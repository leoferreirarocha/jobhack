"""Experience durations from documented dates. Overlaps are counted once."""

import re
from datetime import date

from ..matching import fold

MONTHS = {
    name: number
    for number, names in enumerate(
        (
            "jan january janeiro",
            "feb february fev fevereiro",
            "mar march marco",
            "apr april abr abril",
            "may mai maio",
            "jun june junho",
            "jul july julho",
            "aug august ago agosto",
            "sep sept september set setembro",
            "oct october out outubro",
            "nov november novembro",
            "dec december dez dezembro",
        ),
        1,
    )
    for name in names.split()
}
NAME = "|".join(sorted(MONTHS, key=len, reverse=True))
POINT = (
    r"(?:(?P<{0}iso>(?:19|20)\d\d)-(?P<{0}isom>0[1-9]|1[0-2])(?:-\d\d)?"
    r"|(?:(?P<{0}num>0?[1-9]|1[0-2])\s*/\s*|(?P<{0}name>" + NAME + r")\.?\s*(?:/|de|of)?\s*)?"
    r"(?P<{0}year>(?:19|20)\d\d))"
)
CURRENT = r"present|presente|current|currently|atual|atualmente|now|today|hoje|o momento|ongoing|em andamento"
RANGE = re.compile(
    r"\b"
    + POINT.format("a")
    + r"\s*(?:-|–|—|to|until|till|a|ate|ao)\s*(?:o\s+)?(?:"
    + POINT.format("b")
    + r"|(?P<open>"
    + CURRENT
    + r"))\b"
)
SINCE = re.compile(r"\b(?:since|desde)\s+" + POINT.format("a") + r"\b")
SINGLE = re.compile(r"\b" + POINT.format("a") + r"\b")


def index(year, month):
    return year * 12 + month - 1


def point(match, prefix):
    if match[prefix + "iso"]:
        return int(match[prefix + "iso"]), int(match[prefix + "isom"])
    month = match[prefix + "num"]
    name = match[prefix + "name"]
    return int(match[prefix + "year"]), (
        int(month) if month else MONTHS[name] if name else None
    )


def span(start, end, today=None):
    """Half-open month interval. Year-only dates count whole years between them, so
    "2023 - 2025" is two years, not three."""
    today = today or date.today()
    limit = index(today.year, today.month) + 1
    year, month = start
    first = index(year, month or 1)
    if end is None:
        last = limit
    else:
        other, final = end
        if final:
            last = index(other, final) + 1
        elif month:
            last = index(other, 12) + 1 if other == year else index(other, 1)
        else:
            last = index(other, 1) if other > year else index(other, 12) + 1
    last = min(last, limit)
    return (first, last) if first < last else None


def read(text, today=None):
    """First explicit range in a heading, or a single year. None when undated."""
    text = fold(text.replace("–", "-").replace("—", "-"))
    hit = RANGE.search(text)
    if hit:
        end = None if hit["open"] else point(hit, "b")
        return span(point(hit, "a"), end, today)
    hit = SINCE.search(text)
    if hit:
        return span(point(hit, "a"), None, today)
    hit = SINGLE.search(text)
    if hit:
        start = point(hit, "a")
        return span(start, start, today)
    return None


def strip(text):
    """Heading without its dates, keeping the original accents."""
    plain = text.replace("–", "-").replace("—", "-")
    words = re.sub(
        r"(?i)(?:\b(?:"
        + NAME
        + r"|março)\.?\s*(?:/|de|of)?\s*)?(?:\b(?:0?[1-9]|1[0-2])\s*/\s*)?\b(?:19|20)\d\d\b(?:-\d\d)*",
        " ",
        plain,
    )
    words = re.sub(r"(?i)\b(?:" + CURRENT + r"|até|desde|since|until)\b", " ", words)
    parts = [p.strip(" ,;()[]-–—/") for p in re.split(r"\s*[|·•]\s*", words)]
    return [p for p in parts if re.search(r"\w{2}", p) and fold(p) not in ("ao", "to")]


def dates(start, end="", current=False, today=None):
    """Interval from the form fields YYYY or YYYY-MM."""

    def parts(value):
        hit = re.fullmatch(r"((?:19|20)\d\d)(?:-(0[1-9]|1[0-2]))?(?:-\d\d)?", value or "")
        return (int(hit[1]), int(hit[2]) if hit[2] else None) if hit else None

    first = parts(start)
    if not first:
        return None
    last = parts(end)
    if last is None and not current:
        return span(first, first, today)
    return span(first, None if current else last, today)


def union(intervals):
    """Months covered by at least one interval."""
    total = 0
    edge = None
    for first, last in sorted(i for i in intervals if i):
        if edge is None or first > edge:
            total += last - first
            edge = last
        elif last > edge:
            total += last - edge
            edge = last
    return total


def years(months):
    """Whole years for numeric fields. Half a year rounds up."""
    return int(months / 12 + 0.5)
