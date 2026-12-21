"""Local-only comparisons. No guessed contacts or invented interview data."""

import re
from urllib.parse import urlsplit, parse_qsl, urlencode
from .matching import channels, fold
from .structure import clean_title


def url_key(url):
    if not url:
        return ""
    p = urlsplit(url)
    if re.fullmatch(r"(?:[\w-]+\.)?linkedin\.com", p.hostname or "", re.I):
        ident = re.search(r"/jobs/view/(?:[^/]*-)?(\d+)(?:/|$)", p.path)
        key = ident[1] if ident else dict(parse_qsl(p.query)).get("currentJobId", "")
        if key.isdigit():
            return "linkedin.com/jobs/view/" + key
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
    name = normal(clean_title(title) or title)
    for local, en in [
        ("analista de dados", "data analyst"),
        ("analista de qualidade", "qa analyst"),
        ("desenvolvedor de software", "software developer"),
        ("engenheiro de software", "software engineer"),
        ("desenvolvedor de jogos", "game developer"),
        ("cientista de dados", "data scientist"),
    ]:
        name = name.replace(local, en)
    return name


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
          coalesce(o.first_at,s.at,json_extract(j.body,'$.date')) recorded,coalesce(s.status,t.status,'Candidatura') status, j.source
       FROM jobs j LEFT JOIN outcomes o ON j.id=o.job LEFT JOIN track t ON j.id=t.id
       LEFT JOIN sent s ON j.id=s.id
       WHERE o.job IS NOT NULL OR s.id IS NOT NULL OR t.status IN ('Candidatura','Entrevista','Proposta')""")
    known = Applications(rows)
    known.exceptions = {r[0] for r in db.execute("SELECT id FROM distinct_jobs")}
    return known


def duplicate(job, rows):
    item = rows.ids.get(job.get("id")) or rows.links.get(url_key(job.get("url")))
    if item:
        return dict(
            id=item["id"], status=item["status"], source=item["source"], exact=True
        )
    key = employer(job["company"]), role(job["title"])
    for item in rows.roles.get(key, []):
        if job.get("id", "") + "|" + item["id"] in getattr(rows, "exceptions", set()):
            continue

        def requisition(j):
            code = re.search(
                r"(?:\bjob|\breq|\bref)[ #:.-]*(\d{4,})\b", j["title"], re.I
            )
            return code[1] if code else ""

        if (
            requisition(job)
            and requisition(item)
            and requisition(job) != requisition(item)
        ):
            continue
        from datetime import date

        try:
            if (
                abs(
                    (
                        date.fromisoformat(job["date"][:10])
                        - date.fromisoformat(item["recorded"][:10])
                    ).days
                )
                > 90
            ):
                continue
        except (KeyError, ValueError, TypeError):
            pass
        region, other = (
            normal(job.get("location") or ""),
            normal(item.get("location") or ""),
        )
        if (
            region
            and other
            and region != other
            and not set([region, other])
            & {"brazil", "brasil", "remote", "remoto", "a confirmar"}
        ):
            if region.split()[0] != other.split()[0]:
                continue
        if (
            item["source"] != job.get("source")
            or urlsplit(item["url"] or "").hostname
            != urlsplit(job.get("url") or "").hostname
        ):
            return dict(
                id=item["id"],
                status=item["status"],
                source=item["source"],
                exact=False,
                recorded=item.get("recorded"),
                company=item["company"],
                title=item["title"],
                location=item.get("location"),
                url=item.get("url"),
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
    dates = {row["job"]: row["interview_at"][:10] for row in interviews}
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
                    since=min(dates[i] for i in ids),
                    until=max(dates[i] for i in ids),
                    overlap=len(overlap),
                    score=job.get("score") or 0,
                )
            )
    picks.sort(key=lambda r: (-r["overlap"], -r["interviews"], -r["score"]))
    unique = {}
    for p in picks:
        unique.setdefault(p["id"], p)
    return list(unique.values())[:6]
