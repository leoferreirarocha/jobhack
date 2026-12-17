"""Find public recruiting channels and send only exact, reviewed introductions."""

import hashlib
import json
import re
from email.message import EmailMessage

from . import delivery, progress
from .matching import channels, fold, terms
from .onepage import positive

IGNORE = re.compile(
    r"privacy|accommodat|acessibilidade|privacidade|dpo@|fraud|denunc|compliance|support@|suporte@|do not|never send|nao (?:envie|mande|aceitamos)|unsubscribe|no.?reply|security@|lgpd|legal@|accessibility|disabilit|no agencies|only apply|only via|apenas pelo|exclusivamente pelo"
)
LIMIT = 10


def restricted(job):
    if re.search(
        r"(?:do not|nao|never) (?:contact|email|contat|envie|mande)|no direct (?:contact|email)|no unsolicited",
        fold(job["text"]),
    ):
        return True
    return False


def contacts(job):
    if job.get("portal") or job.get("teaser") or restricted(job):
        return
    for line in job["text"].splitlines():
        if "@" not in line or IGNORE.search(fold(line)):
            continue
        for addr in channels({"text": line}):
            if delivery.EMAIL.fullmatch(addr) and not IGNORE.search(fold(addr)):
                yield addr.lower(), line.strip()[:400]


def discover(service, db):
    plan = service.get(db, "plan", {})
    resume = service.get(db, "resume", "")
    profile = service.get(db, "profile", {})
    if not resume.strip():
        return []
    used = {r[0] for r in db.execute("SELECT address FROM introductions")}
    permitted = {t.lower() for t in terms(plan.get("domains", ""))}
    opportunities = service.search(db, profile)["items"]
    # A contact may be listed on a different posting from this same official company board.
    pool = {}
    for row in db.execute("""SELECT j.body FROM jobs j JOIN boards b ON b.id=j.source
                WHERE j.active=1 AND b.error='' AND j.source NOT LIKE 'community:%'"""):
        if "@" not in row[0]:
            continue
        j = json.loads(row[0])
        if not j["url"]:
            continue
        for addr, line in contacts(j):
            pool.setdefault((j["source"], j["company"]), {}).setdefault(addr, (j, line))
    result = []
    confirmed = positive(resume, terms(profile.get("extra", "")))
    for item in opportunities:
        if (
            item["stale"]
            or item.get("delivery")
            or item.get("status") not in ("", "Salva")
        ):
            continue
        common = [confirmed[k] for k in item["common"] if k in confirmed]
        if len(common) < 2 or (item["score"] or 0) < int(plan.get("threshold", 60)):
            continue
        job = service.job(db, item["id"])
        if restricted(job) or not job["url"] or job["source"] == "manual":
            continue
        available = {addr: (job, line) for addr, line in contacts(job)}
        if not job["source"].startswith("community:"):
            for addr, pair in pool.get((job["source"], job["company"]), {}).items():
                # Named contacts must appear in this very posting. Only generic hiring
                # inboxes can be shared across roles within an official board.
                if re.match(
                    r"^(?:jobs|talent|recrutamento|recruiting|careers|rh|vagas)@", addr
                ):
                    available.setdefault(addr, pair)
        for addr, (source, line) in available.items():
            if addr in used or addr == plan.get("sender", "").lower():
                continue
            used.add(addr)
            stamp = json.dumps(
                [
                    item["id"],
                    addr,
                    line,
                    source["url"],
                    common,
                    plan.get("sender"),
                    plan.get("host"),
                    plan.get("name"),
                ],
                ensure_ascii=False,
            )
            result.append(
                dict(
                    id=hashlib.sha256(stamp.encode()).hexdigest(),
                    company=item["company"],
                    title=item["title"],
                    address=addr,
                    proof=line,
                    url=source["url"],
                    jobUrl=job["url"],
                    common=common[:3],
                    score=item["score"],
                    allowed=addr.split("@")[-1] in permitted,
                )
            )
            if len(result) >= 60:
                return result
    return result


def send(service, data, timestamp):
    items = data.get("items")
    if (
        data.get("approved") is not True
        or not isinstance(items, list)
        or not 1 <= len(items) <= LIMIT
    ):
        raise ValueError("Review and approve 1 to 10 messages.")
    with service.connection() as db:
        plan = service.get(db, "plan", {})
        secret = service.get(db, "secret", "")
        if not (
            secret
            and plan.get("name", "").strip()
            and delivery.EMAIL.fullmatch(plan.get("sender", ""))
            and re.fullmatch(r"[a-zA-Z0-9.-]+\.[a-zA-Z]+", plan.get("host", ""))
        ):
            raise ValueError(
                "Save your name, SMTP credentials and allowed domains first."
            )
        current = {r["id"]: r for r in discover(service, db)}
        sent = db.execute(
            "SELECT count(*) FROM introductions WHERE substr(at,1,10)=?",
            (timestamp[:10],),
        ).fetchone()[0]
        if len(items) + sent > min(LIMIT, int(plan.get("cap", 5))):
            raise ValueError("Daily outreach limit exceeded.")
    queue = []
    for item in items:
        match = current.pop(item.get("id"), None)
        if not match or not match["allowed"] or match["address"] != item.get("address"):
            raise ValueError(
                "Contact unavailable or outside your allowed domains. Refresh the list."
            )
        message = EmailMessage()
        subject = item["subject"].strip()
        body = item["body"].strip()
        if (
            not 1 <= len(subject) <= 180
            or not 1 <= len(body) <= 1500
            or re.search(r"[\r\n]", subject)
        ):
            raise ValueError("Check your subject and message.")
        message["From"] = plan["sender"]
        message["To"] = match["address"]
        message["Subject"] = subject
        message.set_content(body)
        queue.append((message, match))
    receipts = []
    for message, match in queue:
        address = match["address"]
        reserved = False

        def reserve(address=address, match=match):
            nonlocal reserved
            with service.connection() as db:
                db.execute(
                    "INSERT INTO introductions VALUES(?,?,?,?,?)",
                    (address, timestamp, match["company"], match["title"], "Uncertain"),
                )
            reserved = True

        try:
            delivery.transmit(message, plan, secret, reserve)
            with service.connection() as db:
                progress.award(db, "message")
                db.execute(
                    "UPDATE introductions SET status='Accepted by server' WHERE address=?",
                    (address,),
                )
            receipts.append([address, "Accepted by server"])
        except Exception:
            receipts.append(
                [address, "Uncertain" if reserved else "SMTP connection failed"]
            )
            break
    return {"receipts": receipts}
