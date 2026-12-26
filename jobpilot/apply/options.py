"""Map an answer to one of the choices offered by a form, by meaning."""

import re

from ..matching import fold
from .questions import N, NUMBERS, country_key, number, yes_no

EQUIVALENT = {
    # profile value: accepted wording, PT and EN
    "high_school": r"high school|ensino medio|secondary|2o grau|segundo grau",
    "technical": r"tecnic\w+|technical|vocational|associate",
    "bachelor_ongoing": r"(?:superior|graduacao|bachelor\w*|college|degree|undergraduate).{0,30}(?:cursando|andamento|progress|ongoing|current|incomplet\w+)|cursando.{0,20}(?:superior|graduacao)|some college|undergraduate student",
    "bachelor_incomplete": r"(?:superior|graduacao|bachelor\w*).{0,30}(?:incomplet\w+|trancad\w+)|some college|incomplete",
    "bachelor": r"bachelor\w*|superior completo|graduacao(?: completa)?|bacharel\w*|undergraduate degree|college degree|licenciatura|tecnolog\w+|\bbs\b|\bba\b",
    "postgraduate": r"pos.?graduacao|especializacao|postgraduate|graduate certificate|lato sensu",
    "master": r"master\w*|mestrado|\bmba\b|\bmsc?\b",
    "doctorate": r"doctor\w*|doutorado|phd|ph\.d",
    "remote": r"remot\w+|home.?office|work from home",
    "hybrid": r"h[iy]brid\w*",
    "onsite": r"on.?site|presencial|in.?(?:the.)?office|in person",
    "immediate": r"immediat\w*|imediat\w*|right away|asap|now|agora|0 ?(?:days|dias)",
    "native": r"nativ\w*|mother tongue|materna|bilingu\w*",
    "fluent": r"fluen\w*|c1|c2|full professional|proficien\w*|proficient",
    "advanced": r"avancad\w*|advanced|b2|professional working|upper.intermediate",
    "intermediate": r"intermedi\w*|b1|limited working|conversation\w*|moderate|medio|good",
    "basic": r"basic\w*|beginner|iniciante|a1|a2|elementary|novice|fundamental|nocoes",
    "none": r"none|nenhum\w*|no (?:experience|knowledge)|nao (?:tenho|possuo|falo)|sem (?:experiencia|conhecimento)|never",
    "specialist": r"expert|especialista|specialist|master|senior",
    "decline": r"(?:prefer|choose|wish|want|rather|desire) not|do not (?:wish|want)|don'?t (?:wish|want)|decline|prefiro nao|nao (?:desejo|quero|gostaria)|not to (?:say|answer|disclose|identify)",
}
ORDER = {
    "education": ("high_school", "technical", "bachelor_ongoing", "bachelor", "postgraduate", "master", "doctorate"),
    "level": ("none", "basic", "intermediate", "advanced", "fluent", "native"),
    "skill": ("none", "basic", "intermediate", "advanced", "specialist"),
}
PLACEHOLDER = re.compile(r"^(?:|-+|select.*|choose.*|please select.*|selecione.*|escolha.*|\.\.\.|--.*--)$")


def real(options):
    return [i for i, o in enumerate(options) if not PLACEHOLDER.match(fold(o).strip(" .:"))]


def match(value, text):
    rule = EQUIVALENT.get(value)
    return bool(rule and re.search(r"(?<!\w)(?:" + rule + r")(?!\w)", fold(text)))


TIME = re.compile(r"\b(?:years?|yrs?|anos?|months?|mes(?:es)?)\b")


def durations(options):
    """Choices that measure time, such as "0-1 years" or "Mais de 5 anos"."""
    rows = [options[i] for i in real(options)]
    timed = sum(bool(TIME.search(fold(o))) for o in rows)
    return timed > 0 and all(bounds(o) for o in rows)


