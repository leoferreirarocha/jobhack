"""Commands of the Automation Center, the profile tab and the review queue.
The screen and the extension only talk to the engine through this module."""

import base64
import json
import sys
from itertools import zip_longest
from urllib.parse import urlsplit

from .. import delivery, launcher
from ..matching import terms
from . import adapters, api, bank, documents, engine, families, health, logins, mail, options as choices, policy, profile, queue, report, store, tidy
from .answers import REASONS, RULES, Answer, Pending, Responder
from .questions import RULES as INTENTS, Question, yes_no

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
    "login": ("This portal only accepts applications from an account. Sign in, or save the account so JobHack signs in for you.", "Este portal só aceita candidaturas com conta. Entre, ou salve a conta para o JobHack entrar por você."),
    "login-refused": ("The portal refused the saved account. Correct it: JobHack does not try it again.", "O portal recusou a conta salva. Corrija: o JobHack não tenta de novo com ela."),
    "account": ("The form creates an account. Save the password you want for this site.", "O formulário cria uma conta. Salve a senha que você quer usar neste site."),
    "sent-by-user": ("Sent by you in the JobHack window.", "Enviada por você na janela do JobHack."),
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
    "resume-mismatch": ("An answer does not match the attached resume.", "Uma resposta não combina com o currículo anexado."),
    "watching": ("Up to date. New jobs join the queue when they appear.", "Tudo em dia. Vagas novas entram na fila quando aparecerem."),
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
    if not scope:
        complete(db, question, value)
    db.execute("UPDATE apply_review SET status='answered' WHERE id=?", (row["id"],))
    return dict(released=release(db, row["id"]))


KEYS = {intent: key for intent, _, key, _ in INTENTS if key}


def complete(db, question, value):
    """An answer about the person also fills the empty field of the profile, so the next
    form that asks it in other words is answered too."""
    key = KEYS.get(question.intent, "")
    spec = profile.F.get(key)
    if not spec or spec["kind"] not in ("text", "yesno", "choice", "date") or profile.load(db).state(key):
        return
    if spec["kind"] == "yesno":
        value = {True: "yes", False: "no"}.get(value) or yes_no(str(value))
    elif spec["kind"] == "choice":
        value = next((k for k in spec["options"] if k == value or choices.match(k, str(value))), "")
    elif not isinstance(value, str) or question.options and spec["kind"] == "date":
        return
    try:
        if value:
            profile.save(db, {key: dict(value=value)})
    except ValueError:
        pass  # Written in another format: the saved answer still serves the same question.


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
    reasons = ("profile-missing", "duration-missing", "absent", "salary-missing", "salary-currency", "statement-missing", "review-category", "consent-required", "no-material", "document-missing", "not-authorized", "document-name", "format", "resume-mismatch")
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


def approve_all(service, db, ident):
    """The same authorization, for every application that is ready to be read."""
    rows = db.execute("SELECT id FROM apply_task WHERE campaign=? AND state='review' AND reason='pilot-approval'", (ident,)).fetchall()
    for row in rows:
        approve(service, db, row["id"])
    return len(rows)


def stop_following(db, ident):
    """Finish what is in the queue without looking for more jobs."""
    row = queue.campaign(db, ident)
    if not row or row["status"] not in ("running", "paused"):
        raise ValueError("This action is not available now.")
    db.execute(
        "UPDATE apply_campaign SET options=?,reason=CASE WHEN reason='watching' THEN '' ELSE reason END WHERE id=?",
        (store.dump(row["options"] | dict(follow=False)), ident),
    )


def accept(db, task):
    """The candidate checked the differences and keeps these answers and this file."""
    row = queue.load(db, task)
    if row["state"] != "review" or row["reason"] != "resume-mismatch" or not row["checkpoint"].get("clash"):
        raise ValueError("This application is not waiting for this check.")
    queue.checkpoint(db, task, accepted=documents.signature(row["checkpoint"]["clash"]))
    queue.move(db, task, "waiting", "resolved", next_at=0, attempts=0)


