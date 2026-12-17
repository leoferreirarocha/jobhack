"""Deterministic, local affinity. Precompute one vector per source, not one PDF per job."""

import re
from .onepage import CONTACT, heading, lines_of, positive
from .matching import fold
from .structure import clean_title
from .requirements import best as alternative
from .proof import ACTION, SPECIFIC

# Term support, documented use, early example and explicit focus. Do not give
# points for repeated terms, job titles, profile level or visual formatting.
POINTS = (55, 25, 10, 10)
KEYS = ("coverage", "context", "early", "focus")


def index(text, extra=(), title=""):
    section = None
    credential = False
    examples = 0
    featured = set()
    summary = set()
    headline = fold(clean_title(title)) if title else ""
    best = {}
    lines = lines_of(text)
    for number, line in enumerate(lines):
        if number == 0:
            continue
        if heading(line):
            section = heading(line)
            credential = section == "other" and bool(
                re.search("certific|licen", fold(line))
            )
            continue
        if section == "target" or (
            section is None and headline and fold(line) == headline
        ):
            continue
        if CONTACT.search(line) and ("@" in line or section is None):
            continue
        action = bool(ACTION.search(fold(line)))
        example = section in ("experience", "projects") and (
            line.startswith("- ") or action or len(line) > 88
        )
        if example:
            examples += 1
        hits = positive(line, extra, contextual=True)
        if not hits:
            continue
        if section == "skills" and len(featured) < 5:
            for k in sorted(hits, key=lambda k: (fold(line).find(fold(hits[k])), k)):
                if len(featured) < 5:
                    featured.add(k)
        if section == "summary":
            summary.update(hits)
        # A long list under Experience is still a list. Require a work
        # predicate or a substantive phrase beyond the recognized vocabulary.
        residual = fold(line)
        for label in sorted(set(hits.values()), key=lambda s: (-len(s), s)):
            residual = re.sub(
                r"(?<!\w)" + re.escape(fold(label)) + r"(?!\w)", " ", residual
            )
        words = re.findall(r"\b[a-z]{3,}\b", residual)
        detail = (
            example
            and bool(words)
            and (action or len(words) >= 3 and not re.search(r"[,;|].*[,;|]", line))
        )
        documented = (
            section == "languages"
            and bool(
                re.search(
                    r"\b([abc][12]|native|fluent|basic|advanced|intermediate|nativ[oa]|fluente|avancad[oa]|basico|intermediario|proficient|proficiente|bilingual|bilingue)\b",
                    fold(line),
                )
            )
        ) or (credential and len(line) > 8)
        # A dated position followed by work is contextual evidence for the role.
        # Do not award its employer or a target headline technology points.
        role = (
            section == "experience"
            and not line.startswith("- ")
            and re.search(r"\s[·|]\s", line)
            and any(
                re.search(r"\b(?:19|20)\d\d\b", s) for s in lines[number : number + 2]
            )
            and any(
                s.startswith("- ") or ACTION.search(fold(s))
                for s in lines[number + 1 : number + 3]
            )
        )
        proof = detail or documented
        early = documented or detail and examples <= 3
        quality = (proof, early, action, bool(SPECIFIC.search(line)))
        for term in hits:
            strength = quality
            if (
                role
                and term
                in (
                    "Game development",
                    "Tech Art",
                    "Software development",
                    "Ensino",
                    "Data analysis",
                )
                and term
                in positive(re.split(r"\s[·|]\s", line)[0], extra, contextual=True)
            ):
                strength = (True, examples < 3, False, True)
            if term not in best or strength > best[term][0]:
                best[term] = (strength, line[:450])
    featured.update(summary)
    base, context, early_points, focus = POINTS
    return {
        k: (
            base + context * q[0] + early_points * q[1] + focus * (k in featured),
            q[0],
            q[1],
            k in featured,
            line,
        )
        for k, (q, line) in best.items()
    }


def rate(vector, market):
    total = sum(w for _, w in market)
    return (
        round(
            sum(vector.get(alternative(vector, k), (0,))[0] * w for k, w in market)
            / total
        )
        if total
        else None
    )


def explain(vector, market):
    total = sum(w for _, w in market)
    reasons = []
    weights = [0] * 4
    for term, w in market:
        points, proof, early, focus, line = vector.get(
            alternative(vector, term), (0, False, False, False, "")
        )
        for i, flag in enumerate((bool(points), proof, early, focus)):
            if flag:
                weights[i] += w
        reasons.append(
            dict(
                skill=term,
                supported=alternative(vector, term) if points else "",
                weight=w,
                evidence=line,
                proof=proof,
                early=early,
                focus=focus,
                points=points,
            )
        )
    parts = {k: round(100 * v / total) if total else 0 for k, v in zip(KEYS, weights)}
    return dict(
        score=rate(vector, market),
        parts=parts,
        reasons=reasons,
        total=len(reasons),
        count=sum(bool(r["points"]) for r in reasons),
    )


def inspect(text, market, extra=(), title=""):
    return explain(index(text, extra, title), market)


def insights(items):
    """Count actual gaps over the filtered postings. No inferred training or forecast."""
    stats = {}
    for item in items:
        if item.get("stale") or item.get("teaser") or item.get("partialIndex"):
            continue
        gaps = set(item["gaps"])
        for term, weight in item.get("weights", []):
            if term not in gaps:
                continue
            row = stats.setdefault(term, dict(term=term, jobs=0, core=0, examples=[]))
            row["jobs"] += 1
            row["core"] += int(weight >= 4)
            if len(row["examples"]) < 3:
                row["examples"].append(item["id"])
    return sorted(stats.values(), key=lambda x: (-x["core"], -x["jobs"], x["term"]))[
        :10
    ]
