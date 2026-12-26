"""Delegated Application Intelligence: what the candidate authorized, and where."""

import re

from .store import now

MODES = ("conservative", "balanced", "autonomous")
CATEGORIES = "ABCDEF"
ACTIONS = ("auto", "review")
# minimum: what to state when a form or posting asks for a minimum period.
#   evidence  only what dates, projects and typed durations support
#   listed    the requested minimum, for skills present in the profile or resume
#   always    the requested minimum, also for absent skills
MINIMUMS = ("evidence", "listed", "always")
PRESETS = {
    "conservative": dict(
        categories=dict(A="auto", B="auto", C="review", D="auto", E="auto", F="review"),
        minimum="evidence", fallback=False, absentZero=False, openQuestions=False,
        optionalBlank=True,
    ),
    "balanced": dict(
        categories=dict(A="auto", B="auto", C="auto", D="auto", E="auto", F="review"),
        minimum="listed", fallback=True, absentZero=True, openQuestions=False,
        optionalBlank=True,
    ),
    "autonomous": dict(
        categories=dict(A="auto", B="auto", C="auto", D="auto", E="auto", F="auto"),
        minimum="always", fallback=True, absentZero=True, openQuestions=True,
        optionalBlank=True,
    ),
}
# Years used when a listed skill has no duration. Separate per kind of claim.
YEARS = dict(knowledge=1, academic=1, practical=1, professional=1, any=1)
SCOPES = ("category", "language", "family", "platform", "company", "campaign", "intent")
SWITCHES = ("minimum", "fallback", "absentZero", "openQuestions", "optionalBlank")


def default():
    return dict(mode="balanced", authorized="", years=dict(YEARS), rules=[], **{
        k: (dict(v) if isinstance(v, dict) else v) for k, v in PRESETS["balanced"].items()
    })


def switches(row, partial=False):
    out = {}
    if "minimum" in row or not partial:
        if row.get("minimum") not in MINIMUMS:
            raise ValueError("Invalid autonomy rule.")
        out["minimum"] = row["minimum"]
    for name in SWITCHES[1:]:
        if name in row or not partial:
            out[name] = row.get(name) is True
    return out


def clean(data, old=None):
    old = old or default()
    mode = data.get("mode", old["mode"])
    if mode not in MODES:
        raise ValueError("Invalid autonomy mode.")
    preset = PRESETS[mode]
    base = {k: data.get(k, preset[k]) for k in SWITCHES}
    out = dict(mode=mode, authorized=old.get("authorized", ""), **switches(base))
    chosen = {**preset["categories"], **(data.get("categories") or {})}
    if set(chosen) != set(CATEGORIES) or not set(chosen.values()) <= set(ACTIONS):
        raise ValueError("Invalid autonomy rule.")
    out["categories"] = chosen
    years = {**YEARS, **(data.get("years") or {})}
    if set(years) != set(YEARS):
        raise ValueError("Invalid autonomy rule.")
    out["years"] = {}
    for key, value in years.items():
        value = float(value)
        if not 0 <= value <= 20:
            raise ValueError("Enter years between 0 and 20.")
        out["years"][key] = value
    rules = data.get("rules", old.get("rules", []))
    if not isinstance(rules, list) or len(rules) > 200:
        raise ValueError("Invalid autonomy rule.")
    out["rules"] = []
    for rule in rules:
        scope = {
            k: str(rule.get("scope", {}).get(k) or "").strip()[:80]
            for k in SCOPES
            if rule.get("scope", {}).get(k)
        }
        effect = switches(rule.get("effect", {}), partial=True)
        action = rule.get("effect", {}).get("action")
        if action:
            if action not in ACTIONS:
                raise ValueError("Invalid autonomy rule.")
            effect["action"] = action
        if not scope or not effect:
            raise ValueError("Choose a scope and an effect for each rule.")
        out["rules"].append(dict(scope=scope, effect=effect))
    return out


def load(service, db):
    return service.get(db, "applyPolicy") or default()


def save(service, db, data):
    """Changing a rule keeps the authorization; revoking or authorizing is explicit."""
    old = load(service, db)
    if data.get("revoke") is True:
        out = old | dict(authorized="")
    else:
        out = clean(data, old)
        if data.get("authorize") is True:
            out["authorized"] = now()
    service.put(db, "applyPolicy", out)
    log = service.get(db, "applyPolicyLog", [])
    if out != old:
        log.append(dict(at=now(), mode=out["mode"], minimum=out["minimum"], authorized=bool(out["authorized"]), rules=len(out["rules"])))
        service.put(db, "applyPolicyLog", log[-100:])
    return out


def covers(scope, context):
    for key, wanted in scope.items():
        have = context.get(key, "")
        have = have if isinstance(have, (list, tuple, set)) else [have]
        if key == "language":
            wanted = wanted[:2].lower()
        if not any(re.fullmatch(re.escape(str(wanted)), str(h), re.I) for h in have):
            return False
    return True


def resolve(policy, context):
    """Effective switches for one question. More specific scopes win."""
    out = {k: policy[k] for k in SWITCHES}
    out["years"] = policy["years"]
    out["action"] = policy["categories"].get(context.get("category", "F"), "review")
    out["authorized"] = bool(policy.get("authorized"))
    out["applied"] = ""
    for rule in sorted(policy["rules"], key=lambda r: len(r["scope"])):
        if covers(rule["scope"], context):
            out.update(rule["effect"])
            out["applied"] = ", ".join(f"{k}={v}" for k, v in rule["scope"].items())
    return out


