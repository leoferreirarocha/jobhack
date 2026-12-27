"""Persistent campaign queue: states, identity, limits per domain, recovery, progress."""

import json
import random
import re
import time
from datetime import date
from hashlib import sha256
from urllib.parse import urlsplit

from .. import delivery, signals
from . import store

STATES = {
    "found": ("Found", "Encontrada"),
    "eligible": ("Eligible", "Elegível"),
    "preparing": ("Preparing", "Preparando"),
    "ready": ("Ready", "Pronta"),
    "waiting": ("Waiting to run", "Aguardando execução"),
    "navigating": ("Opening page", "Navegando"),
    "reading": ("Reading form", "Interpretando"),
    "answering": ("Answering", "Respondendo"),
    "filling": ("Filling in", "Preenchendo"),
    "validating": ("Checking", "Validando"),
    "submitting": ("Submitting", "Submetendo"),
    "confirmed": ("Confirmed", "Confirmada"),
    "smtp": ("Accepted by SMTP", "Aceita pelo SMTP"),
    "review": ("Needs review", "Revisão necessária"),
    "auth": ("Needs sign-in", "Autenticação necessária"),
    "blocked": ("Blocked by portal", "Bloqueada pelo portal"),
    "retry": ("Waiting to retry", "Aguardando nova tentativa"),
    "failed": ("Failed", "Falha definitiva"),
    "uncertain": ("Uncertain result", "Resultado incerto"),
    "duplicate": ("Duplicate", "Duplicada"),
    "ineligible": ("Not eligible", "Inelegível"),
}
ACTIVE = ("preparing", "navigating", "reading", "answering", "filling", "validating", "submitting")
READY = ("eligible", "ready", "waiting", "retry")
DONE = ("confirmed", "smtp", "failed", "duplicate", "ineligible")
HELP = ("review", "auth", "blocked", "uncertain")
SENT = ("confirmed", "smtp", "submitting", "uncertain")
STEPS = dict(preparing=1, navigating=2, reading=3, answering=3, filling=4, validating=5, submitting=6, confirmed=6, smtp=6)
# Seconds between applications: same domain, same platform, any.
SPEEDS = {
    "conservative": (180, 90, 45),
    "balanced": (90, 40, 15),
    "intensive": (45, 20, 5),
}
FLOOR = (15, 8, 2)
BREAKER = 3
DEFAULTS = dict(
    minScore=0, limit=0, daily=0, emails=False, portals=True, platforms=[],
    speed="balanced", interval=[90, 40, 15], document="adapted", letters=False,
    visible=True, assist=10, attempts=3, pilot=0, screenshots=False,
    follow=False, cleanup="light",
)


def options(data):
    out = {k: data.get(k, v) for k, v in DEFAULTS.items()}
    for key, top in (("minScore", 100), ("limit", 100000), ("daily", 5000), ("assist", 60), ("attempts", 8), ("pilot", 50)):
        out[key] = int(out[key] or 0)
        if not 0 <= out[key] <= top:
            raise ValueError("Check the campaign limits.")
    out["attempts"] = max(1, out["attempts"])
    for key in ("emails", "portals", "letters", "visible", "screenshots", "follow"):
        out[key] = out[key] is True
    # The pilot has a fixed size. Filters are the ones authorized at the start.
    out["follow"] = out["follow"] and not out["pilot"]
    if isinstance(data.get("filters"), dict):
        out["filters"] = data["filters"]
    if out["speed"] not in (*SPEEDS, "custom"):
        raise ValueError("Choose a speed.")
    if out["cleanup"] not in ("light", "all", "keep"):
        raise ValueError("Choose what to do with the resumes.")
    if out["document"] not in ("adapted", "base"):
        raise ValueError("Choose the resume to attach.")
    if out["speed"] == "custom":
        values = [int(v) for v in list(out["interval"])[:3]]
        if len(values) != 3 or any(v > 86400 for v in values):
            raise ValueError("Check the intervals.")
        out["interval"] = [max(v, f) for v, f in zip(values, FLOOR)]
    else:
        out["interval"] = list(SPEEDS[out["speed"]])
    if not isinstance(out["platforms"], list) or len(out["platforms"]) > 40:
        raise ValueError("Check the platforms.")
    out["platforms"] = [str(p)[:40] for p in out["platforms"]]
    if not (out["emails"] or out["portals"]):
        raise ValueError("Choose at least one channel.")
    return out


