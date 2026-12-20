"""Public boards only. Each adapter returns the same portable job schema."""

import hashlib
import html
import json
import re
from datetime import UTC, datetime
from html.parser import HTMLParser
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from .gamefeeds import read_feed, studio
from .brazil import board as gupy_board

DEFAULT_BOARDS = {
    "lever:ciandt": "CI&T",
    "greenhouse:quintoandar": "QuintoAndar",
    "greenhouse:stone": "Stone",
    "greenhouse:wildlifestudios": "Wildlife Studios",
    "greenhouse:vtex": "VTEX",
    "greenhouse:gympass": "Wellhub",
}


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = False

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.skip = True
        if tag in {"br", "p", "li", "div", "h1", "h2", "h3", "h4", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.skip = False
        if tag in {"p", "li", "div", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def clean(raw):
    parser = PlainText()
    parser.feed(html.unescape(raw or ""))
    return "\n".join(
        " ".join(row.split())
        for row in "".join(parser.parts).splitlines()
        if row.strip()
    )


def valid_link(url):
    try:
        parts = urlsplit(url)
        return bool(
            parts.scheme == "https"
            and parts.hostname
            and not parts.username
            and not re.search(r'[\s\\<>"]', url)
        )
    except ValueError:
        return False


def listing(source, company, title, location, text, url="", mode="", date="", key=""):
    if not title.strip() or not company.strip() or (url and not valid_link(url)):
        raise ValueError("Confira o cargo, a empresa e o link HTTPS.")
    key = key or url or "|".join([company, title, location])
    ident = hashlib.sha256((source + "|" + str(key)).encode()).hexdigest()[:24]
    return dict(
        id=ident,
        source=source,
        company=company[:130],
        title=title.strip()[:260],
        location=location[:300],
        text=text.strip()[:50000],
        url=url,
        mode=mode,
        date=(date or "")[:10],
    )


def fetch(url):
    req = Request(
        url, headers={"User-Agent": "JobHack/0.20.0", "Accept": "application/json"}
    )
    with urlopen(req, timeout=18) as response:
        raw = response.read(20_000_001)
    if len(raw) > 20_000_000:
        raise ValueError("Fonte muito grande")
    return json.loads(raw)


def greenhouse(slug, name):
    records = fetch(
        f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
    )["jobs"]
    for record in records:
        if not record.get("absolute_url") or not record.get("internal_job_id"):
            continue
        yield listing(
            "greenhouse:" + slug,
            name,
            record["title"],
            (record.get("location") or {}).get("name") or "",
            clean(record.get("content")),
            record["absolute_url"],
            date=record.get("first_published"),
            key=record["id"],
        )


def lever(slug, name):
    records = fetch(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    if not isinstance(records, list):
        raise ValueError("Resposta inesperada")
    for record in records:
        details = [record.get("descriptionPlain") or ""]
        for section in record.get("lists", []):
            details.extend([section.get("text") or "", clean(section.get("content"))])
        details.append(record.get("additionalPlain") or "")
        created = record.get("createdAt")
        date = (
            datetime.fromtimestamp(created / 1000, UTC).isoformat() if created else ""
        )
        mode = {"remote": "Remoto", "hybrid": "Híbrido", "on-site": "Presencial"}.get(
            record.get("workplaceType"), ""
        )
        yield listing(
            "lever:" + slug,
            name,
            record["text"],
            record["categories"].get("location") or "",
            "\n".join(details),
            record["hostedUrl"],
            mode,
            date,
            record["id"],
        )


COMMUNITIES = {
    "backend-br": "Backend BR",
    "frontendbr": "Frontend BR",
    "qa-brasil": "QA Brasil",
    "react-brasil": "React Brasil",
}
DEFAULT_BOARDS.update({"community:" + slug: name for slug, name in COMMUNITIES.items()})


def community(slug, name):
    if slug not in COMMUNITIES:
        raise ValueError("Comunidade desconhecida")
    issues = fetch(
        f"https://api.github.com/repos/{slug}/vagas/issues?state=open&per_page=50"
    )
    for issue in issues:
        if "pull_request" in issue:
            continue
        title = issue["title"]
        location = re.match(r"^\[([^\]]+)\]\s*", title)
        place = location[1] if location else ""
        title = title[location.end() :] if location else title
        parts = re.split(r"\s+(?:na|no|@|at)\s+", title, flags=re.IGNORECASE)
        company = parts[-1] if len(parts) > 1 else name
        labels = ", ".join(tag["name"] for tag in issue.get("labels", []))
        body = (issue.get("body") or "") + "\n" + labels
        if not title.strip() or not company.strip():
            continue
        yield listing(
            "community:" + slug,
            company,
            title,
            place,
            body,
            issue["html_url"],
            date=issue.get("created_at"),
            key=issue["id"],
        )


def ashby(slug, name):
    items = fetch(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")["jobs"]
    for item in items:
        if item.get("isListed") is False or not valid_link(item.get("jobUrl") or ""):
            continue
        where = [item.get("location")] + [
            v.get("location") for v in (item.get("secondaryLocations") or [])
        ]
        mode = {"remote": "Remoto", "hybrid": "Híbrido", "onsite": "Presencial"}.get(
            (item.get("workplaceType") or "").lower(),
            "Remoto" if item.get("isRemote") else "",
        )
        yield listing(
            "ashby:" + slug,
            name,
            item["title"],
            " / ".join(dict.fromkeys(filter(None, where))),
            item.get("descriptionPlain") or clean(item.get("descriptionHtml")),
            item["jobUrl"],
            mode,
            item.get("publishedAt"),
            item.get("id"),
        )


def workable(slug, name):
    items = fetch(f"https://www.workable.com/api/accounts/{slug}?details=true")["jobs"]
    for item in items:
        url = item.get("url") or item.get("shortlink") or ""
        if not valid_link(url):
            continue
        loc = ", ".join(
            filter(None, [item.get("city"), item.get("state"), item.get("country")])
        )
        text = "\n".join(
            clean(item.get(k)) for k in ("description", "requirements", "benefits")
        )
        yield listing(
            "workable:" + slug,
            name,
            item["title"],
            loc,
            text,
            url,
            "Remoto" if item.get("telecommuting") else "",
            item.get("published_on"),
            item.get("shortcode"),
        )


ADAPTERS = {
    "gupy": gupy_board,
    "feed": read_feed,
    "studio": studio,
    "workable": workable,
    "ashby": ashby,
    "community": community,
    "lever": lever,
    "greenhouse": greenhouse,
}


def read_board(source, name):
    provider, slug = source.split(":", 1)
    if provider == "web":
        from .importer import fetch as import_board

        return import_board(slug, source, name)
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,70}", slug) or provider not in ADAPTERS:
        raise ValueError("Identificador de fonte inválido.")
    return list(ADAPTERS[provider](slug, name))
