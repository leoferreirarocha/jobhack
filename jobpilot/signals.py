"""Local-only comparisons. No guessed contacts or invented interview data."""

import re
from urllib.parse import urlsplit, parse_qsl, urlencode
from .matching import channels, fold
from .structure import clean_title


def url_key(url):
    if not url:
        return ""
    p = urlsplit(url)
    query = sorted(
        (k, v)
        for k, v in parse_qsl(p.query)
        if not re.match(
            r"^(?:utm_.*|trk|ref|source|refId|trackingId|gh_src|jobBoardSource|fbclid|gclid)$",
            k,
            re.I,
        )
    )
    return (
        p.netloc.lower().removeprefix("www.")
        + p.path.rstrip("/")
        + "?"
        + urlencode(query)
    )


def normal(s):
    return " ".join(re.findall(r"[\w+#.]+", fold(s).replace(".", " ")))


def employer(s):
    return re.sub(r" (ltda|llc|inc|corp|limited|s a|sa|gmbh)$", "", normal(s))


def role(title):
    return normal(clean_title(title) or title)


class Applications:
    def __init__(self, rows):
        self.ids = {}
        self.links = {}
        self.roles = {}
        for r in rows:
            self.add(dict(r))

    def add(self, item):
        self.ids[item["id"]] = item
        link = url_key(item.get("url"))
        if link:
            self.links[link] = item
        key = employer(item["company"]), role(item["title"])
        if all(key):
            self.roles.setdefault(key, []).append(item)


def history(db):
    rows = db.execute("""
       SELECT j.id,json_extract(j.body,'$.company') company,json_extract(j.body,'$.title') title,
          json_extract(j.body,'$.url') url,json_extract(j.body,'$.location') location,
          coalesce(s.status,t.status,'Candidatura') status, j.source
       FROM jobs j LEFT JOIN outcomes o ON j.id=o.job LEFT JOIN track t ON j.id=t.id
       LEFT JOIN sent s ON j.id=s.id
       WHERE o.job IS NOT NULL OR s.id IS NOT NULL OR t.status IN ('Candidatura','Entrevista','Proposta')""")
    return Applications(rows)


def duplicate(job, rows):
    item = rows.ids.get(job.get("id")) or rows.links.get(url_key(job.get("url")))
    if item:
        return dict(
            id=item["id"], status=item["status"], source=item["source"], exact=True
        )
    key = employer(job["company"]), role(job["title"])
    for item in rows.roles.get(key, []):
        if (
            item["source"] != job.get("source")
            or urlsplit(item["url"] or "").hostname
            != urlsplit(job.get("url") or "").hostname
        ):
            return dict(
                id=item["id"], status=item["status"], source=item["source"], exact=False
            )
    return None


def contacts(job):
    found = channels(job)
    for row in job.get("publicLinks", [])[:30]:
        if (
            isinstance(row, str)
            and re.fullmatch(
                r"(?:https://(?:[\w-]+\.)?linkedin\.com/in/[\w%-]+/?|[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,})",
                row,
            )
            and row not in found
        ):
            found.append(row)
    return found[:6]


def suggestions(db, jobs):
    from .outcomes import history as records

    interviews = [r for r in records(db) if r["interview_at"]]
    if not interviews:
        return []
    past = {}
    for row in interviews:
        key = normal(row["role"])
        if key:
            past.setdefault(key, set()).add(row["job"])
    by_word = {}
    for title in past:
        for token in set(title.split()):
            by_word.setdefault(token, set()).add(title)
    picks = []
    for job in jobs:
        if (
            job.get("possibleDuplicate")
            or job.get("status") not in {"", "Salva", None}
            or job.get("stale")
            or job.get("delivery")
        ):
            continue
        terms = set(role(job["title"]).split()) - {
            "junior",
            "senior",
            "pleno",
            "de",
            "da",
            "do",
            "and",
            "the",
        }
        if not terms:
            continue
        words = set().union(*(by_word.get(t, set()) for t in terms))
        for title in sorted(words):
            ids = past[title]
            overlap = terms & set(title.split())
            if not overlap or len(overlap) / len(terms | set(title.split())) < 0.5:
                continue
            if (
                len(overlap) == 1
                and len(terms) > 1
                and next(iter(overlap))
                in {
                    "developer",
                    "analista",
                    "engineer",
                    "manager",
                    "assistente",
                    "analyst",
                }
            ):
                continue
            picks.append(
                dict(
                    id=job["id"],
                    role=title,
                    interviews=len(ids),
                    overlap=len(overlap),
                    score=job.get("score") or 0,
                )
            )
    picks.sort(key=lambda r: (-r["overlap"], -r["interviews"], -r["score"]))
    unique = {}
    for p in picks:
        unique.setdefault(p["id"], p)
    return list(unique.values())[:6]
