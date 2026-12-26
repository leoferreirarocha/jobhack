"""Optional reading of the candidate's own mailbox, to recognize what employers answer.
The folder is opened read-only and messages stay unread. A message is data: it can only
move an application the candidate already sent, and every move can be undone."""

import email
import email.policy
import email.utils
import html
import imaplib
import json
import re
import ssl
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256

from . import outcomes, progress
from .apply import queue, store
from .matching import fold

SCHEMA = """
CREATE TABLE IF NOT EXISTS mail_signal(
  id INTEGER PRIMARY KEY AUTOINCREMENT, message TEXT UNIQUE NOT NULL, job TEXT NOT NULL,
  company TEXT NOT NULL, title TEXT NOT NULL, kind TEXT NOT NULL, at TEXT NOT NULL,
  sender TEXT NOT NULL, subject TEXT NOT NULL, status TEXT NOT NULL,
  before TEXT NOT NULL DEFAULT '{}', found TEXT NOT NULL
);
"""
KEY, SECRET = "mailbox", "mailboxSecret"
HOSTS = {
    "imap.gmail.com": ("gmail.com", "googlemail.com"),
    "imap.mail.yahoo.com": ("yahoo.com", "yahoo.com.br", "ymail.com", "rocketmail.com"),
    "imap.mail.me.com": ("icloud.com", "me.com", "mac.com"),
    "imap.uol.com.br": ("uol.com.br",),
    "imap.bol.com.br": ("bol.com.br",),
    "imap.terra.com.br": ("terra.com.br",),
    "imap.zoho.com": ("zoho.com", "zohomail.com"),
    "imap.gmx.com": ("gmx.com",),
}
MICROSOFT = r"@(?:outlook|hotmail|live|msn)\."
# Systems that write on behalf of the employer.
SENDERS = re.compile(
    r"(?:^|\.)(?:greenhouse(?:-mail)?\.io|lever\.co|ashbyhq\.com|workable(?:mail)?\.com|gupy\.(?:io|com\.br)|smartrecruiters\.com|myworkday(?:jobs)?\.com|icims\.com|teamtailor(?:-mail)?\.com|breezy\.hr|recruitee\.com|jobvite\.com|bamboohr\.com|successfactors\.(?:com|eu)|kenoby\.com|solides\.(?:com\.br|jobs)|pandape\.com|personio\.(?:de|com))$"
)
IF = re.compile(r"\b(?:if|should you|in case|may(?! \d)|might|whether|caso|se (?:voce|seu|sua|o seu|a sua|houver|for|formos)|podera|poderemos|eventual)\b")
LATER = re.compile(r"\b(?:if|caso|se)\b.{0,60}\b(?:select|match|shortlist|success|fit|suit|selecion|perfil|compat|avanc|aprov)")
REJECTED = re.compile(
    r"\bnot (?:be )?(?:mov(?:e|ing)|proceed(?:ing)?|progress(?:ing)?|continu(?:e|ing)|advanc(?:e|ing)) (?:forward |further |ahead )?(?:with )?"
    r"|\b(?:decided|chosen|chose) to (?:proceed|move forward|move ahead|continue|pursue) (?:with )?(?:an)?other"
    r"|\b(?:unfortunately|regret).{0,140}\b(?:application|candidacy|position|role|not (?:been )?(?:selected|successful))"
    r"|\b(?:position|role|job) (?:has been|was|is now|has already been) (?:filled|closed|cancell?ed)"
    r"|\byou (?:were|have) not (?:been )?(?:selected|successful)"
    r"|\bnao (?:seguir(?:emos|a|ao)?|daremos (?:continuidade|sequencia|andamento)|avancar(?:emos|a)?|prosseguir(?:emos|a)?|foi (?:possivel|selecionad\w+|aprovad\w+|escolhid\w+))"
    r"|\b(?:optamos|decidimos) (?:por )?(?:seguir|continuar|avancar|prosseguir) com outr"
    r"|\binfelizmente\b.{0,140}\b(?:processo|vaga|candidatura|perfil|etapa)"
    r"|\bvaga (?:foi|esta|ja foi) (?:encerrada|preenchida|cancelada|congelada)"
    r"|\b(?:processo seletivo|sua participacao).{0,40}\b(?:foi encerrad[oa]|chegou ao fim)"
)
INTERVIEW = re.compile(
    r"\b(?:invit(?:e|ed|ing) you|like to (?:invite|schedule|set up|arrange|book)|love to (?:invite|schedule)|want to (?:schedule|invite)).{0,90}\b(?:interview|call|chat|conversation|meeting)\b"
    r"|\b(?:like|love|want) to (?:speak|talk|chat|meet) with you\b"
    r"|\b(?:schedule|book|confirm|confirmed|arrange|pick a time for|choose a time for) (?:a |an |your |the )?(?:\w+ ){0,3}(?:interview|call with)"
    r"|\byour (?:\w+ ){0,3}interview (?:is|has been|was|with|on)\b"
    r"|\binterview (?:invitation|confirmation|scheduled|confirmed)"
    r"|\b(?:convida\w*|convite|gostari\w+ de (?:convida\w*|agendar|marcar|conversar)|queremos (?:agendar|marcar|conversar|te conhecer)|vamos (?:agendar|marcar)).{0,90}\b(?:entrevista|conversa\w*|bate.papo|reuniao|com voce)\b"
    r"|\b(?:agendar|marcar|agende|escolha (?:o|um) horario (?:para|da)|confirmar|confirmada) (?:a |sua |uma |nossa )?(?:\w+ ){0,2}entrevista"
    r"|\b(?:sua )?entrevista (?:\w+ ){0,3}(?:agendada|marcada|confirmada|esta)\b"
)
CONFIRMED = re.compile(
    r"\bthank(?:s| you) (?:so much |very much )?for (?:applying|your (?:application|interest|submission)|submitting)"
    r"|\b(?:received|got) your (?:application|resume|cv)|\byour application (?:for .{0,90} )?(?:has been|was|is) (?:received|submitted|sent|confirmed)"
    r"|\bapplication (?:received|submitted|confirmation)"
    r"|\brecebemos (?:a |o )?(?:sua? |seu )?(?:candidatura|inscricao|curriculo)|\b(?:candidatura|inscricao) .{0,90}\b(?:recebida|enviada|registrada|confirmada|realizada)"
    r"|\bobrigad[oa] (?:por|pel[oa]) (?:se |sua |seu |ter )?(?:candidat\w+|inscri\w+|interesse|enviar)"
)
NOISE = re.compile(r"\b(?:job alert|alerta de vagas?|new jobs|novas vagas|vagas para voce|recommended jobs|vagas recomendadas|newsletter|unsubscribe from job alerts)\b")
SUFFIX = re.compile(r"\b(?:inc|llc|ltd|ltda|limitada|s a|sa|gmbh|corp|corporation|company|co|plc|bv|sl|eireli|me|epp)\b\.?")


