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
    "advanced": r"avan[cz]ad\w*|advanced|b2|professional working|upper.intermediate",
    "intermediate": r"intermedi\w*|b1|limited working|conversation\w*|moderate|medio|good",
    "basic": r"basic\w*|a1 ?- ?a2|beginner|iniciante|a1|a2|elementary|novice|fundamental|nocoes",
    "none": r"not familiar\w*|no proficiency|(?:do not|don'?t) speak|ninguna?|none|nenhum\w*|no (?:experience|knowledge)|nao (?:tenho|possuo|falo)|sem (?:experiencia|conhecimento)|never",
    "specialist": r"expert|especialista|specialist|master|senior",
    "physical": r"fisic\w+|motora|physical|mobility|mobilidade|orthop\w+",
    "hearing": r"auditiv\w+|surd\w+|hearing|deaf\w*",
    "visual": r"visual|cegueira|cego|baixa visao|vision|blind\w*|sight",
    "intellectual": r"intelectual|intellectual|cognitiv\w+|learning disabilit\w+",
    "psychosocial": r"psicossocial|psychosocial|mental|psychiatric|psiquiatric\w+",
    "autism": r"autis\w+|tea|asd|espectro autista",
    "neurodivergence": r"neurodiver\w+|adhd|tdah|dislexi\w+|dyslexi\w+",
    "chronic": r"chronic|cronic\w+|long.term (?:illness|condition)",
    "multiple": r"multipl\w+",
    "rehabilitated": r"reabilitad\w+|rehabilitat\w+",
    "other": r"other|outr[oa]s?",
    "employed": r"employed|empregad\w+|trabalhando|working",
    "unemployed": r"unemployed|desempregad\w+|not (?:currently )?(?:employed|working)|sem trabalho|disponivel no mercado",
    "junior": r"junior|jr|entry.level|early.career|iniciante",
    "mid": r"mid(?:.?level)?|pleno|intermediate|intermediari\w+",
    "senior": r"senior|sr|experienced",
    "decline": r"(?:prefer|choose|wish|want|rather|desire) not|not to (?:self.?)?(?:identify|declare)|self.identify not|do not (?:wish|want)|don'?t (?:wish|want)|decline\w*(?: to)?(?: (?:self.?identify|answer|state|respond))?|prefiro nao|nao (?:desejo|quero|gostaria)|not to (?:say|answer|disclose|identify)",
}
ORDER = {
    "education": ("high_school", "technical", "bachelor_ongoing", "bachelor", "postgraduate", "master", "doctorate"),
    "level": ("none", "basic", "intermediate", "advanced", "fluent", "native"),
    "seniority": ("junior", "mid", "senior"),
    "skill": ("none", "basic", "intermediate", "advanced", "specialist"),
}
# Same meaning in both languages. Only for what the person stated about themselves.
ALIASES = tuple(re.compile(r"(?<!\w)(?:" + rule + r")(?!\w)") for rule in (
    r"mulher(?:es)? cis\w*|cis\w* (?:woman|female)", r"homem cis\w*|cis\w* (?:man|male)",
    r"mulher(?:es)? trans\w*|trans\w* (?:woman|female)|travesti", r"hom(?:em|ens) trans\w*|trans\w* (?:man|male)",
    r"female|woman|women|feminin\w+|mulher(?:es)?", r"male|man|men|masculin\w+|homem|homens",
    r"non.?binary|nao.?binari\w+|genderqueer",
    r"white|caucasian|branc[oa]", r"black(?: or african american)?|african american|pret[oa]|negr[oa]", r"pard[oa]|brown|mixed race",
    r"asian|amarel[oa]|asiatic[oa]", r"indigenous|indigena|native american|american indian",
    r"heterosse?xual|straight|heterosexual", r"homosse?xual|homosexual", r"gay", r"lesbic\w*|lesbian", r"bisse?xual|bisexual", r"pansexual", r"asse?xual|asexual",
    r"she/her\w*|ela/dela\w*|ela", r"he/him\w*|ele/dele\w*|ele", r"they/them\w*|elu/delu\w*|elu",
    r"brazilian|brasileir[oa]",
    r"computer science|ciencias? da computacao|computacao", r"information systems|sistemas? de informac\w+", r"software engineering|engenharia de software",
    r"business(?: administration| management)?|administracao(?: de empresas)?", r"economics|economia|ciencias economicas", r"law|direito", r"psychology|psicologia",
    r"accounting|ciencias contabeis|contabilidade", r"advertising|publicidade(?: e propaganda)?", r"journalism|jornalismo", r"mathematics|matematica", r"statistics|estatistica",
    r"production engineering|industrial engineering|engenharia de producao", r"electrical engineering|engenharia eletrica", r"mechanical engineering|engenharia mecanica", r"civil engineering|engenharia civil",
    r"game design|digital games|jogos digitais", r"architecture|arquitetura(?: e urbanismo)?",
    r"latin america|latam|america latina|south america|america do sul",
))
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
    hit = re.search(r"(?:less than|fewer than|under|below|menos de|abaixo de|ate|up to|<)\s*=?\s*" + big, text)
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


