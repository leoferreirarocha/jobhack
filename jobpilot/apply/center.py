"""Commands of the Automation Center, the profile tab and the review queue.
The screen and the extension only talk to the engine through this module."""

import base64
import json
import re
from urllib.parse import urlsplit

from ..matching import fold, terms
from . import adapters, api, bank, documents, engine, mail, policy, profile, queue, report, store
from .answers import REASONS, RULES, Answer, Responder, Skip
from .questions import Question

RUNNERS = {}
NOTES = {
    # reason: (English, Portuguese)
    "closed": ("The posting is closed.", "A vaga foi encerrada."),
    "stale": ("The posting may be outdated. Refresh jobs.", "A vaga pode estar desatualizada. Atualize as vagas."),
    "no-link": ("The posting has no page to apply on.", "A vaga não tem página de candidatura."),
    "aggregator": ("This site does not allow automation. Use the employer's page.", "Este site não permite automação. Use a página da empresa."),
    "channel-off": ("Channel not selected for this campaign.", "Canal não selecionado nesta campanha."),
    "platform-off": ("Platform not selected for this campaign.", "Plataforma não selecionada nesta campanha."),
    "no-address": ("The posting has no address for resumes.", "A vaga não informa um e-mail para currículos."),
    "payment-request": ("The posting mentions a payment. Check it yourself.", "A vaga menciona pagamento. Verifique você mesmo."),
    "same-posting": ("Same posting already in this campaign.", "Mesma vaga já presente nesta campanha."),
    "mirror": ("Copy of a posting in this campaign.", "Cópia de uma vaga desta campanha."),
    "already-applied": ("You already applied to this posting.", "Você já se candidatou a esta vaga."),
    "repost": ("Repost of a role you applied to.", "Republicação de uma vaga em que você já se candidatou."),
    "possible-repost": ("Possible repost of a role in your history.", "Possível republicação de uma vaga do seu histórico."),
    "login": ("Sign in to the portal, then continue.", "Entre na sua conta do portal e continue."),
    "captcha": ("The portal asks for a check that only you can do.", "O portal pede uma verificação que só você pode fazer."),
    "mfa": ("Enter the code you received.", "Informe o código que você recebeu."),
    "identity": ("The portal asks to verify your identity.", "O portal pede a verificação da sua identidade."),
    "rate-limit": ("The portal asked to slow down.", "O portal pediu para reduzir o ritmo."),
    "refused": ("The portal refused access.", "O portal recusou o acesso."),
    "server-error": ("The portal is having problems.", "O portal está com problemas."),
    "unavailable": ("The page did not respond.", "A página não respondeu."),
    "timeout": ("The page took too long.", "A página demorou demais."),
    "offline": ("No internet connection.", "Sem conexão com a internet."),
    "button": ("A button on the page did not respond.", "Um botão da página não respondeu."),
    "browser-closed": ("The browser window was closed.", "A janela do navegador foi fechada."),
    "browser": ("The browser could not be opened.", "Não foi possível abrir o navegador."),
    "browser-missing": ("Install Google Chrome or Microsoft Edge.", "Instale o Google Chrome ou o Microsoft Edge."),
    "browser-in-use": ("Close the other JobHack browser window.", "Feche a outra janela do navegador do JobHack."),
    "other-instance": ("Another JobHack process is running the queue.", "Outro processo do JobHack está executando a fila."),
    "no-form": ("The application form was not found. The page may have changed.", "O formulário não foi encontrado. A página pode ter mudado."),
    "no-button": ("The button to continue was not found.", "O botão para continuar não foi encontrado."),
    "no-reaction": ("The page did not react to the submission.", "A página não reagiu ao envio."),
    "too-many-pages": ("The form has more steps than expected.", "O formulário tem mais etapas do que o esperado."),
    "page-error": ("The portal showed a message.", "O portal mostrou uma mensagem."),
    "field-invalid": ("The page does not accept a field.", "A página não aceita um dos campos."),
    "not-kept": ("The page changed a filled field.", "A página alterou um campo preenchido."),
    "contradiction": ("Two answers do not agree.", "Duas respostas não combinam."),
    "pilot-approval": ("Ready. Review it and authorize the submission.", "Pronta. Revise e autorize o envio."),
    "unconfirmed": ("Sent, but the portal did not confirm it. Check before trying again.", "Enviada, mas o portal não confirmou. Verifique antes de tentar de novo."),
    "challenge-after-submit": ("The portal asked for a check after the submission.", "O portal pediu uma verificação depois do envio."),
    "interrupted-after-submit": ("Interrupted during the submission. Check the portal.", "Interrompida durante o envio. Verifique o portal."),
    "interrupted": ("Resumed after an interruption.", "Retomada depois de uma interrupção."),
    "paused": ("Paused by you.", "Pausada por você."),
    "requeued": ("Back in the queue.", "De volta à fila."),
    "resolved": ("Questions answered.", "Perguntas respondidas."),
    "not-received": ("You confirmed that nothing was received.", "Você confirmou que nada foi recebido."),
    "confirmed-by-user": ("Confirmed by you.", "Confirmada por você."),
    "address-purpose": ("The address is not meant for applications.", "O endereço não é destinado a candidaturas."),
    "domain-not-authorized": ("Authorize this email domain in Autopilot.", "Autorize este domínio de e-mail no Autopilot."),
    "address-refused": ("The mail server refused the address.", "O servidor de e-mail recusou o endereço."),
    "email-account": ("Check the email account.", "Confira a conta de e-mail."),
    "smtp-connection": ("Could not connect to the mail server.", "Não foi possível conectar ao servidor de e-mail."),
    "document-invalid": ("The PDF failed its integrity check.", "O PDF falhou na verificação de integridade."),
    "document-text": ("The PDF text differs from the approved resume.", "O texto do PDF difere do currículo aprovado."),
    "document-pages": ("Check the number of pages of the resume.", "Confira o número de páginas do currículo."),
    "document-name": ("Your name is not at the top of the resume.", "Seu nome não está no início do currículo."),
    "document-plan": ("Save an Autopilot plan with a tailored resume.", "Salve um plano do Autopilot com currículo adaptado."),
    "document-skills": ("Skills of the resume need your confirmation.", "Competências do currículo precisam da sua confirmação."),
    "document-score": ("Below the minimum match of the plan.", "Abaixo da compatibilidade mínima do plano."),
    "document-format": ("The portal does not accept this file format.", "O portal não aceita este formato de arquivo."),
    "document-size": ("The file is larger than the portal allows.", "O arquivo é maior do que o portal permite."),
    "upload-refused": ("The portal refused the file.", "O portal recusou o arquivo."),
    "upload-unconfirmed": ("The portal did not confirm the file.", "O portal não confirmou o arquivo."),
    "help": ("Waiting for you.", "Aguardando você."),
    "daily-limit": ("Daily limit reached. Continues tomorrow.", "Limite diário atingido. Continua amanhã."),
    "blocked": ("Every remaining portal is paused.", "Todos os portais restantes estão pausados."),
    "layout": ("The page changed. Check it before continuing.", "A página mudou. Confira antes de continuar."),
}