def host(address):
    domain = address.rpartition("@")[2].lower()
    return next((k for k, v in HOSTS.items() if domain in v), "")


def sentences(text):
    """One line each. A single line break is only the width of the message."""
    rows = re.split(r"(?<=[.!?;:])\s+|\n\s*\n", text.replace("\r", ""))
    return [s for s in map(fold, rows) if s]


def states(rule, rows):
    """A sentence says it, and not only as something that might happen."""
    for row in rows:
        hit = rule.search(row)
        if hit and not IF.search(row[: hit.start()]) and not LATER.search(row[hit.start() :]):
            return True
    return False


def classify(subject, body):
    """rejection, interview, confirmation or "". One message has one meaning: a refusal
    also thanks for applying, and a confirmation also mentions a possible interview."""
    if NOISE.search(fold(subject)):
        return ""
    rows = [fold(subject), *sentences(body[:20000])]
    if states(REJECTED, rows):
        return "rejection"
    if states(INTERVIEW, rows):
        return "interview"
    return "confirmation" if any(CONFIRMED.search(s) for s in rows) else ""


def words(text):
    return " " + " ".join(re.findall(r"[a-z0-9+#]+", fold(text))) + " "


def trimmed(company):
    plain = " ".join(re.findall(r"[a-z0-9+#]+", fold(company)))
    return " ".join(SUFFIX.sub(" ", plain).split()) or plain