def nearest(value, options):
    """The closest interval, for an amount outside every one offered."""
    ranges = [(i, r) for i in real(options) if (r := bounds(options[i]))]
    if not ranges:
        return None
    return min(ranges, key=lambda x: max(x[1][0] - value, value - x[1][1], 0))[0]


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
    if len(whole) == 1:
        return whole[0]
    for rule in ALIASES:
        if rule.search(wanted):
            hits = [i for i, t in rows if rule.search(t)]
            if len(hits) == 1:
                return hits[0]
    return None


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


NEGATED = re.compile(r"\b(?:haven'?t|hasn'?t|opposed|not|nao|never|nunca|none|nenhum\w*|no|don'?t|without|sem)\b")


def pick_yes_no(value, options):
    wanted = "yes" if value else "no"
    options = [re.sub(r"\s+", " ", o) for o in options]
    hits = [i for i in real(options) if yes_no(options[i]) == wanted]
    if len(hits) > 1 and not value:
        # "No, only theoretical" is a partial yes.
        hits = [i for i in hits if not re.search(r"\b(?:theor\w+|teorit\w+|theoritical|teoric\w+|basic\w*|some|algum\w*)\b", fold(options[i]))] or hits
    if hits:
        return hits[0]
    said = [i for i in real(options) if re.match(r"(?:yes|sim|no|nao)\b", fold(options[i]).strip())]
    hits = [i for i in said if re.match(r"(?:yes|sim)\b", fold(options[i]).strip()) and value or re.match(r"(?:no|nao)\b", fold(options[i]).strip()) and not value]
    if len(said) > 1 and hits:  # A long sentence that starts with the answer.
        return hits[0]
    # "I am not a veteran" and "I identify as one": polar without the word yes or no.
    rows = [i for i in real(options) if not match("decline", options[i]) and not PASS.search(fold(options[i]))]
    if durations(options):
        return None
    if len(rows) > 2 and not value:
        # "I have never worked here" among several ways of having worked.
        denied = [i for i in rows if not re.search(r"\b(?:theor\w+|teoric\w+|basic\w*|some|algum\w*)\b", fold(options[i])) and re.match(r"(?:\W*\w+){0,3}?\W*\b(?:not|never|nao|nunca|no|nothing|nada)\b", fold(options[i]))]
        return denied[0] if denied and len(denied) < len(rows) - 1 or len(denied) == 1 else None
    if len(rows) != 2:
        return None
    against = [i for i in rows if NEGATED.search(fold(options[i]))]
    if len(against) != 1:
        return None
    return next(i for i in rows if (i in against) != value)


# "Not applicable", "none of the above", "other".
PASS = re.compile(r"^(?:i have )?(?:nothing to declare|nada a declarar|nao (?:possuo|tenho) (?:nenhum\w*|certificac\w+)[\w ]{0,30}|n/?a|n\.a\.?|not applicable|nao se aplica|none(?: of the above)?|nenhum\w*(?: (?:das|dos) (?:anteriores|acima|opcoes))?|nao (?:possuo|tenho)(?: deficiencia)?)\W*$")


def not_applicable(options):
    return next((i for i in real(options) if PASS.search(fold(options[i]).strip())), None)


def other(options):
    return next((i for i in real(options) if re.match(r"(?:other|outr[oa]s?|every(?:where| other)|elsewhere|somewhere else|outside|rest of|fora d[oe]|not listed)\b", fold(options[i]).strip())), None)


def ordinal(share, options):
    """Position on choices ordered from none to a lot, or the reverse, whatever their
    wording: "Never used it", "Used it in a project", "Use it every day"."""
    rows = [i for i in real(options) if not match("decline", options[i])]
    if len(rows) < 3:
        return None
    low = [bool(NEGATED.search(fold(options[i])) or match("none", options[i])) for i in (rows[0], rows[-1])]
    if low[0] == low[1]:
        return None
    rows = rows if low[0] else rows[::-1]
    return rows[0] if share <= 0 else rows[max(1, min(len(rows) - 1, round(share * (len(rows) - 1))))]


def decline(options):
    return next((i for i in real(options) if match("decline", options[i])), None)


def pick_level(number_value, options):
    """1-5 or 1-10 scales and named levels. number_value is 0..4."""
    if durations(options):
        return None
    rows = real(options)
    digits = [(i, int(m[0])) for i in rows if (m := re.match(r"\d{1,2}\b", options[i].strip()))]
    if len(digits) > 2 and len(digits) >= len(rows) - 1:
        low, high = min(d for _, d in digits), max(d for _, d in digits)
        target = low + (high - low) * number_value / 4
        return min(digits, key=lambda d: abs(d[1] - target))[0]
    names = ("none", "basic", "intermediate", "advanced", "specialist")
    index = pick_key(names[int(number_value)], options, "skill")
    return ordinal(number_value / 4, options) if index is None else index
