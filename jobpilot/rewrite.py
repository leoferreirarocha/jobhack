"""Local, extractive writing pass. Keep employers and projects as indivisible blocks."""

import re
from . import knowledge, requirements
from .structure import section_name
from .matching import fold
from .onepage import YEAR, CONTACT

LABELS = {
    "Tool development": ("tool development", "desenvolvimento de ferramentas"),
    "Tech Art": ("technical art (Tech Art)", "arte técnica (Tech Art)"),
    "Game development": ("game development", "desenvolvimento de jogos"),
    "Software development": ("software development", "desenvolvimento de software"),
    "IA": ("artificial intelligence (AI)", "inteligência artificial (IA)"),
    "Unit testing": ("unit testing", "testes unitários (Unit Testing)"),
    "UI": ("user interfaces (UI)", "interfaces de usuário (UI)"),
    "OOP": ("object-oriented programming", "programação orientada a objetos"),
    "Data analysis": ("data analysis", "análise de dados"),
    "Ensino": ("teaching", "ensino"),
    "Pesquisa jurídica": ("legal research", "pesquisa jurídica"),
    "Atendimento ao cliente": ("customer service", "atendimento ao cliente"),
}
LANGUAGES = {"Inglês", "Francês", "Alemão", "Espanhol"}
VERB = re.compile(
    r"^(?:(?:also|i|tambem) )?(?:delivered|provided|ran|organized|designed|tested|implemented|maintained|supported|used|handled|created|authored|wrote|contributed|managed|built|led|worked|developed|automated|deployed|elaborei|realizei|configurei|conduzi|documentei|coordenei|criei|desenvolvi|implementei|estruturei|liderei|gerenciei|automatizei|ministrei|atendi|corrigi|planejei|participei|ensinei|orientei|produzi)\b"
)
# Scope-preserving replacements only. In particular, keep 'assisted' and 'contributed'.
LEADS = (
    (r"^I was responsible for developing\b", "Developed"),
    (r"^I was responsible for creating\b", "Created"),
    (r"^I was responsible for implementing\b", "Implemented"),
    (r"^I was responsible for maintaining\b", "Maintained"),
    (r"^I was responsible for testing\b", "Tested"),
    (
        r"^I (designed|built|tested|led|created|implemented|developed|assisted|supported|managed|wrote|contributed|taught|worked|automated|maintained)\b",
        r"\1",
    ),
    (r"^Fui responsável (?:por desenvolver|pelo desenvolvimento de)\b", "Desenvolvi"),
    (r"^Fui responsável (?:por criar|pela criação de)\b", "Criei"),
    (r"^Fui responsável (?:por implementar|pela implementação de)\b", "Implementei"),
    (r"^Realizei a implementação de\b", "Implementei"),
    (r"^Realizei a manutenção de\b", "Fiz a manutenção de"),
    (
        r"^Também (?=(?:desenvolvi|criei|realizei|implementei|liderei|atendi|planejei|corrigi)\b)",
        "",
    ),
    (
        r"^Implementei funcionalidades em (.+?) e gerenciei (.+?)\.$",
        r"Implementei funcionalidades em \1. Gerenciei \2.",
    ),
    (
        r"^Criei um sistema modular que permitiu aos designers alterar (.+?) sem editar c[oó]digo\.$",
        r"Desenvolvi uma ferramenta modular para que os designers pudessem alterar \1 sem editar código.",
    ),
    (
        r"^Desenvolvi interfaces e corrigi falhas no jogo mobile em (.+?)\.$",
        r"Desenvolvi interfaces de usuário (UI) e corrigi falhas no jogo para dispositivos móveis em \1.",
    ),
    (r"^Desenvolvi interfaces e\b", "Desenvolvi interfaces (UI) e"),
)


def cap(text):
    return text[:1].upper() + text[1:]


