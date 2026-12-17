"""Transparent job-specific priorities and evidence checks shared by drafts and mail."""

import re
from collections import Counter
from . import workkit, affinity, requirements, knowledge
from .proof import ACTION, SPECIFIC
from .matching import skills, fold
from .onepage import heading, positive, lines_of, tailor, CONTACT
from .structure import clean_title

REQUIRED = re.compile(
    r"\b(required|must have|must know|requirement[s]?|mandatory|essential|obrigatori[oa]s?|essencia[l]|necessari[oa]s?|indispensavel|requisitos|precisa ter|imprescindivel)\b"
)
OPTIONAL = re.compile(
    r"\b(preferred|desirable|bonus|optional|plus|nice to have|desejavel|diferencia(?:l|is)|desejaveis|opcional)\b"
)
OTHER = re.compile(
    r"^(?:benefits|perks|beneficios|what we offer|about us|sobre nos|our company|quem somos|responsabilid|your role)"
)


def priorities(job, extra=()):
    return requirements.priorities(job, extra, REQUIRED, OPTIONAL, OTHER)


def classic_priorities(job, extra=()):
    """A term gets its strongest signal only. Repetition does not multiply points."""
    title = skills(fold(clean_title(job["title"])), extra)
    tags = set(job.get("tags", [])) | title
    scores = {k: 5 for k in title}
    mode = 2
    for line in job["text"].splitlines():
        line = fold(line)
        if not line:
            continue
        if OTHER.search(line):
            mode = 2
        signal = 1 if OPTIONAL.search(line) else 4 if REQUIRED.search(line) else None
        if (
            signal
            and len(line) < 65
            and (line.endswith(":") or not skills(line, extra))
        ):
            mode = signal
        terms = skills(line, extra)
        tags.update(terms)
        for k in terms:
            scores[k] = max(scores.get(k, 0), signal or mode)
    return sorted(
        ((k, scores.get(k, 2)) for k in tags), key=lambda it: (-it[1], it[0])
    )[:80]


def evidence(text, extra=(), title=""):
    lines = lines_of(text)
    rows = []
    section = None
    certified = False
    for n, line in enumerate(lines):
        if not n:
            continue
        if heading(line):
            section = heading(line)
            certified = section == "other" and bool(
                re.search(r"certific|licen", fold(line))
            )
            continue
        if section == "target" or (
            n == 1 and title and fold(line) == fold(clean_title(title))
        ):
            continue
        if CONTACT.search(line) and ("@" in line or section is None):
            continue
        words = set(positive(line, extra))
        if not words:
            continue
        action = bool(ACTION.search(fold(line)))
        detailed = section in ("experience", "projects") and (
            line.startswith("- ") or action or len(line) > 88
        )
        documented = (section == "languages" and len(line.split()) >= 2) or (
            certified and len(line) > 8
        )
        rows.append(
            (words, line, detailed or documented, action, bool(SPECIFIC.search(line)))
        )
    return rows


def measure(rows, market):
    total = sum(w for _, w in market)
    supported = weighted = 0
    reasons = []
    for k, w in market:
        hits = [row for row in rows if k in row[0]]
        best = max(hits, key=lambda row: row[2:], default=None)
        if best:
            weighted += w
            if best[2]:
                supported += w
        reasons.append(
            dict(
                skill=k,
                weight=w,
                evidence=best[1][:450] if best else "",
                proof=bool(best and best[2]),
            )
        )
    return dict(
        score=round(100 * (0.8 * weighted + 0.2 * supported) / total)
        if total
        else None,
        count=sum(bool(row["evidence"]) for row in reasons),
        total=len(market),
        reasons=reasons,
    )


def inspect(text, market, extra=(), title=""):
    return affinity.inspect(text, market, extra, title)


def grade(source, market, lang, extra):
    original = source["text"]
    full, added = workkit.append(original, source["items"], lang, dict(market), extra)
    return full, added, inspect(original, market, extra)


