"""Append posting skills in reading order. Leave the candidate's history alone."""

import re
from html import unescape

from . import affinity, fit, knowledge, requirements
from .matching import fold
from .onepage import heading, lines_of, positive
from .structure import body_language, is_focus
from .rewrite import LABELS

# The document language governs labels. Product names keep their original case.
TOOLS = (
    "Go",
    "R",
    "Vue.js",
    "NestJS",
    "Nuxt.js",
    "Next.js",
    "Express.js",
    "jQuery",
    "Tailwind CSS",
    "Bootstrap",
    "AngularJS",
    "Redux",
    "Vite",
    "Jest",
    "JUnit",
    "xUnit",
    "NUnit",
    "Dapper",
    "Entity Framework",
    "LINQ",
    "PowerShell",
    "Bash",
    "GraphQL",
    "Swagger",
    "OpenAPI",
    "SOAP",
    "Kafka",
    "RabbitMQ",
    "NoSQL",
    "MariaDB",
    "DynamoDB",
    "Elasticsearch",
    "Databricks",
    "Snowflake",
    "Hadoop",
    "Airflow",
    "NumPy",
    "SciPy",
    "Figma",
    "Canva",
    "Word",
    "Outlook",
    "Teams",
    "Notion",
    "Trello",
    "Asana",
    "Miro",
    "Jira",
    "TOTVS",
    "Protheus",
    "F#",
    "Svelte",
    "SvelteKit",
    "Azure DevOps",
    "Azure Functions",
    "Azure SQL",
    "Azure Service Bus",
    "ASP.NET Core",
    "Entity Framework Core",
    ".NET Core",
    "Blazor",
    "SignalR",
    "gRPC",
    "REST API",
    "REST APIs",
    "React Query",
    "Tailwind",
    "Vercel",
    "VBA",
    "PL/SQL",
    "T-SQL",
    "Power Automate",
    "Power Apps",
    "SAP S/4HANA",
    "Google Workspace",
    "Google Tag Manager",
    "Google Cloud",
    "Google Analytics 4",
    "Google Search Console",
    "Meta Ads",
    "Lightroom",
    "After Effects",
    "SketchUp",
    "ArcGIS",
    "QGIS",
    "LaTeX",
    "C",
    "XR",
    "VR",
    "AR",
    "OpenXR",
    "ARKit",
    "ARCore",
    "Oculus",
    "SteamVR",
    "MRTK",
    "Addressables",
    "DOTS",
    "Unity ECS",
    "Cinemachine",
    "Unity UI",
    "UI Toolkit",
    "URP",
    "HDRP",
    "ShaderLab",
    "Unity Editor",
    "Unity Profiler",
    "Photon",
    "Spine",
    "UMG",
    "Slate",
    "Niagara",
    "HLSL",
    "GLSL",
    "OpenGL",
    "DirectX",
    "WebGPU",
    "Vulkan",
    "Shader Graph",
    "Substance Painter",
    "ZBrush",
    "Houdini",
    "Rigging",
    "Texturing",
    "Unreal Motion Graphics",
    "Perforce",
    "PostGIS",
    "Power Query",
    "DAX",
    "dbt",
    "Kotlin Multiplatform",
    "Firebase",
    "Fastify",
    "Nest.js",
    "SolidJS",
    "RxJS",
    "Deno",
    "RESTful API",
    "WebSocket",
    "WebSockets",
    "OAuth2",
    "OpenShift",
    "Ansible",
    "Helm",
    "Prometheus",
    "Grafana",
    "GitLab",
    "GitLab CI",
    "GitLab CI/CD",
    "Bitbucket",
    "Datadog",
    "AWS Lambda",
    "Amazon S3",
    "Salesforce Marketing Cloud",
    "HubSpot",
    "RD Station",
    "Mailchimp",
    "Moodle",
    "Google Classroom",
    "GeoGebra",
    "SPSS",
    "Stata",
    "MATLAB",
    "RStudio",
    "Revit",
    "BIM",
    "Primavera P6",
    "CATIA",
    "Lean Six Sigma",
    "PowerPoint",
    "PJe",
    "e-SAJ",
    "ProJuris",
    "Microsoft Teams",
    "Microsoft Word",
    "Microsoft Excel",
    "Microsoft Outlook",
)
VOCAB = {
    fold(a): key
    for key, aliases in requirements.ALIASES_BY_KEY.items()
    for a in aliases
}
for tool in TOOLS:
    VOCAB.setdefault(fold(tool), tool)