# ------------------------------------------------------------------ identity


def role_key(job):
    """Same employer, role and place. Used to recognize mirrors and reposts."""
    place = signals.normal(job.get("location") or "").split(" ")[0]
    return sha256("|".join((signals.employer(job["company"]), signals.role(job["title"]), place)).encode()).hexdigest()


def identity(job, ats=None):
    """The posting, never the document attached to it."""
    if ats and ats.get("id"):
        return ":".join(("ats", ats["platform"], fold_org(ats.get("org")), str(ats["id"]).lower()))
    link = signals.url_key(job.get("url"))
    return "url:" + link if link else "job:" + job["id"]


def fold_org(value):
    return re.sub(r"[^a-z0-9]+", "", (value or "").lower())


def submitted(db, ident, link, task=0):
    """An application already sent in any campaign, whatever resume it used."""
    marks = ",".join("?" * len(SENT))
    row = db.execute(
        f"SELECT id,company,title,url,platform,finished,state FROM apply_task WHERE id!=? AND state IN ({marks}) AND identity=? LIMIT 1",
        (task, *SENT, ident),
    ).fetchone()
    if row:
        return dict(row) | dict(exact=True)
    row = db.execute(
        f"""SELECT id,company,title,url,platform,finished,state FROM apply_task WHERE id!=? AND state IN ({marks}) AND link=?
            AND (finished='' OR julianday('now')-julianday(substr(finished,1,10))<=90) LIMIT 1""",
        (task, *SENT, link),
    ).fetchone()
    return dict(row) | dict(exact=False) if row else None


# ------------------------------------------------------------------ campaigns


def create(db, name, opts, rows, identify):
    """rows: iterable of job dicts. Inserted in batches, never all in memory."""
    ident = db.execute(
        "INSERT INTO apply_campaign(name,status,options,created) VALUES(?,?,?,?)",
        (name[:80] or "Campaign", "draft", store.dump(opts), store.now()),
    ).lastrowid
    if not insert(db, ident, opts, rows, identify):
        raise ValueError("No jobs match the campaign settings.")
    return ident


def extend(db, row, rows, identify):
    """New jobs for a running campaign. Known ones are ignored, the total limit is kept."""
    have = db.execute("SELECT count(*) FROM apply_task WHERE campaign=?", (row["id"],)).fetchone()[0]
    limit = row["options"]["limit"]
    if limit and have >= limit:
        return 0
    known = {r[0] for r in db.execute("SELECT job FROM apply_task WHERE campaign=?", (row["id"],))}
    fresh = (job for job in rows if job["id"] not in known)
    return insert(db, row["id"], row["options"] | dict(limit=limit and limit - have), fresh, identify)


def insert(db, ident, opts, rows, identify):
    batch, total = [], 0

    def flush():
        db.executemany(
            """INSERT OR IGNORE INTO apply_task(campaign,job,identity,link,company,title,location,url,platform,channel,domain,state)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,'found')""",
            batch,
        )
        batch.clear()

    for job in rows:
        ats = identify(job.get("url") or "")
        channel = "portal"
        if opts["emails"] and job.get("recipient"):
            channel = "email"
        host = urlsplit(job.get("url") or "").hostname or ""
        if channel == "email":
            ats, host = dict(platform="email", id="", org=""), "smtp"
        batch.append((
            ident, job["id"], identity(job, ats if channel == "portal" else None), role_key(job), job["company"][:130],
            job["title"][:260], (job.get("location") or "")[:300], job.get("url") or "",
            ats["platform"], channel, host,
        ))
        total += 1
        if len(batch) == 500:
            flush()
        if opts["limit"] and total >= opts["limit"]:
            break
    flush()
    return total