def open_task(service, db, task):
    """Reopen the page for the person. The task continues by itself afterwards."""
    row = queue.load(db, task)
    if row["submitted_at"] or row["state"] not in ("auth", "review", "blocked", "retry", "waiting", "eligible", "failed"):
        raise ValueError("This action is not available now.")
    queue.move(db, task, "waiting", "requeued", next_at=0)
    service.put(db, "applyAssist", dict(task=task))


# ----------------------------------------------------------------- campaigns


def candidates(service, db, ids=None, filters=None):
    """Jobs of the current search, best matches first, or an explicit selection."""
    filters = filters or service.get(db, "profile", {})
    if ids is not None:
        if not isinstance(ids, list) or not 0 < len(ids) <= 20000:
            raise ValueError("Select the jobs.")
        items = [dict(id=str(i), score=None, status="", delivery="") for i in dict.fromkeys(ids)]
    else:
        items = service.search(db, filters, version=service.get(db, "equipped", 0))["items"]
    for item in items:
        if item.get("status") in ("Candidatura", "Entrevista", "Proposta", "Encerrada", "Oculta") or item.get("delivery"):
            continue
        row = db.execute("SELECT body,active FROM jobs WHERE id=?", (item["id"],)).fetchone()
        if not row:
            continue
        job = json.loads(row["body"])
        yield job | dict(recipient=delivery.recipient(job), score=item.get("score"), active=bool(row["active"]))


def selected(service, db, opts, ids=None):
    rows = chosen(service, db, opts, ids)
    return alternate(rows) if opts["pilot"] else rows


def alternate(rows):
    """One job of each portal at a time, in the order they came: a pilot of any size
    tries every portal the search has."""
    groups = {}
    for job in rows:
        groups.setdefault(adapters.identify(job.get("url") or "")["platform"], []).append(job)
    return [job for turn in zip_longest(*groups.values()) for job in turn if job]


def chosen(service, db, opts, ids=None):
    for job in candidates(service, db, ids, opts.get("filters")):
        if opts["minScore"] and (job["score"] is None or job["score"] < opts["minScore"]):
            continue
        email = opts["emails"] and job["recipient"]
        if not email:
            if not opts["portals"]:
                continue
            if opts["platforms"] and adapters.identify(job.get("url") or "")["platform"] not in opts["platforms"]:
                continue
        yield job


COMMON = ("disability", "adult", "workedHere", "relatives", "conflictInterest", "publicOfficial", "nonCompete", "race", "gender", "nationality", "currentSalary", "certifications")


def missing(facts):
    """Statements that many forms ask and only the person can give."""
    out = [k for k in COMMON if not facts.state(k)]
    if facts.value("disability") == "yes":
        out += [k for k in ("disabilityType", "disabilityNearest", "accommodationNeeded") if not facts.state(k)]
    return [[profile.F[k]["en"], profile.F[k]["pt"]] for k in out]


def readiness(service, db):
    """What is missing before a campaign can start, in the order it should be solved."""
    facts, rules = profile.load(db), policy.load(service, db)
    plan = service.get(db, "plan", {}) or {}
    return dict(
        resume=bool(service.get(db, "resume", "").strip()),
        contact=bool(facts.name() and facts.value("email")),
        authorized=bool(rules.get("authorized")),
        legal=sum(facts.state(k) != "" for k in ("workAuthorization", "sponsorship", "consentPrivacy", "consentTruth")),
        salary=bool(facts.value("salary")),
        common=missing(facts),
        mode=rules["mode"],
        email=bool(plan.get("sender") and service.get(db, "secret") and terms(plan.get("domains", ""))),
    )


def settings(data):
    opts = queue.options(data.get("options") or {})
    if opts["pilot"]:
        # Up to 50 applications, and each submission is authorized one by one.
        opts["limit"] = opts["pilot"]
    return opts


