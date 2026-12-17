"""Discovery-only RSS/Atom sources. Never follow feed links or invent missing requirements."""

from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
import re

FEEDS = {
    "indies": ("Work With Indies", "https://www.workwithindies.com/careers/rss.xml"),
    "remote": ("Remote Game Jobs", "https://remotegamejobs.com/feed.rss"),
    "first": (
        "Remote First Jobs · Game development",
        "https://remotefirstjobs.com/rss/jobs/game-development.rss",
    ),
}
for key, query in [
    ("Brazil", "w=Brazil"),
    ("Unity", "q=Unity"),
    ("Godot", "q=Godot"),
    ("Unreal", "q=Unreal"),
    ("Gameplay", "q=Gameplay"),
]:
    FEEDS[key.lower()] = (
        "GameJobs.co · " + key,
        "https://gamejobs.co/search?" + query + "&format=atom",
    )


def brazil_studio(slug, name):
    from .sources import clean, listing

    if slug != "67bits":
        raise ValueError("Unknown studio.")
    url = "https://www.67bits.com/careers"
    with urlopen(
        Request(url, headers={"User-Agent": "JobHack/0.17.2"}), timeout=15
    ) as r:
        html = r.read(2000001)
    if len(html) > 2000000:
        raise ValueError("Unexpected board size.")
    text = (
        clean(html.decode("utf8"))
        .partition("Current Job Openings")[2]
        .partition("Transforming great ideas")[0]
    )
    lines = [
        line.strip(" \u200b") for line in text.splitlines() if line.strip(" \u200b")
    ]
    seen = set()
    for i, where in enumerate(lines):
        if i == 0 or not re.fullmatch(
            r"(?:Remote|Hybrid|On-site)\s*[-–]\s*Bra[zs]il", where, re.I
        ):
            continue
        title = lines[i - 1]
        if title in seen or len(title) > 120:
            continue
        seen.add(title)
        yield listing("studio:67bits", name, title, where, "", url, key=title) | dict(
            teaser=True, feed=name
        )
    if not seen:
        raise ValueError("No recognizable openings at 67 Bits.")


def studio(slug, name):
    from .sources import clean, listing

    if slug == "67bits":
        yield from brazil_studio(slug, name)
        return
    if slug != "datal":
        raise ValueError("Unknown board.")
    origin = "https://datalprojects.com"
    with urlopen(
        Request(origin + "/careers", headers={"User-Agent": "JobHack/0.17.2"}),
        timeout=16,
    ) as r:
        raw = r.read(2100001)
    if len(raw) > 2100000:
        raise ValueError("Unexpected careers page.")
    html = raw.decode("utf8")
    text = "\n" + clean(html) + "\n"
    links = re.findall(
        r'<a[^>]*href="(/careers/[a-z0-9-]+-open-application)"[^>]*>(.*?)</a>',
        html,
        re.S,
    )
    unique = set()
    for path, label in links:
        if path in unique:
            continue
        title = clean(label)
        if not title or not re.match(
            r"^(?:Unity|Unreal|Godot|Game |Minecraft |Roblox )", title
        ):
            continue
        body = text.partition("\n" + title + "\n")[2].partition("View job")[0][:900]
        if "Independent contractor" not in body:
            continue
        where = "Worldwide" if "LocationRemote, worldwide" in body else ""
        if not where:
            continue
        unique.add(path)
        body = re.sub(
            "(Category|Role|Level|Type|Location|Pay)(?=[A-Z])", r"\n\1 · ", body
        )
        yield listing(
            "studio:datal", name, title, where, body, origin + path, "Remoto"
        ) | dict(pool=True, teaser=True, feed=name)
    if not unique:
        raise ValueError("No matching game contracts.")


def indie_links():
    # The RSS archive also includes closed jobs. Keep entries on the current board.
    with urlopen(
        Request(
            "https://www.workwithindies.com/", headers={"User-Agent": "JobHack/0.17.2"}
        ),
        timeout=16,
    ) as r:
        raw = r.read(1800001)
    paths = set(
        re.findall(
            r'href="(?:https://www\.workwithindies\.com)?(/careers/[^"?#]+)"',
            raw.decode("utf8"),
        )
    )
    if not paths:
        raise ValueError("The active job index is unavailable.")
    return paths


def read_feed(slug, name):
    from .sources import clean, listing, valid_link

    url = FEEDS[slug][1]
    request = Request(
        url,
        headers={
            "User-Agent": "JobHack/0.17.2",
            "Accept": "application/atom+xml,application/rss+xml,application/xml,text/xml",
        },
    )
    with urlopen(request, timeout=16) as r:
        payload = r.read(4000001)
    if (
        len(payload) > 4000000
        or b"\x00" in payload
        or re.search(rb"<!\s*(?:DOCTYPE|ENTITY)", payload, re.I)
    ):
        raise ValueError("Invalid job feed.")
    root = ET.fromstring(payload)
    atom = root.tag == "{http://www.w3.org/2005/Atom}feed"
    if atom != (urlsplit(url).hostname == "gamejobs.co") or (
        not atom and root.find("channel") is None
    ):
        raise ValueError("Unknown job feed.")
    records = root.findall("{*}entry" if atom else "channel/item")
    active = indie_links() if slug == "indies" else None
    yielded = 0
    for item in records[:200]:
        raw = (item.findtext("{*}title") or "").strip()
        content = clean(item.findtext("{*}description") or "")
        link = (item.findtext("{*}id" if atom else "link") or "").strip()
        if not valid_link(link) or urlsplit(link).hostname.removeprefix(
            "www."
        ) != urlsplit(url).hostname.removeprefix("www."):
            continue
        if active is not None and urlsplit(link).path not in active:
            continue
        location = mode = date = ""
        if atom or slug == "first":
            title, _, company = raw.rpartition(" at ")
            if slug == "first":
                mode = "Remoto"
            if slug == "brazil":
                location = "Brazil"
        else:
            company, _, title = raw.partition(" is hiring ")
            if slug == "indies":
                title, _, location = title.partition(" to work from ")
                title = re.sub(r"^an? ", "", title)
                if location.lower() in ("anywhere", "worldwide", "remote"):
                    mode = "Remoto"
            else:
                title = title.removesuffix(" (Remote Job)")
                where = re.search(r"(?im)^Location:\s*([^\n]{1,150})", content)
                if where:
                    location = where.group(1)
                mode = "Remoto"
        if not title.strip() or not company.strip():
            continue
        if not atom:
            try:
                date = (
                    parsedate_to_datetime(item.findtext("pubDate") or "")
                    .date()
                    .isoformat()
                )
            except (TypeError, ValueError, OverflowError):
                pass
        # Atom updated is not a publication date. It is shown separately for review.
        updated = (item.findtext("{*}updated") or "")[:10]
        row = listing(
            "feed:" + slug, company, title, location, content, link, mode, date
        )
        yield row | dict(
            feed=name,
            teaser=True,
            updatedAt=updated,
            topic=slug if atom and slug != "brazil" else "",
        )
        yielded += 1
    if records and not yielded and active is None:
        raise ValueError("No recognizable entries in feed.")