def match(jobs, sender, address, subject, body):
    """(job, sure). Sure: the employer wrote it, or a recruiting system in its name, and
    there is one application it can be about."""
    domain = address.rpartition("@")[2].lower()
    system = bool(SENDERS.search(domain))
    labels = [part.replace("-", "") for part in domain.split(".")[:-1]]
    head, text = words(sender + " " + subject), words(body[:20000])
    strong, weak = [], []
    for job in jobs:
        name = trimmed(job["company"])
        if len(name) < 2:
            continue
        mark = f" {name} "
        joined = name.replace(" ", "")
        if mark in words(sender) or not system and any(p == joined or len(joined) > 5 and p.startswith(joined) for p in labels) or system and (mark in head or mark in text):
            strong.append(job)
        elif mark in head or len(name) > 3 and mark in text and words(job["title"]) in head + text:
            weak.append(job)
    rows = strong or weak
    if not rows:
        return None, False
    named = [j for j in rows if words(j["title"]) in head + text]
    chosen = named or rows
    chosen.sort(key=lambda j: j["first"], reverse=True)
    return chosen[0], bool(strong) and len(chosen) == 1


def applications(db):
    """What the candidate already sent. Nothing else can be moved by a message."""
    out = {}
    for row in db.execute(
        """SELECT j.id,json_extract(j.body,'$.company'),json_extract(j.body,'$.title'),coalesce(o.first_at,''),t.status
           FROM track t JOIN jobs j ON j.id=t.id LEFT JOIN outcomes o ON o.job=t.id WHERE t.status IN ('Candidatura','Entrevista','Proposta')"""
    ):
        out[row[0]] = dict(zip(("id", "company", "title", "first", "status"), row), task=0)
    for row in db.execute("SELECT job,company,title,submitted_at,id FROM apply_task WHERE state='uncertain'"):
        out[row[0]] = dict(zip(("id", "company", "title", "first"), row), status="", task=row[4])
    return list(out.values())


# ------------------------------------------------------------------- mailbox


def connect(conf, password):
    box = imaplib.IMAP4_SSL(conf["host"], 993, ssl_context=ssl.create_default_context(), timeout=30)
    try:
        box.login(conf["user"], password)
        if box.select("INBOX", readonly=True)[0] != "OK":
            raise ValueError("The mailbox could not be opened.")
    except BaseException:
        leave(box)
        raise
    return box


def leave(box):
    try:
        box.logout()
    except (imaplib.IMAP4.error, OSError):
        pass


def test(conf, password):
    try:
        leave(connect(conf, password))
    except imaplib.IMAP4.error:
        raise ValueError("The email provider refused the address or the app password.") from None
    except OSError:
        raise ValueError("The email server did not answer. Check the address of the IMAP server.") from None


def parts(data):
    return [row for row in data or [] if isinstance(row, tuple)]


def plain(raw):
    """Subject, sender and visible text of a message."""
    message = email.message_from_bytes(raw, policy=email.policy.default)
    try:
        part = message.get_body(("plain", "html"))
        text = part.get_content() if part else ""
        if part and part.get_content_subtype() == "html":
            text = re.sub(r"(?is)<(script|style|head)\b.*?</\1>", " ", text)
            text = html.unescape(re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?i)<(?:br|/p|/div|/tr|/li|/h\d)[^>]*>", "\n\n", text)))
    except (LookupError, ValueError, KeyError, AttributeError):
        text = ""
    return head(message) | dict(text=text)


def head(message):
    try:
        name, address = email.utils.parseaddr(str(message["From"] or ""))
        subject, ident = str(message["Subject"] or ""), str(message["Message-ID"] or "")
        sent = email.utils.parsedate_to_datetime(str(message["Date"]))
        at = (sent.astimezone() if sent.tzinfo else sent.replace(tzinfo=timezone.utc).astimezone()).replace(tzinfo=None)
    except (ValueError, TypeError, IndexError, AttributeError):
        return dict(name="", address="", subject="", id="", at="")
    return dict(name=name[:200], address=address[:200], subject=subject[:300], id=ident, at=at.isoformat(timespec="seconds"))


