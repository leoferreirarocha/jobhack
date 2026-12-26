"""Receipts and campaign reports. Private answers leave the computer only on request."""

import csv
import io
import json

from . import queue, store
from .answers import RULES

CONFIRMATION = {
    "page": ("Confirmation page", "Página de confirmação"),
    "message": ("Confirmation message", "Mensagem de confirmação"),
    "api": ("Accepted by the official API", "Aceita pela API oficial"),
    "smtp": ("Accepted by the mail server; delivery unknown", "Aceita pelo servidor de e-mail; entrega não confirmada"),
    "user": ("Checked by you", "Verificada por você"),
    "history": ("Listed as applied by the portal", "Listada como enviada pelo portal"),
}


def answers(db, task, private=True):
    out = []
    for row in db.execute("SELECT * FROM apply_answer WHERE task=? ORDER BY id", (task,)):
        value = None
        if not row["sealed"]:
            value = json.loads(row["answer"])
        elif private:
            value = store.unseal(row["answer"])
        rule = RULES.get(row["rule"], ("", row["rule"], row["rule"]))
        out.append(dict(
            question=row["question"], answer=value, private=bool(row["sealed"]), category=row["category"],
            intent=row["intent"], nature=row["nature"], rule=row["rule"], source=[rule[1], rule[2]],
            confidence=row["confidence"], facts=json.loads(row["facts"]), at=row["at"],
        ))
    return out


def receipt(db, task, private=True):
    row = queue.load(db, task)
    evidence = row["evidence"]
    items = answers(db, task, private)
    return dict(
        id=row["id"], campaign=row["campaign"], job=row["job"], company=row["company"], title=row["title"],
        location=row["location"], platform=row["platform"], url=row["url"], channel=row["channel"],
        date=row["submitted_at"] or row["finished"], state=row["state"], reason=row["reason"],
        resume=row["version"], document=row["document"], digest=row["digest"],
        confirmation=evidence.get("kind", ""), message=evidence.get("message", ""), page=evidence.get("url", ""),
        reference=evidence.get("reference", ""), confirmedAt=evidence.get("at", ""), screenshot=evidence.get("screenshot", ""),
        attempts=row["attempts"], files=evidence.get("files", []), seconds=round(row["seconds"]), timing=row["timing"],
        answers=items, inferences=sum(a["nature"] in ("inference", "assumption") for a in items),
        policies=sorted({a["rule"] for a in items if a["nature"] == "assumption"}),
        events=[dict(r) for r in db.execute("SELECT at,state,note FROM apply_event WHERE task=? ORDER BY id DESC LIMIT 60", (task,))],
    )


def summary(db, ident):
    data = queue.progress(db, ident)
    if not data:
        raise ValueError("Campaign not found.")
    c = data["counters"]
    return dict(
        title="JOBHACK AUTOMATION REPORT", campaign="#%04d" % ident, name=data["name"], status=data["status"],
        started=data["started"], finished=data["finished"], total=data["total"], processed=data["done"],
        percent=data["percent"], confirmed=c["confirmed"], smtp=c["smtp"], waiting=c["waiting"], help=c["help"],
        duplicates=c["duplicates"], closed=c["closed"], ineligible=c["ineligible"], failed=c["failed"],
        uncertain=c["uncertain"], questions=c["questions"], bank=c["bank"], composed=c["composed"],
        inferred=c["inferred"], fallback=c["fallback"], documents=c["documents"], generated=store.now(),
    )


COLUMNS = ("id", "company", "title", "platform", "url", "date", "channel", "resume", "document", "digest", "state", "confirmation", "reference", "answers", "inferences", "reason")


def safe(value):
    """Spreadsheet programs run cells that start with these characters."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in "=+-@\t\r" and not text[1:].replace(".", "").isdigit() else text


def export(db, ident, kind="csv", private=False):
    ids = [r[0] for r in db.execute("SELECT id FROM apply_task WHERE campaign=? ORDER BY id", (ident,))]
    if kind == "json":
        rows = [receipt(db, i, private) for i in ids]
        return json.dumps(dict(report=summary(db, ident), applications=rows), ensure_ascii=False, indent=1)
    if kind != "csv":
        raise ValueError("Choose CSV or JSON.")
    out = io.StringIO()
    writer = csv.writer(out)
    head = summary(db, ident)
    for key, value in head.items():
        writer.writerow([key, safe(value)])
    writer.writerow([])
    writer.writerow(COLUMNS)
    counts = {
        r[0]: (r[1], r[2]) for r in db.execute(
            "SELECT task,count(*),sum(nature IN ('inference','assumption')) FROM apply_answer WHERE task IN (SELECT id FROM apply_task WHERE campaign=?) GROUP BY task", (ident,)
        )
    }
    for row in db.execute("SELECT * FROM apply_task WHERE campaign=? ORDER BY id", (ident,)):
        evidence = json.loads(row["evidence"])
        total, inferred = counts.get(row["id"], (0, 0))
        writer.writerow([safe(v) for v in (
            row["id"], row["company"], row["title"], row["platform"], row["url"], row["submitted_at"] or row["finished"],
            row["channel"], row["version"] or "", row["document"], row["digest"], row["state"], evidence.get("kind", ""),
            evidence.get("reference", ""), total, inferred or 0, row["reason"],
        )])
    return "\ufeff" + out.getvalue()
