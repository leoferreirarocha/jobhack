"""Part of the engine that travels in a JobHack backup: ordinary facts, approved
answers and rules. Protected values, sessions, credentials and permissions stay out."""

import json

from . import policy, profile, store

KEY = "applyProfile"
BANK = ("question", "normal", "lang", "category", "intent", "kind", "answer", "origin", "rule", "scope", "at", "expires", "corrections")


def dump(service_policy, db):
    return dict(
        facts=[list(r) for r in db.execute("SELECT key,value,state,origin FROM apply_fact WHERE sealed=0 ORDER BY key")],
        bank=[list(r) for r in db.execute(f"SELECT {','.join(BANK)} FROM apply_bank WHERE sealed=0 AND approved=1 ORDER BY id")],
        policy=(service_policy or policy.default()) | dict(authorized=""),
    )


def validate(data):
    """Same checks as the forms: a restored file is not more trusted than typing."""
    if not isinstance(data, dict) or set(data) != {"facts", "bank", "policy"}:
        raise ValueError()
    facts, seen = [], set()
    for key, value, state, origin in data["facts"]:
        if key not in profile.F or key in seen or profile.F[key]["private"] or state not in profile.STATES or not isinstance(origin, str):
            raise ValueError()
        seen.add(key)
        value = json.loads(value)
        if profile.F[key]["kind"] != "list" and state == "known":
            value = profile.clean(key, value)
        elif state == "known" and not (isinstance(value, list) and all(isinstance(r, dict) for r in value)):
            raise ValueError()
        facts.append((key, store.dump(value), state, origin[:40]))
    bank = []
    for row in data["bank"]:
        if len(row) != len(BANK) or not all(isinstance(v, str) for v in row) or row[BANK.index("category")] not in "ABCDF":
            raise ValueError()
        for name in ("answer", "scope", "corrections"):
            json.loads(row[BANK.index(name)])
        bank.append(tuple(row))
    return dict(facts=facts, bank=bank, policy=policy.clean(data["policy"]) | dict(authorized=""))


def restore(service, db, data):
    data = validate(data)
    # What is protected on this computer is kept: the file never carries it.
    db.execute("DELETE FROM apply_fact WHERE sealed=0")
    db.executemany(
        "INSERT OR REPLACE INTO apply_fact VALUES(?,?,?,?,0,?)", [(*row, store.now()) for row in data["facts"]]
    )
    db.execute("DELETE FROM apply_bank WHERE sealed=0")
    names = ",".join(BANK)
    db.executemany(
        f"INSERT OR IGNORE INTO apply_bank({names},confidence,approved) VALUES({','.join('?' * len(BANK))},1,1)", data["bank"]
    )
    # Answering and sending need a new authorization after a restore.
    service.put(db, "applyPolicy", data["policy"])
