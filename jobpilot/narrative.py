"""Plan and express grounded work. No posting fragments are used as work history."""

import re
from .matching import fold
from . import occupations
from .proof import SPECIFIC

# Shorter verbs for responsibility clauses. Each maps within its own language.
FORMS = (
    ("planejar", "planejei"),
    ("analisar", "analisei"),
    ("revisar", "revisei"),
    ("gerenciar", "gerenciei"),
    ("acompanhar", "acompanhei"),
    ("produzir", "produzi"),
    ("coordenar", "coordenei"),
    ("conduzir", "conduzi"),
    ("organizar", "organizei"),
    ("elaborar", "elaborei"),
    ("monitorar", "monitorei"),
    ("controlar", "controlei"),
    ("executar", "executei"),
    ("documentar", "documentei"),
    ("testar", "testei"),
    ("conciliar", "conciliei"),
    ("registrar", "registrei"),
    ("avaliar", "avaliei"),
)
ENGLISH = dict(
    planning="planned",
    analyzing="analyzed",
    reviewing="reviewed",
    writing="wrote",
    managing="managed",
    designing="designed",
    organizing="organized",
    monitoring="monitored",
    modeling="modeled",
    modelling="modelled",
    cleaning="cleaned",
    building="built",
    coordinating="coordinated",
    preparing="prepared",
    producing="produced",
    conducting="conducted",
    performing="performed",
    running="ran",
    supporting="supported",
    delivering="delivered",
    documenting="documented",
    tracking="tracked",
    creating="created",
    developing="developed",
    maintaining="maintained",
    testing="tested",
    implementing="implemented",
)
NOUNS = {
    "análise de": "Analisei",
    "revisão de": "Revisei",
    "gestão de": "Gerenciei",
    "elaboração de": "Elaborei",
    "controle de": "Controlei",
    "planejamento de": "Planejei",
    "acompanhamento do": "Acompanhei o",
    "acompanhamento de": "Acompanhei",
    "organização de": "Organizei",
    "criação de": "Criei",
    "implementação de": "Implementei",
    "documentação de": "Documentei",
    "coordenação de": "Coordenei",
    "avaliação de": "Avaliei",
    "conciliação bancária de": "Realizei a conciliação bancária de",
    "triagem de": "Realizei a triagem de",
    "manutenção preventiva de": "Executei a manutenção preventiva de",
}


def reshape(sentence):
    s = sentence.strip()
    for key, verb in NOUNS.items():
        match = re.match(
            r"^(?:Fui responsável pel[ao]|Realizei [ao]|Executei [ao]) " + key + r"\s+",
            s,
            re.I,
        )
        if match:
            rest = s[match.end() :]
            if key == "acompanhamento do":
                rest = re.sub(r" e do ", " e o ", rest, count=1)
            return verb + " " + rest
    m = re.match(r"^(?:Fui responsável por|Responsável por)\s+(\w+) ", s, re.I)
    if m and m[1].lower() in dict(FORMS):
        return dict(FORMS)[m[1].lower()].capitalize() + " " + s[m.end() :]
    m = re.match(r"^(?:I was responsible for|Responsible for)\s+(\w+) ", s, re.I)
    if m and m[1].lower() in ENGLISH:
        return ENGLISH[m[1].lower()].capitalize() + " " + s[m.end() :]
    if re.match(
        r"^I (?:ran|performed|modeled|reported|documented|planned|reviewed|analyzed|coordinated|tracked|managed|scheduled|compiled|booked|prepared|reconciled|conducted|delivered|tested|cleaned|monitored|trained|organized|edited|investigated|improved|reduced|audited|increased)\b",
        s,
    ):
        return s[2].upper() + s[3:]
    return s


def phrase(values, pt):
    if len(values) < 2:
        return "".join(values)
    return ", ".join(values[:-1]) + (" e " if pt else " and ") + values[-1]


