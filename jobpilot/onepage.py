"""Single-column A4 resume. Measure the actual fonts before committing any PDF."""

import os
import re
from collections import defaultdict
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import RLock

from pypdf import PdfReader
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from .matching import ALIASES, fold, skills

HEADINGS = {
    "summary": "summary|professional summary|profile|about|about me|career summary|resumo|resumo profissional|perfil|perfil profissional|sobre mim|sobre",
    "target": "objective|career objective|target role|objetivo|objetivo profissional|cargo desejado",
    "experience": "experience|professional experience|work experience|relevant experience|employment|employment history|work history|experiência|experiências|experiência profissional|experiências profissionais|histórico profissional",
    "skills": "technical skills|skills|key skills|skills and tools|technologies|core competencies|tools|competências|competências técnicas|tecnologias|habilidades|habilidades técnicas|conhecimentos|ferramentas|destaques do currículo",
    "projects": "projects|selected projects|personal projects|portfolio|projetos|projetos pessoais|projetos em destaque|portfólio",
    "education": "education|academic background|qualifications|formação|formação acadêmica|educação|escolaridade",
    "languages": "languages|language skills|idiomas|línguas",
    "other": "certificates|certifications|awards|courses|certificações|certificados|cursos|cursos complementares|volunteering|voluntariado|publications|additional information|informações adicionais",
}
SECTIONS = {fold(t): k for k, names in HEADINGS.items() for t in names.split("|")}
BULLET = re.compile(r"^(?:[•●▪·◦‣]|[-*–]\s)\s*")
CONTACT = re.compile(
    r"@|https?://|linkedin|github|portfolio\.|\+?\d[\d ()-]{7,}|\.com\b", re.I
)
YEAR = re.compile(r"\b(?:19|20)\d\d\b")
WIDTH, HEIGHT = A4
MARGIN = 42
LOCK = RLock()
TOO_LONG = (
    "This version exceeds one page. Shorten the text or generate a tailored draft."
)
MISSING = "A character could not be verified in the PDF. Replace unsupported symbols or emoji."
ALIASES_BY_KEY = {g[0]: g for g in ALIASES}


def heading(s):
    return SECTIONS.get(fold(s).strip(" :|-"))


def lines_of(text):
    return [
        " ".join(BULLET.sub("- ", s.strip()).split())
        for s in text.splitlines()
        if s.strip()
    ]


@lru_cache(maxsize=1)
def fonts():
    folder = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    if (folder / "arial.ttf").is_file() and (folder / "arialbd.ttf").is_file():
        for name, file in [("JPText", "arial.ttf"), ("JPBold", "arialbd.ttf")]:
            pdfmetrics.registerFont(TTFont(name, str(folder / file)))
        return "JPText", "JPBold"
    return "Helvetica", "Helvetica-Bold"


def measure(lines, size, gap):
    """Return all baselines in reading order or None. Never clip or emit extra pages."""
    normal, bold = fonts()
    rows = []
    y = HEIGHT - MARGIN
    section = "header"
    for i, line in enumerate(lines):
        kind = heading(line) if i else None
        bullet = line.startswith("- ")
        indent = 10 if bullet else 0
        if not i:
            font, pt, color = bold, 23, "#143241"
        elif kind:
            section = kind
            y -= gap * 2.25
            font, pt, color = bold, 11.5, "#08685f"
        elif section == "target":
            font, pt, color = bold, 12, "#183c4d"
        elif (
            section in ("experience", "projects", "education")
            and not bullet
            and (YEAR.search(line) or "|" in line or heading(lines[i - 1]))
            and len(line) < 125
        ):
            y -= gap * 0.65
            font, pt, color = bold, size + 0.35, "#163646"
        else:
            font, pt, color = normal, size, "#253847"
        width = WIDTH - 2 * MARGIN - indent
        chunks = simpleSplit(line, font, pt, width)
        for n, chunk in enumerate(chunks):
            if pdfmetrics.stringWidth(chunk, font, pt) > width + 0.1:
                return None
            y -= pt
            if y < MARGIN:
                return None
            rows.append(
                (
                    MARGIN + (indent if n else 0),
                    y,
                    chunk,
                    font,
                    pt,
                    color,
                    kind and not n,
                )
            )
            y -= pt * 0.27 + gap * 0.24
        y -= gap * (0.8 if kind else 0.55)
    return rows


def layout(lines):
    for size, gap in [(11, 5.4), (10.5, 4.1), (10, 2.6)]:
        rows = measure(lines, size, gap)
        if rows:
            return rows
    raise ValueError(TOO_LONG)