def draft_changes(original, rendered, before, after):
    """Describe only observable edits in this specific generated draft."""

    def examples(body):
        return [line for line in lines_of(body) if line.startswith("- ")]

    old, new = examples(original), examples(rendered)
    omitted = sum((Counter(old) - Counter(new)).values())
    added = sum((Counter(new) - Counter(old)).values())
    promoted = [
        r["skill"]
        for b, r in zip(before["reasons"], after["reasons"])
        if r["points"] > b["points"]
    ]
    return dict(
        omitted=omitted,
        added=added,
        reordered=old != new and not omitted and not added,
        promoted=promoted,
    )


def generate(
    source, target, market, lang, style, extra=(), *, focused=False, legacy=False
):
    market = list(market)[:80]
    expanded = requirements.expand(market)
    full, added = workkit.append(
        source.get("recovery") or source["text"],
        source["items"],
        lang,
        dict(expanded),
        extra,
        contextual="pool" in source,
    )
    before = inspect(source["text"], market, extra)
    context = None
    trace = dict(
        related=[],
        rewritten=0,
        imported=[],
        recovered=source.get("recovered", False),
        checks=source.get("checks", []),
    )
    if "pool" in source and not legacy:
        additions = knowledge.select(
            source["pool"], source["version"], full, market, extra
        )
        context = dict(extra=extra, additions=additions, trace=trace, title=target)
    result = tailor(
        full, target, expanded, lang, style, focused=focused, context=context
    )
    after = inspect(result["text"], market, extra, target)
    if context is not None:
        rendered = knowledge.facts("\n".join(lines_of(result["text"])[2:]), extra)
        trace["imported"] = [
            dict(skill=k, origin=entry["origin"])
            for k, entry in additions.items()
            if k in rendered
        ]
        result["matched"] = [r["supported"] for r in after["reasons"] if r["points"]]
        result["gaps"] = [r["skill"] for r in after["reasons"] if not r["points"]][:14]
    trace["sources"] = list(
        dict.fromkeys(
            [n for n, row in source.get("origins", []) if row in result["text"]]
            + [
                i["origin"]
                for i in source["items"]
                if i.get("origin")
                and i["name"] in added
                and i["name"] in result["text"]
            ]
        )
    )
    if legacy:
        before = measure(evidence(source["text"], extra), market)
        after = measure(evidence(result["text"], extra, target), market)
    result["analysis"] = dict(
        trace=trace,
        edits=None
        if legacy
        else draft_changes(source["text"], result["text"], before, after),
        initial=before.get("parts"),
        focused=focused,
        before=before["score"],
        after=after,
        version=source["version"],
        items=[i for i in added if fold(i) in fold(result["text"])],
        market=market,
        title=target,
        extra=extra,
    )
    return result


def prepare(job, plan, source, extra):
    weights = classic_priorities(job, extra)
    lang = plan.get("language", "en")
    draft = generate(
        source, job["title"], weights, lang, plan.get("style"), extra, legacy=True
    )
    data = draft["analysis"]["after"]
    hits = [r["skill"] for r in data["reasons"] if r["evidence"]]
    return draft, job | dict(
        focused=True,
        score=data["score"],
        common=hits,
        proofCount=sum(r["proof"] for r in data["reasons"]),
    )


def brief(draft):
    if not draft:
        return None
    data = draft["analysis"]
    return dict(
        before=data["before"],
        base=data.get("base"),
        selected=data["version"],
        goal=data.get("goal"),
        tested=len(data.get("trials", [])),
        proof=sum(r["proof"] for r in data["after"]["reasons"]),
        count=data["after"]["count"],
        total=data["after"]["total"],
    )


def why(job, lang):
    terms = ", ".join(job.get("common", [])[:3])
    if not terms or not job.get("focused"):
        return ""
    return (
        f" No currículo, destaco {terms}."
        if lang == "pt"
        else f" My resume includes details on {terms}."
    )