def campaign(db, ident=0):
    row = db.execute(
        "SELECT * FROM apply_campaign WHERE id=?" if ident else "SELECT * FROM apply_campaign ORDER BY status IN ('running','paused') DESC,id DESC LIMIT 1",
        (ident,) if ident else (),
    ).fetchone()
    return dict(row) | dict(options=json.loads(row["options"])) if row else None


def running(db):
    row = db.execute("SELECT id FROM apply_campaign WHERE status='running' ORDER BY id LIMIT 1").fetchone()
    return campaign(db, row[0]) if row else None


def control(db, ident, action, reason=""):
    row = campaign(db, ident)
    if not row:
        raise ValueError("Campaign not found.")
    status = row["status"]
    allowed = dict(start=("draft",), resume=("paused",), pause=("running",), cancel=("draft", "running", "paused"))
    if status not in allowed[action]:
        raise ValueError("This action is not available now.")
    if action in ("start", "resume"):
        other = running(db)
        if other and other["id"] != ident:
            raise ValueError("Pause the other campaign first.")
    target = dict(start="running", resume="running", pause="paused", cancel="cancelled")[action]
    db.execute(
        "UPDATE apply_campaign SET status=?,reason=?,started=CASE WHEN started='' AND ?='running' THEN ? ELSE started END,finished=CASE WHEN ?='cancelled' THEN ? ELSE finished END WHERE id=?",
        (target, reason, target, store.now(), target, store.now(), ident),
    )
    return target


# ------------------------------------------------------------------ transitions


def move(db, task, state, note="", **columns):
    """One transaction per step: state, columns and history always agree."""
    if state not in STATES:
        raise ValueError("Unknown state.")
    columns = dict(columns, state=state, touched=time.time())
    if state in STEPS:
        columns.setdefault("step", STEPS[state])
    if state in DONE or state == "uncertain":
        columns.setdefault("finished", store.now())
    if state not in ACTIVE:
        columns.setdefault("owner", "")
    if note or state in DONE + HELP + ("retry",):
        columns.setdefault("reason", note)
    row = db.execute("SELECT campaign FROM apply_task WHERE id=?", (task,)).fetchone()
    names = ",".join(k + "=?" for k in columns)
    db.execute(f"UPDATE apply_task SET {names} WHERE id=?", (*columns.values(), task))
    db.execute(
        "INSERT INTO apply_event(campaign,task,at,state,note) VALUES(?,?,?,?,?)",
        (row["campaign"], task, store.now(), state, note[:300]),
    )


def checkpoint(db, task, **values):
    row = db.execute("SELECT checkpoint FROM apply_task WHERE id=?", (task,)).fetchone()
    db.execute(
        "UPDATE apply_task SET checkpoint=?,touched=? WHERE id=?",
        (store.dump(json.loads(row[0]) | values), time.time(), task),
    )


def load(db, ident):
    row = db.execute("SELECT * FROM apply_task WHERE id=?", (ident,)).fetchone()
    if not row:
        raise ValueError("Task not found.")
    return unpack(row)


def unpack(row):
    return dict(row) | {k: json.loads(row[k]) for k in ("checkpoint", "timing", "evidence")}


def recover(db):
    """Called once by the only runner. A task interrupted after the submit click is
    never repeated: it becomes uncertain and has to be reconciled."""
    done = dict(resumed=0, uncertain=0)
    marks = ",".join("?" * len(ACTIVE))
    for row in db.execute(f"SELECT id,state,submitted_at FROM apply_task WHERE state IN ({marks})", ACTIVE).fetchall():
        if row["submitted_at"]:
            move(db, row["id"], "uncertain", "interrupted-after-submit")
            done["uncertain"] += 1
        else:
            move(db, row["id"], "waiting", "interrupted")
            done["resumed"] += 1
    return done