def preview(service, db, data):
    opts = settings(data)
    kinds, total = {}, 0
    for job in selected(service, db, opts, data.get("ids")):
        kind = "email" if opts["emails"] and job["recipient"] else adapters.identify(job.get("url") or "")["platform"]
        kinds[kind] = kinds.get(kind, 0) + 1
        total += 1
    found = total
    if opts["limit"]:
        total = min(total, opts["limit"])
    return dict(total=total, found=found, platforms=kinds, changed=[k for k in health.changed(service, db) if k in kinds], ready=readiness(service, db), options=opts)


def begin(service, db, data):
    if data.get("confirm") is not True:
        raise ValueError("Confirm the authorization to submit.")
    ready = readiness(service, db)
    if not ready["resume"]:
        raise ValueError("Add your resume first.")
    if not ready["contact"]:
        raise ValueError("Complete your name and email in Application Profile Setup.")
    if not ready["authorized"]:
        raise ValueError("Authorize the answer rules first.")
    opts = settings(data)
    opts.pop("filters", None)
    if data.get("ids") is not None:
        opts["follow"] = False  # A list chosen by hand has no filters to follow.
    if opts["follow"]:
        # Later searches on the screen must not change what was authorized here.
        opts["filters"] = service.get(db, "profile", {})
    if opts["emails"] and not ready["email"]:
        raise ValueError("Set up the email account and the authorized domains first.")
    if queue.running(db):
        raise ValueError("Pause the other campaign first.")
    count = db.execute("SELECT count(*) FROM apply_campaign").fetchone()[0] + 1
    ident = queue.create(db, str(data.get("name") or f"#{count:04d}"), opts, selected(service, db, opts, data.get("ids")), adapters.identify)
    if getattr(sys, "frozen", False) and opts["portals"] and health.due(service, db):
        health.ask(service, db)  # A form that changed is known before the first application.
    queue.control(db, ident, "start")
    return ident


OPEN_QUESTION = "SELECT 1 FROM apply_waiting w JOIN apply_review r ON r.id=w.review WHERE w.task=t.id AND r.status='open'"


def pending_count(db, ident=0):
    """How many decisions wait for the candidate: a portal or a question counts once."""
    row = queue.campaign(db, ident)
    total = db.execute("SELECT count(*) FROM apply_review WHERE status='open'").fetchone()[0]
    total += db.execute("SELECT count(*) FROM mail_signal WHERE status='suggested'").fetchone()[0]
    if row:
        total += db.execute(
            "SELECT count(DISTINCT CASE WHEN platform='gupy' THEN platform ELSE domain END||(reason IN ('login','login-refused','account'))) FROM apply_task WHERE campaign=? AND state='auth'", (row["id"],)
        ).fetchone()[0]
        total += db.execute(
            f"SELECT count(*) FROM apply_task t WHERE campaign=? AND state IN ('review','blocked','uncertain') AND NOT EXISTS({OPEN_QUESTION})", (row["id"],)
        ).fetchone()[0]
    return total


