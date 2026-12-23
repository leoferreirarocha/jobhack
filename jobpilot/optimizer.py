"""Source selection, bounded generation and frozen pilot material."""

import re
from hashlib import sha256
from . import (
    affinity,
    refinement,
    fit,
    workkit,
    requirements,
    knowledge,
    archive,
    skill_tail,
)
from .matching import fold
from .structure import clean_title, without_focus

DEFAULT = {"strategy": "auto", "goal": 85}
LIMIT = 6
EMAIL = re.compile(r"[\w.+-]+@[\w.-]+\.\w+")


def percent(value, minimum=0):
    if (
        isinstance(value, bool)
        or not re.fullmatch(r"\d{1,3}", str(value))
        or not minimum <= int(value) <= 100
    ):
        raise ValueError("Choose a whole percentage between the limits.")
    return int(value)


def options(data):
    strategy = data.get("strategy", "auto")
    if strategy not in ("auto", "max", "equipped", "standard"):
        raise ValueError("Invalid tailoring preference.")
    return dict(strategy=strategy, goal=percent(data.get("goal", 85), 1))


def identity_digest(body):
    address = EMAIL.search(body)
    name = fold(body.strip().split("\n")[0])
    return sha256(
        (name + "\n" + (address[0].lower() if address else "")).encode()
    ).hexdigest()


def same_person(base, body):
    def identity(s):
        mail = EMAIL.search(s)
        first = fold(s.strip().split("\n")[0])
        if mail:
            first = re.split(r"\s+[–—|-]\s+|[|·•]", first)[0].strip()
        return first, mail[0].lower() if mail else ""

    name, email = identity(base)
    other, address = identity(body)
    return bool(name and name == other and (not email or email == address))


def raw_body(body, title):
    rows = without_focus(body).splitlines()
    if len(rows) > 1 and fold(rows[1]) == fold(clean_title(title)):
        del rows[1]
    return "\n".join(rows)


def library(service, db, selected=None, *, compatible=False):
    """Fetch only text columns. Never load the entire PDF archive into RAM."""
    base = service.get(db, "resume", "")
    docs = {0: base} if base.strip() else {}
    ids = tuple(n for n in selected if n) if selected is not None else ()
    if selected is not None and not ids:
        return docs
    query = "SELECT num,title,body,style FROM versions"
    if ids:
        query += " WHERE num IN (" + ",".join("?" for _ in ids) + ")"
    linked = service.get(db, "linkedOwner", {})
    for num, title, text, meta in db.execute(query + " ORDER BY num DESC", ids):
        text = raw_body(archive.source_body(text, meta), title)
        if (
            not compatible
            or same_person(base, text)
            or (base and linked.get(str(num)) == identity_digest(base))
        ):
            docs[num] = text
    return docs


def snapshot(service, db, data, plan):
    ids = data.get("approvedIds", [])
    if (
        not isinstance(ids, list)
        or len(ids) > 100
        or any(type(n) != int or n <= 0 for n in ids)
    ):
        raise ValueError("Choose up to 100 saved versions.")
    docs = library(service, db, set(ids), compatible=True)
    if 0 not in docs or set(ids) - set(docs):
        raise ValueError("Review names and contact details in the selected versions.")
    if sum(len(x) for x in docs.values()) > 2_000_000:
        raise ValueError("Select fewer versions.")
    from . import languages

    plan.update(
        smart=True,
        tailored=True,
        optimizer=True,
        approvedIds=sorted(set(ids)),
        minimumBase=percent(data.get("minimumBase", 25)),
        threshold=percent(data.get("goal", 85), 1),
        strategy=data.get("strategy")
        if data.get("strategy") in ("max", "skills")
        else "auto",
    )
    if plan["minimumBase"] > plan["threshold"]:
        raise ValueError("The base minimum cannot exceed the target.")
    return dict(
        text=docs[0],
        version=0,
        hero=service.get(db, "activeClass", ""),
        items=workkit.equipped(service, db),
        expertise=knowledge.profile(service, db),
        languages={k: v for k, v in languages.bases(service, db).items() if v in docs}
        if data.get("useLanguages")
        else {},
        pool=[dict(version=k, text=v) for k, v in docs.items()],
    )


def rank(docs, market, items, lang, extra, active):
    # Collapse duplicates after stripping generated headlines. A tie is real.
    distinct = {}
    for n in sorted(docs, key=lambda n: (n != active, n)):
        text = docs[n]
        key = "\n".join(" ".join(x.split()) for x in text.splitlines() if x.strip())
        if not key or key in distinct:
            continue
        full, _ = workkit.append(
            text, items, lang, dict(requirements.expand(market)), extra, contextual=True
        )
        vector = affinity.index(full, extra)
        score = affinity.rate(vector, market)
        capacity = sum(w for k, w in market if requirements.best(vector, k) in vector)
        distinct[key] = (n, score, capacity)
    return sorted(
        distinct.values(), key=lambda x: (-x[2], -(x[1] or 0), x[0] != active, x[0])
    )