VOCAB.update(
    {
        "golang": "Golang",
        "go": "Golang",
        "vue.js": "Vue",
        "reactjs": "React",
        "react.js": "React",
        "dotnet": ".NET",
        "rest apis": "REST API",
        "ef core": "Entity Framework Core",
        "attention to detail": "Attention to detail",
        "atencao aos detalhes": "Attention to detail",
        "time management": "Time management",
        "gestao do tempo": "Time management",
        "critical thinking": "Critical thinking",
        "pensamento critico": "Critical thinking",
    }
)
# Canonical display labels and short phrases used in both lists and duties.
CONCEPTS = {
    "Agile": ("Agile", "metodologias ágeis", "agile methodologies"),
    "Test frameworks": ("Frameworks de teste", "frameworks de teste"),
    "Test scripting": ("Scripts de teste", "scripts de teste", "test scripts"),
    "Test strategy": (
        "Estratégias de teste",
        "estratégias de teste",
        "test strategies",
    ),
    "Test metrics": ("Métricas de teste", "test metrics", "métricas de qualidade"),
    "Software defects": ("Defeitos de software", "defeitos de software"),
    "Code review": (
        "Revisão de código",
        "revisões de código",
        "revisão de código",
        "code reviews",
    ),
    "Version control": ("Controle de versão", "controle de versão"),
    "Software testing": (
        "Testes de software",
        "testes de software",
        "metodologias de teste",
    ),
    "Web services": ("Serviços web", "web service", "webservices", "serviços web"),
    "Mobile development": (
        "Desenvolvimento mobile",
        "mobile platforms",
        "plataformas móveis",
        "desenvolvimento mobile",
    ),
    "Simulation development": (
        "Desenvolvimento de simulações",
        "immersive simulations",
        "simulations",
        "simulações",
    ),
    "Asset pipelines": ("Pipelines de assets", "asset pipeline", "pipelines de assets"),
    "2D and 3D integration": (
        "Integração 2D e 3D",
        "integration of 2d and 3d content",
        "integração 2d e 3d",
    ),
    "Performance optimization": (
        "Otimização de desempenho",
        "resolve technical bottlenecks",
        "otimização de desempenho",
    ),
    "Scripting": ("Scripting", "scripting"),
    "Mobile UI": (
        "UI mobile",
        "mobile ui",
        "ui features for mobile platforms",
        "interfaces mobile",
    ),
    "Debugging": (
        "Depuração",
        "debug",
        "fix bugs",
        "bug fixing",
        "depuração",
        "correção de bugs",
    ),
    "Code optimization": (
        "Otimização de código",
        "optimize code",
        "optimize and fix bugs",
        "otimização de código",
    ),
    "Technical documentation": (
        "Documentação técnica",
        "document reliable",
        "document code",
        "documentação técnica",
    ),
    "Maintainable code": (
        "Código de fácil manutenção",
        "code maintainability",
        "código de fácil manutenção",
    ),
    "Extensibility": ("Extensibilidade", "extensibilidade"),
    "Analytical thinking": (
        "Pensamento analítico",
        "analytical skills",
        "strong analytical",
        "pensamento analítico",
        "capacidade analítica",
    ),
    "Knowledge sharing": (
        "Compartilhamento de conhecimento",
        "share knowledge",
        "compartilhar conhecimento",
    ),
    "UI design": ("Design de interfaces", "ui/ux design", "design de interfaces"),
    "Cross-functional collaboration": (
        "Colaboração multidisciplinar",
        "cross-disciplinary",
        "cross-functional collaboration",
        "colaboração multidisciplinar",
    ),
    "Accessibility": (
        "Acessibilidade",
        "accessible experiences",
        "accessible interfaces",
        "acessibilidade",
    ),
    "Shaders": ("Shaders", "shader development", "shaders"),
    "Technical art": ("Arte técnica", "tech art", "arte técnica"),
    "3D modeling": ("Modelagem 3D", "3d modelling", "modelagem 3d"),
    "Data visualization": ("Visualização de dados", "visualização de dados"),
    "Financial modeling": ("Modelagem financeira", "modelagem financeira"),
    "Contract drafting": ("Elaboração de contratos", "elaboração de contratos"),
    "Classroom management": ("Gestão de sala de aula", "gestão de sala de aula"),
    "Patient care": ("Assistência ao paciente", "assistência ao paciente"),
}
for name, (translated, *synonyms) in CONCEPTS.items():
    for alias in (name, translated, *synonyms):
        VOCAB.setdefault(fold(alias), name)
