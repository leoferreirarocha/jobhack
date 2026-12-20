"""Rank the local search without changing source or location eligibility."""

from . import affinity, fit, workkit, optimizer, career, knowledge
from .matching import find, terms
from . import languages
from .requirements import SEP


def vector(body, kit, extra):
    expanded, _ = workkit.append(body, kit, extra=extra)
    return {k: entry[0] for k, entry in affinity.index(expanded, extra).items()}


def deck(service, db):
    base = service.get(db, "resume", "")
    extra = terms(service.get(db, "profile", {}).get("extra", ""))
    extra = knowledge.extra_terms(extra, knowledge.profile(service, db))
    items = workkit.equipped(service, db)
    docs = optimizer.library(service, db)
    cards = career.deck(db, base, extra)
    vectors = {}
    for c in cards:
        text = docs[c["num"]]
        c["docLang"] = languages.document(text)
        c["compatible"] = not c["num"] or optimizer.same_person(base, text)
        if text not in vectors:
            vectors[text] = vector(text, items, extra)
        c["quality"] = vectors[text]
    return dict(gearKeys=sorted(workkit.item_terms(items, extra)), cards=cards)


def points(vector, key):
    if SEP not in key:
        return vector.get(key, 0)
    return max(vector.get(k, 0) for k in key.split(SEP))


def score(vector, market):
    total = sum(weight for _, weight in market)
    return (
        round(sum(points(vector, k) * w for k, w in market) / total) if total else None
    )


def pilot_search(jobs, filters, source, extra):
    """Order the review queue using only the frozen main CV, before PDF testing."""
    extra = knowledge.extra_terms(extra, source.get("expertise", []))
    main = vector(source["text"], [], extra)
    translated = {
        r["version"]: vector(r["text"], [], extra)
        for r in source.get("pool", [])
        if r["version"] in source.get("languages", {}).values()
    }

    def rank(job, item):
        market = (
            []
            if job.get("partialIndex") or job.get("teaser")
            else (
                fit.priorities(job, extra)
                if "expertise" in source
                else fit.classic_priorities(job, extra)
            )
        )
        v = (
            translated.get(
                source.get("languages", {}).get(languages.posting(job)), main
            )
            if translated
            else main
        )
        grade = score(v, market)
        item.update(
            score=grade,
            baseScore=grade,
            common=[k for k, w in market if points(v, k)],
            gaps=[k for k, w in market if not points(v, k)],
        )

    return find(
        jobs, filters | dict(minMatch=""), source["text"], known=set(main), ranker=rank
    )


def search(service, db, jobs, filters, active, gaming, extra):
    mode = filters.get("affinityMode", "equipped")
    bases = languages.bases(service, db)
    docs = optimizer.library(
        service,
        db,
        None if mode == "best" else {active, *bases.values()},
        compatible=mode == "best",
    )
    base = docs.get(0, "")
    if not docs or (mode == "base" and not base):
        return find(jobs, filters, "", gaming=gaming)
    current = active if active in docs else next(iter(docs))
    kit = workkit.equipped(service, db)
    raw = vector(base, [], extra) if base else {}
    raw_current = vector(docs[current], [], extra) if current else raw
    sources = {} if kit else {0: raw, current: raw_current}
    for n, text in docs.items():
        if n not in sources:
            sources[n] = vector(text, kit, extra)
    # Identical evidence vectors need a single score calculation per job.
    ordered = sorted(sources, key=lambda n: (n != current, n))
    unique = {}
    for n in ordered:
        unique.setdefault(tuple(sorted(sources[n].items())), n)
    selected = raw if mode == "base" else sources[current]
    raw_bases = {
        n: (vector(docs[n], [], extra) if kit else sources[n])
        for n in set(bases.values())
        if n and n in docs
    }

    def rank(job, item):
        if job.get("partialIndex") or (job.get("teaser") and not job["text"]):
            item.update(score=None, weights=[])
            return
        market = service.requirements.priorities(job, extra)
        code = languages.posting(job)
        item["postingLang"] = code
        localized = bases.get(code)
        best = current
        if mode == "equipped" and current == 0 and localized in docs:
            best = localized
        if mode == "best" and market:
            best = max(unique.values(), key=lambda n: score(sources[n], market))
        if mode == "base":
            best = localized if localized in docs else 0
        reference = raw_bases.get(localized, raw)
        v = reference if mode == "base" else sources[best]
        grade = score(v, market) if best in docs else None
        matches = [k for k, w in market if points(v, k)]
        missing = [k for k, w in market if not points(v, k)]
        item.update(
            score=grade,
            weights=market,
            common=matches,
            gaps=missing,
            sourceNum=best,
            baseScore=score(reference, market) if base else None,
            coverage=round(100 * len(matches) / len(market)) if market else None,
        )
        if kit and grade is not None and mode != "base" and best == current:
            item["gain"] = grade - score(raw_current, market)

    result = find(
        jobs, filters, docs[current], known=set(selected), gaming=gaming, ranker=rank
    )
    result["insights"] = affinity.insights(result["items"])
    return result