def compact(s):
    return "".join(s.split())


def export_pdf(text):
    with LOCK:
        lines = lines_of(text)
        if not lines:
            raise ValueError("Add your resume first.")
        rows = layout(lines)
        output = BytesIO()
        page = Canvas(output, pagesize=A4, pageCompression=1)
        page.setTitle("Resume")
        page.setAuthor("")
        for x, y, line, font, size, color, rule in rows:
            if rule:
                page.setStrokeColor("#b2cecc")
                page.setLineWidth(0.6)
                page.line(MARGIN, y + size + 3, WIDTH - MARGIN, y + size + 3)
            page.setFillColor(color)
            page.setFont(font, size)
            page.drawString(x, y, line)
        page.showPage()
        page.save()
        raw = output.getvalue()
        doc = PdfReader(BytesIO(raw))
        if len(doc.pages) != 1 or compact(doc.pages[0].extract_text()) != compact(
            "".join(lines)
        ):
            raise ValueError(MISSING)
        return raw


def positive(resume, keys=()):
    """Prefer actual source spellings. Never import unsupported skills from postings."""
    result = {}
    keys = set(keys)
    for line in lines_of(resume):
        norm = fold(line)
        for clause in re.split(r"[;]|[.!?]\s|,?\s+(?:but|mas|porem)\s+", norm):
            # Portuguese "no projeto" is not an English negation.
            clause = re.sub(
                r"\bno (?=projeto|trabalho|brasil|sistema|desenvolvimento|setor|ambiente|aplicativo|jogo|time|atendimento|processo|banco|uso|mercado)",
                "em ",
                clause,
            )
            if re.search(
                r"\b(no|not|never|without|lack|lacking|sem|nao|nunca|currently learning|learning to|aprendendo|studying|estudando|quero aprender|seeking|looking for)\b",
                clause,
            ):
                continue
            if re.match(r"^(?:- )?(?:learning|studying) ", clause):
                continue
            for key in skills(clause, keys):
                for alias in ALIASES_BY_KEY.get(key, [key]):
                    m = re.search(
                        r"(?<!\w)" + re.escape(fold(alias)) + r"(?!\w)", clause
                    )
                    if m:
                        # Match either the local spelling or an alias already in the CV.
                        result.setdefault(
                            key,
                            key
                            if key
                            in {
                                "Playtesting",
                                "Prototyping",
                                "Game mechanics",
                                "Game design",
                                "Level design",
                            }
                            and not re.search(r"[ãéíâê]", alias)
                            else alias,
                        )
                        break
    return result


def tailor(resume, target, market, lang="en"):
    with LOCK:
        return _tailor(resume, target, market, lang)