def messages(box, since, wanted):
    """Read the headers of the period and the text of what may concern an application."""
    month = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()[since.month - 1]
    kind, found = box.uid("SEARCH", None, "SINCE", f"{since.day:02d}-{month}-{since.year}")
    uids = found[0].split()[-2000:] if kind == "OK" and found and found[0] else []
    chosen = []
    for i in range(0, len(uids), 200):
        kind, data = box.uid("FETCH", b",".join(uids[i : i + 200]).decode(), "(UID BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE MESSAGE-ID)])")
        for info, raw in parts(data if kind == "OK" else []):
            number = re.search(rb"UID (\d+)", info)
            if number and wanted(head(email.message_from_bytes(raw, policy=email.policy.default))):
                chosen.append(number[1].decode())
    for uid in chosen[-300:]:
        kind, data = box.uid("FETCH", uid, "(UID BODY.PEEK[]<0.250000>)")
        for _, raw in parts(data if kind == "OK" else [])[:1]:
            yield plain(raw)


def read(service):
    """Look at the last days again. What was already handled is recognized by its id."""
    with service.connection() as db:
        conf, secret = service.get(db, KEY, {}), service.get(db, SECRET, "")
        jobs = applications(db)
        seen = {r[0] for r in db.execute("SELECT message FROM mail_signal")}
    if not conf.get("on") or not secret:
        return 0
    last = conf.get("read", "")
    since = min(date.fromisoformat(last[:10]) - timedelta(days=3), date.today()) if last else date.today() - timedelta(days=30)
    names = [trimmed(j["company"]) for j in jobs]

    def wanted(row):
        domain = row["address"].rpartition("@")[2].lower()
        text = words(row["name"] + " " + row["subject"])
        return bool(row["id"]) and digest(row) not in seen and bool(
            SENDERS.search(domain) or any(f" {n} " in text or len(n) > 3 and n.replace(" ", "") in domain.replace(".", "").replace("-", "") for n in names)
            or classify(row["subject"], "")
        )

    error, count = "", 0
    try:
        if jobs:
            box = connect(conf, store.unseal(secret))
            try:
                for row in messages(box, since, wanted):
                    with service.connection() as db:
                        count += bool(handle(db, row))
            finally:
                leave(box)
    except imaplib.IMAP4.error:
        error = "password"
    except (OSError, ValueError):
        error = "connection"
    with service.connection() as db:
        now = service.get(db, KEY, {})
        if now.get("on"):
            service.put(db, KEY, now | dict(error=error) | ({} if error else dict(read=store.now())))
    return count


def digest(row):
    return sha256(row["id"].encode("utf-8", "replace")).hexdigest()


# ------------------------------------------------------------------- effects


def handle(db, row):
    """One message: record it, move the application, or ask."""
    kind = classify(row["subject"], row["text"])
    if not kind or not row["at"]:
        return False
    jobs = [j for j in applications(db) if not j["first"] or row["at"][:10] >= j["first"][:10]]
    job, sure = match(jobs, row["name"], row["address"], row["subject"], row["text"])
    if not job or kind == "confirmation" and not sure:
        return False
    # An uncertain application is only settled by the candidate.
    sure = sure and not job["task"] and not (kind == "rejection" and job["status"] == "Proposta")
    if kind == "interview" and job["status"] in ("Entrevista", "Proposta"):
        sure = True
    from .apply.browser import redact

    new = db.execute(
        "INSERT OR IGNORE INTO mail_signal(message,job,company,title,kind,at,sender,subject,status,found) VALUES(?,?,?,?,?,?,?,?,?,?)",
        (digest(row), job["id"], job["company"], job["title"], kind, row["at"], row["address"].rpartition("@")[2][:120], redact(row["subject"])[:200], "suggested", store.now()),
    )
    if not new.rowcount:
        return False
    if sure:
        settle(db, new.lastrowid)
    return True


def settle(db, ident):
    """Apply what the message says and keep what is needed to undo it."""
    row = db.execute("SELECT * FROM mail_signal WHERE id=?", (ident,)).fetchone()
    old = db.execute("SELECT status,note,follow FROM track WHERE id=?", (row["job"],)).fetchone()
    result = db.execute("SELECT * FROM outcomes WHERE job=?", (row["job"],)).fetchone()
    before = dict(track=list(old) if old else None, outcome=list(result) if result else None)
    status = old["status"] if old else ""
    target = dict(interview="Entrevista", rejection="Encerrada").get(row["kind"], "")
    if target == "Entrevista" and status in ("Entrevista", "Proposta"):
        target = ""
    if target:
        body = db.execute("SELECT body FROM jobs WHERE id=?", (row["job"],)).fetchone()
        outcomes.record(db, json.loads(body[0]), target, row["at"])
        db.execute(
            "INSERT INTO track VALUES(?,?,'','') ON CONFLICT(id) DO UPDATE SET status=excluded.status", (row["job"], target),
        )
        if target == "Entrevista":
            progress.award(db, "interview")
    db.execute("UPDATE mail_signal SET status='recorded',before=? WHERE id=?", (store.dump(before | dict(moved=target)), ident))