VOCAB.update(
    {
        "integracao e entrega continuas": "CI/CD",
        "continuous integration and delivery": "CI/CD",
        "problem-solving": "Resolução de problemas",
        "communicate clearly": "Comunicação",
        "collaborate effectively": "Trabalho em equipe",
        "collaboration": "Trabalho em equipe",
        "restful apis": "REST API",
        "restful api": "REST API",
        "unreal motion graphics": "UMG",
        "nest.js": "NestJS",
        "microsoft excel": "Excel",
        "microsoft word": "Word",
        "microsoft outlook": "Outlook",
        "orientacao a objetos": "OOP",
    }
)
PATTERN = re.compile(
    r"(?<![\w@])(?:"
    + "|".join(re.escape(s) for s in sorted(VOCAB, key=lambda x: (-len(x), x)))
    + r")(?!\w)"
)
SKIP = re.compile(
    r"^(?:how we (?:do )?make your work|como tornamos seu trabalho|o que voce ganha|our perks|epic job .*benefits|what we provide|compensation and benefits|about us|about the company|our benefits|benefits|perks|what we offer|who we are|how to apply|sobre nos|sobre a empresa|quem somos|beneficios|o que oferecemos|como se candidatar|remuneracao|our values|nossos valores)\b"
)
PREFERRED = re.compile(
    r"^(?:preferred|optional|nice.to.have|bonus|desejaveis|diferenciais?|seria um diferencial|opcionais|requisitos desejaveis|requisitos opcionais|habilidades desejaveis)\b"
)
START = re.compile(
    r"^(?:o que estamos procurando|o que voce fara|o que buscamos|what you bring|in this role|what you.ll do|what we do|your profile|your impact|you will|key responsibilities|qualifications|required|requirements?|skills?|mandatory|what you.ll need|what we.re looking for|must.have|minimum qualifications|responsibilities|responsabilidades|atribuicoes|atividades|competencias|habilidades|tecnologias|stack|necessario|requisitos|obrigatori[ao]s?|o que voce precisa|perfil desejado)\b"
)
IGNORE = re.compile(
    r"\b(?:nao (?:e |sera )?(?:precisa|necessari[ao]|exigid[ao]|obrigatori[ao])|sem necessidade|not (?:a )?(?:requirement|required|necessary|needed)|no experience (?:with|in)|not mandatory|dispensavel|not used|not part of|nao usamos|nao utilizamos)\b"
)
NEVER = {"OAB"}  # registration, not a skill
LOCAL = {
    "Inglês": ("English", "Inglês"),
    "Alemão": ("German", "Alemão"),
    "Francês": ("French", "Francês"),
    "Espanhol": ("Spanish", "Espanhol"),
    "API": ("API", "API"),
    "Golang": ("Go", "Go"),
    "Attention to detail": ("Attention to detail", "Atenção aos detalhes"),
    "Time management": ("Time management", "Gestão do tempo"),
    "Critical thinking": ("Critical thinking", "Pensamento crítico"),
}


def label(key, pt):
    labels = LOCAL.get(key) or LABELS.get(key)
    if not labels and key in CONCEPTS:
        labels = (key, CONCEPTS[key][0])
    if labels:
        value = labels[int(pt)]
        return value[:1].upper() + value[1:]
    variants = requirements.ALIASES_BY_KEY.get(key, ())
    if not pt and len(variants) > 1 and re.search("[áéíóúãçêô]", key.lower()):
        translated = next((s for s in variants if s.isascii()), key)
        return translated[:1].upper() + translated[1:]
    return key


