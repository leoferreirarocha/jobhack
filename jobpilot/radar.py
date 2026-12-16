"""Store listing transitions only after a complete, successful adapter call."""

import json
import re
from .matching import fold

SCHEMA = """
CREATE TABLE IF NOT EXISTS feed_seen(source TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS vacancy_alerts(
 n INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT, title TEXT, company TEXT, kind TEXT, at TEXT
);
CREATE INDEX IF NOT EXISTS alert_job ON vacancy_alerts(id,n);
"""


def observe(db, source, rows, at):
    previous = {
        r[0]: r[1]
        for r in db.execute(
            "SELECT id,body FROM jobs WHERE source=? AND active>0", (source,)
        )
    }
    first = db.execute("INSERT OR IGNORE INTO feed_seen VALUES(?)", (source,)).rowcount
    if first and not previous:
        return
    partial = source.split(":")[0] in {"feed", "community", "studio", "workable"}
    current = {r["id"]: r for r in rows}
    events = []
    for key, job in current.items():
        if key in previous:
            continue
        seen = db.execute("SELECT 1 FROM discovery WHERE id=?", (key,)).fetchone()
        kind = ("returned" if partial else "reopened") if seen else "new"
        events.append((key, job["title"], job["company"], kind, at))
    for key in previous.keys() - current.keys():
        job = json.loads(previous[key])
        events.append(
            (key, job["title"], job["company"], "missing" if partial else "closed", at)
        )
    db.executemany(
        "INSERT INTO vacancy_alerts(id,title,company,kind,at) VALUES(?,?,?,?,?)", events
    )
    db.execute(
        "DELETE FROM vacancy_alerts WHERE n <= (SELECT max(n)-3000 FROM vacancy_alerts)"
    )


def recent(db):
    return [
        dict(row)
        for row in db.execute("""SELECT a.*,j.active FROM vacancy_alerts a LEFT JOIN jobs j ON a.id=j.id
           WHERE n IN (SELECT max(n) FROM vacancy_alerts GROUP BY id) ORDER BY n DESC""")
    ]


EXCLUDE = re.compile(
    r"\b(?:except|excluding|excludes?|exceto|menos|outside|fora d[oa]|not (?:available |open )?(?:to |in )?|no candidates (?:from )?)\s*(?:in |from |the )?(?:brasil|brazil|latam|latin america)\b|\b(?:brasil|brazil|latam) (?:excluded|not eligible|excluido)\b"
)
RESTRICT = re.compile(
    r"\b(?:(?:us|usa|uk|europe|eu|canada|united states|portugal|india|emea|apac)[ -]only|(?:must (?:be (?:based|located)|reside|live)|only (?:open to|available)) in (?:the )?(?!brasil|brazil|latam|latin america|south america)|(?:apenas|somente) (?:para )?(?:residentes )?(?:em |nos? )?(?:eua|estados unidos|portugal|europa))\b"
)
BRAZIL = re.compile(r"\b(?:brazil|brasil|br)\b")
WIDE = re.compile(
    r"\b(?:latam|latin america|america latina|worldwide|anywhere|south america|america do sul|global remote|remote global)\b"
)
DIRECT = re.compile(
    r"\b(?:hiring (?:in|from)|remote (?:in|from)|based in|residing in|candidates (?:in|from)|remoto (?:no|do)|residentes no)\s+(?:brasil|brazil)\b"
)
FREELANCE = re.compile(
    r"\b(?:freelanc(?:e|er|ing)|independent contractor|contractor|freela|autonomo|por projeto|project.based)\b"
)


def signals(job):
    loc = fold(job["location"])
    summary = fold(job["title"] + " " + job["text"][:9000])
    combined = loc + " " + summary
    scope = ""
    if job.get("mode") == "Remoto" or re.search(r"\b(?:remote|remoto|remota)\b", loc):
        if EXCLUDE.search(combined) or RESTRICT.search(combined):
            scope = "restricted"
        elif BRAZIL.search(loc) or DIRECT.search(summary):
            scope = "br"
        elif WIDE.search(loc) or re.search(
            r"\b(?:work from anywhere|hiring worldwide|remote (?:across|in) (?:latam|latin america))\b",
            summary,
        ):
            scope = "wide"
    return dict(scope=scope, freelance=bool(FREELANCE.search(summary)))