def decide(service, db, ident, choice):
    from .apply import center

    row = db.execute("SELECT * FROM mail_signal WHERE id=?", (int(ident),)).fetchone()
    if not row or (choice, row["status"]) not in (("confirm", "suggested"), ("dismiss", "suggested"), ("undo", "recorded")):
        raise ValueError("This message was already handled.")
    if choice == "dismiss":
        db.execute("UPDATE mail_signal SET status='dismissed' WHERE id=?", (row["id"],))
    elif choice == "confirm":
        # Any answer from the employer proves that the application arrived.
        for task in db.execute("SELECT id FROM apply_task WHERE job=? AND state='uncertain'", (row["job"],)).fetchall():
            center.reconcile_history(service, db, queue.reconcile(db, task[0], "applied"), "applied")
        settle(db, row["id"])
    else:
        before = json.loads(row["before"])
        now = db.execute("SELECT status FROM track WHERE id=?", (row["job"],)).fetchone()
        # A stage the candidate changed afterwards is theirs.
        if before.get("moved") and now and now[0] == before["moved"]:
            if before["track"]:
                db.execute("UPDATE track SET status=? WHERE id=?", (before["track"][0], row["job"]))
            else:
                db.execute("DELETE FROM track WHERE id=?", (row["job"],))
            db.execute("DELETE FROM outcomes WHERE job=?", (row["job"],))
            if before["outcome"]:
                db.execute(f"INSERT INTO outcomes VALUES({','.join('?' * len(before['outcome']))})", before["outcome"])
        db.execute("UPDATE mail_signal SET status='undone' WHERE id=?", (row["id"],))


def configure(service, data):
    if data.get("on") is not True:
        with service.connection() as db:
            service.put(db, KEY, {})
            service.put(db, SECRET, "")
        return
    user = str(data.get("user") or "").strip()
    if not re.fullmatch(r"[^@\s\"\\]{1,64}@[\w.-]+\.\w{2,}", user):
        raise ValueError("Enter a valid email address.")
    server = str(data.get("host") or "").strip().lower() or host(user)
    if re.search(MICROSOFT, user.lower()) or server.endswith(("outlook.com", "office365.com")):
        raise ValueError("Outlook.com no longer accepts app passwords for reading. Use another provider or forward the messages.")
    if not re.fullmatch(r"(?=.{4,200}$)[a-z0-9-]+(?:\.[a-z0-9-]+)+", server):
        raise ValueError("Enter the IMAP server of your provider.")
    with service.connection() as db:
        old, saved = service.get(db, KEY, {}), service.get(db, SECRET, "")
    password = str(data.get("password") or "").replace(" ", "")
    if not password and saved and (old.get("user"), old.get("host")) == (user, server):
        password = store.unseal(saved)
    if not password:
        raise ValueError("Enter the app password.")
    conf = dict(on=True, user=user, host=server)
    test(conf, password)
    with service.connection() as db:
        service.put(db, KEY, conf | ({k: old[k] for k in ("read",) if k in old} if old.get("user") == user else {}))
        service.put(db, SECRET, store.seal(password))


def view(service, db):
    conf = service.get(db, KEY, {})
    return dict(
        on=bool(conf.get("on")), user=conf.get("user", ""), host=conf.get("host", ""), read=conf.get("read", ""), error=conf.get("error", ""),
        recent=[dict(r) for r in db.execute("SELECT id,job,company,title,kind,at,sender,subject,status FROM mail_signal WHERE status IN ('recorded','suggested') ORDER BY at DESC LIMIT 12")],
    )


def due(conf, hours=1):
    last = conf.get("read", "")
    return bool(conf.get("on")) and (not last or datetime.now() - datetime.fromisoformat(last) > timedelta(hours=hours))