LIST = re.compile(
    r"^(?:(?:required|technical|hard|soft|core) )?(?:skills?|tools?|technologies|stack|tech stack|requirements?|must.haves?|habilidades|ferramentas|tecnologias|competencias|requisitos)(?: (?:tecnic[ao]s?|necessari[ao]s?|obrigatori[ao]s?|mandatori[ao]s?|minimos))?\s*(?:$|:)"
)
SECTION_BREAK = re.compile(
    r"\n|(?<=\.)\s+|(?=\b(?:diferenciais|nice.to.have|preferred (?:skills|qualifications)|benef[ií]cios|benefits|required skills|requisitos(?: obrigat[oó]rios)?|requirements|responsabilidades|responsibilities)\s*:)",
    re.I,
)


def listed_name(value):
    """Keep unfamiliar product names in explicit skill lists, never paste sentences."""
    value = value.strip(" :•·–-").rstrip(".")
    if re.search(
        r"^(?:in|em|de|for|para|with|com)\s|\b(?:bachelor|degree|universidade|graduacao|science|information systems|education|higher education|superior completo|information technology|systems analysis|development)\b",
        fold(value),
    ):
        return None
    if not 2 <= len(value) <= 42 or fold(value) in {
        "general",
        "strong",
        "prior",
        "work",
        "proven",
        "hands-on",
        "working",
        "professional",
        "basic",
        "previous",
        "relevant",
        "practical",
        "solid",
        "excellent",
        "extensive",
        "required skills",
        "preferred skills",
        "technical skills",
        "what we offer",
        "how to apply",
        "apply",
        "apply now",
        "apply here",
        "about",
        "nice to have",
        "bonus",
        "hiring",
        "responsibilities",
        "preferred",
        "optional",
        "education",
        "experience",
        "skills",
        "mandatory",
        "requirements",
        "remote work",
        "qualifications",
        "responsabilidades",
        "saiba mais",
        "diferenciais",
        "formacao",
        "experiencia",
        "beneficios",
        "candidatar-se",
        "candidatar",
        "required",
        "obrigatorio",
        "preferencial",
        "opcional",
        "tools",
        "oab",
        "clt",
        "pj",
        "pcd",
        "brasil",
        "brazil",
        "remote",
        "remoto",
    }:
        return None
    if not re.fullmatch(r"[a-zA-ZÀ-ÿ][\w.+#/-]*(?: [A-ZÀ-Ý0-9][\w.+#/-]*){0,3}", value):
        return None
    if not re.search(r"[A-ZÀ-Ý#+.]|\d", value) and not re.fullmatch(
        r"(?:dbt|npm|pnpm|yarn|pytest|pytorch|pandas|scikit-learn|pyspark|fastify|nginx|webpack|vite)",
        value,
    ):
        return None
    return value


TECH_PREFIX = re.compile(
    r"^(?:(?:strong|solid|prior|hands.on|professional|proven|practical|advanced|basic)\s+)*"
    r"(?:(?:experience|knowledge|familiarity|proficiency|expertise|skills?|working) (?:in|with|of|using)|"
    r"(?:experiência|experiencia|conhecimento|familiaridade|domínio|dominio) (?:com|em|de)|"
    r"using|use|including|such as|utilizando|como)\s+",
    re.I,
)
TECH_SUFFIX = re.compile(
    r"\s+(?:experience|knowledge|skills?|proficiency|expertise|é um diferencial|is a plus|preferred|optional|desejável|obrigatório|required)\b.*$",
    re.I,
)


def product_names(chunk, in_list):
    """Accept short product names, never a free-form sentence from the posting."""
    clean = chunk.strip(" \t:-–()").rstrip(".")
    value = TECH_SUFFIX.sub("", TECH_PREFIX.sub("", clean))
    contextual = value != clean
    for part in re.split(r"\s+(?:e|ou|and|or|/|&)\s+|[()]", value, flags=re.I):
        part = part.strip()
        if in_list or contextual or re.fullmatch(r"[A-Z][a-z]+[A-Z][\w.#+]*", part):
            name = listed_name(part)
            if name and not PATTERN.search(fold(name)):
                yield name