def note(reason):
    if reason in NOTES:
        return list(NOTES[reason])
    if reason in REASONS:
        return list(REASONS[reason])
    if reason:
        return ["Unexpected problem. Try again.", "Problema inesperado. Tente novamente."]
    return ["", ""]


def runner(service):
    key = str(service.folder)
    if key not in RUNNERS:
        RUNNERS[key] = engine.Runner(service)
    return RUNNERS[key]


def busy(service):
    row = RUNNERS.get(str(service.folder))
    return bool(row and row.busy())


# ------------------------------------------------------------------ review


def answer_review(service, db, data):
    """Save an answer and release every application that waited only for it."""
    row = db.execute("SELECT * FROM apply_review WHERE id=? AND status='open'", (int(data["id"]),)).fetchone()
    if not row:
        raise ValueError("This question was already answered.")
    options = tuple(json.loads(row["options"]))
    question = Question(
        text=row["question"], norm=row["normal"], lang=row["lang"], intent=row["intent"], category=row["category"],
        kind=row["kind"], options=options,
    )
    value = data.get("answer")
    if row["kind"] == "multi":
        if not isinstance(value, list) or not value or not set(value) <= set(options):
            raise ValueError("Choose the answers.")
    elif options:
        if value not in options:
            raise ValueError("Choose one of the options.")
    elif row["kind"] == "check":
        value = value is True
    elif not isinstance(value, str) or not value.strip() or len(value) > 10000:
        raise ValueError("Enter the answer.")
    task = db.execute(
        "SELECT t.* FROM apply_waiting w JOIN apply_task t ON t.id=w.task WHERE w.review=? ORDER BY t.id LIMIT 1", (row["id"],)
    ).fetchone()
    scope = {}
    wanted = data.get("scope", "")
    if wanted == "company" and task:
        scope = dict(company=task["company"])
    elif wanted == "platform" and task:
        scope = dict(platform=task["platform"])
    elif wanted == "job" and task:
        scope = dict(company=task["company"], family=task["family"])
    elif wanted == "family" and task and task["family"]:
        scope = dict(family=task["family"])
    bank.learn(db, question, value, dict(job={}), approved=True, origin="user", rule="review", confidence=1, scope=scope)
    db.execute("UPDATE apply_review SET status='answered' WHERE id=?", (row["id"],))
    return dict(released=release(db, row["id"]))


