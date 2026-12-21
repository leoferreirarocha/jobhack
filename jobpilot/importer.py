"""Import public job pages, structured boards and feeds into the regular schema."""

import json
from html import unescape
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
from defusedxml import ElementTree
from . import public_web
from .sources import clean, listing

PROVIDERS = {
    "jobs.lever.co": "lever",
    "boards.greenhouse.io": "greenhouse",
    "job-boards.greenhouse.io": "greenhouse",
    "jobs.ashbyhq.com": "ashby",
    "apply.workable.com": "workable",
}


def board(url):
    url = public_web.address(url)
    parts = urlsplit(url)
    host = parts.hostname
    slug = parts.path.strip("/").split("/")[0]
    provider = PROVIDERS.get(host)
    if host.endswith(".gupy.io"):
        provider, slug = "gupy", host.split(".")[0]
    if provider and re.fullmatch(r"[a-zA-Z0-9_-]{1,70}", slug):
        return provider, slug
    return "web", url


def text(value):
    if isinstance(value, list):
        return ", ".join(dict.fromkeys(filter(None, map(text, value))))
    if isinstance(value, dict):
        return text(value.get("name") or value.get("value"))
    return str(value or "").strip()


def place(value):
    if isinstance(value, list):
        return text(list(map(place, value)))
    if not isinstance(value, dict):
        return text(value)
    address = value.get("address") or value
    if not isinstance(address, dict):
        return text(address)
    return text(
        [address.get(k) for k in ("addressLocality", "addressRegion", "addressCountry")]
    ) or text(value)


def postings(data):
    stack = [data]
    while stack:
        item = stack.pop()
        if isinstance(item, list):
            stack.extend(reversed(item))
        if isinstance(item, dict):
            if "JobPosting" in text(item.get("@type")).split("/")[-1].split(", "):
                yield item
            else:
                stack.extend(reversed(list(item.values())))


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta, self.fields, self.json, self.links = {}, {}, [], []
        self.stack = []
        self.script = None
        self.ignore = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta":
            self.meta[a.get("property") or a.get("name") or a.get("itemprop")] = (
                a.get("content") or ""
            )
        if tag in {
            "meta",
            "link",
            "img",
            "br",
            "hr",
            "input",
            "source",
            "area",
            "base",
            "embed",
            "param",
            "track",
            "wbr",
            "col",
        }:
            if tag == "br":
                self.handle_data("\n")
            return
        if tag == "script" and "ld+json" in (a.get("type") or ""):
            self.script = []
        if (
            tag
            in {
                "style",
                "script",
                "nav",
                "footer",
                "noscript",
                "svg",
                "aside",
                "form",
                "button",
                "template",
            }
            or "hidden" in a
        ):
            self.ignore.add(len(self.stack))
        field = tag if tag in {"title", "h1", "main", "article", "body"} else ""
        hint = (
            str(a.get("itemprop") or "")
            + " "
            + str(a.get("id") or "")
            + " "
            + str(a.get("class") or "")
        )
        for k, pattern in {
            "company": r"hiringOrganization|company[-_ ]?name|employer[-_ ]?name",
            "location": r"job[-_ ]*location|\blocation\b",
            "description": r"\bdescription\b|job[-_ ]?description|posting[-_ ]?content",
        }.items():
            if re.search(pattern, hint, re.I):
                field = k
                break
        if (
            tag == "a"
            and "/company/" in (a.get("href") or "")
            and not self.fields.get("company")
        ):
            field = "company"
        if (
            tag == "a"
            and re.match(
                r"^(mailto:|https://(?:[\w-]+\.)?linkedin\.com/in/)",
                a.get("href") or "",
                re.I,
            )
            and not self.ignore
        ):
            nearby = (
                "".join(self.fields.get("body", [])[-8:])[-140:]
                + " "
                + hint
                + " "
                + str(a.get("aria-label", ""))
            )
            if re.search(
                r"recruit|recrut|hiring|talent|career|vagas|jobs|rh@",
                nearby + " " + a["href"],
                re.I,
            ) and not re.search(
                r"privacy|privacidade|fraud|acomoda|accessibility|lgpd|dpo@",
                nearby + " " + a["href"],
                re.I,
            ):
                self.links.append(a["href"].split("?")[0].removeprefix("mailto:"))
        self.stack.append((tag, field))
        if len(self.stack) > 200:
            raise ValueError("unreadable")
        if tag in {"p", "h1", "h2", "li", "section", "div", "h3", "tr"}:
            self.handle_data("\n")

    def handle_endtag(self, tag):
        if tag == "script" and self.script is not None:
            try:
                self.json.extend(postings(json.loads("".join(self.script))))
            except (ValueError, RecursionError):
                pass
            self.script = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                self.ignore = {n for n in self.ignore if n < i}
                break
        if tag in {"p", "h1", "h2", "li", "section", "div", "h3", "tr"}:
            self.handle_data("\n")

    def handle_data(self, data):
        if self.script is not None:
            self.script.append(data)
        if not self.ignore:
            for k in {key for _, key in self.stack if key}:
                self.fields.setdefault(k, []).append(data)

    def get(self, name):
        return "\n".join(
            " ".join(line.split())
            for line in "".join(self.fields.get(name, [])).splitlines()
            if line.strip()
        )


