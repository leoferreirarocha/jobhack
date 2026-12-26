"""Windows integration. Credentials are protected for the current user with DPAPI."""

import base64
import hashlib
import os
import re
import smtplib
import ssl
import subprocess
import sys
from ctypes import Structure, byref, c_ulong, c_void_p, create_string_buffer, string_at
from email.message import EmailMessage
from pathlib import Path

from .matching import fold, terms

EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", re.ASCII)
TASK = (
    "JobHack-Preview021-" + hashlib.sha256(str(Path.home()).encode()).hexdigest()[:12]
)


class Blob(Structure):
    _fields_ = [("size", c_ulong), ("ptr", c_void_p)]


def protect(value, decrypt=False):
    from ctypes import addressof, windll

    raw = base64.b64decode(value) if decrypt else value.encode()
    buffer = create_string_buffer(raw)
    source = Blob(len(raw), addressof(buffer))
    result = Blob()
    function = (
        windll.crypt32.CryptUnprotectData
        if decrypt
        else windll.crypt32.CryptProtectData
    )
    if not function(byref(source), None, None, None, None, 1, byref(result)):
        raise ValueError("O Windows não conseguiu proteger ou abrir a credencial.")
    try:
        data = string_at(result.ptr, result.size)
        return data.decode() if decrypt else base64.b64encode(data).decode()
    finally:
        windll.kernel32.LocalFree(c_void_p(result.ptr))


def powershell(*args, **values):
    """Windows PowerShell 5. Modules of a newer PowerShell, inherited from the terminal
    that opened the app, would break its own commands."""
    env = {k: v for k, v in os.environ.items() if k.upper() != "PSMODULEPATH"}
    return subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", *args],
        env=env | values, capture_output=True, text=True, timeout=60,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def windows_task(name, flag="", when=(), time=""):
    """Create or replace one task of the current user. No cadence removes it."""
    if os.name != "nt":
        raise ValueError("O agendamento requer Windows.")

    def invoke(*args):
        return subprocess.run(
            ["schtasks.exe", *args],
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=20,
        ).returncode

    if not when:
        if invoke("/Query", "/TN", name) == 0 and invoke("/Delete", "/TN", name, "/F"):
            raise ValueError("O Windows recusou a remoção da tarefa.")
        return
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", time):
        raise ValueError("Escolha o horário.")
    exe = Path(sys.executable)
    command = f'"{exe}" {flag}'
    if not getattr(sys, "frozen", False):
        command = f'"{exe.with_name("pythonw.exe")}" "{Path(__file__).resolve().parents[1] / "app.py"}" {flag}'
    if invoke(
        "/Create", "/TN", name, "/TR", command, "/SC", *when, "/ST", time, "/IT", "/F"
    ):
        raise ValueError(
            "O Agendador do Windows recusou a tarefa. Confira as permissões, o caminho do app e o horário."
        )


def schedule(plan):
    """The recurring search."""
    if plan["cadence"] == "off":
        return windows_task(TASK)
    cadence = {
        "daily": ["DAILY"],
        "weekly": ["WEEKLY", "/D", plan["day"]],
        "hours": ["HOURLY", "/MO", str(int(plan["interval"]))],
    }[plan["cadence"]]
    windows_task(TASK, "--cycle", cadence, plan["time"])


def daily(time):
    """The daily summary. An empty time removes it."""
    windows_task(TASK + "-Daily", "--daily", ["DAILY"] if time else (), time)