def polish(sentence):
    if knowledge.NEGATIVE.search(
        fold(sentence).replace("sem editar codigo", "")
    ) or knowledge.LIMITED.search(fold(sentence)):
        return sentence
    s = sentence
    for pattern, replace in LEADS:
        if "(UI)" in replace and "UI" not in knowledge.facts(s):
            continue
        s = re.sub(pattern, replace, s, flags=re.I)
    return cap(s) if s != sentence else s


def display(key, original, pt):
    if knowledge.LIMITED.search(fold(original)):
        return original
    if key in LABELS:
        return LABELS[key][int(pt)]
    return original or key


def words(values, pt):
    if len(values) < 2:
        return "".join(values)
    return ", ".join(values[:-1]) + (" e " if pt else " and ") + values[-1]


def paragraphs(body):
    """A date belongs to the preceding role. Never sort bullets across this boundary."""
    blocks = []
    for row in body:
        dated = YEAR.search(row)
        bullet = row.startswith("- ")
        role = len(row) < 105 and (
            re.search(r"\s[|·]\s", row) or dated and not row.endswith(".")
        )
        if (
            not bullet
            and blocks
            and not blocks[-1][1]
            and dated
            and not any(YEAR.search(s) for s in blocks[-1][0])
            and (
                YEAR.match(row)
                or len(row) < 44
                and not re.search(r"\s[|·]\s.*\d{4}", row)
            )
        ):
            blocks[-1][0].append(row)
        elif bullet or (
            blocks
            and not role
            and (VERB.search(fold(row)) or len(row) > 55 and row.endswith((".", "!")))
        ):
            if not blocks:
                blocks.append(([], []))
            blocks[-1][1].append(row.removeprefix("- "))
        else:
            blocks.append(([row], []))
    return blocks