def extract(description, extra=()):
    """Use only the posting body. Never import titles, role filters or raw prose."""
    text = unescape(description)
    text = re.sub(r"</?(?:br|p|li|div|h[1-6])\b[^>]*>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>|[*\x60]", "", text)
    custom = {
        fold(t): t for t in extra if fold(t) and fold(t) not in VOCAB and len(t) <= 64
    }
    skip = False
    found = {}
    in_list = False
    for raw in SECTION_BREAK.split(text):
        raw = (
            re.sub(r"(?:https?://|www\.)\S+|\S+@\S+", "", raw)
            .strip(" -•·\t")
            .lstrip("# ")
        )
        line = fold(raw)
        if not line:
            continue
        if SKIP.search(line):
            skip = True
            in_list = False
        elif PREFERRED.search(line):
            skip, in_list = False, True
            raw = re.sub(
                r"^(?:preferred(?: skills| qualifications)?|nice.to.have|bonus|optional|diferenciais?|desejáveis|desejaveis|requisitos desejáveis|habilidades desejáveis)\s*:?\s*",
                "",
                raw,
                flags=re.I,
            )
        elif START.search(line):
            skip = False
            in_list = bool(LIST.match(line))
        elif LIST.match(line):
            skip, in_list = False, True
        if skip or re.search(
            r"^(recruiting team|hiring team|equipe de recrutamento|recruiter)\b", line
        ):
            continue
        if re.search(
            r"\b(bachelor|master.s degree|diploma|degree in|higher education|graduacao|ensino superior|formacao superior|superior em)\b",
            line,
        ):
            in_list = False
            # An education line may also carry real tools. Ignore degree names.
        if LIST.match(line):
            raw = raw.partition(":")[2]
        for chunk in re.split(r"[,;|•·]|\b(?:but|mas)\b", raw, flags=re.I):
            clause = fold(chunk)
            if IGNORE.search(clause):
                continue
            hits = []
            for match in PATTERN.finditer(clause):
                key = VOCAB[match[0]]
                if (
                    key == "Teams"
                    and not re.search(r"\b(?:ms|microsoft) teams\b", clause)
                    and not (in_list and chunk.strip() == "Teams")
                ):
                    continue
                if key == "C" and not re.search(r"(?<![\w.])C(?![\w+#])", chunk):
                    continue
                if key == "Produção" and re.search(r"\b(?:em|na|a) producao\b", clause):
                    continue
                if key in NEVER or (
                    match[0] in ("go", "r")
                    and not re.search(
                        r"\b" + ("Go" if match[0] == "go" else "R") + r"\b(?!\$)", raw
                    )
                ):
                    continue
                hits.append((match.start(), key))
            for normalized, key in custom.items():
                m = re.search(r"(?<!\w)" + re.escape(normalized) + r"(?!\w)", clause)
                if m:
                    hits.append((m.start(), key))
            for name in product_names(chunk, in_list):
                if fold(name) not in custom:
                    hits.append((clause.find(fold(name)), name))
            # A combined design expression should still surface both UI and UX.
            if "ui/ux design" in clause:
                hits.extend(
                    [
                        (clause.index("ui/ux design"), "UI"),
                        (clause.index("ui/ux design") + 3, "UX"),
                    ]
                )
            for _, key in sorted(hits):
                found.setdefault(fold(key), key)
    return list(found.values())


def split(text):
    """Move complete skill sections, including inline headings, to the end."""
    body = []
    skills = []
    title = ""
    inside = False
    for i, row in enumerate(text.splitlines()):
        name, sep, inline = row.partition(":")
        kind = heading(row) or (heading(name) if sep else None)
        if i and kind:
            inside = kind == "skills"
            if inside:
                title = title or name.strip()
                if sep and inline.strip():
                    skills.append(inline.strip())
                continue
        if inside:
            if row.strip() and not is_focus(row) and row not in skills:
                skills.append(row)
        else:
            body.append(row)
    return "\n".join(body).rstrip(), title, skills


