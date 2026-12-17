"""Conservative handling of real-world titles, headings and lines from PDF text."""

import re
from datetime import date
from .matching import fold

FOCUS_PREFIX = ("Role focus · ", "Foco da vaga · ")


def is_focus(row):
    return row.lstrip().startswith(FOCUS_PREFIX)


def without_focus(text):
    return "\n".join(r for r in text.splitlines() if not is_focus(r))


STYLE = {
    "font": "sans",
    "accent": "navy",
    "order": "auto",
    "title": True,
    "layout": "editorial",
}


def preferences(raw):
    raw = raw or {}
    choices = {
        "font": ("sans", "serif", "humanist"),
        "accent": ("navy", "ink", "teal", "berry"),
        "layout": ("editorial", "classic", "minimal"),
        "order": ("auto", "experience", "education"),
    }
    return {
        k: raw.get(k) if raw.get(k) in values else STYLE[k]
        for k, values in choices.items()
    } | {"title": raw.get("title") is not False}


def clean_title(title):
    s = " ".join(title.split())
    # Never break C#, C++, .NET or hyphenated roles.
    s = re.sub(r"^(?:\s*\[[^]]{1,70}\]\s*)+", "", s)
    s = re.sub(
        r"^(?:(?:job|req|ref|id|vaga)\s*[-:#]?\s*|#)\d{3,}\s*[-:/|–—]?\s*",
        "",
        s,
        flags=re.I,
    )
    sites = r"brazil|brasil|br|latam|remote|remot[oa]|on[- ]?site|presencial|h[ií]brid[oa]|hybrid|home office|clt|pj|usa|united states|canada|portugal|uk|united kingdom|s[aã]o paulo|rio de janeiro|curitiba|sp|rj|pr|worldwide|emea|global|full[- ]time|part[- ]time|fully remote|100% remot[oea]"
    s = re.sub(
        r"\s*[\[(](?:(?:job|req|ref|id|vaga)\s*[-:#]?\s*\d+|(?:"
        + sites
        + r")(?:[\s,/|-]+(?:"
        + sites
        + r"))*)[\])]",
        " ",
        s,
        flags=re.I,
    )
    s = re.sub(
        r"(?:\s*[,|/·]\s*|\s+[-–—]\s+)(?:" + sites + r")(?:$|[\s,/|·–—-].*)",
        "",
        s,
        flags=re.I,
    )
    s = re.sub(r"\s+(?:job|req|ref|id|vaga)\s*[-:#]?\s*\d{3,}\s*$", "", s, flags=re.I)
    s = re.sub(r"\bdev\s*ops\b", "DevOps", s, flags=re.I)
    s = " ".join(s.strip(" ,|/·–—-").split())
    return s if len(s) <= 88 and not re.search(r"https?://|@|\b\d{5,}\b", s) else ""


def recent(study):
    year = date.today().year
    years = [int(v) for row in study for v in re.findall(r"\b(?:19|20)\d{2}\b", row)]
    return any(year - 1 <= y <= year + 1 for y in years) or any(
        re.search(r"\b(expected|cursando|previst[oa]|in progress)\b", fold(x))
        for x in study
    )


HEAD = {
    "summary": ("Summary", "Resumo profissional"),
    "experience": ("Experience", "Experiência profissional"),
    "projects": ("Selected projects", "Projetos selecionados"),
    "education": ("Education", "Formação"),
    "skills": ("Skills", "Competências técnicas"),
    "languages": ("Languages", "Idiomas"),
}


def section_name(key, pt):
    return HEAD[key][int(pt)]


def body_language(lines, default):
    pt = en = 0
    for line in lines:
        key = fold(line).strip(" :|-")
        if re.fullmatch(
            r"experiencias?( profissionais| profissional)?|formacao( academica)?|idiomas|projetos.*|habilidades.*|competencias.*|resumo( profissional)?|perfil profissional",
            key,
        ):
            pt += 1
        elif re.fullmatch(
            r"(professional |work |relevant )?experience|education|languages|.*projects|.*skills|.*summary|employment history",
            key,
        ):
            en += 1
    return pt > en if pt != en else default == "pt"


def join_rows(kind, body, year):
    """Reflow PDF wraps without mixing adjacent positions and dates."""
    output = []
    for row in body:
        if not output or row.startswith("- "):
            output.append(row)
            continue
        prev = output[-1]
        standalone = bool(
            year.search(row) and (len(row) <= 68 or year.match(row))
        ) or bool(len(row) < 84 and re.search(r"\s[|·]\s", row))
        wrapped = (
            row[:1].islower()
            or row[0] in ",;)"
            or len(prev) >= 72
            or row.endswith(".")
            and len(row) < 18
        )
        if (
            not standalone
            and not prev.endswith((".", "!", "?", ":"))
            and not (
                len(prev) < 72 and (year.search(prev) or re.search(r"\s[|·]\s", prev))
            )
            and not (
                kind == "skills" and len(prev) < 60 and not prev.endswith((",", "|"))
            )
            and (wrapped or kind == "summary" and len(prev) > 45)
        ):
            if prev.endswith("-") and row[:1].islower():
                output[-1] = prev[:-1] + row
            else:
                output[-1] = prev + ("" if row[0] in ",;)" else " ") + row
        else:
            output.append(row)
    return output


def parse(lines, default, opts, heading, contact, year):
    pt = body_language(lines, default)
    header = [lines[0]]
    parts = {}
    labels = {}
    kind = None
    known = any(heading(line) == "experience" for line in lines)
    for i, line in enumerate(lines[1:], 1):
        section = heading(line)
        if section:
            kind = section if section != "other" else "extra:" + fold(line)
            parts.setdefault(kind, [])
            labels.setdefault(kind, section_name(kind, pt) if kind in HEAD else line)
            continue
        if kind is None:
            if i <= 5 and (
                contact.search(line)
                and len(line) < 180
                and not line.startswith("- ")
                or i <= 2
                and len(line) < 54
                and not year.search(line)
                and not line.startswith("- ")
            ):
                header.append(line)
                continue
            if (
                i <= 5
                and len(line) < 72
                and re.search(r"\s[·|]\s", line)
                and not year.search(line)
                and not line.endswith(".")
            ):
                # A pre-existing headline belongs under the name, never under experience.
                header.insert(1, line)
                continue
            kind = (
                "summary"
                if known or (len(line) > 80 and not line.startswith("- "))
                else "experience"
            )
            parts.setdefault(kind, [])
            labels[kind] = section_name(kind, pt)
        if kind != "target":
            parts[kind].append(line)
    first = opts["order"] == "education" or (
        opts["order"] == "auto" and recent(parts.get("education", []))
    )
    order = (
        ["summary"]
        + (["education", "experience"] if first else ["experience", "education"])
        + ["projects", "skills", "languages"]
    )
    sections = []
    for key in dict.fromkeys(order + list(parts)):
        if not parts.get(key):
            continue
        body = join_rows(key, parts[key], year)
        sections.append((labels[key], key if key in HEAD else "other", body))
    return pt, header, sections
