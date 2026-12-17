"""Bilingual role vocabulary and explicit alternatives, separate from factual evidence."""

import re
from .matching import ALIASES, fold, skills
from .structure import clean_title
from . import occupations

# Only direct synonyms live here. Related tools are never silently substituted.
ALIASES_PLUS = {
    "Tool development": (
        "tool development",
        "desenvolvimento de ferramentas",
        "built tools",
        "developed tools",
        "criação de ferramentas",
    ),
    "Tech Art": (
        "technical art",
        "technical artist",
        "tech artist",
        "arte técnica",
        "artista técnico",
        "artista técnica",
        "tech art",
    ),
    "Game development": (
        "desenvolvedor de jogos",
        "desenvolvedora de jogos",
        "programação de jogos",
        "game developer",
        "game programmer",
        "game programming",
        "games development",
    ),
    "Software development": (
        "software developer",
        "software engineer",
        "engenharia de software",
        "desenvolvedor de software",
        "desenvolvedora de software",
    ),
    "IA": ("artificial intelligence", "inteligência artificial"),
    "Unit testing": (
        "unit test",
        "unit-testing",
        "teste unitário",
        "testes de unidade",
        "teste de unidade",
    ),
    "UI": (
        "user interface",
        "user interfaces",
        "interface do usuário",
        "interfaces de usuário",
        "interface de usuário",
        "interface gráfica",
        "interfaces gráficas",
        "interfaces de jogo",
    ),
    "OOP": (
        "programação orientada a objetos",
        "object-oriented programming",
        "object oriented programming",
    ),
    "3D modeling": ("modelagem 3D", "3D modelling", "3D modeling"),
    "3D models": ("modelos 3D", "3D models"),
    "Shaders": ("shader", "shaders"),
    "VFX": ("visual effects", "efeitos visuais", "VFX"),
    "Pipelines": ("pipeline",),
    "Data analysis": ("data analyst", "analista de dados"),
    "Lesson planning": (
        "planejamento de aulas",
        "planejei aulas",
        "planned lessons",
        "planos de aula",
        "lesson plans",
        "planejamento de aula",
    ),
    "Ensino": ("professor", "professora", "docente", "teacher", "teaching"),
    "Pesquisa jurídica": ("pesquisa de jurisprudência", "legal research"),
    "Atendimento ao cliente": ("atendimento a clientes", "client services"),
    "Alemão": ("German",),
}
for key, phrases in occupations.ALIASES.items():
    ALIASES_PLUS[key] = (*ALIASES_PLUS.get(key, ()), *phrases)
ALIASES_BY_KEY = {g[0]: tuple(g) for g in ALIASES}
for key, variants in ALIASES_PLUS.items():
    ALIASES_BY_KEY[key] = (*ALIASES_BY_KEY.get(key, (key,)), *variants)
LOOKUP = {fold(a): k for k, row in ALIASES_PLUS.items() for a in (k, *row)}
ALIASES_BY_KEY["UI"] += ("interfaces", "interface")
MORE = re.compile(
    r"(?<!\w)(?:"
    + "|".join(re.escape(t) for t in sorted(LOOKUP, key=len, reverse=True))
    + r")(?!\w)"
)
# Each entry has to be independently supported. Never add a named competitor.
FAMILIES = (
    (
        ("Ensino", "Training", "Workshop facilitation"),
        "instruction",
        "ensino e aprendizagem",
    ),
    (
        ("Suporte técnico", "Atendimento ao cliente", "Customer success"),
        "service roles",
        "atendimento",
    ),
    (("Revit", "AutoCAD", "BIM"), "design workflows", "fluxos de projeto"),
    (
        ("Time series", "Statistical modeling"),
        "quantitative methods",
        "métodos quantitativos",
    ),
    (("Google Sheets", "Excel"), "spreadsheets", "planilhas"),
    (("AutoCAD", "SolidWorks"), "CAD tools", "ferramentas CAD"),
    (("HubSpot", "Salesforce"), "CRM platforms", "plataformas de CRM"),
    (("Unity", "Godot", "Unreal Engine"), "game engines", "motores de jogos"),
    (("Maya", "Blender"), "3D tools", "ferramentas 3D"),
    (
        ("SQL Server", "PostgreSQL", "MySQL", "SQLite"),
        "relational databases",
        "bancos de dados relacionais",
    ),
    (("AWS", "Azure", "GCP"), "cloud platforms", "plataformas de nuvem"),
    (("Playwright", "Selenium", "Cypress"), "browser testing", "testes de navegador"),
    (("Power BI", "Tableau", "Looker"), "data visualization", "visualização de dados"),
    (("React", "Angular", "Vue"), "front-end development", "desenvolvimento front-end"),
)
# Presentation order only. This never contributes evidence or weights.
FOCUS = {
    "Tech Art": (
        "Tech Art",
        "Unity",
        "Unreal Engine",
        "Godot",
        "Blender",
        "Maya",
        "C#",
        "Game development",
        "UI",
        "Tool development",
        "VFX",
        "Shaders",
        "Python",
        "IA",
    ),
    "Data analysis": ("Data analysis", "SQL", "Python", "Excel", "Power BI", "Tableau"),
    "Ensino": (
        "Ensino",
        "Didática",
        "Lesson planning",
        "Gestão de sala",
        "Avaliação formativa",
    ),
    "Software development": (
        "Software development",
        "Backend",
        "Frontend",
        "Java",
        "C#",
        "Python",
        "Unit testing",
        "SQL",
    ),
}
SEP = " / "