def evidence_text(text, automatic=()):
    """Job-derived keywords belong only to the posting that supplied them."""
    if not automatic:
        return text
    imported = {fold(x) for x in automatic if isinstance(x, str)}
    rows = []
    inside = False
    for i, row in enumerate(text.splitlines()):
        kind = heading(row) if i else None
        if kind:
            inside = kind == "skills"
        elif inside:
            parts = re.split(r"(\s*[,;|·•]\s*)", row)
            survivors = [
                j
                for j in range(0, len(parts), 2)
                if fold(parts[j].lstrip("- ")) not in imported
            ]
            if not survivors:
                continue
            row = parts[survivors[0]] + "".join(
                parts[j - 1] + parts[j] for j in survivors[1:]
            )
        rows.append(row)
    return "\n".join(rows)


def append_list(existing, added):
    if not added:
        return
    if not existing:
        existing.append(" | ".join(added))
    elif all(re.match(r"^[-•]\s+", x) for x in existing):
        existing.extend(existing[0][0] + " " + term for term in added)
    elif len(existing) > 1 and all(not re.search(r"[,;|·•]", x) for x in existing):
        existing.extend(added)
    else:
        last = existing[-1].rstrip()
        match = re.search(r"\s*[,;|·•]\s*", last)
        sep = match[0].rstrip() + " " if match else " | "
        existing[-1] = last.rstrip(",;|·• ") + sep + sep.join(added)


def upgrade_copy(row):
    """Fold the 0.17.1 label into Skills only when opening an editable copy."""
    legacy = []
    for line in row["body"].splitlines():
        if is_focus(line):
            _, _, terms = line.lstrip().partition(" · ")
            legacy.extend(x.strip() for x in terms.split("|") if x.strip())
    if not legacy:
        return row
    body, title, items = split(row["body"])
    if not title:
        return row
    append_list(items, legacy)
    return row | dict(
        body="\n".join([body, title, *items]), autoSkills=[*row["autoSkills"], *legacy]
    )


def compose(text, keys, profile, extra, lang, *, original=""):
    pt = body_language(text.splitlines(), lang)
    body, title, existing = split(text)
    known = knowledge.collect(text, extra)
    # Vocabulary outside the scorer can still be present in the candidate's text.
    for line in text.splitlines()[1:]:
        if not knowledge.NEGATIVE.search(fold(line)) and not knowledge.LIMITED.search(
            fold(line)
        ):
            for key in extract(line, extra):
                known.setdefault(key, key)
    evidence = text + "\n" + original
    blocked = knowledge.denied(evidence, extra)
    for row in evidence.splitlines():
        for clause in re.split(r"[;.!?]\s+|\s+(?:but|mas|porém)\s+", row, flags=re.I):
            if knowledge.NEGATIVE.search(fold(clause)):
                blocked.update(extract(clause, extra))
                blocked.update(VOCAB[m[0]] for m in PATTERN.finditer(fold(clause)))
    for entry in profile:
        for k in extract("Skills: " + entry, extra):
            if len(entry) <= 64 and not knowledge.NEGATIVE.search(fold(entry)):
                known.setdefault(k, entry)
    seen = set(extract("\n".join(existing), [*extra, *keys])) | set(
        positive("\n".join(existing), extra, contextual=True)
    )
    present = {
        fold(v.strip().lstrip("- "))
        for v in re.split(r"[,;|·•\n]", "\n".join(existing))
    }
    added = []
    automatic = []
    for k in keys:
        if k in seen:
            continue
        v = label(k, pt)
        if k in blocked or fold(v) in present:
            continue
        if k not in known:
            automatic.append(v)
        elif known[k] and knowledge.LIMITED.search(fold(known[k])):
            v = known[k]
        if v not in added:
            added.append(v)
    append_list(existing, added)
    if not keys and not any(is_focus(row) for row in text.splitlines()):
        return text, [], []
    if existing:
        body += (
            "\n"
            + (title or ("Habilidades" if pt else "Skills"))
            + "\n"
            + "\n".join(existing)
        )
    return body, added, automatic