def _tailor(resume, target, market, lang):
    lines = lines_of(resume)
    if len(lines) == 1 and len(lines[0]) > 90:
        raise ValueError(
            "Put your name on the first line and add line breaks before each section."
        )
    if not lines:
        raise ValueError("Add your resume first.")
    target = " ".join(target.split())[:180]
    if heading(target):
        target += " position" if lang != "pt" else " (vaga)"
    if not target:
        raise ValueError("Choose a role first.")
    pt = lang == "pt"
    weights = dict(market[:80])
    current = "header"
    sections = []
    header = []
    for i, line in enumerate(lines):
        kind = heading(line) if i else None
        if kind and i:
            current = kind
            sections.append((line, kind, []))
        elif current == "header" and (
            not i
            or (
                i < 5
                and (CONTACT.search(line) or len(line) < 56)
                and not BULLET.match(line)
                and (not YEAR.search(line) or CONTACT.search(line))
            )
        ):
            header.append(line)
        else:
            if current == "header":
                current = "experience"
                sections.append(("Experiência" if pt else "Experience", current, []))
            if current != "target":
                sections[-1][2].append(line)
    evidence = "\n".join(
        line for _, kind, body in sections if kind != "target" for line in body
    )
    confirmed = positive(evidence, weights)
    matches = [k for k in weights if k in confirmed]
    order = sorted(matches, key=lambda k: -weights[k])
    top = [confirmed[k] for k in order[:10]]
    intro = [*header, "Objetivo profissional" if pt else "Target role", target]
    if top:
        intro.extend(
            ["Habilidades técnicas" if pt else "Key skills", "  |  ".join(top)]
        )
    # Each group owns its role heading. A selected bullet always brings its context.
    groups = []
    for index, (name, kind, body) in enumerate(sections):
        if not body or kind == "target":
            continue
        if kind == "skills" and top:
            # The targeted list replaces a generic inventory. The editor shows what was left out.
            continue
        group = None
        # Keep wrapped bullet lines together when importing plain text from a PDF.
        joined = []
        for line in body:
            if len(line) > 580 and not line.startswith("- ") and kind == "summary":
                joined.extend(re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", line))
                continue
            if (
                joined
                and joined[-1].startswith("- ")
                and not line.startswith("- ")
                and not YEAR.search(line)
                and line[:1].islower()
                and not joined[-1].endswith((".", "!", "?"))
            ):
                joined[-1] += " " + line
            else:
                joined.append(line)
        for line in joined:
            isbullet = line.startswith("- ")
            if (
                group
                and not isbullet
                and not group["bullets"]
                and kind in ("experience", "projects", "education")
                and len(group["head"]) < 3
                and YEAR.search(line)
                and not any(YEAR.search(h) for h in group["head"])
            ):
                group["head"].append(line)
                continue
            if not group or not isbullet:
                group = dict(index=index, head=[], bullets=[], kind=kind)
                groups.append(group)
                if not isbullet:
                    group["head"].append(line)
            if isbullet:
                group["bullets"].append(line)

    def score(line):
        found = positive(line, weights)
        return sum(weights[k] for k in matches if k in found) + (
            0.3 if re.search(r"\d[%+]|\b\d+\s+\w+", line) else 0
        )

    candidates = []
    for idx, g in enumerate(groups):
        g["bullets"] = list(
            dict.fromkeys(sorted(g["bullets"], key=score, reverse=True))
        )
        priority = {
            "experience": 4,
            "projects": 3,
            "summary": 2,
            "languages": 2,
            "education": 3,
        }.get(g["kind"], 1)
        # Reserve space for a first entry in each section before filling by relevance.
        for n, line in enumerate(g["bullets"] or g["head"]):
            first = not n and (not idx or groups[idx - 1]["index"] != g["index"])
            rank = (
                int(first),
                score(line) + priority + (0.5 if not n else 0),
                -idx,
                -n,
            )
            candidates.append((rank, idx, n))

    def compose(chosen):
        output = intro.copy()
        last = None
        for idx in sorted(chosen):
            g = groups[idx]
            if g["index"] != last:
                output.append(sections[g["index"]][0])
                last = g["index"]
            output.extend(g["head"])
            if g["bullets"]:
                output.extend(g["bullets"][i] for i in sorted(chosen[idx]))
        return output

    chosen = defaultdict(list)
    if not measure(intro, 10, 2.6):
        raise ValueError(TOO_LONG)
    for _, idx, n in sorted(candidates, reverse=True)[:280]:
        chosen[idx].append(n)
        if not measure(compose(chosen), 10, 2.6):
            chosen[idx].pop()
            if not chosen[idx]:
                del chosen[idx]
    final = compose(chosen)
    if candidates and not chosen:
        raise ValueError(TOO_LONG)
    text = "\n".join(final)
    export_pdf(text)
    omitted = [s for s in lines if s not in final and not heading(s)]
    return dict(
        text=text,
        matched=top,
        omitted=omitted,
        gaps=[k for k in weights if k not in confirmed][:14],
        count=len(lines),
        pageCount=1,
    )


def audit(text):
    """Check the actual export and return factual prompts, never an ATS prediction."""
    if len(text) > 65000:
        raise ValueError(TOO_LONG)
    raw = lines_of(text)
    if not raw:
        raise ValueError("Add your resume first.")
    sections = {heading(line) for line in raw}
    issues = []
    if not re.search(r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}", text):
        issues.append("email")
    if not sections.intersection({"experience", "projects"}):
        issues.append("evidence")
    elif not YEAR.search(text):
        issues.append("dates")
    if len(raw[0]) > 70 or "@" in raw[0] or heading(raw[0]):
        issues.append("name")
    if any(len(line) > 330 for line in raw):
        issues.append("long")
    bullets = [line for line in raw if line.startswith("- ")]
    if bullets and not any(
        re.search(r"\b\d+(?:[.,]\d+)?(?:\s?%|\s+[a-zA-Z]{3,})", line)
        for line in bullets
    ):
        issues.append("impact")
    if len(set(fold(line) for line in bullets)) < len(bullets):
        issues.append("repeated")
    result = {
        "issues": issues,
        "words": len(text.split()),
        "bullets": len(bullets),
        "error": "",
        "extracted": "",
    }
    try:
        output = export_pdf(text)
        result["extracted"] = PdfReader(BytesIO(output)).pages[0].extract_text()
    except ValueError as exc:
        result["error"] = str(exc)
    return result