def recognized(norm, extra=(), *, posting=False):
    result = skills(norm, extra) | activity_terms(norm)
    result.update(LOOKUP[m[0]] for m in MORE.finditer(norm))
    # Resolve nested phrases without scoring a second, unrelated profession.
    if "indicadores de desempenho" in norm:
        result.add("KPIs")
    if "Data cleaning" in result and "cleaning" not in norm.replace(
        "data cleaning", ""
    ).replace("cleaning data", ""):
        result.discard("Limpeza")
    if re.search(
        r"\b(?:desenvolvi|implementei|criei|desenhei|desenvolvimento de) interfaces?\b",
        norm,
    ) and re.search(
        r"\b(?:unity|jogo|jogos|figma|telas|usuario|menu|web|aplicativo|mobile)\b", norm
    ):
        result.add("UI")

    return result


# Recognize productive actions across sentence structures, not a free-standing
# noun such as "tools". The same rules apply to postings and candidate text.
ACTIVITIES = {
    "Data visualization": re.compile(
        r"\b(?:visuali[sz]ed (?:the )?data|visualizei dados)\b"
    ),
    "Ensino": re.compile(
        r"\b(?:ministrei aulas|lecionei|ensinei|taught (?:classes|courses|students))\b"
    ),
    "Lesson planning": re.compile(
        r"\b(?:planejei|planejar|planejamento de) (?:\d+ )?aulas\b"
    ),
    "Tool development": re.compile(
        r"\b(?:(?:criei|desenvolvi|desenvolver|criar|implementei|implementar)\s+(?:(?:uma|um|novas?|de|e)\s+){0,3}ferramentas?|(?:develop|developing|developed|build|building|built|implement|implemented|created|create)\s+(?:(?:a|new|internal|art|production|custom|and|pipelines?|software)\s+){0,4}tools?)\b"
    ),
    "Data analysis": re.compile(
        r"\b(?:analy[sz](?:ed|ing|e) (?:the )?(?:sales |business |financial )?data|analisei (?:os )?dados)\b"
    ),
    "Atendimento ao cliente": re.compile(
        r"\b(?:atendi (?:os )?clientes|assisted customers|supported customers)\b"
    ),
}


def activity_terms(text):
    return {k for k, rule in ACTIVITIES.items() if rule.search(text)}


def expand(market):
    weights = {}
    for label, weight in market:
        for key in label.split(SEP):
            weights[key] = max(weights.get(key, 0), weight)
    return list(weights.items())


def best(vector, label):
    return max(label.split(SEP), key=lambda k: vector[k][0] if k in vector else 0)


def alternatives(line, keys):
    """Only merge choices expressed together in a listing, never independent skills."""
    if not re.search(r"\b(?:or|ou)\b", line):
        return []
    spans = []
    for k in keys:
        for a in ALIASES_BY_KEY.get(k, (k,)):
            m = re.search(r"(?<!\w)" + re.escape(fold(a)) + r"(?!\w)", line)
            if m:
                spans.append((m.start(), m.end(), k))
                break
    ordered = sorted(spans)
    out = []
    for (_, end, a), (start, finish, b) in zip(ordered, ordered[1:]):
        if re.fullmatch(r"\s*,?\s*(or|ou)\s+", line[end:start]) or (
            line[end:start].strip() == ","
            and re.match(
                r",?\s+(or|ou)\s+(similar|another|outr[ao]|equivalent|equivalente)",
                line[finish:],
            )
        ):
            out.append((a, b))
    return out