def pending(db, ident=0, limit=80):
    """One list, most urgent first: an interview to confirm, what stops a whole portal,
    what is one click from being sent, what may already have been sent, questions by
    reach, and the rest."""
    row = queue.campaign(db, ident)
    letters = [dict(r) | dict(kind="mail", said=r["kind"]) for r in db.execute(
        "SELECT id,job,company,title,kind,at,sender,subject FROM mail_signal WHERE status='suggested' ORDER BY kind!='interview',at DESC LIMIT ?", (limit,)
    )]
    out = [r for r in letters if r["said"] == "interview"]
    if row:
        for r in db.execute(
            """SELECT min(id) AS task,domain,platform,reason,count(*) AS tasks,json_extract(checkpoint,'$.site') AS site FROM apply_task
               WHERE campaign=? AND state='auth' GROUP BY CASE WHEN platform='gupy' THEN platform ELSE domain END,reason IN ('login','login-refused','account') ORDER BY tasks DESC""",
            (row["id"],),
        ):
            entry = r["reason"] in queue.ENTRY
            site = logins.SHARED.get(r["platform"]) or r["site"] or r["domain"]
            out.append(dict(r) | dict(kind="signin" if entry else "check", site=site if entry else "", text=note(r["reason"])))
        for kind, rule in (("approve", "state='review' AND reason='pilot-approval'"), ("uncertain", "state='uncertain'")):
            for r in db.execute(f"SELECT id AS task,company,title,platform,state,reason FROM apply_task WHERE campaign=? AND {rule} ORDER BY id LIMIT ?", (row["id"], limit)):
                out.append(dict(r) | dict(kind=kind, text=note(r["reason"])))
    out += [r for r in letters if r["said"] != "interview"]
    for r in sorted(bank.pending(db), key=lambda r: -r["tasks"]):
        out.append(r | dict(kind="question", field=r["kind"], note=note(r["reason"])))
    if row:
        for r in db.execute(
            f"""SELECT id AS task,company,title,platform,state,reason FROM apply_task t WHERE campaign=? AND state IN ('review','blocked')
                AND reason!='pilot-approval' AND NOT EXISTS({OPEN_QUESTION}) ORDER BY state DESC,id LIMIT ?""", (row["id"], limit),
        ):
            out.append(dict(r) | dict(kind="look", text=note(r["reason"])))
    return dict(items=out[:limit], total=pending_count(db, ident))


def overview(service, db, ident=0):
    row = queue.campaign(db, ident)
    out = dict(
        ready=readiness(service, db),
        campaign=queue.progress(db, row["id"]) if row else None,
        campaigns=[dict(r) for r in db.execute("SELECT id,name,status,created FROM apply_campaign ORDER BY id DESC LIMIT 50")],
        pending=pending_count(db, ident),
        states={k: list(v) for k, v in queue.STATES.items()},
        speeds=queue.SPEEDS, floor=queue.FLOOR,
        health=health.view(service, db),
        accounts=logins.view(service, db), storage=tidy.usage(service, db),
        assist=service.get(db, "applyAssist", {}), startup=launcher.startup_status(),
    )
    if out["campaign"]:
        camp = out["campaign"]
        camp["note"] = note(camp["reason"])
        camp["options"].pop("filters", None)
        last = service.get(db, "applyFollow", {})
        if camp["options"].get("follow") and camp["status"] in ("running", "paused"):
            camp["follow"] = {k: last.get(k) for k in ("next", "at", "added")} if last.get("campaign") == camp["id"] else dict(next=0, at="", added=0)
        for item in camp["recent"]:
            item["text"] = note(item["note"])
        for item in camp["paused"]:
            item["text"] = note(item["reason"])
            item["forever"] = item["blocked"] > 1e12
        if camp["current"] and camp["current"]["rule"]:
            camp["current"]["rule"] = list(RULES[camp["current"]["rule"]][1:]) if camp["current"]["rule"] in RULES else ["", ""]
    worker = RUNNERS.get(str(service.folder))
    out["worker"] = note(worker.message) if worker and worker.message else ["", ""]
    return out


def details(db, task):
    out = report.receipt(db, task)
    row = queue.load(db, task)
    out["note"] = note(out["reason"])
    out["submitted"] = bool(row["submitted_at"])
    out["clash"] = row["checkpoint"].get("clash", [])
    out["blocking"] = out["reason"] == "resume-mismatch"
    out["portalMessage"] = row["checkpoint"].get("message", "")
    out["confirmationText"] = list(report.CONFIRMATION.get(out["confirmation"], ("", "")))
    for event in out["events"]:
        event["text"] = note(event["note"])
    return out


# ------------------------------------------------------------------- answers


def responder(service, db, job, platform="", number=0):
    facts = profile.load(db)
    filters = service.get(db, "subscription", {}) or service.get(db, "profile", {}) or {}
    return Responder(
        db, facts, policy.load(service, db), job, resume=service.get(db, "resume", ""), platform=platform,
        campaign=number, extra=terms(filters.get("extra", "")),
    )