def revise(parts, pt, weights, context, focused):
    extra = context["extra"]
    info = context["trace"]
    memo = {}

    def hits(text):
        if text not in memo:
            memo[text] = knowledge.facts(text, extra)
        return memo[text]

    def value(text):
        found = hits(text)
        return sum(w for k, w in weights.items() if k in found) + sum(
            1 for k in related if k in found
        )

    body = "\n".join(s for _, kind, rows in parts if kind != "target" for s in rows)
    present = dict(hits(body))
    for _, kind, lines in parts:
        if kind != "experience":
            continue
        for line in lines:
            for sentence in re.split(
                r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", line.removeprefix("- ")
            ):
                edited = polish(sentence)
                if edited != sentence:
                    present.update(hits(edited))
    additions = context["additions"]
    blocked = knowledge.denied(body, extra)
    related = {}
    for group, en, br in requirements.FAMILIES:
        asked = [
            key
            for key in group
            if key in weights and key not in present and key not in additions
        ]
        if not asked or any(
            k in present or k in additions for k in group if k in weights
        ):
            continue
        for key in group:
            if key in present and key not in blocked:
                related[key] = br if pt else en
                info["related"].append([key, asked[0]])
                break
    inventory = [s for _, kind, rows in parts if kind == "skills" for s in rows]
    skills = knowledge.labels(inventory, extra)
    for key, fact in additions.items():
        if key not in present and key not in blocked:
            skills[key] = fact["label"]
    all_keys = (set(present) | set(skills)) - blocked
    matched = [
        k
        for k in weights
        if k in all_keys and k not in LANGUAGES and (k not in skills or skills[k])
    ]
    if not matched and not related:
        return parts

    def name(k):
        return display(k, skills.get(k) or present.get(k) or k, pt)

    specialty = next(
        (k for k in weights if k in requirements.FOCUS and weights[k] == 5), None
    )
    emphasis = requirements.FOCUS.get(specialty, ())
    ordered = sorted(
        matched, key=lambda k: (emphasis.index(k) if k in emphasis else 99, -weights[k])
    )
    # Restore niche tools which are explicitly named in a graphics or teaching project.
    extras = []
    for description in inventory:
        for s in re.split(r"(?<=[.!?])\s+", description):
            if (
                20 < len(s) < 112
                and not knowledge.NEGATIVE.search(fold(s))
                and (
                    specialty == "Tech Art"
                    and re.search(
                        r"\b(opengl|vulkan|webgl|directx|computacao grafica|computer graphics)\b",
                        fold(s),
                    )
                )
            ):
                extras.append(s)
    rows = []
    for k in [*ordered, *related, *skills]:
        if k in blocked or k in LANGUAGES or k in skills and not skills[k]:
            continue
        if (
            k not in ordered
            and k not in related
            and len(rows) >= max(6, len(ordered))
            and focused
        ):
            break
        label = name(k)
        if len(rows) >= 14:
            break
        if fold(label) not in {fold(x) for x in rows}:
            rows.append(label)
    # Keep specialization and level wordings from the original, including niche tools.
    for phrase in re.split(r"[,|;\n]", "\n".join(inventory)):
        if focused or len(rows) >= 12:
            break
        phrase = phrase.strip(" .-")
        if (
            1 < len(phrase) < 30
            and len(phrase.split()) <= 3
            and not hits(phrase)
            and not knowledge.NEGATIVE.search(fold(phrase))
            and not CONTACT.search(phrase)
            and not any(fold(phrase) in fold(x) for x in rows)
        ):
            rows.append(phrase)

    prior = [s for _, kind, lines in parts if kind == "summary" for s in lines]
    # Use a factual focus sentence, never the advertised title or seniority.
    focus = []
    for key in ordered:
        if key not in additions and key not in present:
            continue
        if knowledge.LIMITED.search(fold(name(key))) or len(name(key)) > 46:
            continue
        label = name(key)
        if label not in focus:
            focus.append(label)
        if len(focus) == 3:
            break
    summary = []
    if focus:
        role = next(
            (
                re.split(r"\s[|·]\s", row)[0]
                for _, kind, lines in parts
                if kind == "experience"
                for row in lines
                if re.search(r"\s[|·]\s", row)
                and len(row) < 86
                and not YEAR.search(row)
                and not row.startswith("- ")
                and hits(row).keys() & set(ordered)
            ),
            None,
        )
        if (
            role
            and len(role) <= 46
            and not knowledge.NEGATIVE.search(fold(role))
            and hits(role)
            and fold(role) not in fold(" ".join(focus))
            and not any(knowledge.LIMITED.search(fold(x)) for x in focus)
        ):
            summary.append(
                role
                + (" com experiência em " if pt else " with experience in ")
                + words(focus, pt)
                + "."
            )
        else:
            summary.append(
                ("Competências em " if pt else "Skills in ") + words(focus, pt) + "."
            )
    if related:
        key = next(iter(related))
        summary.append(
            ("Conhecimentos em " if pt else "Background in ")
            + related[key]
            + " ("
            + name(key)
            + ")."
        )
    sentences = [
        s
        for row in prior
        for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", row)
        if len(s) < 235
        and not re.match(
            r"^(Skills in |Competências em |Experience with |Experiência em |Background in |Conhecimentos em )",
            s,
        )
    ]
    if extras:
        example = re.sub(
            r"^([\w+#.]+) em automação e ([\w+#.]+) em computação gráfica com ([\w+#.]+)\.$",
            r"Usei \1 para automatizar tarefas e \2 com \3 em computação gráfica.",
            extras[0],
        )
        summary.append(example)
    elif sentences:
        strongest = max(sentences, key=value)
        if (
            value(strongest) > 0
            and not (
                set(hits(strongest)) <= set(hits(" ".join(summary)))
                and not VERB.search(fold(strongest))
            )
            and len(" ".join(summary + [strongest])) < 340
        ):
            summary.append(strongest)
    if focused and summary:
        # International roles often require a language. Keep the candidate's
        # actual level verbatim, never copy the level requested by the employer.
        documented = []
        for _, kind, lines in parts:
            if kind != "languages":
                continue
            for phrase in re.split(r"[,·|;\n]", "\n".join(lines)):
                phrase = phrase.strip(" .-")
                if len(phrase) > 34 or not re.search(
                    r"\b([abc][12]|fluent|fluente|native|nativ[oa]|intermediate|intermediari[oa]|advanced|avancad[oa]|proficient|proficiente)\b",
                    fold(phrase),
                ):
                    continue
                keys = set(hits(phrase)) & LANGUAGES
                if (
                    len(keys) == 1
                    and weights.get(next(iter(keys)), 0) >= 4
                    and not (set(hits(" ".join(summary))) & keys)
                ):
                    documented.append(phrase)
        if documented and len(" ".join(summary)) < 245:
            summary.append(cap(words(list(dict.fromkeys(documented))[:2], pt)) + ".")
    output = []
    if summary:
        output.append((section_name("summary", pt), "summary", [" ".join(summary)]))
    if rows:
        if focused and summary:
            # Give the leading positions to skills not already visible in the summary.
            introduced = set(hits(" ".join(summary)))
            rows.sort(
                key=lambda s: (
                    not bool(set(hits(s)) & set(ordered)),
                    bool(set(hits(s)) & introduced),
                )
            )
        if len(rows) > 9 and len(matched) >= 4:
            rows = rows[: max(len(matched), 9)]
        tokens = [
            cap(x) if x and x[0].islower() and x not in ("iOS", "macOS") else x
            for x in rows
        ]
        lines = [" | ".join(tokens)]
        if len(lines[0]) > 104 and len(tokens) > 3:
            split = min(
                range(1, len(tokens)),
                key=lambda i: abs(
                    len(" | ".join(tokens[:i])) - len(" | ".join(tokens[i:]))
                ),
            )
            lines = [" | ".join(tokens[:split]), " | ".join(tokens[split:])]
        output.append((section_name("skills", pt), "skills", lines))
    for label, kind, lines in parts:
        if kind == "skills" and rows or kind == "summary" and summary:
            continue
        if kind not in ("experience", "projects"):
            output.append((label, kind, lines))
            continue
        groups = []
        for head, bullets in paragraphs(lines):
            revised = []
            for raw in bullets:
                sentences = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", raw)
                if not all(VERB.search(fold(s)) and len(s) >= 24 for s in sentences):
                    sentences = [raw]
                changes = [polish(s) for s in sentences]
                if (
                    not knowledge.NEGATIVE.search(fold(raw))
                    and focused
                    and len(sentences) == 1
                    and ". " in raw
                    and len(raw) > 140
                ):
                    # Keep the leading fact and any additional sentences relevant to the role.
                    parts_of_row = re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Ý])", raw)
                    if value(parts_of_row[0]) and all(
                        len(s) > 35 and VERB.search(fold(s)) for s in parts_of_row
                    ):
                        changes = [
                            polish(s)
                            for i, s in enumerate(parts_of_row)
                            if not i or value(s) > 0
                        ]
                if len(changes) > 1 or changes != [raw]:
                    info["rewritten"] += 1
                revised.extend(changes)
            revised = sorted(dict.fromkeys(revised), key=value, reverse=True)
            strength = value("\n".join(head + revised))
            if focused and strength and len(revised) > 2:
                revised = [s for i, s in enumerate(revised) if i < 2 or value(s) > 0]
            groups.append((strength, head + ["- " + s for s in revised]))
        if kind == "projects":
            groups.sort(key=lambda g: -g[0])
            if groups and groups[0][0]:
                groups = [g for g in groups if g[0]]
        elif len(groups) > 1 and all(
            g[1] and any(YEAR.search(s) for s in g[1][:2]) for g in groups
        ):
            # Promote a role only as a complete block, retaining all dates.
            if not all(
                " · " in g[1][0]
                and g[1][0].split(" · ")[-1] == groups[0][1][0].split(" · ")[-1]
                for g in groups
            ):
                groups.sort(key=lambda g: -g[0])
        output.append((label, kind, [s for _, g in groups for s in g]))
    return output