def claim(db, task, owner):
    """Atomic. Two executions can never hold the same application."""
    marks = ",".join("?" * len(READY))
    return db.execute(
        f"UPDATE apply_task SET owner=?,touched=?,attempts=attempts+1 WHERE id=? AND owner='' AND state IN ({marks})",
        (owner, time.time(), task, *READY),
    ).rowcount == 1


# ------------------------------------------------------------------ limits


def keys_of(task):
    """Unrelated employer sites share no limit, so "generic" is not one platform."""
    host = "d:" + task["domain"]
    return host, host if task["platform"] == "generic" else "p:" + task["platform"]


def domain(db, key):
    row = db.execute("SELECT * FROM apply_domain WHERE domain=?", (key,)).fetchone()
    return dict(row) if row else dict(domain=key, last=0, blocked=0, failures=0, opened=0, reason="")


def put_domain(db, row):
    db.execute(
        "INSERT OR REPLACE INTO apply_domain VALUES(:domain,:last,:blocked,:failures,:opened,:reason)", row
    )


def started(db, task, moment=None):
    for key in keys_of(task):
        put_domain(db, domain(db, key) | dict(last=moment or time.time()))


def backoff(attempt, base=60, top=6 * 3600, chance=random.random):
    """Exponential with full jitter over the upper half."""
    delay = min(top, base * 2 ** max(0, attempt - 1))
    return delay * (0.5 + chance() / 2)


def retry_after(value, moment=None):
    """Seconds from a Retry-After header, as a number or an HTTP date."""
    value = (value or "").strip()
    if value.isdigit():
        return min(int(value), 7 * 86400)
    try:
        from email.utils import parsedate_to_datetime

        return max(0, min(parsedate_to_datetime(value).timestamp() - (moment or time.time()), 7 * 86400))
    except (TypeError, ValueError):
        return 0


def limited(db, task, seconds, reason="rate-limit"):
    """The portal asked for a pause: applies to the domain and to its platform."""
    until = time.time() + seconds
    for key in keys_of(task):
        row = domain(db, key)
        put_domain(db, row | dict(blocked=max(row["blocked"], until), reason=reason))


def outcome(db, task, ok, reason=""):
    """Circuit breaker. Repeated failures pause the platform, not the campaign."""
    key = keys_of(task)[1]
    row = domain(db, key)
    if ok:
        put_domain(db, row | dict(failures=0, opened=0, blocked=0, reason=""))
        return False
    row["failures"] += 1
    if row["failures"] >= BREAKER:
        row["opened"] += 1
        # An unexpected page structure does not heal alone: wait for the user.
        forever = reason == "layout" or row["opened"] >= 5
        row.update(
            failures=0,
            blocked=2e12 if forever else time.time() + backoff(row["opened"], 900),
            reason=reason or "failures",
        )
        put_domain(db, row)
        return True
    put_domain(db, row)
    return False


def release(db, key):
    put_domain(db, domain(db, key) | dict(blocked=0, failures=0, opened=0, reason=""))


ENTRY = ("login", "login-refused", "account")


def signed(db, task):
    """The portal let an application through: the others that waited for the same
    sign-in get another turn."""
    from .logins import SHARED

    column = "platform" if task["platform"] in SHARED else "domain"
    return again(db, f"{column}=?", (task[column],))


def entered(db, host):
    """The person opened a portal to sign in, or saved its account."""
    from .logins import SHARED, belongs

    platform = next((k for k, d in SHARED.items() if belongs(host, d)), "")
    if platform:
        return again(db, "platform=?", (platform,))
    return again(db, "(domain=? OR json_extract(checkpoint,'$.site')=? OR json_extract(checkpoint,'$.site') LIKE ?)", (host, host, "%." + host))


