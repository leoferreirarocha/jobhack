"""Local job outcomes. Track one funnel per job, independently of the current stage."""

import re

SCHEMA = """
CREATE TABLE IF NOT EXISTS outcomes(
 job TEXT PRIMARY KEY, company TEXT, role TEXT, version INTEGER, first_at TEXT,
 interview_at TEXT, offer_at TEXT, accepted INTEGER NOT NULL DEFAULT 0
);
"""
STAGES = ("Candidatura", "Entrevista", "Proposta")


def occupation(title):
    name = re.sub(
        r"(?i)\b(?:junior|júnior|pleno|sênior|senior|sr|jr|mid-level)\b\.?", "", title
    )
    return " ".join(name.strip(" -|/").split()) or title


def get(db, key):
    row = db.execute("SELECT * FROM outcomes WHERE job=?", (key,)).fetchone()
    return dict(row) if row else {}


def record(db, job, status, stamp, data=None, *, accepted=None):
    data = data or {}
    prev = get(db, job["id"])
    if status not in STAGES and not prev:
        return
    version = prev.get("version")
    if accepted is not None:
        version = accepted
    elif "usedResume" in data and not prev.get("accepted"):
        raw = data["usedResume"]
        version = int(raw) if raw not in ("", None) else None
        if (
            version
            and version != prev.get("version")
            and not db.execute(
                "SELECT 1 FROM versions WHERE num=?", (version,)
            ).fetchone()
        ):
            raise ValueError("Unknown resume version.")
    role = (
        " ".join(str(data.get("profession", "")).split())[:160]
        or prev.get("role")
        or occupation(job["title"])
    )
    db.execute(
        "INSERT OR REPLACE INTO outcomes VALUES(?,?,?,?,?,?,?,?)",
        (
            job["id"],
            job["company"],
            role,
            version,
            prev.get("first_at", stamp),
            prev.get("interview_at") or (stamp if status == "Entrevista" else None),
            prev.get("offer_at") or (stamp if status == "Proposta" else None),
            int(bool(prev.get("accepted") or accepted is not None)),
        ),
    )


def backfill(db):
    # Earlier builds stored only the latest stage. Do not guess a date or a PDF.
    rows = db.execute("""SELECT j.id,json_extract(j.body,'$.company') AS company,json_extract(j.body,'$.title') AS title,
            t.status, s.at, (SELECT max(v.num) FROM versions v WHERE v.job=j.id AND v.origin='accepted') as doc
            FROM jobs j LEFT JOIN track t ON j.id=t.id LEFT JOIN sent s ON j.id=s.id AND s.status='Aceito pelo servidor'
            WHERE (t.status IN ('Candidatura','Entrevista','Proposta') OR s.id IS NOT NULL)
             AND NOT EXISTS (SELECT 1 FROM outcomes o WHERE o.job=j.id)""").fetchall()
    for row in rows:
        status = row["status"] if row["status"] in STAGES else STAGES[0]
        record(
            db,
            row,
            STAGES[0],
            row["at"] or "",
            accepted=row["doc"] if row["at"] else None,
        )
        if status in STAGES[1:]:
            record(db, row, status, "unknown")


def history(db):
    return [
        dict(r)
        for r in db.execute("""
      SELECT o.*,json_extract(j.body,'$.title') title,t.status, v.num available
      FROM outcomes o JOIN jobs j ON j.id=o.job LEFT JOIN track t ON t.id=o.job
      LEFT JOIN versions v ON v.num=o.version ORDER BY o.first_at DESC,o.job""")
    ]
