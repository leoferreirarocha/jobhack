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
PATTERN = re.compile(
    r"(?<![\w@])(?:"
    + "|".join(re.escape(s) for s in sorted(VOCAB, key=lambda x: (-len(x), x)))
    + r")(?!\w)"
)
SKIP = re.compile(
    r"^(?:about us|about the company|our benefits|benefits|perks|what we offer|who we are|how to apply|sobre nos|sobre a empresa|quem somos|beneficios|o que oferecemos|como se candidatar|remuneracao|our values|nossos valores)\b"
)
PREFERRED = re.compile(
    r"^(?:preferred|optional|nice.to.have|bonus|desejaveis|diferenciais?|seria um diferencial|opcionais|requisitos desejaveis|requisitos opcionais|habilidades desejaveis)\b"
)
START = re.compile(
    r"^(?:qualifications|required|requirements?|skills?|mandatory|what you.ll need|what we.re looking for|must.have|minimum qualifications|responsibilities|responsabilidades|atribuicoes|atividades|competencias|habilidades|tecnologias|stack|necessario|requisitos|obrigatori[ao]s?|o que voce precisa|perfil desejado)\b"
)
IGNORE = re.compile(
    r"\b(?:nao (?:e |sera )?(?:precisa|necessari[ao]|exigid[ao]|obrigatori[ao])|sem necessidade|not (?:a )?(?:requirement|required|necessary|needed)|no experience (?:with|in)|not mandatory|dispensavel|is a plus|e um diferencial)\b"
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
    if not re.search(r"[A-ZÀ-Ý#+.]|\d", value):
        return None
    return value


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
        if SKIP.search(line) or PREFERRED.search(line):
            skip = True
            in_list = False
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
            continue
        if LIST.match(line):
            raw = raw.partition(":")[2]
        for chunk in re.split(r"[,;|•·]|\b(?:but|mas)\b", raw, flags=re.I):
            clause = fold(chunk)
            if (
                IGNORE.search(clause)
                or PREFERRED.search(clause.strip())
                or re.search(
                    r"\b(?:optional|nice.to.have|preferred|opcional|desejavel)\b",
                    clause,
                )
            ):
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
            if in_list:
                for part in re.split(r"\s+(?:e|ou|and|or|/)\s+", chunk, flags=re.I):
                    name = listed_name(part)
                    if (
                        name
                        and not PATTERN.search(fold(name))
                        and fold(name) not in custom
                    ):
                        hits.append((clause.find(fold(name)), name))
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


def compose(text, keys, profile, extra, lang):
    pt = body_language(text.splitlines(), lang)
    body, title, existing = split(text)
    known = knowledge.collect(text, extra)
    blocked = knowledge.denied(text, extra)
    for row in text.splitlines():
        for clause in re.split(r"[;.!?]\s+|\s+(?:but|mas|porém)\s+", row, flags=re.I):
            if knowledge.NEGATIVE.search(fold(clause)):
                blocked.update(extract(clause, extra))
                blocked.update(VOCAB[m[0]] for m in PATTERN.finditer(fold(clause)))
    for entry in profile:
        for k in extract(entry, extra):
            if len(entry) <= 64 and not knowledge.NEGATIVE.search(fold(entry)):
                known.setdefault(k, entry)
    seen = set(extract("\n".join(existing), [*extra, *keys])) | set(
        positive("\n".join(existing), extra, contextual=True)
    )
    added = []
    automatic = []
    for k in keys:
        if k in seen:
            continue
        v = label(k, pt)
        if k in blocked:
            continue
        if k not in known:
            if len(v) <= 64:
                automatic.append(v)
            continue
        elif knowledge.LIMITED.search(fold(known[k])):
            v = known[k]
        if v not in added and len(added) < 12:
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
        postingSkills=[],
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
        autoSkills=[],
        reviewSkills=automatic,
        count=len(lines_of(text)),
        analysis=analysis,
        matched=[r["supported"] for r in after["reasons"] if r["points"]],
        gaps=[r["skill"] for r in after["reasons"] if not r["points"]],
        omitted=[],
    )


def finalize(draft, job, profile, extra, lang):
    """Apply the same skills list to other pilot strategies after screening."""
    text, added, automatic = compose(
        draft["text"], extract(job["text"], extra), profile, extra, lang
    )
    draft.update(
        text=text, count=len(lines_of(text)), autoSkills=[], reviewSkills=automatic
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
        draft["analysis"]["trace"].update(
            addedSkills=added, postingSkills=[], reviewSkills=automatic
        )
    return draft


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
    for value in approved:
        known.update(extract("Required skills: " + ", ".join(split(value)[2]), extra))
    denied = knowledge.denied(body, extra)
    return sorted((set(keys) - known) | (set(keys) & denied))