def priorities(job, extra, required, optional, other):
    title = recognized(fold(clean_title(job["title"])), extra, posting=True)
    scores = {k: 5 for k in title}
    choices = set()
    independent = set(title)
    mode = 2
    ignored = set()
    skip = False
    for text in re.split(r"\n|(?<=[.;])\s+(?=[A-ZÀ-Ý])", job["text"]):
        line = fold(text).strip(" ·-*")
        if not line:
            continue
        if re.match(
            r"^(?:our benefits|benefits|perks|beneficios|about us|sobre nos|quem somos|what we offer|o que oferecemos)\b",
            line,
        ):
            skip = True
        if re.match(
            r"^(?:responsibilities|responsabilidades|atividades|atribuicoes|what you.ll do|your responsibilities|your role|principais atividades|o que voce vai fazer)\b",
            line,
        ):
            skip = False
            mode = 3
        elif other.search(line) or re.match(
            r"^(?:what you.ll do|what youll do|more about you|sobre voce|your responsibilities|o que voce vai fazer)",
            line,
        ):
            mode = 2
        need = re.match(
            r"^(?:what you.?ll need|what we.re looking for|what were looking for|minimum qualifications|you have|qualifications|o que voce precisa|requisitos minimos|voce precisa|perfil desejado)\b",
            line,
        )
        signal = (
            1
            if optional.search(line)
            or re.match(
                r"^(preferred qualifications|nice.to.haves?|desejaveis|diferenciais|seria um diferencial)",
                line,
            )
            else 4
            if required.search(line) or need
            else None
        )
        keys = recognized(line, extra, posting=True)
        if re.search(
            r"\b(?:recruiting team|recruitment team|equipe de recrutamento|hiring team)\b",
            line,
        ) and ("@" in line or "contact" in line or "contato" in line):
            ignored.update(keys)
            continue
        if signal:
            skip = False
        if skip:
            ignored.update(keys)
            continue
        if signal and len(line) < 74 and (line.endswith(":") or not keys):
            mode = signal
        pairs = alternatives(line, keys)
        choices.update(pairs)
        independent.update(keys - {k for pair in pairs for k in pair})
        for key in keys:
            scores[key] = max(scores.get(key, 0), signal or mode)
    for tag in job.get("tags", []):
        if tag not in ignored:
            scores.setdefault(tag, 2)
    if (
        "Data cleaning" in scores
        and "Limpeza" in scores
        and "cleaning"
        not in fold(job["text"])
        .replace("data cleaning", "")
        .replace("cleaning data", "")
    ):
        scores.pop("Limpeza")
    for specific, generic in (
        ("Contract review", "Contratos"),
        ("Electronic records", "Prontuário"),
        ("Google Analytics", "Analytics"),
        ("Preventive maintenance", "Manutenção"),
    ):
        if (
            specific in scores
            and generic not in title
            and scores.get(generic, 0) <= scores[specific]
        ):
            scores.pop(generic, None)
    for a, b in sorted(choices):
        if (
            a not in independent
            and b not in independent
            and a in scores
            and b in scores
        ):
            scores[a + SEP + b] = max(scores.pop(a), scores.pop(b))
    return sorted(scores.items(), key=lambda x: (-x[1], x[0]))[:80]


def checks(job):
    """Eligibility is never inferred from a keyword or a date."""
    text = fold(job.get("text", ""))
    return (
        ["enrollment"]
        if re.search(
            r"\b(currently enrolled|must be enrolled|matricula ativa|estar cursando|regularmente matriculad[oa]|cursando (?:o )?ensino superior)\b",
            text,
        )
        else []
    )


def conditions(job):
    """Keep precise eligibility language visible without granting years or licenses."""
    rows = []
    for section in re.split(r"\n|(?<=[.;])\s+", job.get("text", "")):
        if re.search(
            r"\b(?:\d+\+?\s*(?:anos|years|months|meses)|[abc][12]|bachelor|mestrado|superior completo|bacharelado|graduacao|master.s degree|phd|licenciatura|certification|certificacao|registro ativo|oab|crm ativo|coren|crea|licensed|degree in)\b",
            fold(section),
        ):
            rows.append(section.strip()[:220])
    return list(dict.fromkeys(rows))[:6]