def plan(parts, weights, context, ordered, name, hits, pt):
    """Compose a profile from separate evidence tiers. Do not give a tool
    professional scope merely because it is declared next to an employer."""
    pack = occupations.classify(context["title"], weights)
    trace = context["trace"]
    trace["sector"] = pack[0]
    trace["practice"] = pack[3 + int(pt)]
    roles = [
        re.split(r"\s[|·]\s", line)[0]
        for _, kind, lines in parts
        if kind == "experience"
        for line in lines
        if not line.startswith("- ") and re.search(r"\s[|·]\s", line)
    ]
    role = next(
        (r for r in roles if fold(r) == fold(context["title"]) and len(r) < 48), ""
    )
    applied = set()
    projects = set()
    for _, kind, lines in parts:
        if kind not in ("experience", "projects"):
            continue
        for line in lines:
            if not line.startswith("- ") or len(line.split()) < 4:
                continue
            if re.search(
                r"\b(basic|basico|beginner|familiarity|iniciante|aprendendo|studying|never|nunca|under supervision|nao)\b",
                fold(line),
            ):
                continue
            (projects if kind == "projects" else applied).update(hits(line))
    scope = accomplishment(parts, weights, hits, pt)
    scoped = set(hits(scope)) if scope else set()
    if not applied - scoped:
        scope = ""
        scoped = set()
    seen = set()
    role_terms = set(hits(role)) if role else set()
    result = []
    for keys, prefix, limit in [
        (applied, ("Hands-on work in ", "Atuação em "), 3),
        (projects - applied, ("Project work in ", "Projetos com foco em "), 2),
        (set(ordered) - applied - projects, ("Skills in ", "Conhecimentos em "), 3),
    ]:
        row = []
        for key in ordered:
            if key not in keys or key in role_terms or key in scoped:
                continue
            label = name(key)
            if len(label) > 46 or re.search(
                r"\b(basic|beginner|intermediate|advanced|familiarity|introductory|personal|academic|coursework|limited|basico|basica|iniciante|intermediari[oa]|avancad[oa]|familiaridade|curso|[abc][12])\b",
                fold(label),
            ):
                continue
            if any(fold(label) in fold(s) or fold(s) in fold(label) for s in seen):
                continue
            row.append(label)
            seen.add(label)
            if len(row) == limit:
                break
        if row:
            if (
                "APIs" in row
                and "REST" in row
                and any(
                    re.search(r"\brest apis?\b", fold(line))
                    for _, _, lines in parts
                    for line in lines
                )
            ):
                row.remove("REST")
                row[row.index("APIs")] = "APIs REST" if pt else "REST APIs"
            result.append(prefix[int(pt)] + phrase(row, pt) + ".")
    if (
        role
        and result
        and applied
        and result[0].startswith(("Hands-on work in ", "Atuação em "))
    ):
        result[0] = (
            role
            + (" com atuação em " if pt else " with experience in ")
            + result[0].split(" em " if pt else " in ", 1)[1]
        )
    # Prefer a specific, verifiable scope over another standalone list.
    # Condense one real clause only. No number is moved to another task.
    if scope and result:
        if len(result) > 1 and result[-1].startswith(
            ("Skills in ", "Conhecimentos em ")
        ):
            result.pop()
        if len(result) > 1 and result[-1].startswith(
            ("Project work in ", "Projetos com foco")
        ):
            result.pop()
        if len(" ".join(result + [scope])) < 320:
            result.append(scope)
    return result


# Grammatical transformations of a full work clause. Each pattern retains
# object and scope. Exclude partial ownership, qualifications and negations.
SCOPE_EN = (
    ("maintaining|maintained", "Maintaining"),
    ("cleaning|cleaned", "Cleaning"),
    ("planning|planned", "Planning"),
    ("modeling|modeled", "Modeling"),
    ("testing|tested", "Testing"),
    ("building|built", "Building"),
    ("managing|managed", "Managing"),
    ("developed|developing", "Developing"),
    ("wrote|writing", "Writing"),
    ("analyzed|analyzing", "Analyzing"),
)
SCOPE_PT = (
    (r"revisei (.+)", r"revisão de \1"),
    (r"planejei (.+)", r"planejamento de \1"),
    (r"acompanhei o (.+)", r"acompanhamento do \1"),
    (r"(?:realizei|executei) a (.+)", r"\1"),
    (r"elaborei (.+)", r"elaboração de \1"),
    (r"conduzi (.+)", r"condução de \1"),
    (r"registrei (.+)", r"registro de \1"),
    (r"analisei (.+)", r"análise de \1"),
    (r"criei (.+)", r"criação de \1"),
    (r"controlei (.+)", r"controle de \1"),
    (r"desenvolvi (.+)", r"desenvolvimento de \1"),
)


