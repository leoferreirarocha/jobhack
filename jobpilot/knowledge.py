"""Local candidate declarations and reusable evidence. Never ingest search terms or XP."""

import re
from .matching import fold
from .onepage import CONTACT, heading, lines_of, positive, YEAR
from .structure import join_rows, is_focus
from . import requirements

LIMIT = 150


def validate(names):
    if not isinstance(names, list) or len(names) > LIMIT:
        raise ValueError("Enter up to 150 skills.")
    result = {}
    for value in names:
        if not isinstance(value, str) or len(value.splitlines()) > 1:
            raise ValueError("Enter one skill per line.")
        label = " ".join(value.split()).strip(",; ")
        if not label:
            continue
        if (
            len(label) > 64
            or CONTACT.search(label)
            or heading(label)
            or re.search(r"[<>|]", label)
            or not fold(label)
        ):
            raise ValueError(
                "Check skill names and remove headings or contact details."
            )
        result.setdefault(fold(label), label)
    return list(result.values())


def extra_terms(extra, names):
    # A free-form declared term becomes searchable only on literal mention.
    return list(
        dict.fromkeys(
            [*extra, *(n for n in names if not requirements.recognized(fold(n)))]
        )
    )


def profile(service, db):
    return service.get(db, "expertise", [])


def portfolio(service, db):
    hero = service.get(db, "activeClass", "")
    return [
        dict(kind="project", name=x["name"], detail=" ".join(x["text"].split()))
        for x in service.get(db, "workbench", [])
        if x.get("hero") == hero
        and x.get("kind") == "project"
        and x.get("text")
        and len(x["text"]) <= 500
        and not CONTACT.search(x["name"] + " " + x["text"])
        and not heading(x["name"])
        and not heading(x["text"])
    ][:60]


def facts(value, extra=()):
    return positive(value, extra, contextual=True)


LIMITED = re.compile(
    r"\b(basic|beginner|intermediate|advanced|familiarity|introductory|personal|academic|coursework|non.professional|some|limited|under supervision|basico|basica|iniciante|intermediari[oa]|avancad[oa]|familiaridade|academico|academica|pessoal|supervisao|curso|cursando|no[cç]oes|a[12]|b[12]|c[12])\b",
    re.I,
)
NEGATIVE = re.compile(
    r"\b(never|without|not|lack|lacking|sem|nunca|nao|learning|studying|aprendendo|estudando|seeking|looking for|quero aprender)\b|(?:^|\s)no (?:experience|knowledge|prior|skills)\b"
)


def denied(text, extra):
    blocked = set()
    for line in lines_of(text):
        for clause in re.split(r"[;]|[.!?]\s|,?\s+(?:but|mas|porem)\s+", fold(line)):
            if NEGATIVE.search(clause.replace("sem editar codigo", "")) or (
                re.match(r"^(?:- )?no ", clause) and not facts(clause, extra)
            ):
                blocked.update(requirements.recognized(clause, extra))
    return blocked


def labels(body, extra):
    """Keep explicit skill qualifiers. Never promote an unqualified subset of a longer claim."""
    out = {}
    for row in body:
        if is_focus(row):
            continue
        for block in re.split(r"\s*(?:[|;•·])\s*|(?<=[.])\s+(?=[A-ZÀ-Ý])", row):
            if not block.strip() or NEGATIVE.search(fold(block)):
                continue
            scoped = bool(LIMITED.search(fold(block))) and bool(
                re.search(r"[:(]", block)
            )
            for part in [block] if scoped else block.split(","):
                qualified = bool(LIMITED.search(fold(part)))
                phrase = re.sub(
                    r"^(?:tools|skills|languages|frameworks|linguagens|ferramentas|competencias|tecnologias)\s*[:.]\s*",
                    "",
                    part.strip(),
                    flags=re.I,
                ).strip(" .-")
                if not phrase:
                    continue
                keys = facts(phrase, extra)
                for k in keys:
                    if qualified:
                        out[k] = phrase if len(phrase) < 100 else None
                    elif (
                        len(phrase) <= 33
                        and len(phrase.split()) <= 3
                        and len(keys) == 1
                    ):
                        out.setdefault(k, phrase)
                    else:
                        out.setdefault(k, k)
    return out