def parse(url, html, source="manual", company=""):
    page = Page()
    if html.lstrip().startswith(("{", "[")):
        page.json.extend(postings(json.loads(html)))
    else:
        page.feed(html)
        page.close()
    if len(page.json) > 1 and source == "manual":
        raise ValueError("multiple-listings")
    if (
        not page.json
        and source != "manual"
        and re.search(r"<(?:rss|feed|rdf:RDF)\b", html[:1000], re.I)
    ):
        root = ElementTree.fromstring(html)
        for node in [*root.findall(".//{*}item"), *root.findall(".//{*}entry")][:250]:
            props = {x.tag.split("}")[-1]: x.text or x.get("href", "") for x in node}
            page.json.append(
                dict(
                    title=props.get("title"),
                    url=props.get("link"),
                    description=props.get("description")
                    or props.get("content")
                    or props.get("summary"),
                )
            )
    if not page.json:
        if source != "manual":
            raise ValueError("no-feed")
        title = (
            page.get("h1").split("\n")[0]
            or page.meta.get("og:title")
            or page.get("title")
        )
        parts = re.split(r"\s+(?:[|–—]|at|na|no)\s+", title, maxsplit=1)
        host = urlsplit(url).hostname
        doc_title = page.get("title")
        if host.endswith(".greenhouse.io") and " at " in doc_title:
            parts = [title, doc_title.rsplit(" at ", 1)[1]]
        elif host == "jobs.lever.co" and doc_title.endswith(" - " + title):
            parts = [title, doc_title[: -(3 + len(title))]]
        desc = page.get("description") or page.get("article") or page.get("main")
        if len(desc) < 100:
            desc = max([desc, page.get("article"), page.get("main")], key=len)
        linkedin = host == "linkedin.com" or host.endswith(".linkedin.com")
        if linkedin:
            for value in [page.meta.get("og:title", ""), doc_title]:
                direct = re.match(
                    r"^(.+?)\s+(?:na empresa|at)\s+(.+?)\s+[—–]\s+(.+?)\s*\|\s*LinkedIn(?: Jobs)?$",
                    value,
                    re.I,
                )
                if direct:
                    parts = [direct[1], direct[2]]
                    break
                vals = re.split(r"\s+\|\s+", value)
                hiring = re.match(
                    r"(.+?)\s+(?:is hiring|está contratando|contrata|hiring)\s+(.+)",
                    value,
                    re.I,
                )
                if hiring:
                    parts = [parts[0], hiring[1]]
                    break
                if len(vals) >= 3 and vals[-1].lower() == "linkedin":
                    parts = [parts[0], vals[-2]]
                    break
        desc = re.split(
            r"(?im)^\s*(?:similar jobs|vagas semelhantes|vagas similares|more jobs|outras vagas|people also viewed|about the company|sobre a empresa)\s*$",
            desc,
        )[0]
        if not desc:
            desc = page.get("body") or page.meta.get("description", "")
            desc = re.split(
                r"(?im)^\s*(?:similar jobs|vagas semelhantes|vagas similares|more jobs|outras vagas|people also viewed|about the company|sobre a empresa)\s*$",
                desc,
            )[0]
        if re.search(
            r"não aceita (?:mais )?candidaturas|no longer accepting applications|vaga encerrada",
            page.get("body")[:2800],
            re.I,
        ):
            raise ValueError("closed-listing")
        company_name = (
            company
            or page.get("company").split("\n")[0]
            or page.meta.get("hiringOrganization")
            or (parts[1] if len(parts) > 1 else "")
        )
        if linkedin and (
            not company_name
            or "linkedin.com" in company_name.lower()
            or company_name.lower() == "linkedin"
        ):
            raise ValueError("missing-company")
        if len(desc) < 100 or not re.search(
            r"requisit|experi[eê]nc|responsib|qualific|benef[ií]|hiring|apply|vaga|candidat|job description|compet[eê]nc|skills",
            desc,
            re.I,
        ):
            raise ValueError("unreadable")
        return [
            listing(
                source,
                company_name or "—",
                parts[0],
                page.get("location") or page.meta.get("jobLocation", ""),
                desc,
                url,
            )
            | dict(importMethod="page", publicLinks=page.links[:30])
        ]
    rows = {}
    for info in page.json[:250]:
        link = urljoin(url, text(info.get("url"))) if source != "manual" else url
        if source != "manual" and not info.get("url") and len(page.json) > 1:
            continue
        body = "\n".join(
            filter(
                None,
                (
                    clean(text(info.get(key)))
                    for key in (
                        "description",
                        "responsibilities",
                        "qualifications",
                        "skills",
                        "experienceRequirements",
                        "educationRequirements",
                        "employmentType",
                        "jobBenefits",
                    )
                ),
            )
        )
        if not body or not text(info.get("title")):
            continue
        pay = info.get("baseSalary")
        if isinstance(pay, dict) and isinstance(pay.get("value"), dict):
            v = pay["value"]
            money = " - ".join(
                filter(
                    None,
                    map(text, [v.get("minValue") or v.get("value"), v.get("maxValue")]),
                )
            )
            if money:
                body += (
                    "\n"
                    + str(pay.get("currency") or "")
                    + " "
                    + money
                    + " / "
                    + text(v.get("unitText"))
                )
        job = listing(
            source,
            unescape(text(info.get("hiringOrganization")))
            or company
            or page.get("company")
            or "—",
            unescape(text(info.get("title"))),
            place(info.get("jobLocation") or info.get("applicantLocationRequirements")),
            body,
            public_web.address(link),
            "Remoto" if "TELECOMMUTE" in text(info.get("jobLocationType")) else "",
            text(info.get("datePosted")),
        )
        rows[job["id"]] = job | dict(
            importMethod="structured",
            publicLinks=page.links[:30] if len(page.json) == 1 else [],
        )
    if not rows:
        raise ValueError("unreadable")
    return list(rows.values())


def fetch(url, source="manual", company=""):
    address, html = public_web.read(url)
    if re.search(r"/(?:authwall|login|checkpoint|signin)(?:/|\?|$)", address, re.I):
        raise ValueError("login-required")
    try:
        jobs = parse(address, html, source, company)
    except ValueError as exc:
        if str(exc) in ("multiple-listings", "missing-company", "closed-listing"):
            raise
        raise ValueError("unreadable") from None
    if source != "manual":
        for job in jobs:
            job["portal"] = True
    return jobs
