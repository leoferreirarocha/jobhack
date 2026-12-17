"""Portable resume inventory, career progress and locally scoped weekly practice."""

from datetime import date, timedelta
from hashlib import sha256
import json
from . import archive, progress
from .matching import fold
from .onepage import positive, heading, lines_of, CONTACT, document
from .structure import clean_title

SCHEMA = """
CREATE TABLE IF NOT EXISTS practice_week(
 monday TEXT PRIMARY KEY, targets TEXT NOT NULL, sample INTEGER NOT NULL, focus TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS learning_notes(
 monday TEXT NOT NULL, slot INTEGER NOT NULL, plan TEXT NOT NULL, outcome TEXT NOT NULL,
 PRIMARY KEY(monday,slot)
);
"""
PATHS = ("code", "games", "qa", "data", "support")


def monday():
    d = date.today()
    return (d - timedelta(days=d.weekday())).isoformat()


def role_job(target):
    return dict(
        id="role:" + sha256(fold(target).encode()).hexdigest()[:20],
        title=target[:260],
        company="",
    )


def facts(body, title=""):
    # A target added by the generator is not proof of experience.
    lines = lines_of(body)
    if len(lines) > 1 and title and fold(lines[1]) == fold(clean_title(title)):
        lines.pop(1)
    return "\n".join(
        line
        for line in lines
        if not heading(line)
        and not (CONTACT.search(line) and len(line) < 170 and "@" in line)
    )


def deck(db, base, extra):
    cards = []
    if base.strip():
        cards.append(
            dict(
                num=0,
                title="",
                company="",
                origin="base",
                keys=sorted(positive(facts(base), extra)),
            )
        )
    for row in db.execute("""SELECT num,job,title,company,origin,created,body,style
        FROM versions WHERE num IN (SELECT COALESCE(MAX(CASE WHEN num=(SELECT CAST(value AS INTEGER) FROM kv WHERE k='equipped') THEN num END),MAX(num))
        FROM versions GROUP BY digest,job)
        ORDER BY num DESC"""):
        card = dict(row)
        card["keys"] = sorted(
            positive(
                facts(
                    archive.source_body(card.pop("body"), card.pop("style")),
                    card["title"],
                ),
                extra,
            )
        )
        cards.append(card)
    return cards


def craft(db, job, out, style, stamp):
    pdf, out["pageCount"] = document(out["text"], style)
    automatic = out.get("autoSkills", [])
    digest = sha256(pdf).hexdigest()
    existing = db.execute(
        "SELECT num FROM versions WHERE job=? AND digest=? AND style=? ORDER BY num DESC LIMIT 1",
        (job["id"], digest, archive.metadata(style, automatic)),
    ).fetchone()
    if existing:
        return existing[0]
    return archive.record(db, job, out["text"], style, pdf, stamp, "crafted", automatic)


def once(db, action, points):
    db.execute(
        "INSERT INTO milestones SELECT ?,?,? WHERE NOT EXISTS (SELECT 1 FROM milestones WHERE action=?)",
        (str(date.today()), action, points, action),
    )


def unlock(db, branch, index):
    if branch not in PATHS or index not in (0, 1, 2):
        raise ValueError("Unknown skill.")
    db.execute("BEGIN IMMEDIATE")
    key = "node_" + branch + "_"
    if (
        index
        and not db.execute(
            "SELECT 1 FROM milestones WHERE action=?", (key + str(index - 1),)
        ).fetchone()
    ):
        raise ValueError("Finish the previous node first.")
    once(db, key + str(index), [15, 25, 40][index])
    return dict(progress=progress.status(db))


def weekly(service, db, data):
    db.execute("BEGIN IMMEDIATE")
    hero = service.get(db, "activeClass", "")
    week = monday() + ("@" + hero if hero else "")
    row = db.execute("SELECT * FROM practice_week WHERE monday=?", (week,)).fetchone()
    if not row:
        profile = service.get(db, "profile", {})
        found = service.search(db, profile, version=service.get(db, "equipped", 0))
        counts = {}
        sample = 0
        for item in found["items"]:
            if item.get("stale"):
                continue
            sample += 1
            for tag in set(item["common"] + item["gaps"]):
                counts[tag] = counts.get(tag, 0) + 1
        targets = sorted(counts.items(), key=lambda x: (-x[1], x[0]))[:3]
        if not targets:
            if "slot" in data:
                raise ValueError("Reopen this week's missions.")
            return dict(week=week, targets=[], sample=sample)
        db.execute(
            "INSERT INTO practice_week VALUES(?,?,?,?)",
            (week, json.dumps(targets), sample, str(profile.get("roles", ""))[:200]),
        )
        row = db.execute(
            "SELECT * FROM practice_week WHERE monday=?", (week,)
        ).fetchone()
    targets = json.loads(row["targets"])
    if "slot" in data:
        i = int(data["slot"])
        a, b = (str(data.get(k, "")).strip() for k in ("plan", "outcome"))
        if (
            not 0 <= i < len(targets)
            or data.get("week") != week
            or data.get("skill") != targets[i][0]
        ):
            raise ValueError("Reopen this week's missions.")
        if not 12 <= len(a) <= 500 or not 12 <= len(b) <= 500:
            raise ValueError("Write 12 to 500 characters in each field.")
        db.execute(
            "INSERT OR REPLACE INTO learning_notes VALUES(?,?,?,?)", (week, i, a, b)
        )
        once(db, "week_" + week + "_" + str(i), 35)
    notes = {
        r["slot"]: dict(r)
        for r in db.execute("SELECT * FROM learning_notes WHERE monday=?", (week,))
    }
    return dict(
        week=week,
        targets=targets,
        sample=row["sample"],
        focus=row["focus"],
        notes=notes,
        progress=progress.status(db),
    )