def collect(text, extra):
    """Import only positive facts, never the headline of a saved application."""
    section = None
    rows = []
    proven = {}
    for line in lines_of(text)[1:]:
        if heading(line):
            section = heading(line)
            continue
        if section not in (
            "skills",
            "experience",
            "projects",
            "summary",
        ) or CONTACT.search(line):
            continue
        if section == "skills":
            rows.append(line)
        elif not LIMITED.search(fold(line)):
            for key in facts(line, extra):
                proven.setdefault(key, key)
    proven.update(labels(rows, extra))
    blocked = denied(text, extra)
    return {k: v for k, v in proven.items() if v and k not in blocked}


def pool(docs, allowed, names, extra):
    # Authored sources are preferable to other generated drafts. Never use
    # another person's resume, a job title or the game's progression as a fact.
    declarations = {}
    for name in names:
        for key in sorted(facts(name, extra)):
            declarations.setdefault(key, name)
    return [("profile", declarations)] + [
        (str(n), collect(text, extra)) for n, text in docs.items() if n in allowed
    ]


def select(pool, version, body, market, extra):
    owned = facts("\n".join(join_rows("experience", lines_of(body), YEAR)), extra)
    blocked = denied(body, extra)
    needed = dict(requirements.expand(market))
    for family, _, _ in requirements.FAMILIES:
        if set(family) & needed.keys() and not (
            set(family) & needed.keys() & owned.keys()
        ):
            for k in family:
                needed.setdefault(k, 0)
    selected = {}
    for origin, labels_by_key in pool:
        if origin == str(version):
            continue
        for k, label in labels_by_key.items():
            if k not in needed or k in owned or k in blocked or k in selected:
                continue
            if k in ("Inglês", "Francês", "Alemão", "Espanhol") and origin != "profile":
                continue
            # Multi-term qualifications travel as a whole, never as a new proficiency.
            if set(facts(label, extra)) & blocked:
                continue
            selected[k] = dict(label=label, origin=origin)
    return selected


def recover_roles(text, docs, allowed, market, extra):
    """Recover original bullets for identical employer, job and dates only."""
    from .rewrite import paragraphs

    needed = dict(requirements.expand(market))
    blocked = denied(text, extra)

    def experience(raw):
        section = ""
        lines = []
        for row in lines_of(raw):
            if heading(row):
                section = heading(row)
            elif section == "experience":
                lines.append(row)
        return paragraphs(join_rows("experience", lines, YEAR))

    def identity(head):
        key = " ".join(head)
        if not YEAR.search(key) or not re.search(r"\s[·|]\s", key):
            return ""
        return " ".join(key.casefold().split())

    originals = {}
    for n, doc in docs.items():
        if n not in allowed:
            continue
        for head, bullets in experience(doc):
            if identity(head) and same_language(text, doc):
                originals.setdefault(identity(head), []).extend(bullets)
    if not originals:
        return None
    changed = False
    rewritten = []
    for head, bullets in experience(text):
        evidence = set(facts("\n".join(bullets), extra))
        for b in originals.get(identity(head), []):
            keys = set(facts(b, extra))
            if (
                not (
                    (keys & set(needed)) - evidence
                    or (not bullets and keys and len(b) < 240)
                    or (
                        len(bullets) < 3
                        and re.search(r"\b\d+\s+\w+", b)
                        and len(b) < 240
                    )
                )
                or keys & blocked
                or CONTACT.search(b)
                or fold(b) in fold(text)
            ):
                continue
            bullets.append(b)
            changed = True
            evidence.update(keys)
        rewritten.extend(head + ["- " + b for b in bullets])
    if not changed:
        return None
    result = []
    section = ""
    for row in lines_of(text):
        if heading(row):
            section = heading(row)
            if section == "experience":
                if rewritten:
                    result.extend([row] + rewritten)
                    rewritten = []
                continue
        if section != "experience":
            result.append(row)
    return "\n".join(result)