def again(db, rule, values):
    rows = db.execute(f"SELECT id FROM apply_task WHERE state='auth' AND submitted_at='' AND reason IN (?,?,?) AND {rule}", (*ENTRY, *values)).fetchall()
    for row in rows:
        move(db, row["id"], "waiting", "resolved", next_at=0, attempts=0)
    return len(rows)


def next_task(db, ident, interval, moment=None):
    """(task, wait). Skips paused domains so one portal never stops the others."""
    moment = moment or time.time()
    marks = ",".join("?" * len(READY))
    row = db.execute(
        f"""SELECT t.platform,t.domain,max(min(t.next_at),
              coalesce(max(d.last),0)+?,coalesce(max(p.last),0)+?,
              coalesce(max(d.blocked),0),coalesce(max(p.blocked),0)) AS due, min(t.id) AS first
            FROM apply_task t LEFT JOIN apply_domain d ON d.domain='d:'||t.domain
            LEFT JOIN apply_domain p ON p.domain='p:'||t.platform
            WHERE t.campaign=? AND t.owner='' AND t.state IN ({marks})
            GROUP BY t.platform,t.domain ORDER BY max(due,?),first LIMIT 1""",
        (interval[0], interval[1], ident, *READY, moment),
    ).fetchone()
    if not row:
        return None, None
    due = row["due"]
    if due > moment:
        return None, due - moment
    # Oldest ready task of that domain, honouring its own retry time.
    task = db.execute(
        f"SELECT * FROM apply_task WHERE campaign=? AND owner='' AND state IN ({marks}) AND platform=? AND domain=? AND next_at<=? ORDER BY next_at,id LIMIT 1",
        (ident, *READY, row["platform"], row["domain"], moment),
    ).fetchone()
    return (unpack(task), 0) if task else (None, 1)


def sent_today(db, ident):
    return db.execute(
        "SELECT count(*) FROM apply_task WHERE campaign=? AND submitted_at LIKE ?",
        (ident, date.today().isoformat() + "%"),
    ).fetchone()[0]


# ------------------------------------------------------------------ screening


def screen(db, ident, opts, *, limit=200, jobs=None):
    """Found -> waiting, duplicate or ineligible, in small batches."""
    rows = db.execute(
        "SELECT * FROM apply_task WHERE campaign=? AND state='found' ORDER BY id LIMIT ?", (ident, limit)
    ).fetchall()
    if not rows:
        return 0
    prior = jobs if jobs is not None else signals.history(db)
    for row in rows:
        source = db.execute("SELECT body,active FROM jobs WHERE id=?", (row["job"],)).fetchone()
        if not source:
            move(db, row["id"], "ineligible", "closed")
            continue
        job = json.loads(source["body"])
        reason = eligibility(job, row, opts, bool(source["active"]))
        if reason:
            move(db, row["id"], "ineligible", reason)
            continue
        same = db.execute(
            "SELECT id FROM apply_task WHERE campaign=? AND id<? AND identity=? AND state!='ineligible' LIMIT 1",
            (ident, row["id"], row["identity"]),
        ).fetchone()
        mirror = same or db.execute(
            "SELECT id FROM apply_task WHERE campaign=? AND id<? AND link=? AND platform!=? AND state NOT IN ('ineligible','duplicate') LIMIT 1",
            (ident, row["id"], row["link"], row["platform"]),
        ).fetchone()
        if mirror and not distinct(db, job, mirror["id"]):
            move(db, row["id"], "duplicate", "same-posting" if same else "mirror")
            continue
        earlier = submitted(db, row["identity"], row["link"], row["id"])
        if earlier and not distinct(db, job, earlier["id"]):
            move(db, row["id"], "duplicate", "already-applied" if earlier["exact"] else "repost")
            continue
        hit = signals.duplicate(job, prior)
        if hit:
            move(db, row["id"], "duplicate", "already-applied" if hit["exact"] else "possible-repost")
            continue
        move(db, row["id"], "eligible")
    return len(rows)