def release(db, review):
    out = 0
    for waiting in db.execute("SELECT task FROM apply_waiting WHERE review=?", (review,)).fetchall():
        still = db.execute(
            "SELECT 1 FROM apply_waiting w JOIN apply_review r ON r.id=w.review WHERE w.task=? AND r.status='open' LIMIT 1", (waiting[0],)
        ).fetchone()
        task = db.execute("SELECT state,submitted_at FROM apply_task WHERE id=?", (waiting[0],)).fetchone()
        if not still and task and task["state"] == "review" and not task["submitted_at"]:
            queue.move(db, waiting[0], "waiting", "resolved", next_at=0, attempts=0)
            out += 1
    return out


def reopen(db):
    """The profile or the rules changed: give the waiting applications another turn."""
    reasons = ("profile-missing", "duration-missing", "absent", "salary-missing", "salary-currency", "statement-missing", "review-category", "consent-required", "no-material", "document-missing", "not-authorized", "document-name", "format")
    marks = ",".join("?" * len(reasons))
    rows = db.execute(f"SELECT id FROM apply_task WHERE state='review' AND submitted_at='' AND reason IN ({marks})", reasons).fetchall()
    for row in rows:
        db.execute("UPDATE apply_review SET status='stale' WHERE status='open' AND id IN (SELECT review FROM apply_waiting WHERE task=?)", (row["id"],))
        db.execute("DELETE FROM apply_waiting WHERE task=?", (row["id"],))
        queue.move(db, row["id"], "waiting", "requeued", next_at=0, attempts=0)
    return len(rows)


def approve(service, db, task):
    """Pilot: the authorization covers exactly the answers and files shown."""
    row = queue.load(db, task)
    if row["state"] != "review" or row["reason"] != "pilot-approval" or not row["checkpoint"].get("preview"):
        raise ValueError("This application is not waiting for authorization.")
    queue.checkpoint(db, task, approved=row["checkpoint"]["preview"])
    queue.move(db, task, "waiting", "resolved", next_at=0, attempts=0)


def open_task(service, db, task):
    """Reopen the page for the person. The task continues by itself afterwards."""
    row = queue.load(db, task)
    if row["submitted_at"] or row["state"] not in ("auth", "review", "blocked", "retry", "waiting", "eligible", "failed"):
        raise ValueError("This action is not available now.")
    queue.move(db, task, "waiting", "requeued", next_at=0)
    service.put(db, "applyAssist", dict(task=task))
