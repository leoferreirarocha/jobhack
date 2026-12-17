"""Source selection, bounded generation and frozen pilot material."""

import re
from . import affinity, fit, workkit
from .matching import fold
from .structure import clean_title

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


def same_person(base, body):
    def identity(s):
        mail = EMAIL.search(s)
        return fold(s.strip().split("\n")[0]), mail[0].lower() if mail else ""

    name, email = identity(base)
    other, address = identity(body)
    return bool(name and name == other and (not email or email == address))


def raw_body(body, title):
    rows = body.splitlines()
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
    query = "SELECT num,title,body FROM versions"
    if ids:
        query += " WHERE num IN (" + ",".join("?" for _ in ids) + ")"
    for num, title, text in db.execute(query + " ORDER BY num DESC", ids):
        text = raw_body(text, title)
        if not compatible or same_person(base, text):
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
    plan.update(
        smart=True,
        tailored=True,
        optimizer=True,
        approvedIds=sorted(set(ids)),
        minimumBase=percent(data.get("minimumBase", 25)),
        threshold=percent(data.get("goal", 85), 1),
        strategy="max" if data.get("strategy") == "max" else "auto",
    )
    if plan["minimumBase"] > plan["threshold"]:
        raise ValueError("The base minimum cannot exceed the target.")
    return dict(
        text=docs[0],
        version=0,
        hero=service.get(db, "activeClass", ""),
        items=workkit.equipped(service, db),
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
        full, _ = workkit.append(text, items, lang, dict(market), extra)
        vector = affinity.index(full, extra)
        score = affinity.rate(vector, market)
        capacity = sum(w for k, w in market if k in vector)
        distinct[key] = (n, score, capacity)
    return sorted(
        distinct.values(), key=lambda x: (-x[2], -(x[1] or 0), x[0] != active, x[0])
    )


def optimize(docs, active, items, target, market, lang, style, extra, settings):
    """Generate from one source at a time. Use only confirmed external examples."""
    market = list(market)[:80]
    choice = options(settings)
    strategy = choice["strategy"]
    goal = choice["goal"]
    base = affinity.inspect(docs.get(0, ""), market, extra)["score"]
    candidates = docs if strategy in ("auto", "max") else {active: docs[active]}
    ranked = rank(candidates, market, items, lang, extra, active)
    trials = []
    winner = None
    # Always check the base as well as the most promising alternatives.
    selected = ranked[:LIMIT]
    baseline = next((x for x in ranked if x[0] == 0), None)
    if baseline and baseline not in selected:
        selected[-1] = baseline
    for n, _, _ in selected:
        source = dict(text=docs[n], version=n, items=items)
        for deep in [False, True]:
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
            # A stronger final document wins. Prefer the simpler edit at equal quality.
            key = (
                score if score is not None else -1,
                proof,
                deep == (strategy == "max"),
                n == active,
                -n,
            )
            if not winner or key > winner[0]:
                winner = (key, draft)
            if (
                strategy == "standard"
                or not market
                or (strategy != "max" and score is not None and score >= goal)
            ):
                break
    if not winner:
        raise ValueError(trials[0]["error"] if trials else "Add a resume first.")
    draft = winner[1]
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


def manual(service, db, material, target, market, lang, style, extra, recipe=None):
    config = options(service.get(db, "optimization", DEFAULT))
    active = material["version"]
    docs = library(
        service,
        db,
        None if config["strategy"] in ("auto", "max") else set(),
        compatible=True,
    )
    items = material["items"]
    if config["strategy"] in ("equipped", "standard"):
        docs[active] = material["text"]
    if recipe is not None:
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
    return optimize(docs, active, items, target, market, lang, style, extra, config)


def prepare(job, plan, source, extra, *, preview=False):
    if not plan.get("optimizer"):
        draft, final = fit.prepare(job, plan, source, extra)
        return draft, final, ""
    market = fit.priorities(job, extra)
    docs = {r["version"]: r["text"] for r in source["pool"]}
    initial = affinity.rate(affinity.index(docs[0], extra), market)
    reason = ""
    if initial is None or initial < plan["minimumBase"]:
        reason = "Below the main resume minimum"
        if not preview:
            return None, job | dict(score=initial, baseScore=initial), reason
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
    )
    data = draft["analysis"]
    after = data["after"]
    hits = [r["skill"] for r in after["reasons"] if r["evidence"]]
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