def accomplishment(parts, weights, hits, pt):
    examples = []
    for _, kind, lines in parts:
        if kind != "experience":
            continue
        for row in lines:
            if not row.startswith("- ") or not SPECIFIC.search(row):
                continue
            raw = reshape(row[2:]).rstrip(".")
            if len(raw) > 147 or re.search(
                r"\b(?:nao|never|without|under supervision|nunca|not|sem|assisted|ajudei|apoiei|basic|basico)\b",
                fold(raw),
            ):
                continue
            points = sum(weights.get(k, 0) for k in hits(row))
            if not points:
                continue
            # Keep a reported result or coordinated clause intact in work history.
            if re.search(r"[,;]|\b(?:and|e) [a-z]+(?:ei|ed|i)\b", fold(raw)):
                continue
            if pt:
                for pattern, repl in SCOPE_PT:
                    m = re.fullmatch(pattern, raw, re.I)
                    if m:
                        scope = m.expand(repl)
                        if scope.startswith("acompanhamento do "):
                            scope = scope.replace(" e o ", " e do ", 1)
                        examples.append(
                            (points, "Minha experiência inclui " + scope + ".")
                        )
                        break
            else:
                for verbs, phrase_start in SCOPE_EN:
                    match = re.match(r"^(?:" + verbs + r") (.+)$", raw, re.I)
                    if match:
                        examples.append(
                            (
                                points,
                                "My work includes "
                                + phrase_start.lower()
                                + " "
                                + match[1]
                                + ".",
                            )
                        )
                        break
    return max(examples, key=lambda x: x[0])[1] if examples else ""


def rank_line(row, hits, weights, seen):
    found = set(hits(row)) & set(weights)
    return (
        sum(weights[k] for k in found - seen),
        sum(weights[k] for k in found),
        bool(SPECIFIC.search(row)),
    )


def order(rows, hits, weights):
    """Prefer new evidence over the fourth example of the same keyword."""
    pending = list(dict.fromkeys(rows))
    seen = set()
    result = []
    while pending and len(result) < 6:
        row = max(pending, key=lambda r: rank_line(r, hits, weights, seen))
        result.append(row)
        seen.update(hits(row))
        pending.remove(row)
    return result + pending


def review(text, before, after, trace, extra):
    from .onepage import lines_of, heading, positive

    featured = []
    current = ""
    block = ""
    for row in lines_of(text)[1:]:
        if heading(row):
            current = heading(row)
            block = ""
        elif current in ("experience", "projects"):
            if not row.startswith("- "):
                if not re.match(r"^(?:19|20)\d\d", row):
                    block = row
            elif block:
                evidence = positive(row, extra, contextual=True)
                if block not in featured and any(
                    x["supported"] in evidence for x in after["reasons"] if x["points"]
                ):
                    featured.append(block)
    trace["featured"] = featured[:4]
    trace["strengths"] = [
        r["skill"]
        for r in sorted(after["reasons"], key=lambda r: -r["points"] * r["weight"])
        if r["proof"]
    ][:6]
    trace["lost"] = [
        b["skill"]
        for b, a in zip(before["reasons"], after["reasons"])
        if a["points"] < b["points"]
    ]
    trace["gained"] = [
        a["skill"]
        for b, a in zip(before["reasons"], after["reasons"])
        if a["points"] and not b["points"]
    ]
    trace["gaps"] = [r["skill"] for r in after["reasons"] if not r["points"]][:8]
