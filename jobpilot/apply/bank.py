"""Local, incremental answer bank and the consolidated review queue."""

import json
from datetime import date, timedelta

from . import store
from .questions import similarity

SCOPE = ("company", "platform", "family", "job", "language")
# Values that change with time are asked again after this many days.
VALID = dict(salary=180, start=60, notice=180, currentSalary=180, currentCompany=180, currentRole=180)
NEAR = 0.82


def personalize(norm, job):
    """Company and role names do not make a question new."""
    from ..matching import fold

    for name, token in ((job.get("company"), "{company}"), (job.get("title"), "{role}")):
        name = fold(name or "")
        if len(name) > 2:
            norm = norm.replace(name, token)
    return norm


def value(row):
    return store.unseal(row["answer"]) if row["sealed"] else json.loads(row["answer"])


def allowed(scope, context):
    for key, wanted in scope.items():
        have = context.get(key, "")
        have = have if isinstance(have, (list, tuple)) else [have]
        if str(wanted).casefold() not in {str(h).casefold() for h in have}:
            return False
    return True


def find(db, question, context, today=None):
    """Approved answer to an equivalent question. Narrow scopes come first."""
    today = (today or date.today()).isoformat()
    norm = personalize(question.norm, context.get("job", {}))
    best = None
    rows = db.execute(
        "SELECT * FROM apply_bank WHERE approved=1 AND (normal=? OR intent=? OR intent IN ('unknown','open')) ORDER BY id DESC",
        (norm, question.intent),
    )
    for row in rows:
        if row["expires"] and row["expires"] < today:
            continue
        scope = json.loads(row["scope"])
        if not allowed(scope, context):
            continue
        if row["normal"] == norm:
            score = 1.0
        elif row["category"] == "E" or question.category == "E":
            # A legal statement is reused only for the same wording.
            continue
        else:
            score = similarity(row["normal"], norm)
        if score < NEAR:
            continue
        rank = (len(scope), score, row["id"])
        if best is None or rank > best[0]:
            best = (rank, row)
    if not best:
        return None
    row = best[1]
    db.execute("UPDATE apply_bank SET uses=uses+1 WHERE id=?", (row["id"],))
    return dict(id=row["id"], value=value(row), confidence=best[0][1], question=row["question"])


def learn(db, question, answer, context, *, approved, origin, rule, confidence, scope=None):
    """Record the structure of a question. An inferred answer stays unapproved, so it
    is never reused as if it were a fact."""
    norm = personalize(question.norm, context.get("job", {}))
    if not norm:
        return None
    scope = {k: v for k, v in (scope or {}).items() if k in SCOPE and v}
    sealed = question.category == "E"
    packed = store.seal(answer) if sealed else store.dump(answer)
    packed_scope = json.dumps(scope, sort_keys=True, ensure_ascii=False)
    old = db.execute(
        "SELECT * FROM apply_bank WHERE normal=? AND kind=? AND scope=?",
        (norm, question.kind, packed_scope),
    ).fetchone()
    days = VALID.get(question.intent)
    expires = (date.today() + timedelta(days=days)).isoformat() if days and approved else ""
    if old:
        if old["approved"] and not approved:
            return old["id"]
        history = json.loads(old["corrections"])
        if old["approved"] and value(old) != answer:
            history.append(dict(at=store.now(), answer=None if sealed else value(old), origin=old["origin"], rule=old["rule"]))
        db.execute(
            "UPDATE apply_bank SET answer=?,sealed=?,origin=?,rule=?,confidence=?,at=?,expires=?,approved=?,corrections=? WHERE id=?",
            (packed, int(sealed), origin, rule, confidence, store.now(), expires, int(approved), store.dump(history[-20:]), old["id"]),
        )
        return old["id"]
    return db.execute(
        """INSERT INTO apply_bank(question,normal,lang,category,intent,kind,answer,sealed,origin,rule,confidence,scope,at,expires,approved)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (question.text[:2000], norm[:2000], question.lang, question.category, question.intent, question.kind, packed, int(sealed), origin, rule, confidence, packed_scope, store.now(), expires, int(approved)),
    ).lastrowid


def ask(db, question, reason, context, task=0, draft=""):
    """Add to the review queue once, whatever the number of forms that ask it."""
    norm = personalize(question.norm, context.get("job", {}))
    row = db.execute("SELECT id FROM apply_review WHERE normal=? AND kind=?", (norm, question.kind)).fetchone()
    if row is None:
        for other in db.execute(
            "SELECT id,normal FROM apply_review WHERE status='open' AND kind=? AND intent=?", (question.kind, question.intent)
        ):
            if question.category != "E" and similarity(other["normal"], norm) >= NEAR:
                row = other
                break
    if row is None:
        ident = db.execute(
            "INSERT INTO apply_review(normal,kind,question,options,lang,category,intent,reason,draft,at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (norm[:2000], question.kind, question.text[:2000], store.dump(list(question.options)[:200]), question.lang, question.category, question.intent, reason, draft or "", store.now()),
        ).lastrowid
    else:
        ident = row["id"]
        db.execute("UPDATE apply_review SET status='open' WHERE id=? AND status!='open'", (ident,))
    if task:
        db.execute("INSERT OR IGNORE INTO apply_waiting VALUES(?,?)", (ident, task))
    return ident


def pending(db, limit=200):
    return [
        dict(row) | dict(options=json.loads(row["options"]))
        for row in db.execute(
            """SELECT r.*,count(w.task) AS tasks,max(t.company) AS company,max(t.title) AS title
               FROM apply_review r LEFT JOIN apply_waiting w ON w.review=r.id
               LEFT JOIN apply_task t ON t.id=w.task
               WHERE r.status='open' GROUP BY r.id ORDER BY tasks DESC,r.id LIMIT ?""",
            (limit,),
        )
    ]


def entries(db, before=0, limit=60, text=""):
    rows = db.execute(
        """SELECT * FROM apply_bank WHERE (?=0 OR id<?) AND (?='' OR question LIKE ?)
           ORDER BY id DESC LIMIT ?""",
        (before, before, text, "%" + text + "%", limit + 1),
    ).fetchall()
    return dict(
        items=[
            {k: r[k] for k in ("id", "question", "lang", "category", "intent", "kind", "origin", "rule", "confidence", "at", "expires", "approved", "uses")}
            | dict(answer=value(r), scope=json.loads(r["scope"]), corrections=json.loads(r["corrections"]))
            for r in rows[:limit]
        ],
        more=len(rows) > limit,
    )