def explain(found, question):
    base = dict(question=question.text, intent=question.intent, category=question.category, kind=question.kind)
    if isinstance(found, Answer):
        return base | dict(
            status="answer", answer=found.value, text=found.text, indexes=list(found.indexes), rule=found.rule, nature=found.nature,
            source=list(RULES[found.rule][1:]), confidence=found.confidence, facts=found.facts, private=question.category == "E",
        )
    if isinstance(found, Pending):
        return base | dict(status="review", reason=found.reason, note=note(found.reason), draft=found.draft)
    return base | dict(status="skip")


def answers_for(service, db, data):
    """The same engine for the desktop simulator and for JobHack Fill. The fields come
    from an external page and are only read as questions."""
    fields = data.get("fields")
    if not isinstance(fields, list) or not 0 < len(fields) <= 150:
        raise ValueError("Invalid form.")
    clean = []
    for f in fields:
        if not isinstance(f, dict):
            raise ValueError("Invalid form.")
        rows = f.get("options") if isinstance(f.get("options"), list) else []
        limits = f.get("limits") if isinstance(f.get("limits"), dict) else {}
        kind = f.get("type") if f.get("type") in ("text", "textarea", "email", "tel", "url", "number", "date", "month", "select", "radio", "checkbox", "checkboxes", "multiselect", "combobox", "buttons", "file") else "text"
        clean.append(dict(
            {k: str(f.get(k) or "")[:2000] for k in ("label", "name", "id", "autocomplete", "placeholder", "description")},
            type=kind, options=[str(o)[:300] for o in rows[:300]], required=f.get("required") is not False,
            limits={k: limits[k] for k in ("max", "low", "high") if isinstance(limits.get(k), (int, float, str)) and str(limits[k]).strip()},
        ))
    job = None
    if data.get("job"):
        row = db.execute("SELECT body FROM jobs WHERE id=?", (str(data["job"]),)).fetchone()
        job = json.loads(row[0]) if row else None
    job = job or dict(
        id="", title=str(data.get("title") or "")[:260], company=str(data.get("company") or "")[:130],
        text=str(data.get("text") or "")[:50000], location=str(data.get("location") or "")[:300], level="", mode="",
    )
    platform = adapters.identify(str(data.get("url") or job.get("url") or ""))["platform"]
    engine_ = responder(service, db, job, platform)
    questions = engine_.read(clean, str(data.get("lang") or "")[:2], adapters.get(platform).hints)
    out = []
    for f, q in zip(clean, questions):
        if f["type"] == "file":
            out.append(explain(None, q) | dict(status="file", document=document_kind(service, db, str(data.get("url") or "")) if q.intent == "resume" else None))
        else:
            out.append(explain(engine_.answer(q, f["required"]), q))
    return dict(answers=out, platform=platform, job=job["id"], authorized=bool(engine_.rules.get("authorized")))


def queued(db, url):
    found = adapters.identify(url)
    job = dict(url=url, id="")
    row = db.execute(
        "SELECT id FROM apply_task WHERE identity IN (?,?) ORDER BY id DESC LIMIT 1", (queue.identity(job, found), queue.identity(job)),
    ).fetchone()
    return found, row


def document_kind(service, db, url):
    """Which resume JobHack Fill would attach, before it is prepared."""
    _, row = queued(db, url)
    if row and queue.load(db, row[0])["version"]:
        return ["The one prepared for this job", "O preparado para esta vaga"]
    return ["Your resume, tailored to this page", "Seu currículo, adaptado a esta página"]