def optimize(
    docs,
    active,
    items,
    target,
    market,
    lang,
    style,
    extra,
    settings,
    *,
    pool=None,
    checks=(),
    pin=False,
    archives=None,
):
    """Generate from one source at a time. Use only confirmed external examples."""
    market = list(market)[:80]
    choice = options(settings)
    strategy = choice["strategy"]
    goal = choice["goal"]
    base = affinity.inspect(docs.get(0, ""), market, extra)["score"]
    candidates = (
        docs if not pin and strategy in ("auto", "max") else {active: docs[active]}
    )
    ranked = rank(candidates, market, items, lang, extra, active)
    trials = []
    winner = None
    # Always check the base as well as the most promising alternatives.
    selected = ranked[:LIMIT]
    baseline = next((x for x in ranked if x[0] == 0), None)
    if baseline and baseline not in selected:
        selected[-1] = baseline
    preferred = next((x for x in ranked if x[0] == active), None)
    if preferred and preferred not in selected:
        selected[-1] = preferred
    for n, _, _ in selected:
        source = dict(text=docs[n], version=n, items=items)
        if pool is not None:
            source.update(pool=pool, checks=checks)
            if archives:
                raw = docs[n]
                if n != active and not pin:
                    raw = knowledge.complete_source(raw, docs[active], extra)
                full, projects, recovered, origins = knowledge.consolidate(
                    raw, n, archives, set(archives), market, extra
                )
                source.update(
                    recovery=full,
                    items=[*items, *projects],
                    recovered=recovered,
                    origins=origins,
                )
        # Try the focused composition first so hitting the goal early
        # cannot leave an unfocused first pass as the only candidate.
        modes = (
            (True, False)
            if pool is not None and market and strategy != "standard"
            else (False, True)
        )
        for deep in modes:
            try:
                draft = fit.generate(
                    source, target, market, lang, style, extra, focused=deep
                )
            except ValueError as exc:
                trials.append(dict(version=n, error=str(exc), deep=deep))
                if strategy == "standard":
                    break
                continue
            data = draft["analysis"]
            grade = data["after"]
            score = grade["score"]
            proof = sum(r["proof"] for r in grade["reasons"])
            trials.append(
                dict(
                    version=n,
                    deep=deep,
                    score=score,
                    before=data["before"],
                    proof=proof,
                )
            )
            # Compare actual PDFs. Break ties using proof and source fidelity.
            key = (
                score if score is not None else -1,
                proof,
                data["before"] or 0,
                -len(data.get("trace", {}).get("imported", [])),
                int("pool" in source and deep and bool(market)),
                data.get("trace", {}).get("rewritten", 0),
                deep == (strategy == "max"),
                n == active,
                -n,
            )
            if not winner or key > winner[0]:
                winner = (key, draft)
            if (
                strategy == "standard"
                or not market
                or (
                    strategy != "max"
                    and score is not None
                    and score >= max(goal, min(100, (data["before"] or 0) + 30))
                )
            ):
                break
    if not winner:
        raise ValueError(trials[0]["error"] if trials else "Add a resume first.")
    draft = refinement.finish(
        winner[1], docs[active], active, market, extra, target, style, trials
    )
    data = draft["analysis"]
    score = data["after"]["score"]
    data.update(
        base=base,
        goal=goal,
        trials=trials,
        distinct=len(ranked),
        considered=len(candidates),
        strategy=strategy,
        met=score is not None and score >= goal,
    )
    return draft


def manual(
    service, db, material, target, market, lang, style, extra, recipe=None, job=None
):
    config = options(service.get(db, "optimization", DEFAULT))
    active = material["version"]
    docs = library(service, db, compatible=True)
    authored = {
        0,
        *(
            row[0]
            for row in db.execute(
                "SELECT num FROM versions WHERE origin IN ('save','download')"
            )
        ),
    }
    evidence = knowledge.pool(docs, authored, knowledge.profile(service, db), extra)
    # Only explicitly equipped or authored revisions are reusable as a manual base.
    docs = {n: v for n, v in docs.items() if n in authored or n == active}
    if not docs and not active:
        raise ValueError("Add a resume first.")
    items = list(material["items"])
    archives = {k: v for k, v in docs.items() if k in authored}
    if not recipe and config["strategy"] != "standard":
        items.extend(knowledge.portfolio(service, db))
    if active and active not in docs:
        archives = {}
        docs[active] = material["text"]
        evidence = []
        items = []
    if config["strategy"] in ("equipped", "standard"):
        docs[active] = material["text"]
    if recipe is not None:
        archives = {}
        # Explicit one-off recipe. Do not change the character or the saved plan.
        if recipe.get("hero") != service.get(db, "activeClass", ""):
            raise ValueError("Reload the current career.")
        items = [x for x in workkit.records(service, db) if x["id"] in recipe["items"]]
        if len(items) > 8 or len(items) != len(recipe["items"]):
            raise ValueError("Choose up to eight confirmed items.")
        active = int(recipe["version"])
        docs = library(service, db, {active})
        if active not in docs:
            raise ValueError("Reopen the collection.")
        config = dict(strategy="equipped", goal=percent(recipe["goal"], 1))
    if recipe and not same_person(docs.get(0, ""), docs[active]):
        evidence = []
        items = []
    if config["strategy"] == "standard":
        evidence = None
    output = optimize(
        docs,
        active,
        items,
        target,
        market,
        lang,
        style,
        extra,
        config,
        pool=evidence,
        checks=requirements.checks(job or {}),
        pin=bool(active) or material.get("pinned", False),
        archives=archives,
    )
    output["referenceText"] = docs[active]
    output["analysis"]["trace"]["conditions"] = requirements.conditions(job or {})
    return output


