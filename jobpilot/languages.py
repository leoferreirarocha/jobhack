"""Deterministic posting language, explicitly designated bases and portable names."""

import re
import functools
from .matching import fold
from .structure import clean_title, body_language

WORDS = {
    "pt": "para com vaga vagas nossa nosso empresa requisitos qualificacoes desejavel voce experiencia trabalhar desenvolvimento conhecimento sobre responsabilidades profissionais colaboracao habilidades estamos equipe de e do da em que um uma por na no".split(),
    "en": "the to with for your our is of in are and as this have role join team working experience required skills responsibilities qualifications looking knowledge must you development will candidates".split(),
    "es": "el la los las y con para del en experiencia requisitos buscamos puesto trabajar conocimientos dominio empresa equipo trabajo habilidades nuestro una responsabilidades que esta ofrecemos".split(),
    "fr": "les votre vous nous notre pour poste recherche travail une avec dans des du et connaissances competences equipe sur avez serez maitrise missions un".split(),
    "de": "der die das und den in sie mit fur unsere wir du sind eine ein erfahrung kenntnisse aufgaben bieten bewerbung stellenbeschreibung sowie zu".split(),
}
TOKENS = {k: set(v) for k, v in WORDS.items()}


def detect(short):
    tokens = set(re.findall(r"[a-z]+", fold(short)))
    scores = sorted(((len(d & tokens), k) for k, d in TOKENS.items()), reverse=True)
    (best, code), (second, _) = scores[:2]
    return code if best >= 3 and best >= second + 2 else ""


def posting(job):
    return job.get("postingLang") or detect_posting(job.get("text", "")[:4000])


detect_posting = functools.lru_cache(512)(detect)


def document(body):
    rows = body[:6000].splitlines()
    if body_language(rows, "pt") == body_language(rows, "en"):
        return "pt" if body_language(rows, "en") else "en"
    return detect(body[:4000])


def filename(body, title="", code="", extension="pdf"):
    name = re.split(r"[\n|•·\t]| - | – | — ", body.strip())[0].strip()
    if (
        re.search(
            r"[\d@:/\\]|\b(?:resume|curriculo|summary|resumo|cv|skills|experience|experiencia)\b",
            fold(name),
        )
        or len(name) > 80
    ):
        name = ""
    if re.search(
        r"\b(developer|designer|analyst|desenvolvedor[a]?|analista|engenheir[ao]|engineer|full stack|junior|senior|gerente|professor[a]?)\b",
        fold(name),
    ):
        name = ""
    parts = name.split()
    if len(parts) > 2:
        name = parts[0] + " " + parts[-1]
    if name.isupper():
        name = name.title()
    kind = {
        "pt": "Curriculo",
        "en": "Resume",
        "es": "CV",
        "fr": "CV",
        "de": "Lebenslauf",
    }.get(code or document(body), "CV")
    title = re.sub(r"\s*\|[^|]*\|\s*LinkedIn\s*$", "", title, flags=re.I)
    role = clean_title(title) if title else ""
    role = re.sub(r"^[-–— ]+", "", role)
    if role.startswith("Base · "):
        role = ""

    def safe(s):
        return (
            re.sub(
                r"\s+",
                " ",
                re.sub(r'[\\/:*?"<>|\x00-\x1f\u202a-\u202e\u2066-\u2069]', " ", s),
            )
            .strip(" .-")[:55]
            .rstrip(" .")
        )

    return " - ".join(filter(None, map(safe, [name, role, kind]))) + "." + extension


def bases(service, db):
    mapping = service.get(db, "languageBases", {})
    base = service.get(db, "resume", "")
    if base and 0 not in mapping.values():
        code = document(base)
        if code:
            mapping.setdefault(code, 0)
    return mapping


def designate(service, db, code, num):
    if code not in TOKENS:
        raise ValueError("Invalid language")
    current = bases(service, db)
    if num is not None:
        from .optimizer import library

        if num not in library(service, db, {num}, compatible=True):
            raise ValueError(
                "Review names and contact details in the selected versions."
            )
        current = {k: v for k, v in current.items() if v != num}
        current[code] = num
    else:
        current.pop(code, None)
    service.put(db, "languageBases", current)
    return current


def approved(job, plan, source):
    """Limit the pilot to authorized documents. Never add a live version to a saved plan."""
    code = posting(job)
    choices = source.get("languages", {})
    if not code or not choices:
        return plan, source
    selected = choices.get(code)
    if selected is None:
        return plan, source
    row = next((r for r in source["pool"] if r["version"] == selected), None)
    if not row:
        return plan, source
    return (
        plan | dict(language=code if code in {"en", "pt"} else plan["language"]),
        source
        | dict(
            text=row["text"],
            pool=[dict(version=0, text=row["text"])],
            selected=selected,
        ),
    )