def document(service, db, data):
    """The resume for the form open in the person's browser: the one of the queue when
    there is one, else prepared under the same saved plan as a campaign."""
    from .. import companion

    url = str(data.get("url") or "")
    _, row = queued(db, url)
    task = queue.load(db, row[0]) if row else None
    source = db.execute("SELECT body FROM jobs WHERE id=?", (task["job"],)).fetchone() if task else None
    opts = queue.options(dict(document="adapted"))
    if source:
        job, opts = json.loads(source[0]), queue.campaign(db, task["campaign"])["options"]
    elif str(data.get("text") or "").strip() and str(data.get("company") or "").strip():
        job = companion.from_page({k: str(data.get(k) or "")[:50000] for k in ("url", "title", "company", "text", "location")}, store.now)
    else:
        # A form without its description: nothing to tailor for.
        job, opts = dict(id="", title=str(data.get("title") or "")[:260], company="", text="", url=url), opts | dict(document="base")
    facts = profile.load(db)
    name = facts.name() or (service.get(db, "plan", {}) or {}).get("name", "")
    try:
        found = documents.prepare(service, db, job, task or dict(version=0, digest=""), opts, name)
    except documents.Unavailable as err:
        return dict(note=note(str(err)))
    if task and not task["submitted_at"] and task["state"] not in queue.ACTIVE:
        db.execute("UPDATE apply_task SET version=?,document=?,digest=? WHERE id=?", (found["version"], found["name"], found["digest"], task["id"]))
    return dict(name=found["name"], version=found["version"], size=found["size"], data=base64.b64encode(found["pdf"]).decode("ascii"))


def page(service, db, url, sent=False):
    """State of an address open in the person's browser, for JobHack Fill."""
    found, row = queued(db, url)
    out = dict(platform=found["platform"], name=adapters.get(found["platform"]).name, task=None)
    if not row:
        return out
    task = queue.load(db, row[0])
    open_ = task["state"] in ("found", "review", "auth", "blocked", "uncertain", "failed", *queue.READY)
    if sent and open_:
        # Sent by the person outside the runner: their word is the evidence.
        task, open_ = engine.confirm(service, db, task["id"], "confirmed-by-user", dict(kind="user", at=store.now())), False
    out["task"] = dict(id=task["id"], title=task["title"], company=task["company"], state=list(queue.STATES[task["state"]]), note=note(task["reason"]), open=open_)
    return out


def edit_bank(db, data):
    ident = int(data["id"])
    row = db.execute("SELECT * FROM apply_bank WHERE id=?", (ident,)).fetchone()
    if not row:
        raise ValueError("Answer not found.")
    if data.get("delete") is True:
        db.execute("DELETE FROM apply_bank WHERE id=?", (ident,))
        return
    if data.get("revoke") is True:
        db.execute("UPDATE apply_bank SET approved=0 WHERE id=?", (ident,))
        return
    value, old = data.get("answer"), bank.value(row)
    if not isinstance(value, (str, bool, list)) or value in ("", []) or len(str(value)) > 10000:
        raise ValueError("Enter the answer.")
    history = json.loads(row["corrections"])
    if old != value:
        history.append(dict(at=store.now(), answer=None if row["sealed"] else old, origin=row["origin"], rule=row["rule"]))
    db.execute(
        "UPDATE apply_bank SET answer=?,origin='user',rule='review',approved=1,confidence=1,at=?,corrections=? WHERE id=?",
        (store.seal(value) if row["sealed"] else store.dump(value), store.now(), store.dump(history[-20:]), ident),
    )


# -------------------------------------------------------------------- screen