def projects(docs, allowed, market, extra):
    """Reuse project text as a unit, never as work for a different employer."""
    from .rewrite import paragraphs

    needed = dict(requirements.expand(market))
    candidates = {}
    for n, text in docs.items():
        if n not in allowed:
            continue
        in_projects = False
        rows = []
        for line in lines_of(text):
            if heading(line):
                in_projects = heading(line) == "projects"
            elif in_projects:
                rows.append(line)
        for head, bullets in paragraphs(join_rows("projects", rows, YEAR)):
            if (
                len(head) != 1
                or not bullets
                or CONTACT.search(head[0])
                or len(head[0]) > 100
            ):
                continue
            detail = " ".join(bullets)
            if (
                len(detail) > 500
                or CONTACT.search(detail)
                or NEGATIVE.search(fold(detail))
            ):
                continue
            hits = set(facts(head[0] + " " + detail, extra)).intersection(needed)
            if not hits:
                continue
            candidates.setdefault(
                fold(head[0]),
                dict(
                    name=head[0],
                    detail=detail,
                    kind="project",
                    origin=n,
                    priority=sum(needed[k] for k in hits),
                ),
            )
    return sorted(candidates.values(), key=lambda p: -p["priority"])[:6]


def consolidate(body, version, docs, allowed, market, extra):
    """Collect verbatim facts under their original headings, never merge
    education dates or proficiency levels into a different claim."""
    others = allowed - {version}
    text = recover_roles(body, docs, others, market, extra) or body
    recovered = text != body
    needed = set(dict(requirements.expand(market)))
    denied_keys = denied(text, extra)
    owned = set(facts(text, extra))
    origins = []
    for n, raw in docs.items():
        if n not in others:
            continue
        kind = label = ""
        for row in lines_of(raw)[1:]:
            if heading(row):
                kind, label = heading(row), row
                continue
            if (
                kind not in ("education", "languages", "other")
                or CONTACT.search(row)
                or len(row) > 160
            ):
                continue
            if kind == "other" and not re.search("certific|licen", fold(label)):
                continue
            if kind == "education" and (
                not YEAR.search(row) or not re.search(r"\s[·|]\s", row)
            ):
                continue
            if kind == "languages" and not re.search(
                r"\b([abc][12]|fluent|fluente|native|nativ[oa]|advanced|avancad[oa])\b",
                fold(row),
            ):
                continue
            keys = set(facts(row, extra))
            if (
                not (keys & needed)
                or keys & (owned | denied_keys)
                or NEGATIVE.search(fold(row))
            ):
                continue
            if kind == "education" and any(
                heading(s) == "education" for s in lines_of(text)
            ):
                continue
            text += "\n" + label + "\n" + row
            owned.update(keys)
            origins.append((n, row))
    projects_for_job = projects(
        docs, {n for n in others if same_language(body, docs[n])}, market, extra
    )
    projects_for_job = [
        p
        for p in projects_for_job
        if not denied_keys.intersection(facts(p["detail"] + " " + p["name"], extra))
    ]
    return text, projects_for_job, recovered, origins


def complete_source(raw, primary, extra):
    """A specialized alternative may be only a portfolio fragment. Bring over
    entire, distinct work blocks and missing sections from the chosen baseline."""
    from .rewrite import paragraphs

    if not primary or not same_language(primary, raw):
        return raw

    def blocks(body):
        sections = {}
        kind = None
        for line in lines_of(body):
            if heading(line):
                kind = heading(line)
                sections.setdefault(kind, [line])
            elif kind:
                sections[kind].append(line)
        return sections

    source, anchor = blocks(raw), blocks(primary)
    for k in ("education", "languages", "experience"):
        if k not in anchor:
            continue
        if k not in source:
            raw += "\n" + "\n".join(anchor[k])
        elif k == "experience":
            old = fold(" ".join(source[k]))
            for head, bullets in paragraphs(join_rows(k, anchor[k][1:], YEAR)):
                tokens = re.split(r"\s[|·]\s", " ".join(head))
                if (
                    len(tokens) < 2
                    or not YEAR.search(" ".join(head))
                    or not bullets
                    or fold(tokens[1]) in old
                ):
                    continue
                raw += "\n" + "\n".join(
                    [anchor[k][0], *head, *("- " + b for b in bullets)]
                )
    return raw


def same_language(a, b):
    from .structure import body_language

    return body_language(a.splitlines(), "en") == body_language(b.splitlines(), "en")