def recipient(job):
    if job.get("portal") or job.get("teaser") or "@" not in job["text"]:
        return ""
    matches = set()
    # Accept a wrapped address only when the next line contains that address alone.
    lines = [line.strip() for line in job["text"].splitlines() if line.strip()]
    for i, line in enumerate(lines):
        if (
            "@" not in line
            and i + 1 < len(lines)
            and EMAIL.fullmatch(lines[i + 1].rstrip("."))
            and re.search(
                r"(?:para|to|e-?mail|at|cv|resume|curriculo)\s*:?\s*$", fold(line)
            )
        ):
            line += " " + lines[i + 1]
        normalized = fold(line)
        if re.search(
            r"\b(nao|not|never|duvidas?|perguntas?|questions?|accommodations?|help|doubts?|acessibilidade|privacy|privacidade|denuncia|fraude|acomodacao)\b",
            normalized,
        ):
            continue
        if re.search(
            r"\b(envie|enviar|encaminhe|mandar|mande|encaminhar|send|e-?mail|submit|forward)\b.{0,80}\b(cv|curriculo|resume)\b",
            normalized,
        ):
            matches.update(address.lower() for address in EMAIL.findall(line))
    return next(iter(matches)) if len(matches) == 1 else ""


def gate(job, plan):
    if job.get("portal"):
        return "Portal ou instruções manuais"
    if job.get("teaser") or job.get("stale") or job["source"] == "manual":
        return "Confira a vigência do anúncio"
    if (
        job["mode"] == "A confirmar"
        or not job.get("location")
        or job["location"] == "A confirmar"
    ):
        return "Confirme local e modalidade"
    if job["source"].startswith("community:") and (
        job["location"].lower() in ("remoto", "remote")
    ):
        return "Confirme o país do trabalho remoto"
    if job["review"]:
        return "Confira a remuneração"
    if len(job["common"]) < 2:
        return "Menos de dois termos em comum"
    if (
        job["score"] is None
        or job["score"] < int(plan["threshold"])
        or not job["common"]
    ):
        return "Cobertura abaixo do mínimo ou indisponível"
    dest = recipient(job)
    if not dest:
        return "Portal ou instruções manuais"
    if dest.split("@")[1] not in {v.lower() for v in terms(plan["domains"])}:
        return "Domínio fora da lista autorizada"
    if re.search(
        r"pretensao|assunto|subject|portfolio|cover letter|salary expectation|teste tecnico|deposito|pagamento antecipado|taxa de inscricao|nao envie|do not send|do not (?:e-?mail|submit)|exclusivamente (?:no|pelo) (?:site|portal)|apply (?:only|exclusively) (?:through|via|on)|nao aceitamos curriculos por e-?mail",
        fold(job["text"]),
    ):
        return "Requisitos de envio específicos"
    return ""


def fingerprint(job):
    return hashlib.sha256(
        fold(job["company"] + "|" + job["title"] + "|" + recipient(job)).encode()
    ).hexdigest()


def message_for(job, name, lang="en"):
    from .fit import why

    detail = why(job, lang)
    if lang != "pt":
        return (
            f"Hello,\n\nI am applying for the {job['title']} position at {job['company']}.{detail} "
            "I have attached my resume and would welcome a chance to discuss the role."
            f"\n\nBest regards,\n{name}"
        )
    return (
        f"Olá, equipe de recrutamento!\n\nTenho interesse na vaga de {job['title']}.{detail} "
        "Encaminho meu currículo em anexo e fico à disposição para conversar sobre a oportunidade."
        f"\n\nAtenciosamente,\n{name}"
    )


def deliver(job, plan, secret, pdf, reserve):
    from .languages import filename

    message = EmailMessage()
    message["From"] = plan["sender"]
    message["To"] = recipient(job)
    lang = plan.get("language", "pt")
    message["Subject"] = (
        f"{'Candidatura' if lang == 'pt' else 'Application'} • {job['title']} • {plan['name']}"
    )
    message.set_content(message_for(job, plan["name"], lang))
    message.add_attachment(
        pdf,
        maintype="application",
        subtype="pdf",
        filename=filename(plan["name"], job["title"], lang),
    )
    transmit(message, plan, secret, reserve)


def transmit(message, plan, secret, reserve):
    with smtplib.SMTP_SSL(
        plan["host"], 465, timeout=20, context=ssl.create_default_context()
    ) as smtp:
        smtp.login(plan["sender"], protect(secret, True))
        reserve()
        smtp.send_message(message)