def action(service, cmd, data):
    """Every command of the engine. Only the app and its paired extension reach it."""
    if cmd == "applyTestMail":
        with service.connection() as db:
            plan, secret = service.get(db, "plan", {}) or {}, service.get(db, "secret")
        return mail.test(plan, secret)
    if cmd == "applyStartup":
        return dict(state=launcher.startup(data.get("enable") is True) if "enable" in data else launcher.startup_status())
    wake, freed = False, 0
    with service.connection() as db:
        if cmd == "applyCenter":
            out = overview(service, db, int(data.get("id") or 0))
        elif cmd == "applyProfile":
            if data.get("sync") is True:
                profile.sync(service, db)
            out = profile.view(db) | dict(
                policy=policy.load(service, db), policyLog=service.get(db, "applyPolicyLog", [])[-20:], presets=policy.PRESETS,
                families=[[k, families.label(k, "en"), families.label(k, "pt")] for k in families.FAMILIES],
                files=documents.files(service, db), apis=sorted(service.get(db, "applyApis", {})), ready=readiness(service, db),
            )
        elif cmd == "applySaveProfile":
            profile.save(db, data["fields"])
            released, wake = reopen(db), True
            out = dict(released=released, ready=readiness(service, db))
        elif cmd == "applyPolicy":
            saved = policy.save(service, db, data)
            reopen(db)
            wake, out = True, saved
        elif cmd == "applyFile":
            if data.get("remove"):
                out = documents.detach(service, db, str(data["remove"]))
            else:
                try:
                    blob = base64.b64decode(data["body"], validate=True)
                except ValueError:
                    raise ValueError("Use a PDF, PNG or JPG file up to 6 MB.") from None
                out = documents.attach(service, db, data.get("kind"), str(data.get("name") or ""), blob)
        elif cmd == "applyApi":
            out = api.configure(service, db, data.get("platform"), str(data.get("org") or ""), str(data.get("key") or ""))
        elif cmd == "applyAsk":
            out = answers_for(service, db, data)
        elif cmd == "applyPage":
            out = page(service, db, str(data.get("url") or "")[:2000], data.get("sent") is True)
        elif cmd == "applyDocument":
            out = document(service, db, data)
        elif cmd == "applyPreview":
            out = preview(service, db, data)
        elif cmd == "applyStart":
            out = dict(id=begin(service, db, data))
            wake = True
        elif cmd == "applyControl":
            wanted = data.get("action")
            if wanted not in ("start", "pause", "resume", "cancel"):
                raise ValueError("This action is not available now.")
            out = dict(status=queue.control(db, int(data["id"]), wanted))
            if wanted == "cancel":
                row = queue.campaign(db, int(data["id"]))
                freed = tidy.clean(service, db, row["options"].get("cleanup", "light"), row["id"])["bytes"]
            wake = True
        elif cmd == "applyTasks":
            group = data.get("group", "")
            groups = dict(done=queue.DONE, help=("review", "auth", "blocked", "uncertain"), waiting=("found", *queue.READY), active=queue.ACTIVE)
            states = groups.get(group) or ((group,) if group in queue.STATES else ())
            out = queue.listing(db, int(data["id"]), states=states, before=int(data.get("before") or 0), text=str(data.get("text") or "")[:80])
            for item in out["items"]:
                item["text"] = note(item["reason"])
        elif cmd == "applyTask":
            out = details(db, int(data["id"]))
        elif cmd == "applyRequeue":
            task = int(data.get("task") or 0)
            states = ("review", "auth", "blocked", "failed", "retry") if task else ("blocked", "failed", "retry")
            out = dict(released=queue.requeue(db, int(data["id"]), task=task, states=states))
            wake = True
        elif cmd == "applyOpen":
            if data.get("task"):
                open_task(service, db, int(data["task"]))
            else:
                url = str(data.get("url") or "")
                if urlsplit(url).scheme != "https" or not urlsplit(url).hostname:
                    raise ValueError("Enter an HTTPS address.")
                service.put(db, "applyAssist", dict(url=url[:2000]))
            wake, out = True, {}
        elif cmd == "applyHealth":
            if not health.samples(db):
                raise ValueError("Refresh jobs first: there is no open job in a known portal.")
            health.ask(service, db)
            wake, out = True, health.view(service, db)
        elif cmd == "applyCloseBrowser":
            service.put(db, "applyAssist", {})
            out = {}
        elif cmd == "applyApprove":
            approve(service, db, int(data["task"]))
            wake, out = True, {}
        elif cmd == "applyAccept":
            accept(db, int(data["task"]))
            wake, out = True, {}
        elif cmd == "applyApproveAll":
            out = dict(released=approve_all(service, db, int(data["id"])))
            wake = True
        elif cmd == "applyLogin":
            if data.get("remove"):
                logins.remove(service, db, str(data["remove"]))
                out = dict(released=0)
            else:
                out = dict(released=queue.entered(db, logins.save(service, db, data)))
                wake = True
            out["accounts"] = logins.view(service, db)
        elif cmd == "applyTidy":
            out = tidy.clean(service, db, data.get("mode"))
        elif cmd == "applyFollow":
            stop_following(db, int(data["id"]))
            wake, out = True, {}
        elif cmd == "applyReconcile":
            row = queue.reconcile(db, int(data["task"]), data.get("result"))
            reconcile_history(service, db, row, data.get("result"))
            wake, out = True, {}
        elif cmd == "applyRelease":
            queue.release(db, str(data["domain"]))
            wake, out = True, {}
        elif cmd == "applyPending":
            out = pending(db, int(data.get("id") or 0))
        elif cmd == "applyAnswer":
            out = answer_review(service, db, data)
            wake = True
        elif cmd == "applyBank":
            out = bank.entries(db, int(data.get("before") or 0), text=str(data.get("text") or "")[:80])
        elif cmd == "applyBankEdit":
            edit_bank(db, data)
            out = {}
        elif cmd == "applyExport":
            out = dict(name=f"jobhack-report-{int(data['id']):04d}." + str(data.get("kind")), body=report.export(db, int(data["id"]), data.get("kind"), data.get("private") is True))
        elif cmd == "applyReport":
            out = report.summary(db, int(data["id"]))
        else:
            raise ValueError("Unknown command.")
        active = queue.running(db) is not None or bool(service.get(db, "applyAssist", {})) or bool(service.get(db, health.KEY, {}).get("run"))
    # After the commit, so the worker sees what was just saved.
    if cmd == "applyTidy":
        freed = tidy.WORTH if out["bytes"] else 0  # Asked for by the person: always worth it.
    tidy.compact(service, freed)
    if wake and active:
        runner(service).ensure()
    return out