def distinct(db, job, task):
    other = db.execute("SELECT job FROM apply_task WHERE id=?", (task,)).fetchone()
    return bool(other and db.execute(
        "SELECT 1 FROM distinct_jobs WHERE id IN (?,?)",
        (job["id"] + "|" + other["job"], other["job"] + "|" + job["id"]),
    ).fetchone())


def eligibility(job, row, opts, active):
    if not active:
        return "closed"
    if job.get("teaser") or job.get("stale"):
        return "stale"
    if row["channel"] == "portal":
        if not opts["portals"]:
            return "channel-off"
        if urlsplit(job.get("url") or "").scheme not in ("https", "http") or not row["domain"]:
            return "no-link"
        if re.search(r"(?:^|\.)(?:linkedin|indeed|glassdoor)\.", row["domain"]):
            # Aggregators forbid automation; the employer's own page is required.
            return "aggregator"
        if opts["platforms"] and row["platform"] not in opts["platforms"]:
            return "platform-off"
    elif not delivery.recipient(job):
        return "no-address"
    if re.search(r"deposito|pagamento antecipado|taxa de inscricao|application fee|upfront payment", signals.fold(job.get("text", ""))):
        return "payment-request"
    return ""


# ------------------------------------------------------------------ progress


def progress(db, ident, moment=None):
    moment = moment or time.time()
    row = campaign(db, ident)
    if not row:
        return None
    states = dict(db.execute("SELECT state,count(*) FROM apply_task WHERE campaign=? GROUP BY state", (ident,)))
    count = lambda names: sum(states.get(n, 0) for n in names)
    total = sum(states.values())
    done = count(DONE)
    reasons = dict(db.execute(
        "SELECT reason,count(*) FROM apply_task WHERE campaign=? AND state IN ('ineligible','failed') GROUP BY reason", (ident,)
    ))
    closed = reasons.get("closed", 0)
    natures = {r[0]: r[1] for r in db.execute(
        "SELECT rule,count(*) FROM apply_answer WHERE task IN (SELECT id FROM apply_task WHERE campaign=?) GROUP BY rule", (ident,)
    )}
    prepared = db.execute("SELECT count(*) FROM apply_task WHERE campaign=? AND digest!=''", (ident,)).fetchone()[0]
    active = db.execute(
        f"SELECT * FROM apply_task WHERE campaign=? AND state IN ({','.join('?' * len(ACTIVE))}) ORDER BY touched DESC LIMIT 1", (ident, *ACTIVE)
    ).fetchone()
    from .answers import RULES

    kinds = {}
    for rule, amount in natures.items():
        kind = RULES.get(rule, ("fact",))[0]
        kinds[kind] = kinds.get(kind, 0) + amount
    out = dict(
        id=ident, name=row["name"], status=row["status"], reason=row["reason"], options=row["options"],
        created=row["created"], started=row["started"], finished=row["finished"],
        total=total, done=done, percent=round(100 * done / total, 2) if total else 0,
        touched=total - states.get("found", 0) - states.get("eligible", 0) - states.get("waiting", 0) - done,
        states=states,
        counters=dict(
            found=total,
            eligible=total - states.get("found", 0) - states.get("ineligible", 0) - states.get("duplicate", 0),
            documents=prepared,
            questions=sum(v for k, v in natures.items() if k != "document"),
            bank=natures.get("bank", 0),
            composed=kinds.get("composed", 0),
            inferred=kinds.get("inference", 0) + kinds.get("assumption", 0),
            fallback=sum(natures.get(r, 0) for r in ("fallback-listed", "absent-zero", "minimum-policy", "favorable", "posting", "estimated", "salary-estimated", "decline")),
            confirmed=states.get("confirmed", 0),
            smtp=states.get("smtp", 0),
            waiting=count(READY) + states.get("found", 0),
            help=count(("review", "auth", "blocked")),
            duplicates=states.get("duplicate", 0),
            closed=closed,
            ineligible=states.get("ineligible", 0) - closed,
            failed=states.get("failed", 0),
            uncertain=states.get("uncertain", 0),
        ),
        current=current(unpack(active)) if active else None,
        recent=[
            dict(r) for r in db.execute(
                """SELECT e.at,e.state,e.note,t.id AS task,t.company,t.title,t.platform FROM apply_event e JOIN apply_task t ON t.id=e.task
                   WHERE e.id IN (SELECT id FROM apply_event WHERE campaign=? ORDER BY id DESC LIMIT 300)
                   AND e.state IN ('confirmed','smtp','failed','review','auth','blocked','uncertain','retry','duplicate','ineligible')
                   ORDER BY e.id DESC LIMIT 8""",
                (ident,),
            )
        ],
        paused=[
            dict(r) for r in db.execute("SELECT domain,blocked,reason FROM apply_domain WHERE blocked>? ORDER BY domain LIMIT 20", (moment,))
        ],
    )
    out["ready"] = db.execute("SELECT count(*) FROM apply_task WHERE campaign=? AND state='review' AND reason='pilot-approval'", (ident,)).fetchone()[0]
    out["eta"] = estimate(db, row, states, moment)
    return out


