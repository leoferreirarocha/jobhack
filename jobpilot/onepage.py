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
from .proof import ACTION, SPECIFIC
from . import requirements
from .focus import focus_sections, focus_examples
from .structure import clean_title, parse, preferences, section_name, is_focus

HEADINGS = {
    "summary": "summary|professional summary|professional profile|resumo de qualificações|síntese profissional|apresentação|profile|about|about me|career summary|resumo|resumo profissional|perfil|perfil profissional|sobre mim|sobre",
    "target": "objective|career objective|target role|objetivo|objetivo profissional|cargo desejado",
    "experience": "experience|professional experience|work experience|relevant experience|employment|employment history|work history|career history|work background|professional background|trajetória profissional|atuação profissional|experiência|experiências|experiência profissional|experiências profissionais|experiencia de trabalho|experiencia profissional relevante|experiencia relevante|historico de trabalho|histórico profissional",
    "skills": "technical skills|skills|key skills|skills and tools|technologies|core competencies|tools|competências|competências técnicas|tecnologias|habilidades|habilidades técnicas|conhecimentos|ferramentas|habilidades e competências|conhecimentos técnicos|principais competências|core skills|expertise|technical expertise|areas of expertise|destaques do currículo",
    "projects": "projects|selected projects|personal projects|portfolio|projetos|projetos pessoais|projetos em destaque|projetos selecionados|projetos profissionais|projetos relevantes|relevant projects|portfólio",
    "education": "education|academic background|education and training|academic qualifications|academic history|formação superior|formação e cursos|qualifications|formação|formação acadêmica|educação|escolaridade",
    "languages": "languages|language skills|idiomas|línguas|foreign languages|línguas estrangeiras",
    "other": "certificates|certifications|awards|courses|certificações|certificados|cursos|licenças e certificados|licenças e certificações|licenses & certifications|licenses and certifications|professional development|cursos complementares|volunteering|voluntariado|publications|additional information|informações adicionais",
}
SECTIONS = {fold(t): k for k, names in HEADINGS.items() for t in names.split("|")}
BULLET = re.compile(r"^(?:[•●▪·◦‣]|[-*–]\s)\s*")
CONTACT = re.compile(
    r"@|https?://|linkedin\.com|github\.com|portfolio\.|(?:\+?\d[\d ()-]{7,}\d)|\.com\b",
    re.I,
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


@lru_cache(maxsize=3)
def fonts(family="sans"):
    folder = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    files = {
        "sans": ("arial.ttf", "arialbd.ttf"),
        "serif": ("georgia.ttf", "georgiab.ttf"),
        "humanist": ("segoeui.ttf", "segoeuib.ttf"),
    }[family]
    if all((folder / x).is_file() for x in files):
        names = ("Body" + family, "Bold" + family)
        for name, file in zip(names, files):
            pdfmetrics.registerFont(TTFont(name, str(folder / file)))
        return names
    if family == "serif":
        return "Times-Roman", "Times-Bold"
    return "Helvetica", "Helvetica-Bold"


def measure(lines, size, gap, style=None, *, flow=False):
    """Measure a single sheet, or collect unbroken paragraphs for pagination."""
    style = preferences(style)
    normal, bold = fonts(style["font"])
    accent = {
        "navy": "#174475",
        "ink": "#212121",
        "teal": "#006859",
        "berry": "#85205a",
    }[style["accent"]]
    rows = []
    y = HEIGHT - MARGIN
    section = "header"
    for i, line in enumerate(lines):
        kind = heading(line) if i else None
        bullet = line.startswith("- ")
        indent = 10 if bullet else 0
        if not i:
            font, pt, color = bold, 22, "#161d2a"
        elif kind:
            section = kind
            y -= gap * 2.25
            font, pt, color = bold, 11.3, accent
        elif (
            section == "header"
            and i == 1
            and len(line) < 90
            and not CONTACT.search(line)
        ):
            font, pt, color = bold, 11.4, accent
        elif section == "header" and CONTACT.search(line):
            font, pt, color = normal, 9.8, "#384156"
        elif section == "target":
            font, pt, color = bold, 11, accent
        elif (
            section in ("experience", "projects", "education")
            and not bullet
            and (
                YEAR.search(line)
                or "|" in line
                or " · " in line
                or heading(lines[i - 1])
            )
            and len(line) < 94
        ):
            y -= gap * 0.65
            font, pt, color = bold, size + 0.25, "#1B2532"
        else:
            font, pt, color = normal, size, "#252935"
        width = WIDTH - 2 * MARGIN - indent
        chunks = simpleSplit(line, font, pt, width)
        if flow:
            chunks = [
                part for chunk in chunks for part in wrap_word(chunk, font, pt, width)
            ]
            block = []
        # Keep the last two or three words together on a short final line.
        if len(chunks) > 1 and len(chunks[-1]) < 15:
            words = chunks[-2].split()
            while len(words) > 3 and len(chunks[-1]) < 18:
                candidate = words[-1] + " " + chunks[-1]
                if pdfmetrics.stringWidth(candidate, font, pt) > width:
                    break
                chunks[-1] = candidate
                words.pop()
                chunks[-2] = " ".join(words)
        for n, chunk in enumerate(chunks):
            if pdfmetrics.stringWidth(chunk, font, pt) > width + 0.1:
                return None
            y -= pt
            if y < MARGIN and not flow:
                return None
            (block if flow else rows).append(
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
        if flow:
            rows.append((block, bool(kind or font == bold)))
        y -= gap * (0.8 if kind else 0.55)
    return rows


def wrap_word(chunk, font, size, width):
    """Split only an overwide token, e.g. an unbroken URL. Preserve every glyph."""
    if pdfmetrics.stringWidth(chunk, font, size) <= width + 0.1:
        yield chunk
        return
    begin = 0
    used = 0
    for i, char in enumerate(chunk):
        advance = pdfmetrics.stringWidth(char, font, size)
        if used + advance > width:
            yield chunk[begin:i]
            begin, used = i, 0
        used += advance
    if begin < len(chunk):
        yield chunk[begin:]


def paginate(lines, style):
    """Rebase measured rows at page breaks without losing section/font context."""
    blocks = measure(lines, 11, 5.4, style, flow=True)
    pages = [[]]
    offset = 0
    for i, (block, keep) in enumerate(blocks):
        # A heading stays with the role and its first lines. Short bullets move intact.
        end = block[-1] if len(block) <= 5 else block[1]
        if keep:
            for more, linked in blocks[i + 1 : i + 3]:
                end = more[-1] if len(more) <= 5 else more[1]
                if not linked:
                    break
        if pages[-1] and end[1] + offset < MARGIN:
            pages.append([])
        for j, (x, y, chunk, face, pt, color, rule) in enumerate(block):
            # Keep at least two lines together at the bottom of a long paragraph.
            orphan = j == len(block) - 2 and j >= 2 and block[-1][1] + offset < MARGIN
            if pages[-1] and (y + offset < MARGIN or orphan):
                pages.append([])
            if not pages[-1]:
                offset = HEIGHT - MARGIN - pt - y
            pages[-1].append((x, y + offset, chunk, face, pt, color, rule))
    return pages


def layout(lines, style=None):
    for size, gap in [(11.5, 7.3), (11, 5.4), (10.5, 4.1), (10, 2.6)]:
        rows = measure(lines, size, gap, style)
        if rows:
            return rows
    raise ValueError(TOO_LONG)


def compact(s):
    return "".join(s.split())


def export_pdf(text, style=None, *, single_page=False):
    return document(text, style, single_page=single_page)[0]


def document(text, style=None, *, single_page=False):
    """Return verified bytes and page count. Only compact rewrite trials require one page."""
    with LOCK:
        lines = lines_of(text)
        if not lines:
            raise ValueError("Add your resume first.")
        try:
            sheets = [layout(lines, style)]
        except ValueError as exc:
            if single_page or str(exc) != TOO_LONG:
                raise
            sheets = paginate(lines, style)
        output = BytesIO()
        page = Canvas(output, pagesize=A4, pageCompression=1, invariant=1)
        page.setTitle("Resume")
        page.setAuthor("")
        design = preferences(style)
        for rows in sheets:
            if design["layout"] == "editorial":
                page.setFillColor(
                    {
                        "navy": "#174475",
                        "ink": "#212121",
                        "teal": "#006859",
                        "berry": "#85205a",
                    }[design["accent"]]
                )
                page.rect(MARGIN, HEIGHT - 27, 48, 3, fill=1, stroke=0)
            for x, y, line, font, size, color, rule in rows:
                if rule and design["layout"] != "minimal":
                    page.setStrokeColor("#c1c6ce")
                    page.setLineWidth(0.6)
                    if design["layout"] == "editorial":
                        edge = x + pdfmetrics.stringWidth(line, font, size) + 12
                        if edge < WIDTH - MARGIN:
                            page.line(
                                edge, y + size * 0.36, WIDTH - MARGIN, y + size * 0.36
                            )
                    else:
                        page.line(MARGIN, y + size + 3, WIDTH - MARGIN, y + size + 3)
                page.setFillColor(color)
                page.setFont(font, size)
                page.drawString(x, y, line)
            page.showPage()
        page.save()
        raw = output.getvalue()
        doc = PdfReader(BytesIO(raw))
        extracted = "".join(p.extract_text() for p in doc.pages)
        if len(doc.pages) != len(sheets) or compact(extracted) != compact(
            "".join(lines)
        ):
            raise ValueError(MISSING)
        return raw, len(sheets)


def positive(resume, keys=(), *, contextual=False):
    """Prefer actual source spellings. Never import unsupported skills from postings."""
    result = {}
    keys = set(keys)
    for line in lines_of(resume):
        if is_focus(line):
            continue
        norm = fold(line)
        for clause in re.split(r"[;]|[.!?]\s|,?\s+(?:but|mas|porem)\s+", norm):
            # Portuguese "no projeto" is not an English negation.
            clause = re.sub(
                r"\bno (?=prontuario|controle|planejamento|hospital|laboratorio|ensino|projeto|trabalho|brasil|sistema|desenvolvimento|setor|ambiente|aplicativo|jogo|time|atendimento|processo|banco|uso|mercado)",
                "em ",
                clause,
            )
            if contextual:
                clause = re.split(r"\s+(?:without|sem)\s+", clause, maxsplit=1)[0]
            if re.search(
                r"\b(no|not|never|without|lack|lacking|sem|nao|nunca|currently learning|learning to|aprendendo|studying|estudando|quero aprender|seeking|looking for)\b",
                clause,
            ):
                continue
            if re.match(r"^(?:- )?(?:learning|studying) ", clause):
                continue
            if contextual:
                for key in sorted(requirements.activity_terms(clause)):
                    result.setdefault(key, key)
            vocabulary = requirements.ALIASES_BY_KEY if contextual else ALIASES_BY_KEY
            for key in sorted(
                requirements.recognized(clause, keys)
                if contextual
                else skills(clause, keys)
            ):
                for alias in vocabulary.get(key, [key]):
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


def tailor(
    resume, target, market, lang="en", style=None, *, focused=False, context=None
):
    with LOCK:
        return _tailor(
            resume, target, market, lang, preferences(style), focused, context
        )


def _tailor(resume, target, market, lang, style, focused, context=None):
    lines = lines_of(resume)
    if len(lines) == 1 and len(lines[0]) > 90:
        raise ValueError(
            "Put your name on the first line and add line breaks before each section."
        )
    if not lines:
        raise ValueError("Add your resume first.")
    if not target.strip():
        raise ValueError("Choose a role first.")
    title = clean_title(target)
    if heading(title):
        title = ""
    weights = dict(market[:80])
    pt, header, sections = parse(lines, lang, style, heading, CONTACT, YEAR)
    evidence = "\n".join(
        line for _, kind, body in sections if kind != "target" for line in body
    )
    if context is not None:
        from .rewrite import revise

        sections = revise(sections, pt, weights, context, focused)
        evidence = "\n".join(
            line for _, kind, body in sections if kind != "target" for line in body
        )
    confirmed = positive(evidence, weights, contextual=context is not None)
    matches = [k for k in weights if k in confirmed]
    order = sorted(matches, key=lambda k: -weights[k])
    top = [confirmed[k] for k in order[:10]]
    intro = header.copy()
    if title and style["title"]:

        def headline(row):
            if CONTACT.search(row) or YEAR.search(row) or len(row) > 82:
                return False
            return (
                fold(row) == fold(title)
                or re.search(r"\s[·|]\s", row)
                and not re.search(r"\b(?:brasil|brazil|remote|remoto|[A-Z]{2})$", row)
                or re.search(
                    r"\b(developer|designer|engineer|analyst|manager|programmer|"
                    r"desenvolvedora?|engenheir[oa]|analista|programadora?|gerente|"
                    r"specialist|especialista|diretora?|coordenadora?|professora?|docente|teacher|artist|artista|advogad[oa]|lawyer|enfermeir[oa]|nurse|recepcionista|vendedora?|consultora?|pesquisadora?|cientista|assistente|auxiliar)\b",
                    fold(row),
                )
            )

        intro = [intro[0], title] + [row for row in intro[1:] if not headline(row)]
    if top and context is None:
        # Preserve proven tools even for a sparse posting. Only true matches go
        # to the match report and languages have their own section when present.
        inventory = "\n".join(
            line for _, kind, body in sections if kind == "skills" for line in body
        )
        extra = positive(inventory, ALIASES_BY_KEY)
        language_keys = positive(
            "\n".join(
                line
                for _, kind, body in sections
                if kind == "languages"
                for line in body
            ),
            ("Inglês", "Francês", "Espanhol", "Alemão"),
        )
        pool = {**extra, **confirmed}
        ranked = order + sorted(
            extra, key=lambda k: (fold(inventory).find(fold(extra[k])), k)
        )
        # Preserve level qualifiers such as basic SQL as well as niche tools.
        labels = []
        phrases = [p.strip(" -") for p in re.split(r"[,|;•\n]", inventory)]
        fragments = {p: set(positive(p, weights)) for p in phrases if 1 < len(p) <= 42}
        for k in dict.fromkeys(ranked):
            if k in language_keys or (focused and len(order) >= 4 and k not in weights):
                continue
            original = next(
                (p for p, keys in fragments.items() if keys == {k}), pool[k]
            )
            if fold(original) not in {fold(v) for v in labels}:
                labels.append(original)
            if len(labels) == 14:
                break
        for phrase in () if focused and len(order) >= 4 else fragments:
            if len(labels) >= 14:
                break
            if (
                len(phrase) <= 30
                and len(phrase.split()) <= 4
                and not skills(fold(phrase))
                and positive(phrase, [phrase])
                and fold(phrase) not in {fold(v) for v in labels}
            ):
                labels.append(phrase)
        if labels:
            labels[0] = labels[0][0].upper() + labels[0][1:]
            sections = [section for section in sections if section[1] != "skills"]
        pos = next(
            (
                i
                for i, (_, kind, _) in enumerate(sections)
                if kind in ("other", "languages")
            ),
            len(sections),
        )
        if labels:
            sections.insert(
                pos, (section_name("skills", pt), "skills", [" | ".join(labels)])
            )
    if focused and matches and context is None:
        sections = focus_sections(sections, weights, positive)
    # Each group owns its role heading. A selected bullet always brings its context.
    groups = []
    for index, (name, kind, body) in enumerate(sections):
        if not body or kind == "target":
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
            if (
                group
                and not isbullet
                and kind in ("experience", "projects")
                and group["head"]
                and len(line) > 55
                and not (len(line) < 85 and re.search(r"\s[|·]\s", line))
                and not YEAR.match(line)
            ):
                # Keep prose achievements linked to their employer or project.
                line = "- " + line
                isbullet = True
            if not group or not isbullet:
                group = dict(index=index, head=[], bullets=[], kind=kind)
                groups.append(group)
                if not isbullet:
                    group["head"].append(line)
            if isbullet:
                group["bullets"].append(line)

    @lru_cache(maxsize=1024)
    def terms_on_line(line):
        return frozenset(
            positive(line, weights, contextual=context is not None)
        ).intersection(weights)

    @lru_cache(maxsize=512)
    def score(line):
        found = terms_on_line(line)
        relevance = sum(weights[k] ** 0.75 for k in matches if k in found)
        return (
            relevance
            + 0.42 * bool(SPECIFIC.search(line))
            + 0.22 * bool(ACTION.search(fold(line)))
        )

    for g in groups:
        g["bullets"] = list(
            dict.fromkeys(sorted(g["bullets"], key=score, reverse=True))
        )
    if matches:
        focus_examples(groups, terms_on_line, weights, focused)
    if context is not None and focused:
        # Highlight the best project as a whole when it carries more of the brief.
        def strength(g):
            return sum(
                weights[k] for k in terms_on_line(" ".join(g["head"] + g["bullets"]))
            )

        project = [g for g in groups if g["kind"] == "projects"]
        experience = [g for g in groups if g["kind"] == "experience"]
        if (
            project
            and experience
            and max(map(strength, project)) > max(map(strength, experience))
        ):
            groups = [g for g in groups if g["kind"] != "projects"]
            first = next(i for i, g in enumerate(groups) if g["kind"] == "experience")
            groups[first:first] = project
        elif (
            project
            and experience
            and style["order"] == "auto"
            and max(map(strength, project))
        ):
            # Keep relevant project evidence together with work history, ahead
            # of older education. Preserve any education-first preference.
            groups = [g for g in groups if g["kind"] != "projects"]
            last = max(i for i, g in enumerate(groups) if g["kind"] == "experience")
            groups[last + 1 : last + 1] = project
    candidates = []
    for idx, g in enumerate(groups):
        priority = {
            "experience": 4,
            "projects": 3,
            "summary": 2,
            "languages": 2,
            "education": 3,
        }.get(g["kind"], 1)
        # Reserve space for a first entry in each section before filling by relevance.
        for n, line in enumerate(g["bullets"] or g["head"]):
            head_score = score(" ".join(g["head"])) if g["bullets"] and n == 0 else 0
            first = not n and (not idx or groups[idx - 1]["index"] != g["index"])
            rank = (
                2
                if first and g["kind"] in ("education", "experience", "skills")
                else int(first),
                score(line) + head_score + priority + (1.5 if not n else 0),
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
    if not measure(intro, 10, 2.6, style):
        raise ValueError(TOO_LONG)
    # Cover more distinct requirements before repeating similar examples.
    # This affects selection only. Role dates and project ownership stay in source order.
    covered = set()
    pending = sorted(candidates, reverse=True)[:280]

    def value(candidate):
        (tier, points, role, bullet), index, slot = candidate
        group = groups[index]
        if group["kind"] in ("experience", "projects") and group["bullets"]:
            fresh = terms_on_line(group["bullets"][slot]) - covered
            points += sum(weights[key] ** 0.75 for key in sorted(fresh))
        return tier, points, role, bullet

    while pending:
        winner = max(pending, key=value)
        pending.remove(winner)
        _, idx, n = winner
        chosen[idx].append(n)
        if not measure(compose(chosen), 10, 2.6, style):
            chosen[idx].pop()
            if not chosen[idx]:
                del chosen[idx]
        elif (
            groups[idx]["kind"] in ("experience", "projects") and groups[idx]["bullets"]
        ):
            covered.update(terms_on_line(groups[idx]["bullets"][n]))
    final = compose(chosen)
    if candidates and not chosen:
        raise ValueError(TOO_LONG)
    text = "\n".join(final)
    export_pdf(text, style)
    omitted = [s for s in lines if compact(s) not in compact(text) and not heading(s)]
    return dict(
        text=text,
        matched=top,
        omitted=omitted,
        gaps=[k for k in weights if k not in confirmed][:14],
        count=len(lines),
        pageCount=1,
    )


def audit(text, style=None):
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
        output, result["pages"] = document(text, style)
        result["extracted"] = "\n".join(
            p.extract_text() for p in PdfReader(BytesIO(output)).pages
        )
    except ValueError as exc:
        result["error"] = str(exc)
    return result