def prepare(job, plan, source, extra, *, preview=False):
    if not plan.get("optimizer"):
        draft, final = fit.prepare(job, plan, source, extra)
        skill_tail.finalize(
            draft, job, source.get("expertise", []), extra, plan.get("language", "en"), original=source["text"]
        )
        draft["pendingSkills"] = skill_tail.pending(draft, source, extra, plan)
        after = draft["analysis"]["after"]
        final.update(
            score=after["score"],
            common=[r["skill"] for r in after["reasons"] if r["evidence"]],
            proofCount=sum(r["proof"] for r in after["reasons"]),
        )
        return (
            draft,
            final,
            ("Review unconfirmed skills" if draft.get("pendingSkills") else ""),
        )
    from . import languages

    plan, source = languages.approved(job, plan, source)
    modern = "expertise" in source
    extra = knowledge.extra_terms(extra, source.get("expertise", []))
    market = (
        fit.priorities(job, extra) if modern else fit.classic_priorities(job, extra)
    )
    docs = {r["version"]: r["text"] for r in source["pool"]}
    initial = affinity.rate(affinity.index(docs[0], extra), market)
    reason = ""
    if initial is None or initial < plan["minimumBase"]:
        reason = "Below the main resume minimum"
        if not preview:
            return None, job | dict(score=initial, baseScore=initial), reason
    if plan["strategy"] == "skills":
        from .onepage import document

        choices = []
        for n, _, _ in rank(docs, market, [], plan["language"], extra, 0)[:LIMIT]:
            candidate = skill_tail.generate(
                docs[n],
                n,
                job,
                market,
                source.get("expertise", []),
                extra,
                plan["language"],
                plan["threshold"],
            )
            try:
                _, candidate["pageCount"] = document(candidate["text"], plan["style"])
            except ValueError:
                continue
            choices.append(candidate)
        if not choices:
            raise ValueError("Review the tailored PDF before sending.")
        draft = max(choices, key=lambda d: d["analysis"]["after"]["score"] or 0)
        draft["analysis"]["base"] = initial
    else:
        draft = optimize(
            docs,
            0,
            source["items"],
            job["title"],
            market,
            plan["language"],
            plan["style"],
            extra,
            dict(strategy=plan["strategy"], goal=plan["threshold"]),
            pool=knowledge.pool(docs, set(docs), source["expertise"], extra)
            if modern
            else None,
            checks=requirements.checks(job),
            archives=docs if modern else None,
        )
        skill_tail.finalize(
            draft, job, source.get("expertise", []), extra, plan["language"], original=source["text"]
        )
    data = draft["analysis"]
    if "selected" in source:
        data.update(reference=source["selected"], version=source["selected"])
    draft["postingLang"] = languages.posting(job)
    draft["docLang"] = languages.document(draft["text"])
    data["trace"]["conditions"] = requirements.conditions(job)
    draft["pendingSkills"] = skill_tail.pending(draft, source, extra, plan)
    if draft.get("pendingSkills"):
        reason = "Review unconfirmed skills"
    if (
        languages.posting(job)
        and draft["docLang"]
        and draft["postingLang"] != draft["docLang"]
        and not reason
    ):
        reason = "Review resume language"
    after = data["after"]
    hits = [r["supported"] for r in after["reasons"] if r["evidence"]]
    if modern and requirements.checks(job) and not reason:
        reason = "Check current enrollment before applying."
    if data["trace"].get("repair") == "review":
        reason = "One-page version lost evidence. Review the original."
    if not data["met"] and not reason:
        reason = "Final PDF below affinity target"
    final = job | dict(
        score=after["score"],
        baseScore=initial,
        focused=True,
        common=hits,
        proofCount=sum(r["proof"] for r in after["reasons"]),
    )
    return draft, final, reason