def current(task):
    point = task["checkpoint"]
    return dict(
        id=task["id"], job=task["job"], company=task["company"], title=task["title"], platform=task["platform"], url=task["url"],
        state=task["state"], step=task["step"], steps=task["steps"], version=task["version"], document=task["document"],
        question=point.get("question", ""), rule=point.get("rule", ""), page=point.get("page", 0),
        updated=time.strftime("%H:%M:%S", time.localtime(task["touched"])),
    )


def estimate(db, row, states, moment):
    """Observed speed only. A range while the sample is small, nothing when blocked."""
    ident, interval = row["id"], row["options"]["interval"]
    left = {r[0]: (r[1], r[2]) for r in db.execute(
        f"SELECT platform,count(*),count(DISTINCT domain) FROM apply_task WHERE campaign=? AND state IN ({','.join('?' * (len(READY) + len(ACTIVE)))}) GROUP BY platform",
        (ident, *READY, *ACTIVE),
    )}
    pending = states.get("found", 0)
    waiting = sum(n for n, _ in left.values())
    if row["status"] == "paused":
        return dict(state="paused")
    if not waiting and not pending and row["options"].get("follow") and not any(states.get(s) for s in HELP):
        return dict(state="watching")
    if not waiting and not pending:
        return dict(state="help" if any(states.get(s) for s in HELP) else "done")
    seen = {}
    recent = db.execute(
        "SELECT platform,seconds,state FROM apply_task WHERE campaign=? AND seconds>0 ORDER BY touched DESC LIMIT 200", (ident,)
    ).fetchall()
    for r in recent:
        seen.setdefault(r["platform"], []).append(r["seconds"])
    paused = {r["domain"][2:]: r["blocked"] for r in db.execute("SELECT domain,blocked FROM apply_domain WHERE domain LIKE 'p:%' AND blocked>?", (moment,))}
    runnable = {k: v for k, v in left.items() if paused.get(k, 0) < 1e12}
    if left and not runnable and not pending:
        return dict(state="blocked")
    samples = [r["seconds"] for r in recent]
    share = sum(states.get(s, 0) for s in DONE + HELP if s not in ("duplicate", "ineligible"))
    dropped = states.get("duplicate", 0) + states.get("ineligible", 0)
    if pending:
        # Jobs still to be screened follow the proportion observed so far.
        known = sum(states.values()) - pending
        rate = (known - dropped) / known if known else 0.7
        runnable["?"] = (max(1, round(pending * rate)), 1)
    if len(samples) < 3:
        guess = 60
        spread = 1.0
    else:
        samples.sort()
        guess = sum(samples) / len(samples)
        spread = max(0.12, min(1.0, 2.5 / len(samples) ** 0.5))
    work = sum(n * (sum(seen[p]) / len(seen[p]) if len(seen.get(p, ())) >= 3 else guess) for p, (n, _) in runnable.items())
    # The slowest platform sets the floor: its own spacing cannot be shortened.
    spacing = max(
        [max(n * interval[1], n / max(1, hosts) * interval[0]) for p, (n, hosts) in runnable.items() if p != "?"]
        + [sum(n for n, _ in runnable.values()) * interval[2] + work]
    )
    spacing += max([paused[p] - moment for p in runnable if p in paused] or [0])
    daily = row["options"]["daily"]
    if daily:
        spacing = max(spacing, max(0, sum(n for n, _ in runnable.values()) / daily - 1) * 86400)
    return dict(
        state="running", low=round(spacing * (1 - spread * 0.35)), high=round(spacing * (1 + spread)),
        samples=len(samples), average=round(guess), attempted=share,
        waitingHelp=sum(states.get(s, 0) for s in HELP),
    )