def generate(raw, version, job, market, profile, extra, lang, goal):
    if not raw.strip():
        raise ValueError("Add a resume first.")
    keys = extract(job["text"], extra)
    text, added, automatic = compose(raw, keys, profile, extra, lang)
    before = affinity.inspect(raw, market, extra, job["title"])
    after = affinity.inspect(text, market, extra, job["title"])
    grade = after["score"]
    trace = dict(
        addedSkills=added,
        postingSkills=automatic,
        reviewSkills=automatic,
        related=[],
        imported=[],
        rewritten=0,
        checks=requirements.checks(job),
        conditions=requirements.conditions(job),
    )
    analysis = dict(
        version=version,
        reference=version,
        strategy="skills",
        referenceScore=before["score"],
        title=job["title"],
        market=market,
        extra=extra,
        before=before["score"],
        initial=before["parts"],
        base=before["score"],
        after=after,
        goal=goal,
        met=grade is not None and grade >= goal,
        trace=trace,
        items=[],
        focused=False,
        edits=fit.draft_changes(raw, text, before, after),
    )
    return dict(
        text=text,
        referenceText=raw,
        autoSkills=automatic,
        reviewSkills=automatic,
        count=len(lines_of(text)),
        analysis=analysis,
        matched=[r["supported"] for r in after["reasons"] if r["points"]],
        gaps=[r["skill"] for r in after["reasons"] if not r["points"]],
        omitted=[],
    )


def finalize(draft, job, profile, extra, lang, *, original=""):
    """Apply the same skills list to other pilot strategies after screening."""
    text, added, automatic = compose(
        draft["text"],
        extract(job["text"], extra),
        profile,
        extra,
        lang,
        original=original or draft.get("referenceText", ""),
    )
    draft.update(
        text=text,
        count=len(lines_of(text)),
        autoSkills=automatic,
        reviewSkills=automatic,
    )
    if "analysis" in draft:
        analysis = draft["analysis"]
        if "market" in analysis:
            final = affinity.inspect(text, analysis["market"], extra, job["title"])
            analysis["after"] = final
            analysis["met"] = final["score"] is not None and final[
                "score"
            ] >= analysis.get("goal", 0)
            draft["matched"] = [r["supported"] for r in final["reasons"] if r["points"]]
            draft["gaps"] = [r["skill"] for r in final["reasons"] if not r["points"]]
        trace = analysis["trace"]
        trace.update(
            addedSkills=list(dict.fromkeys([*trace.get("addedSkills", []), *added])),
            postingSkills=automatic,
            reviewSkills=automatic,
        )
        if "market" in analysis and draft.get("referenceText"):
            source = draft["referenceText"]
            before = affinity.inspect(source, analysis["market"], extra, job["title"])
            analysis["edits"] = fit.draft_changes(source, text, before, final)
    return draft


def pending(draft, source, extra, plan):
    """Never expand an existing delivery consent. Only the generated tail can opt in."""
    if plan.get("allowPostingSkills") is not True:
        flagged = review_attachment(draft["text"], source, extra)
        return sorted(set(flagged) | set(draft.get("autoSkills", [])))
    clean = evidence_text(draft["text"], draft.get("autoSkills", []))
    return review_attachment(clean, source, extra)


def review_attachment(text, source, extra=()):
    """Inspect the actual skills section against frozen, authorized inputs only."""
    approved = [source.get("text", ""), *(v["text"] for v in source.get("pool", []))]
    approved.extend(source.get("expertise", []))
    approved.extend(
        (v.get("name", "") + " " + v.get("detail", "")) for v in source.get("items", [])
    )
    body = "\n".join(approved)
    items = split(text)[2]
    if not items:
        return []
    keys = extract("Required skills: " + ", ".join(items), extra)
    known = set(knowledge.collect(body, extra)) | set(extract(body, extra))
    for term in source.get("expertise", []):
        known.update(extract("Required skills: " + term, extra))
    for value in approved:
        known.update(extract("Required skills: " + ", ".join(split(value)[2]), extra))
    denied = knowledge.denied(body, extra)
    return sorted((set(keys) - known) | (set(keys) & denied))