def reconcile_history(service, db, row, result):
    """Keep the shared history in agreement with what the person verified."""
    if result == "applied":
        found = db.execute("SELECT body FROM jobs WHERE id=?", (row["job"],)).fetchone()
        if found:
            engine.record(db, json.loads(found[0]), row["version"], row["state"])
    elif row["channel"] == "email":
        db.execute("DELETE FROM sent WHERE id=? AND status='Verificar envio'", (row["job"],))


def resume(service):
    """On startup: continue a campaign that was running when the app closed."""
    with service.connection() as db:
        service.put(db, "applyAssist", {})
        active = queue.running(db) is not None or bool(service.get(db, health.KEY, {}).get("run"))
    if active:
        runner(service).ensure()
    return active


def scheduled(service):
    """Task Scheduler: advance the running campaign without the interface."""
    with service.connection() as db:
        if queue.running(db) is None:
            return "idle"
    return runner(service).serve(once=True)


def examine(service):
    """Daily run: check the portals here, unless the open app is using the browser."""
    with service.connection() as db:
        if queue.running(db) is not None:
            return health.ask(service, db)  # The campaign checks them before it goes on.
        health.ask(service, db)
    worker = engine.Runner(service)
    worker.serve(once=True)


def reset(service):
    worker = RUNNERS.pop(str(service.folder), None)
    if worker:
        worker.stop()
    (service.folder / "browser-session").unlink(missing_ok=True)
    for name in ("browser", "documents", "evidence"):
        # Sessions of the portals and private files belong to the data being erased.
        import shutil

        shutil.rmtree(service.folder / name, ignore_errors=True)


def stop(service, timeout=15):
    """Leave the queue at its last checkpoint. The next start continues it."""
    worker = RUNNERS.pop(str(service.folder), None)
    if worker:
        worker.stop(timeout)
