"""Space used by the resumes written for a campaign. Each application gets its own PDF,
so a large round leaves hundreds of files that nobody opens again.

light: resumes that were never sent are deleted, and the ones sent keep only their text.
The same PDF is drawn again from it when it is opened. all: deletes both. keep: neither.
Receipts always keep the name and the digest of the file that was sent."""

import sqlite3
from contextlib import closing

from .. import languages
from . import queue
from .documents import BASE

MODES = ("light", "all", "keep")
WORTH = 4 * 1024 * 1024  # Bytes freed before the database file is rewritten.


def rows(service, db, campaign=0, live=False):
    """Resumes the queue wrote. Not the ones in use elsewhere, nor, while the campaign
    is alive, the ones of applications that can still go on."""
    kept = {service.get(db, "equipped", 0), *languages.bases(service, db).values()}
    held = queue.ACTIVE if live else (*queue.ACTIVE, *queue.HELP)
    marks = ",".join("?" * len(held))
    found = db.execute(
        f"""SELECT v.num,length(v.pdf) AS pdf,length(v.body) AS body,max(t.state IN ('confirmed','smtp','uncertain','submitting')) AS sent,
              max(t.state IN ({marks}) AND c.status IN ('running','paused')) AS held
            FROM versions v JOIN apply_task t ON t.version=v.num JOIN apply_campaign c ON c.id=t.campaign
            WHERE v.job!=? AND v.origin IN ('crafted','accepted') AND (?=0 OR t.campaign=?) GROUP BY v.num""",
        (*held, BASE, campaign, campaign),
    ).fetchall()
    return [r for r in found if r["num"] not in kept and not r["held"]]


def usage(service, db):
    """What a manual cleaning would free now."""
    every = [r for r in rows(service, db) if r["pdf"] or not r["sent"]]
    return dict(count=len(every), bytes=sum(r["pdf"] + (0 if r["sent"] else r["body"]) for r in every))


def clean(service, db, mode, campaign=0):
    if mode not in MODES:
        raise ValueError("Choose what to do with the resumes.")
    out = dict(count=0, bytes=0)
    if mode == "keep":
        return out
    for row in rows(service, db, campaign):
        if row["sent"] and mode == "light":
            if row["pdf"]:
                db.execute("UPDATE versions SET pdf=x'' WHERE num=?", (row["num"],))
                out["count"] += 1
                out["bytes"] += row["pdf"]
            continue
        db.execute("DELETE FROM versions WHERE num=?", (row["num"],))
        db.execute("DELETE FROM version_posting WHERE num=?", (row["num"],))
        db.execute("UPDATE apply_task SET version=0 WHERE version=?", (row["num"],))
        out["count"] += 1
        out["bytes"] += row["pdf"] + row["body"]
    return out


def compact(service, freed):
    """Give the space back to the disk. Skipped while something else uses the file."""
    if freed < WORTH:
        return False
    try:
        with closing(sqlite3.connect(service.path, timeout=2, isolation_level=None)) as db:
            db.execute("VACUUM")
        return True
    except sqlite3.OperationalError:
        return False