def bounds(text):
    """Numeric interval described by an option: "1-2 years", "5+", "less than 1"."""
    text = fold(text).replace("–", "-")
    text = re.sub(r"(\d)[.,](?=\d{3}\b)", r"\1", text)
    text = re.sub(r"\b(?:an?|one|uma?)(?= (?:years?|months?|ano|mes)\b)", "1", text)
    text = re.sub(r"(?:r\$|us\$|\$|€|£|brl|usd|eur)", " ", text)
    scale = 1 / 12 if re.search(r"\b(?:months?|mes(?:es)?)\b", text) and not re.search(r"\b(?:years?|anos?)\b", text) else 1
    big = r"(\d+(?:\.\d+)?)\s*(k\b)?"

    def amount(value, thousand=None):
        return number(value) * (1000 if thousand else 1) * scale if value in NUMBERS else float(value) * (1000 if thousand else 1) * scale

    if re.search(r"\b(?:none|no experience|nenhum\w*|sem experiencia|nao (?:tenho|possuo))\b", text):
        return 0.0, 0.0
    hit = re.search(r"(?:less than|under|below|menos de|abaixo de|ate|up to|<)\s*=?\s*" + big, text)
    if hit:
        top = amount(hit[1], hit[2])
        return 0.0, top if re.match(r"ate|up to", hit[0]) else top - 1e-6
    hit = re.search(r"(?:more than|over|above|mais de|acima de|at least|a partir de|>)\s*=?\s*" + big, text) or re.search(big + r"\s*(?:\+|or more|ou mais|and above|and up)", text)
    if hit:
        low = amount(hit[1], hit[2])
        return low + (1e-6 if re.match(r"more than|over|above|mais de|acima|>(?!=)", hit[0]) else 0), float("inf")
    hit = re.search(big + r"\s*(?:years?|anos?|months?|meses|mes)?\s*(?:-|to|a|e|ate|and|until)\s*" + big, text)
    if hit:
        return amount(hit[1], hit[2] or hit[4]), amount(hit[3], hit[4])
    hit = re.search(big, text) or re.search(r"\b" + N + r"\b", text)
    if hit:
        value = amount(hit[1], hit[2] if hit.lastindex and hit.lastindex > 1 else None)
        return value, value
    return None


def pick_number(value, options):
    """Option whose interval contains the value. Adjacent bounds go to the lower
    option only when the value does not reach the next one."""
    ranges = [(i, bounds(options[i])) for i in real(options)]
    ranges = [(i, r) for i, r in ranges if r]
    inside = [(i, r) for i, r in ranges if r[0] <= value <= r[1]]
    if inside:
        # "1-3" and "3-5" with 3: the option that starts at the value.
        return max(inside, key=lambda x: (x[1][0], -x[1][1]))[0]
    below = [(i, r) for i, r in ranges if r[1] < value]
    above = [(i, r) for i, r in ranges if r[0] > value]
    if below and above:  # A gap such as "1-2" and "3-5" with 2.5.
        return max(below, key=lambda x: x[1][1])[0]
    if below and len(ranges) > 1 and all(r[1] != float("inf") for _, r in ranges):
        return max(below, key=lambda x: x[1][1])[0]
    return None


def pick_text(value, options):
    """Exact, then contained, then equivalent wording. None instead of a guess."""
    wanted = fold(str(value)).strip(" .")
    rows = [(i, fold(options[i]).strip(" .")) for i in real(options)]
    if not wanted:
        return None
    for i, text in rows:
        if text == wanted:
            return i
    place = country_key(str(value))
    if place:
        for i, _ in rows:
            if country_key(options[i]) == place:
                return i
    whole = [i for i, t in rows if re.search(r"(?<!\w)" + re.escape(wanted) + r"(?!\w)", t)]
    if len(whole) == 1:
        return whole[0]
    whole = [i for i, t in rows if len(t) > 2 and re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", wanted)]
    return whole[0] if len(whole) == 1 else None


def pick_key(value, options, scale=""):
    """A profile key such as "bachelor" or "advanced"."""
    rows = real(options)
    hits = [i for i in rows if match(value, options[i])]
    if value == "bachelor":
        hits = [i for i in hits if not match("bachelor_ongoing", options[i]) and not match("bachelor_incomplete", options[i]) and not match("postgraduate", options[i])] or []
    if value in ("bachelor_ongoing", "bachelor_incomplete") and not hits:
        hits = [i for i in rows if match("high_school", options[i])]
    if hits:
        return hits[0]
    order = ORDER.get(scale, ())
    if value in order:
        # The nearest lower level offered. Never claims a higher one.
        for lower in reversed(order[: order.index(value)]):
            for i in rows:
                if match(lower, options[i]):
                    return i
    return None


def pick_yes_no(value, options):
    wanted = "yes" if value else "no"
    hits = [i for i in real(options) if yes_no(options[i]) == wanted]
    return hits[0] if hits else None


def decline(options):
    return next((i for i in real(options) if match("decline", options[i])), None)


def pick_level(number_value, options):
    """1-5 or 1-10 scales and named levels. number_value is 0..4."""
    if durations(options):
        return None
    rows = real(options)
    digits = [(i, int(m[0])) for i in rows if (m := re.match(r"\d{1,2}\b", options[i].strip()))]
    if len(digits) == len(rows) and len(rows) > 2:
        low, high = min(d for _, d in digits), max(d for _, d in digits)
        target = low + (high - low) * number_value / 4
        return min(digits, key=lambda d: abs(d[1] - target))[0]
    names = ("none", "basic", "intermediate", "advanced", "specialist")
    return pick_key(names[int(number_value)], options, "skill")