def listing(db, ident, *, states=(), before=0, limit=60, text=""):
    marks = ",".join("?" * len(states))
    rows = db.execute(
        f"""SELECT id,job,company,title,location,platform,channel,state,reason,url,version,document,attempts,next_at,submitted_at,finished,touched
            FROM apply_task WHERE campaign=? AND (?=0 OR id<?) {"AND state IN (" + marks + ")" if states else ""}
            AND (?='' OR company LIKE ? OR title LIKE ?) ORDER BY id DESC LIMIT ?""",
        (ident, before, before, *states, text, f"%{text}%", f"%{text}%", limit + 1),
    ).fetchall()
    return dict(items=[dict(r) for r in rows[:limit]], more=len(rows) > limit)


def requeue(db, ident, *, task=0, states=("review", "auth", "blocked", "failed", "retry"), force=False):
    """Give tasks another turn. Submitted or uncertain ones are never included."""
    if set(states) & set(SENT):
        raise ValueError("Submitted applications are never repeated.")
    marks = ",".join("?" * len(states))
    rows = db.execute(
        f"SELECT id,reason FROM apply_task WHERE campaign=? AND (?=0 OR id=?) AND state IN ({marks}) AND submitted_at=''",
        (ident, task, task, *states),
    ).fetchall()
    for row in rows:
        if row["reason"] == "resume-mismatch":
            # The resume may have been corrected: prepare the document again.
            db.execute("UPDATE apply_task SET version=0,document='',digest='' WHERE id=?", (row["id"],))
        move(db, row["id"], "waiting", "requeued", attempts=0, next_at=0, finished="")
    return len(rows)


def answered(db, task):
    """Questions asked only for this application have nothing left to release."""
    alone = [r[0] for r in db.execute("SELECT review FROM apply_waiting WHERE task=? AND review NOT IN (SELECT review FROM apply_waiting WHERE task!=?)", (task, task))]
    db.execute("DELETE FROM apply_waiting WHERE task=?", (task,))
    db.executemany("UPDATE apply_review SET status='stale' WHERE status='open' AND id=?", [(i,) for i in alone])


def reconcile(db, task, result):
    """The candidate checked the portal: applied, or confirmed that nothing arrived."""
    row = load(db, task)
    if result == "applied" and row["state"] not in ("uncertain", *HELP, "failed", *READY) or result != "applied" and row["state"] != "uncertain":
        raise ValueError("This application is not uncertain.")
    if result == "applied":
        move(db, task, "smtp" if row["channel"] == "email" else "confirmed", "confirmed-by-user", submitted_at=row["submitted_at"] or store.now(), next_at=0,
             evidence=store.dump(row["evidence"] | dict(kind="user", at=store.now())))
        answered(db, task)
    elif result == "missing":
        move(db, task, "waiting", "not-received", submitted_at="", attempts=0, next_at=0, finished="")
    else:
        raise ValueError("Choose the result.")
    return load(db, task)
