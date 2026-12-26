"""Local repository, search indexes and application cycles."""

import hashlib
import json
import re
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError

from . import (
    delivery,
    outreach,
    progress,
    archive,
    career,
    paths,
    radar,
    toolkit,
    brazil,
    fit,
    workkit,
    knowledge,
    optimizer,
    searchlab,
    skill_tail,
    campaign,
    outcomes,
    seasons,
    languages,
    companion,
    signals,
    launcher,
    locks,
    apply,
)
from .ranking_cache import Requirements
from .discovery import evidence
from .onepage import tailor, TOO_LONG, MISSING, audit, document
from .catalog import CATALOG, STARTER, GAME_BOARDS
from .games import game_search
from .documents import MAX_TEXT, draft, export_pdf
from .matching import analyze, find, terms
from .sources import DEFAULT_BOARDS, listing, read_board

DEFAULT_FILTERS = dict(
    roles="",
    required="",
    omit="",
    place="Brazil",
    extra="",
    CLT="",
    PJ="",
    modes=[],
    levels=[],
    kinds=[],
    strict=False,
    paid=False,
    equivalent=False,
    newOnly=False,
    untracked=False,
    directGames=False,
    days="",
    minMatch="",
    companies="",
)
DEFAULT_PLAN = dict(
    cadence="off",
    day="MON",
    interval=6,
    time="17:00",
    threshold=60,
    cap=5,
    domains="",
    sender="",
    host="smtp.gmail.com",
    name="",
    send=False,
    reorder=False,
    tailored=False,
    smart=False,
    language="en",
)
TRACK = ["Salva", "Candidatura", "Entrevista", "Proposta", "Encerrada", "Oculta"]
LOCK = Lock()


def encode(data):
    return json.dumps(data, ensure_ascii=False)


def now():
    return datetime.now().isoformat(timespec="seconds")


class Service:
    def __init__(self, folder):
        from .pages import Pages

        self.pages = Pages()
        self.reading = False
        self.requirements = Requirements()
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / "jobpilot.sqlite3"
        with self.connection() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS game_sources(id TEXT PRIMARY KEY,updated TEXT DEFAULT '',error TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS boards(id TEXT PRIMARY KEY, name TEXT, updated TEXT DEFAULT '', error TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,source TEXT,body TEXT, active INTEGER);
            CREATE TABLE IF NOT EXISTS discovery(id TEXT PRIMARY KEY, first_seen TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS active_source ON jobs(source,active);
            CREATE TABLE IF NOT EXISTS track(id TEXT PRIMARY KEY, status TEXT, note TEXT, follow TEXT);
            CREATE TABLE IF NOT EXISTS sent(id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE, at TEXT, status TEXT);
            CREATE TABLE IF NOT EXISTS introductions(address TEXT PRIMARY KEY, at TEXT, company TEXT, title TEXT, status TEXT);
            CREATE TABLE IF NOT EXISTS milestones(day TEXT,action TEXT,points INTEGER,PRIMARY KEY(day,action));
            CREATE TABLE IF NOT EXISTS report_index(id INTEGER PRIMARY KEY, data TEXT);
            CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, at TEXT, data TEXT);
            """)
            db.executescript(
                archive.SCHEMA
                + career.SCHEMA
                + paths.SCHEMA
                + radar.SCHEMA
                + outcomes.SCHEMA
                + apply.store.SCHEMA
            )
            if not self.get(db, "outcomes_v1"):
                outcomes.backfill(db)
                self.put(db, "outcomes_v1", True)
            if not self.get(db, "discovery_v1"):
                db.execute("INSERT OR IGNORE INTO discovery SELECT id,'' FROM jobs")
                self.put(db, "discovery_v1", True)
            if not self.get(db, "ready"):
                db.executemany(
                    "INSERT OR IGNORE INTO boards(id,name) VALUES(?,?)",
                    (DEFAULT_BOARDS | STARTER).items(),
                )
                self.put(db, "ready", True)

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            yield db

    def get(self, db, key, default=None):
        row = db.execute("SELECT value FROM kv WHERE k=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, db, key, value):
        db.execute("INSERT OR REPLACE INTO kv VALUES(?,?)", (key, encode(value)))

    def attachment(self, resume, job, plan, extra=()):
        if plan.get("tailored"):
            lang = plan.get("language", "en")
            out = tailor(
                resume,
                job["title"],
                [(k, 1) for k in job["common"]],
                lang,
                plan.get("style"),
            )
            return skill_tail.finalize(out, job, [], extra, lang, original=resume)
        if plan.get("reorder"):
            resume = draft(resume, job["title"], job["common"], reorder_only=True)
        packet = dict(text=resume, autoSkills=[])
        if plan.get("skillsOnly", not plan.get("send") and not plan.get("reorder")):
            return skill_tail.finalize(
                packet, job, [], extra, plan.get("language", "en")
            )
        return packet

    @staticmethod
    def index_report(db, ident, data):
        summary = dict(
            mode=data["mode"],
            sent=data["sent"],
            scanned=data["scanned"],
            matched=len(data["rows"]),
            warnings=len(data["errors"]),
        )
        db.execute(
            "INSERT OR REPLACE INTO report_index VALUES(?,?)", (ident, encode(summary))
        )

    def state(self):
        with self.connection() as db:
            boards = [
                dict(row)
                for row in db.execute("""SELECT boards.*,
                       (SELECT count(*) FROM jobs WHERE source=boards.id AND active=1) AS total
                       FROM boards ORDER BY name""")
            ]
            for row in db.execute(
                "SELECT id,data FROM reports WHERE id NOT IN (SELECT id FROM report_index)"
            ):
                self.index_report(db, row[0], json.loads(row[1]))
            reports = [
                dict(id=row[0], at=row[1], **json.loads(row[2]))
                for row in db.execute(
                    "SELECT r.id,r.at,i.data FROM reports r JOIN report_index i ON i.id=r.id ORDER BY r.id DESC LIMIT 50"
                )
            ]
            return dict(
                profile=DEFAULT_FILTERS | self.get(db, "profile", {}),
                equipped=self.get(db, "equipped", 0),
                searches=self.get(db, "searches", {}),
                language=self.get(db, "language", "en"),
                settings=progress.options(self.get(db, "settings", {})),
                progress=progress.status(db),
                season=seasons.season(db, self.get(db, "season", {})),
                roster=paths.view(self, db),
                kit=workkit.records(self, db),
                expertise=knowledge.profile(self, db),
                optimization=self.get(db, "optimization", optimizer.DEFAULT),
                tools=toolkit.view(self, db),
                alerts=radar.recent(db),
                catalog=DEFAULT_BOARDS | CATALOG,
                studios=GAME_BOARDS,
                brazil=brazil.INDEX,
                gameUpdate=self.get(db, "gameUpdate", {}),
                introductions=[
                    dict(r)
                    for r in db.execute(
                        "SELECT * FROM introductions ORDER BY at DESC LIMIT 100"
                    )
                ],
                launcher=launcher.status(),
                practiceReviews=self.get(db, "practiceReviews", {}),
                languageBases=languages.bases(self, db),
                displayName=self.get(db, "displayName", ""),
                resume=self.get(db, "resume", ""),
                plan=self.get(db, "plan", DEFAULT_PLAN),
                hasSecret=bool(self.get(db, "secret")),
                boards=boards,
                reports=reports,
                folder=str(self.folder),
                subscribed=self.get(db, "subscription", {}),
            )

    def job(self, db, ident):
        row = db.execute("SELECT body,active FROM jobs WHERE id=?", (ident,)).fetchone()
        if not row:
            raise ValueError("Vaga indisponível. Atualize a lista.")
        job = json.loads(row[0])
        recipient = delivery.recipient(job)
        contacts = signals.contacts(job)
        if recipient and recipient not in contacts:
            contacts.insert(0, recipient)
        return job | dict(
            contacts=contacts,
            active=bool(row[1]),
            recipient=recipient,
            postingLang=languages.posting(job),
            duplicate=signals.duplicate(job, signals.history(db)),
        )

    def save_jobs(self, db, jobs, visibility=1):
        jobs = list(jobs)
        stamp = now()[:10]
        db.executemany(
            "INSERT OR IGNORE INTO discovery VALUES(?,?)",
            [(j["id"], stamp) for j in jobs],
        )
        db.executemany(
            "INSERT OR REPLACE INTO jobs VALUES(?,?,?,?)",
            [(j["id"], j["source"], encode(j), visibility) for j in jobs],
        )

    def search(self, db, profile, tracked=False, version=None, approved=None):
        gaming = (
            version is not None
            and not tracked
            and game_search(terms(profile.get("roles", "")))
        )
        # 0 = inactive, 1 = connected, 2 = game discovery only.
        if tracked:
            where = "t.id IS NOT NULL OR s.id IS NOT NULL"
        else:
            active = "j.active IN (1,2)" if gaming else "j.active=1"
            where = active + " AND COALESCE(t.status,'')!='Oculta'"
        rows = db.execute(
            """SELECT j.body,j.active,t.status,t.note,t.follow,coalesce(b.error,g.error),s.status AS delivery,d.first_seen
                           FROM jobs j LEFT JOIN discovery d ON j.id=d.id LEFT JOIN boards b ON j.source=b.id LEFT JOIN game_sources g ON g.id=j.source
                           LEFT JOIN track t ON j.id=t.id LEFT JOIN sent s ON s.id=j.id WHERE """
            + where
        )
        jobs = [
            json.loads(r[0])
            | dict(
                status=r[2] or "",
                note=r[3] or "",
                follow=r[4] or "",
                stale=bool(r[5]) or not r[1],
                delivery=r[6] or "",
                firstSeen=r[7] or "",
            )
            for r in rows
        ]
        filters = (
            {"affinityMode": profile.get("affinityMode", "equipped")}
            if tracked
            else profile
        )
        base = self.get(db, "resume", "")
        if approved is not None:
            extra = terms(filters.get("extra", ""))
            if "pool" in approved:
                return searchlab.pilot_search(jobs, filters, approved, extra)
            collected = workkit.search_terms(approved["items"], approved["text"], extra)
            return find(
                jobs, filters | dict(minMatch=""), approved["text"], known=collected
            )
        if version is None:
            return find(jobs, filters, base)
        if profile.get("affinityMode") or profile.get("signals"):
            return searchlab.search(
                self,
                db,
                jobs,
                filters,
                version,
                gaming,
                knowledge.extra_terms(
                    terms(profile.get("extra", "")), knowledge.profile(self, db)
                ),
            )
        if version:
            v = archive.lookup(db, version)
            body = career.facts(archive.original(v), v["title"])
        else:
            body = career.facts(base)
        extra = terms(profile.get("extra", ""))
        basic = set(career.positive(body, extra))
        kit = workkit.equipped(self, db)
        known = workkit.search_terms(kit, body, extra) if kit else basic
        result = find(jobs, filters, body, known=known, gaming=gaming)
        if kit:
            for item in result["items"]:
                hits = set(item["common"])
                count = len(hits) + len(item["gaps"])
                if count and item["score"] is not None:
                    item["gain"] = item["score"] - round(
                        100 * len(hits & basic) / count
                    )
        return result

    def action(self, cmd, data):
        if cmd.startswith("apply"):
            return apply.center.action(self, cmd, data)
        if cmd == "searchPage":
            return self.pages.read(data)
        if cmd in companion.ACTIONS:
            return companion.action(self, cmd, data, now)
        if cmd in ("outcomes", "season"):
            with self.connection() as db:
                if cmd == "outcomes":
                    return outcomes.history(db)
                if "reward" in data:
                    return seasons.reward(self, db, data)
                if "goals" in data:
                    return seasons.configure(self, db, data)
                return seasons.season(db, self.get(db, "season", {}))
        if cmd == "chapter":
            with self.connection() as db:
                campaign.claim(db, int(data["number"]))
                return dict(progress=progress.status(db), roster=paths.view(self, db))
        if cmd == "distinctJob":
            with self.connection() as db:
                j = self.job(db, data["id"])
                if j.get("duplicate") and not j["duplicate"]["exact"]:
                    db.execute(
                        "INSERT OR IGNORE INTO distinct_jobs VALUES(?)",
                        (j["id"] + "|" + j["duplicate"]["id"],),
                    )
                return {}
        if cmd == "confirmSkills":
            with self.connection() as db:
                from .matching import fold as normalize_skill
                import re as skill_re

                labels = knowledge.validate(data["skills"])
                text = data["text"]
                if not text or len(text) > 65000:
                    raise ValueError("Invalid resume.")
                names = knowledge.validate([*knowledge.profile(self, db), *labels])
                body, title, items = skill_tail.split(text)
                blocked = knowledge.denied(text, labels)
                if any(set(skill_tail.extract(x, labels)) & blocked for x in labels):
                    raise ValueError("Resolve conflicting skills first.")
                existing = normalize_skill(" | ".join(items))
                skill_tail.append_list(
                    items,
                    [
                        x
                        for x in labels
                        if normalize_skill(x)
                        not in {
                            normalize_skill(t.strip().lstrip("- "))
                            for t in skill_re.split("[,;|·•]", existing)
                        }
                    ],
                )
                updated = "\n".join(
                    [
                        body,
                        title
                        or (
                            "Habilidades" if data.get("language") == "pt" else "Skills"
                        ),
                        *items,
                    ]
                )
                if len(updated) > 65000:
                    raise ValueError("Review document length.")
                self.put(db, "expertise", names)
                return dict(profile=names, text=updated)
        if cmd == "expertise":
            with self.connection() as db:
                names = knowledge.validate(data.get("skills"))
                self.put(db, "expertise", names)
                return names
        if cmd == "optimization":
            with self.connection() as db:
                settings = optimizer.options(data)
                self.put(db, "optimization", settings)
                return settings
        if cmd == "contactFacts":
            with self.connection() as db:
                job = self.job(db, data["id"])
                src = workkit.material(self, db)
                extra = terms(self.get(db, "profile", {}).get("extra", ""))
                from .requirements import expand

                weights = dict(expand(fit.priorities(job, extra)))
                expanded, _ = workkit.append(
                    src["text"], src["items"], "en", weights, extra
                )
                rows = fit.evidence(expanded, extra)
                examples = [
                    (sum(weights.get(k, 0) for k in keys), line.removeprefix("- "))
                    for keys, line, proof, *_ in rows
                    if proof
                    and line.startswith("- ")
                    and not fit.CONTACT.search(line)
                    and len(line) <= 250
                    and keys.intersection(weights)
                ]
                return dict(
                    examples=[
                        line for _, line in sorted(set(examples), reverse=True)[:6]
                    ]
                )
        if cmd == "kit":
            with self.connection() as db:
                return workkit.change(self, db, data)
        if cmd == "evaluate":
            market = data["market"]
            if len(market) > 80 or len(data["text"]) > 65000:
                raise ValueError("Invalid analysis.")
            # Editor and generated PDF must measure the same visible text.
            body = data["text"]
            score = fit.inspect(
                body, market, data.get("extra", []), data.get("title", "")
            )
            if data.get("refreshTrace") is True:
                from .narrative import review

                trace = {}
                raw = data.get("referenceText", "")[:65000]
                baseline = fit.inspect(
                    raw, market, data.get("extra", []), data.get("title", "")
                )
                review(body, baseline, score, trace, data.get("extra", []))
                return dict(
                    after=score,
                    summary=trace,
                    edits=fit.draft_changes(raw, data["text"], baseline, score),
                )
            return score
        if cmd == "posting":
            return brazil.hydrate(self, data["id"])
        if cmd == "practiceReview":
            from datetime import date, timedelta

            with self.connection() as db:
                group = self.get(db, "activeClass", "")
                if group != data.get("hero"):
                    raise ValueError("Reload the current career.")
                key = group + ":" + str(data["topic"])[:120]
                items = self.get(db, "practiceReviews", {})
                if data.get("clear"):
                    items.pop(key, None)
                else:
                    items[key] = dict(
                        variant=int(bool(data.get("variant"))),
                        due=(date.today() + timedelta(days=3)).isoformat(),
                        note=str(data.get("note", ""))[:300],
                    )
                self.put(db, "practiceReviews", items)
                return items
        if cmd == "career":
            with self.connection() as db:
                return paths.action(self, db, data, DEFAULT_FILTERS)
        if cmd == "toolkit":
            return toolkit.action(self, data)
        if cmd in ("deck", "equipResume", "skill", "week", "notes"):
            with self.connection() as db:
                if cmd == "skill":
                    return career.unlock(db, data.get("branch"), int(data["index"]))
                if cmd == "week":
                    return career.weekly(self, db, data)
                if cmd == "notes":
                    return {
                        "items": [
                            dict(r) | {"term": json.loads(r["targets"])[r["slot"]][0]}
                            for r in db.execute(
                                "SELECT n.*, w.targets FROM learning_notes n JOIN practice_week w ON w.monday=n.monday ORDER BY n.monday DESC, n.slot"
                            )
                        ]
                    }
                if cmd == "equipResume":
                    number = int(data["num"])
                    if number:
                        archive.lookup(db, number)
                    self.put(db, "equipped", number)
                    return {}
                return searchlab.deck(self, db)

        if cmd in ("versions", "version", "archivePdf", "forgetVersion", "saveVersion"):
            with self.connection() as db:
                if cmd == "versions":
                    return archive.listing(db, data)
                if cmd == "forgetVersion":
                    db.execute("PRAGMA secure_delete=ON")
                    num = int(data["num"])
                    if (
                        num <= 0
                        or not db.execute(
                            "SELECT 1 FROM versions WHERE num=?", (num,)
                        ).fetchone()
                    ):
                        raise ValueError("This version no longer exists.")
                    for (key,) in db.execute(
                        "SELECT k FROM kv WHERE k LIKE 'desk:%'"
                    ).fetchall():
                        desk = self.get(db, key, {})
                        if desk.get("version") == num:
                            self.put(db, key, desk | dict(version=0))
                    approved = self.get(db, "approvedKit", {})
                    if int(data["num"]) in [
                        approved.get("version"),
                        *(d["version"] for d in approved.get("pool", [])),
                        *self.get(db, "plan", {}).get("approvedIds", []),
                    ]:
                        plan = self.get(db, "plan", DEFAULT_PLAN.copy())
                        self.put(
                            db,
                            "plan",
                            plan
                            | dict(
                                send=False, smart=False, optimizer=False, approvedIds=[]
                            ),
                        )
                        self.put(db, "approvedKit", {})
                    self.put(
                        db,
                        "languageBases",
                        {
                            k: v
                            for k, v in languages.bases(self, db).items()
                            if v != num
                        },
                    )
                    db.execute(
                        "DELETE FROM version_posting WHERE num=?", (int(data["num"]),)
                    )
                    db.execute("DELETE FROM versions WHERE num=?", (int(data["num"]),))
                    if self.get(db, "equipped", 0) == int(data["num"]):
                        self.put(db, "equipped", 0)
                    return {}
                if cmd == "saveVersion":
                    if data["id"].startswith("role:"):
                        src = db.execute(
                            "SELECT title FROM versions WHERE job=? LIMIT 1",
                            (data["id"],),
                        ).fetchone()
                        if not src:
                            raise ValueError("This version no longer exists.")
                        job = dict(id=data["id"], company="", title=src[0])
                    else:
                        job = self.job(db, data["id"])
                    saved = archive.save(db, job, data, now())
                    if "text" in job:
                        db.execute(
                            "INSERT OR IGNORE INTO version_posting VALUES(?,?)",
                            (saved["num"], encode(job)),
                        )
                    progress.award(db, "archive")
                    return saved
                row = archive.lookup(db, data["num"], cmd == "archivePdf")
                if cmd == "version":
                    snap = db.execute(
                        "SELECT body FROM version_posting WHERE num=?", (data["num"],)
                    ).fetchone()
                    if snap:
                        row["postingSnapshot"] = json.loads(snap[0])
                if cmd == "version" and data.get("editCopy") is True:
                    return skill_tail.upgrade_copy(row)
                return row
        if cmd == "queue":
            return self.cycle("queue")
        if cmd == "dispatch":
            picks = data.get("tickets")
            if (
                not data.get("confirm") is True
                or not isinstance(picks, list)
                or not 1 <= len(picks) <= 500
            ):
                raise ValueError("Review your selection.")
            return self.cycle("selected", set(picks))
        if cmd == "practice":
            with self.connection() as db:
                progress.award(db, "practice")
                tier = data.get("tier", 1)
                if tier in (2, 3, 4):
                    career.once(db, "duel_" + str(tier), 10 * tier)
                if data.get("job"):
                    self.job(db, data["job"])
                    career.once(db, "boss_" + data["job"], 30)
                return {"progress": progress.status(db), "roster": paths.view(self, db)}
        if cmd == "audit":
            result = audit(data["text"], data.get("style"))
            if not result["error"]:
                with self.connection() as db:
                    progress.award(db, "audit")
            return result
        if cmd in ("settings", "progress"):
            with self.connection() as db:
                settings = progress.options(self.get(db, "settings", {}))
                if cmd == "settings":
                    settings = progress.options(settings | data)
                    if progress.status(db)["level"] < {"gold": 2, "violet": 3}.get(
                        settings["tint"], 1
                    ):
                        settings["tint"] = "pink"
                    if progress.status(db)["level"] < {
                        "tide": 2,
                        "ember": 3,
                        "bloom": 5,
                    }.get(settings["scene"], 1):
                        settings["scene"] = "city"
                    if settings["gear"] not in progress.inventory(db):
                        settings["gear"] = "base"
                    self.put(db, "settings", settings)
                return {
                    "settings": settings,
                    "progress": progress.status(db),
                    "roster": paths.view(self, db),
                }
        if cmd == "state":
            return self.state()
        if cmd == "language":
            with self.connection() as db:
                self.put(db, "language", "pt" if data.get("lang") == "pt" else "en")
            return {}
        if cmd == "contacts":
            with self.connection() as db:
                return {"items": outreach.discover(self, db)}
        if cmd == "introduce":
            with self.exclusive():
                return outreach.send(self, data, now())
        if cmd == "syncGames":
            with self.exclusive():
                return self.refresh_games()
        if cmd in ("sync", "simulate", "run"):
            return self.cycle(cmd)
        if cmd == "reset":
            apply.center.reset(self)
        if cmd == "resume" and self.reading:
            return self.change(cmd, data)
        if cmd in ("plan", "catalog", "board", "remove", "reset", "resume"):
            with self.exclusive():
                return self.change(cmd, data)
        with self.connection() as db:
            if cmd == "search":
                result = self.search(
                    db, data["profile"], data.get("tracked"), data.get("version")
                )
                if data["profile"].get("signals") and not data.get("tracked"):
                    prior = signals.history(db)
                    if prior.ids:
                        for item in result["items"]:
                            if item["id"] not in prior.ids and signals.duplicate(
                                item, prior
                            ):
                                item["possibleDuplicate"] = True
                    result["recommended"] = (
                        signals.suggestions(db, result["items"]) if prior.ids else []
                    )
                return (
                    self.pages.begin(result, data["pageSize"])
                    if data.get("pageSize")
                    else result
                )
            if cmd == "report":
                row = db.execute(
                    "SELECT id,at,data FROM reports WHERE id=?", (int(data["id"]),)
                ).fetchone()
                if not row:
                    raise ValueError("Report no longer available.")
                return dict(id=row[0], at=row[1], **json.loads(row[2]))
            if cmd == "saveSearch":
                name = str(data["name"]).strip()[:60]
                if not name or name in {"__proto__", "constructor", "prototype"}:
                    raise ValueError("Enter a search name.")
                saved = self.get(db, "searches", {})
                if data.get("remove"):
                    saved.pop(name, None)
                else:
                    if name not in saved and len(saved) >= 30:
                        raise ValueError("Limit of 30 saved searches.")
                    saved[name] = self.get(db, "profile", DEFAULT_FILTERS)
                self.put(db, "searches", saved)
                if not data.get("remove"):
                    progress.award(db, "search")
                return {}
            if cmd == "evidence":
                j = self.job(db, data["id"])
                extra = terms(self.get(db, "profile", {}).get("extra", ""))
                text = (
                    archive.original(archive.lookup(db, data["version"]))
                    if data.get("version")
                    else self.get(db, "resume", "")
                )
                return {"pairs": evidence(text, j, extra)}
            if cmd == "filters":
                self.put(db, "profile", data["profile"])
            elif cmd == "job":
                j = self.job(db, data["id"])
                row = db.execute(
                    "SELECT status,note,follow FROM track WHERE id=?", (j["id"],)
                ).fetchone()
                return (
                    j
                    | (dict(row) if row else {})
                    | dict(outcome=outcomes.get(db, j["id"]))
                )
            elif cmd == "preview":
                job = self.job(db, data["id"])
                if job.get("partialIndex"):
                    raise ValueError("Open the complete posting first.")
                resume = self.get(db, "resume", "")
                if not resume:
                    raise ValueError("Salve o currículo base para gerar uma prévia.")
                plan = self.get(db, "plan", DEFAULT_PLAN)
                extra = self.get(db, "subscription", {}).get("extra", "")
                if plan.get("smart"):
                    spec = self.get(db, "approvedKit", {})
                    if not spec:
                        raise ValueError("Save the plan again.")
                    preview, final, reason = optimizer.prepare(
                        job, plan, spec, terms(extra), preview=True
                    )
                    preview["screening"] = reason
                    if plan.get("strategy") != "skills":
                        _, preview["pageCount"] = document(
                            preview["text"], plan.get("style")
                        )
                    return preview | dict(
                        style=plan.get("style"),
                        message=delivery.message_for(
                            final,
                            plan["name"],
                            languages.approved(job, plan, spec)[0]["language"],
                        ),
                    )
                match = find([job], {"extra": extra}, resume)["items"][0]
                packet = self.attachment(resume, job | match, plan, terms(extra))
                _, packet["pageCount"] = document(packet["text"], plan.get("style"))
                return {
                    **packet,
                    "style": plan.get("style"),
                    "message": delivery.message_for(
                        job, plan["name"], plan.get("language", "pt")
                    ),
                }
            elif cmd == "draft":
                material = workkit.material(self, db)
                if "sourceNum" in data and not data.get("recipe"):
                    selected = int(data["sourceNum"])
                    docs = optimizer.library(self, db, {selected})
                    if selected not in docs:
                        raise ValueError("Reopen the collection.")
                    material.update(version=selected, text=docs[selected], pinned=True)
                profile = self.get(db, "profile", DEFAULT_FILTERS)
                extra = knowledge.extra_terms(
                    terms(profile.get("extra", "")), knowledge.profile(self, db)
                )
                if data.get("id"):
                    job = self.job(db, data["id"])
                    if job.get("partialIndex"):
                        raise ValueError("Open the complete posting first.")
                    if "sourceNum" not in data and not data.get("recipe"):
                        n = languages.bases(self, db).get(languages.posting(job))
                        if n and not material["version"]:
                            source = optimizer.library(self, db, {n}).get(n)
                            if source:
                                material.update(version=n, text=source, pinned=True)
                    market = fit.priorities(job, extra)
                    target = job["title"]
                    sample = 1
                else:
                    result = self.search(
                        db,
                        {"affinityMode": "equipped", **profile},
                        version=material["version"],
                    )
                    sample = sum(not r.get("partialIndex") for r in result["items"])
                    if not sample:
                        raise ValueError("No matching jobs. Adjust your filters.")
                    market = result["market"]
                    roles = terms(profile["roles"])
                    target = roles[0] if roles else ""
                style = progress.options(self.get(db, "settings", {}))["style"]
                skills_only = bool(
                    data.get("id")
                    and not data.get("recipe")
                    and data.get("skillsOnly") is True
                )
                lang = self.get(db, "language", "en")
                doc_lang = next(
                    (
                        k
                        for k, v in languages.bases(self, db).items()
                        if v == material["version"]
                    ),
                    languages.document(material["text"]),
                )
                if doc_lang in {"pt", "en"} and data.get("id"):
                    lang = doc_lang
                if skills_only:
                    n = material["version"]
                    # Preserve even an existing headline in a hand-edited copy.
                    raw = (
                        archive.original(archive.lookup(db, n))
                        if n
                        else material["text"]
                    )
                    names = (
                        knowledge.profile(self, db)
                        if not n
                        or optimizer.same_person(self.get(db, "resume", ""), raw)
                        else []
                    )
                    out = skill_tail.generate(
                        raw,
                        n,
                        job,
                        market,
                        names,
                        extra,
                        lang,
                        self.get(db, "optimization", optimizer.DEFAULT)["goal"],
                    )
                else:
                    out = optimizer.manual(
                        self,
                        db,
                        material,
                        target,
                        market,
                        lang,
                        style,
                        extra,
                        data.get("recipe"),
                        job if data.get("id") else None,
                    )
                if data.get("id") and not skills_only and out.get("analysis"):
                    skill_tail.finalize(out, job, knowledge.profile(self, db), extra, lang)
                progress.award(db, "draft")
                source = job if data.get("id") else career.role_job(target)
                number = career.craft(db, source, out, style, now())
                if data.get("editor") is True:
                    out["hud"] = dict(
                        progress=progress.status(db), roster=paths.view(self, db)
                    )
                    out["deck"] = searchlab.deck(self, db)
                if data.get("id"):
                    db.execute(
                        "INSERT OR IGNORE INTO version_posting(num,body) VALUES (?,?)",
                        (number, encode(source)),
                    )
                return out | {
                    "sample": sample,
                    "postingLang": languages.posting(source),
                    "docLang": doc_lang,
                    "style": style,
                    "job": source["id"],
                    "version": number,
                }
            elif cmd == "track":
                applied_job = self.job(db, data["id"])
                if data["status"] in TRACK:
                    outcomes.record(db, applied_job, data["status"], now(), data)
                    if data["status"] in TRACK[:4]:
                        progress.award(
                            db,
                            {
                                "Salva": "save",
                                "Candidatura": "apply",
                                "Entrevista": "interview",
                                "Proposta": "offer",
                            }[data["status"]],
                        )
                    if data.get("follow"):
                        progress.award(db, "follow")
                    db.execute(
                        "INSERT OR REPLACE INTO track VALUES(?,?,?,?)",
                        (
                            data["id"],
                            data["status"],
                            data.get("note", "")[:4000],
                            data.get("follow", "")[:10],
                        ),
                    )
                else:
                    db.execute("DELETE FROM track WHERE id=?", (data["id"],))
            elif cmd == "manual":
                if not data["text"].strip():
                    raise ValueError("Cole a descrição.")
                job = analyze(
                    listing(
                        "manual",
                        data["company"],
                        data["title"],
                        data["location"],
                        data["text"],
                        data["url"],
                        data["mode"],
                        now(),
                    )
                )
                job["publicLinks"] = data.get("publicLinks", [])[:30]
                job.update(
                    capturedAt=now(),
                    importMethod=data.get("method") or "manual",
                    contactContext={
                        k: str(data.get("contactContext", {}).get(k, ""))[:210]
                        for k in job["publicLinks"]
                        if isinstance(k, str)
                    },
                )
                companion.captured(
                    job, now, job["importMethod"], data.get("employer", "")
                )
                existing = db.execute(
                    "SELECT body FROM jobs WHERE id=?", (job["id"],)
                ).fetchone()
                if existing and not data.get("replace"):
                    old = json.loads(existing[0])
                    if (
                        old["company"] != job["company"]
                        or old["title"] != job["title"]
                        or len(job["text"]) < len(old["text"]) * 0.6
                    ):
                        raise ValueError("changed-listing")
                self.save_jobs(db, [job])
                return job | dict(
                    alreadyTracked=bool(
                        db.execute(
                            "SELECT 1 FROM track WHERE id=?", (job["id"],)
                        ).fetchone()
                    )
                )
            elif cmd == "delete":
                db.execute(
                    "UPDATE jobs SET active=0 WHERE id=? AND source='manual'",
                    (data["id"],),
                )
            else:
                raise ValueError("Ação desconhecida.")
        return {}

    @contextmanager
    def exclusive(self, reading=False):
        if not LOCK.acquire(blocking=False):
            raise ValueError(
                "Já existe uma operação em andamento. Aguarde a conclusão."
            )
        try:
            with (self.folder / "cycle.lock").open("a+b") as fp:
                try:
                    locks.acquire(fp)
                except OSError:
                    raise ValueError(
                        "Outra instância está atualizando as vagas."
                    ) from None
                # A search only writes listings: the resume can change meanwhile.
                self.reading = reading
                yield
        finally:
            self.reading = False
            LOCK.release()

    def change(self, cmd, data):
        with self.connection() as db:
            if cmd == "resume":
                if len(data["text"]) > MAX_TEXT:
                    raise ValueError("Limite de 60 mil caracteres.")
                old_resume = self.get(db, "resume", "")
                if (
                    "displayName" in data
                    or not data["text"].strip()
                    or not optimizer.same_person(old_resume, data["text"])
                ):
                    self.put(
                        db,
                        "displayName",
                        " ".join(data.get("displayName", "").split())[:80]
                        if data["text"].strip()
                        else "",
                    )
                if not data["text"].strip() or not optimizer.same_person(
                    old_resume, data["text"]
                ):
                    self.put(db, "linkedOwner", {})
                # Removing one file should not delete an independent skill ledger.
                # Only retain a binding digest until a new identity is supplied.
                if not data["text"].strip():
                    db.execute("PRAGMA secure_delete=ON")
                    if old_resume and self.get(db, "expertise", []):
                        self.put(
                            db, "ledgerOwner", optimizer.identity_digest(old_resume)
                        )
                else:
                    owner = self.get(db, "ledgerOwner", "")
                    if (
                        old_resume
                        and not optimizer.same_person(old_resume, data["text"])
                    ) or (owner and owner != optimizer.identity_digest(data["text"])):
                        self.put(db, "expertise", [])
                    db.execute("DELETE FROM kv WHERE k='ledgerOwner'")
                if not data["text"].strip() or (
                    old_resume and not optimizer.same_person(old_resume, data["text"])
                ):
                    self.put(db, "languageBases", {})
                if "language" in data:
                    mapping = {
                        k: v for k, v in self.get(db, "languageBases", {}).items() if v
                    }
                    if (
                        data.get("language") in languages.TOKENS
                        and data["text"].strip()
                    ):
                        mapping[data["language"]] = 0
                    self.put(db, "languageBases", mapping)
                self.put(db, "resume", data["text"].strip())
                self.put(db, "approvedKit", {})
                if data["text"].strip():
                    progress.award(db, "resume")
                plan = self.get(db, "plan", DEFAULT_PLAN.copy())
                plan["send"] = False
                plan["smart"] = False
                plan.update(optimizer=False, approvedIds=[])
                self.put(db, "plan", plan)
            if cmd in {"catalog", "board"}:
                current_plan = self.get(db, "plan", DEFAULT_PLAN.copy())
                if current_plan["send"]:
                    current_plan["send"] = False
                    self.put(db, "plan", current_plan)
            if cmd == "catalog":
                available = DEFAULT_BOARDS | CATALOG
                keys = set(data["ids"])
                if not keys or not keys <= available.keys():
                    raise ValueError("Choose sources from the catalog.")
                current = {r[0] for r in db.execute("SELECT id FROM boards")}
                if len(current | keys) > 220:
                    raise ValueError("Maximum 220 connected sources.")
                db.executemany(
                    "INSERT OR IGNORE INTO boards(id,name) VALUES(?,?)",
                    [(k, available[k]) for k in keys],
                )
            if cmd == "board":
                slug = data["slug"].strip()
                provider = data["provider"]
                if provider == "web":
                    from .public_web import address

                    slug = address(slug)
                elif provider not in (
                    "lever",
                    "greenhouse",
                    "ashby",
                    "workable",
                    "gupy",
                ) or not re.fullmatch(r"[\w-]{1,70}", slug, re.ASCII):
                    raise ValueError(
                        "Use apenas o identificador da empresa, sem a URL."
                    )
                if db.execute("SELECT count(*) FROM boards").fetchone()[0] >= 220:
                    raise ValueError("Maximum 220 connected sources.")
                db.execute(
                    "INSERT OR IGNORE INTO boards(id,name) VALUES(?,?)",
                    (provider + ":" + slug, data["name"].strip()[:100] or slug),
                )
            if cmd == "remove":
                db.execute("DELETE FROM boards WHERE id=?", (data["id"],))
                db.execute("DELETE FROM feed_seen WHERE source=?", (data["id"],))
                db.execute(
                    "UPDATE jobs SET active=0 WHERE source=? AND source!='manual'",
                    (data["id"],),
                )
            if cmd == "plan":
                plan = {k: data.get(k, v) for k, v in DEFAULT_PLAN.items()}
                profile = self.get(db, "profile", DEFAULT_FILTERS)
                if (
                    not 1 <= int(plan["interval"]) <= 23
                    or not 1 <= int(plan["cap"]) <= 500
                    or not 1 <= int(plan["threshold"]) <= 100
                ):
                    raise ValueError("Confira frequência, limite e cobertura.")
                if data.get("password"):
                    self.put(db, "secret", delivery.protect(data["password"]))
                old = self.get(db, "plan", DEFAULT_PLAN)
                if (old["host"], old["sender"]) != (
                    plan["host"],
                    plan["sender"],
                ) and not data.get("password"):
                    self.put(db, "secret", "")
                plan["smart"] = data.get("smart") is True
                plan["skillsOnly"] = data.get("skillsOnly") is True
                plan["allowPostingSkills"] = data.get("allowPostingSkills") is True
                approved = {}
                if data.get("optimizer") is True:
                    approved = optimizer.snapshot(self, db, data, plan)
                    plan["useLanguages"] = bool(data.get("useLanguages"))
                if plan["smart"]:
                    plan["tailored"] = True
                    if not approved:
                        approved = workkit.material(self, db)
                    if not approved["text"].strip():
                        raise ValueError("Add a resume first.")
                    plan["sourceVersion"] = approved["version"]
                    plan["itemCount"] = len(approved["items"])
                self.put(db, "approvedKit", approved)
                plan["language"] = self.get(db, "language", "en")
                plan["style"] = progress.options(self.get(db, "settings", {}))["style"]
                if plan["send"]:
                    if (
                        not self.get(db, "resume")
                        or not terms(profile["roles"])
                        or not terms(profile["place"])
                    ):
                        raise ValueError(
                            "Salve o currículo, os cargos e a região antes de ativar envios."
                        )
                    if not (
                        terms(plan["domains"])
                        and plan["name"].strip()
                        and delivery.EMAIL.fullmatch(plan["sender"])
                        and self.get(db, "secret")
                        and re.fullmatch(r"[a-zA-Z0-9.-]+\.[a-zA-Z]+", plan["host"])
                    ):
                        raise ValueError(
                            "Confira nome, e-mail, senha de aplicativo, servidor e domínios."
                        )
                    if not plan.get("tailored"):
                        export_pdf(self.get(db, "resume", ""), plan.get("style"))
                    if not data.get("approved"):
                        raise ValueError("Confirme a autorização de envio.")
                if plan["cadence"] != "off" or old["cadence"] != "off":
                    delivery.schedule(plan)
                self.put(db, "plan", plan)
                self.put(db, "subscription", profile)
            if cmd == "reset":
                self.requirements.clear()
                languages.detect_posting.cache_clear()
                if self.get(db, "plan", DEFAULT_PLAN)["cadence"] != "off":
                    delivery.schedule({"cadence": "off"})
                db.execute("PRAGMA secure_delete=ON")
                for table in (
                    "class_xp",
                    "attempts",
                    "recovered",
                    "applied_once",
                    "vacancy_alerts",
                    "feed_seen",
                    "kv",
                    "boards",
                    "game_sources",
                    "jobs",
                    "track",
                    "outcomes",
                    "sent",
                    "reports",
                    "report_index",
                    "milestones",
                    "versions",
                    "distinct_jobs",
                    "version_posting",
                    "learning_notes",
                    "practice_week",
                    "introductions",
                    "discovery",
                    *apply.store.TABLES,
                ):
                    db.execute("DELETE FROM " + table)
                self.pages.clear()
                db.execute("UPDATE totals SET n=0")
                db.executemany(
                    "INSERT INTO boards(id,name) VALUES(?,?)",
                    (DEFAULT_BOARDS | STARTER).items(),
                )
                self.put(db, "ready", True)
        return {}

    def refresh_games(self):
        errors = self.refresh(games=True)
        with self.connection() as db:
            report = dict(at=now(), total=len(GAME_BOARDS), errors=errors)
            self.put(db, "gameUpdate", report)
        return report

    def refresh(self, games=False, other_only=False):
        with self.connection() as db:
            sources = (
                list(GAME_BOARDS.items())
                if games
                else list(db.execute("SELECT id,name FROM boards"))
            )
            if other_only:
                sources = [s for s in sources if s[0] not in GAME_BOARDS]
            connected = {r[0] for r in db.execute("SELECT id FROM boards")}
            if games:
                db.executemany(
                    "INSERT OR IGNORE INTO game_sources(id) VALUES(?)",
                    [(key,) for key in GAME_BOARDS],
                )

        def fetch_board(source, name):
            try:
                return read_board(source, name)
            except HTTPError as exc:
                if (
                    not games
                    or exc.code not in {502, 503, 504}
                    or (exc.headers and exc.headers.get("Retry-After"))
                ):
                    raise
                exc.close()
                time.sleep(1)
                return read_board(source, name)

        errors = []
        with ThreadPoolExecutor(max_workers=5) as pool:
            tasks = {
                pool.submit(fetch_board, source, name): (source, name)
                for source, name in sources
            }
            for future in as_completed(tasks):
                source, name = tasks[future]
                try:
                    rows = [analyze(j) for j in future.result()]
                except Exception as err:
                    if isinstance(err, HTTPError):
                        err.close()
                    reason = (
                        f"HTTP {err.code}"
                        if isinstance(err, HTTPError)
                        else "Sem conexão ou resposta incompatível"
                    )
                    errors.append(name + " · " + reason)
                    with self.connection() as db:
                        db.execute(
                            "UPDATE boards SET error=? WHERE id=?", (reason, source)
                        )
                        db.execute(
                            "UPDATE game_sources SET error=? WHERE id=?",
                            (reason, source),
                        )
                    continue
                with self.connection() as db:
                    if source.startswith("gupy:"):
                        rows = brazil.reuse(db, source, rows)
                    radar.observe(db, source, rows, now())
                    db.execute("UPDATE jobs SET active=0 WHERE source=?", (source,))
                    self.save_jobs(
                        db, rows, 2 if games and source not in connected else 1
                    )
                    db.execute(
                        "UPDATE game_sources SET error='',updated=? WHERE id=?",
                        (now(), source),
                    )
                    db.execute(
                        "UPDATE boards SET error='',updated=? WHERE id=?",
                        (now(), source),
                    )
        return errors

    def review_jobs(self, items):
        # Reuse one connection, while still seeing reservations made earlier in this cycle.
        with self.connection() as db:
            prior = signals.history(db)
            for item in items:
                row = db.execute(
                    "SELECT body FROM jobs WHERE id=?", (item["id"],)
                ).fetchone()
                if row is None:
                    continue
                job = json.loads(row[0]) | item
                job["recipient"] = delivery.recipient(job) if "@" in job["text"] else ""
                fingerprint = delivery.fingerprint(job) if job["recipient"] else ""
                previous = db.execute(
                    "SELECT status FROM sent WHERE id=? OR fingerprint=?",
                    (job["id"], fingerprint),
                ).fetchone()
                hit = signals.duplicate(job, prior)
                if not previous and hit:
                    previous = (
                        "Candidatura registrada"
                        if hit["exact"]
                        else "Possível duplicata · revisar na vaga",
                    )
                yield item, job, fingerprint, previous
                if (
                    not previous
                    and db.execute(
                        "SELECT 1 FROM sent WHERE id=?", (job["id"],)
                    ).fetchone()
                ):
                    prior.add(
                        dict(
                            id=job["id"],
                            source=job["source"],
                            company=job["company"],
                            title=job["title"],
                            url=job["url"],
                            status="Candidatura",
                        )
                    )

    def cycle(self, mode, tickets=None):
        with self.exclusive(mode == "sync"):
            with self.connection() as db:
                plan = self.get(db, "plan", DEFAULT_PLAN)
                if mode == "scheduled" and plan["cadence"] == "off":
                    return {}
                profile = self.get(db, "subscription") or self.get(
                    db, "profile", DEFAULT_FILTERS
                )
                if mode == "sync":
                    profile = {
                        "affinityMode": "equipped",
                        **self.get(db, "profile", DEFAULT_FILTERS),
                    }
                secret = self.get(db, "secret")
                resume = self.get(db, "resume", "")
                approved = (
                    self.get(db, "approvedKit", {})
                    if plan.get("smart") and mode != "sync"
                    else None
                )
                if approved is not None and not approved:
                    raise ValueError("Save the plan again.")
            explore_games = mode == "sync" and game_search(
                terms(profile.get("roles", ""))
            )
            if explore_games:
                errors = self.refresh_games()["errors"] + self.refresh(other_only=True)
            else:
                errors = [] if mode == "queue" else self.refresh()
            with self.connection() as db:
                result = self.search(
                    db,
                    profile,
                    version=self.get(db, "equipped", 0) if mode == "sync" else None,
                    approved=approved,
                )
                scanned = db.execute(
                    "SELECT count(*) FROM jobs WHERE active IN (1,2)"
                    if explore_games
                    else "SELECT count(*) FROM jobs WHERE active=1"
                ).fetchone()[0]
                count = db.execute(
                    "SELECT count(*) FROM sent WHERE substr(at,1,10)=?", (now()[:10],)
                ).fetchone()[0]
            report = dict(
                mode=mode,
                scanned=scanned,
                errors=errors,
                rows=[],
                sent=0,
                cuts=result.get("cuts", {}),
                eligible=len(result["items"]),
            )
            enabled = mode in ("run", "selected", "scheduled") and plan["send"]
            if mode == "selected" and not enabled:
                raise ValueError("Enable automatic applications by email")
            context = hashlib.sha256(
                encode([plan, profile, resume, approved]).encode()
            ).digest()
            pdf = None
            for item, job, fingerprint, previous in self.review_jobs(result["items"]):
                ticket = hashlib.sha256(
                    context
                    + encode(
                        [
                            job.get(k)
                            for k in (
                                "id",
                                "location",
                                "mode",
                                "kind",
                                "level",
                                "pay",
                                "date",
                                "source",
                                "company",
                                "title",
                                "url",
                                "text",
                                "recipient",
                            )
                        ]
                    ).encode()
                ).hexdigest()
                if tickets is not None and ticket not in tickets:
                    continue
                prepared = None
                failure = ""
                if (
                    approved
                    and not previous
                    and not job.get("portal")
                    and job.get("recipient")
                    and not job.get("stale")
                    and not job.get("teaser")
                    and not job.get("partialIndex")
                    and job.get("source") != "manual"
                ):
                    try:
                        prepared, job, failure = optimizer.prepare(
                            job, plan, approved, terms(profile.get("extra", ""))
                        )
                        if not failure:
                            if job["score"] is None or (
                                not plan.get("optimizer")
                                and job["score"] < int(profile.get("minMatch") or 0)
                            ):
                                failure = "Cobertura abaixo do mínimo ou indisponível"
                            elif prepared.get("pendingSkills"):
                                failure = "Review unconfirmed skills"
                            elif not job.get("proofCount"):
                                failure = (
                                    "Confirm a supporting example in the final PDF."
                                )
                    except ValueError:
                        failure = "Review the tailored PDF before sending."
                elif (
                    approved
                    and not job.get("recipient")
                    and not job.get("stale")
                    and job.get("source") != "manual"
                ):
                    failure = "Portal ou instruções manuais"
                reason = failure or delivery.gate(job, plan)
                if not reason and not approved and resume:
                    try:
                        basic = self.attachment(
                            resume, job, plan, terms(profile.get("extra", ""))
                        )
                        if skill_tail.pending(
                            basic, {"text": resume}, terms(profile.get("extra", "")), plan,
                        ):
                            reason = "Review unconfirmed skills"
                    except ValueError:
                        reason = "Review the tailored PDF before sending."
                if previous:
                    reason = (
                        previous[0]
                        if previous[0].startswith("Possível")
                        else "Já registrado · " + previous[0]
                    )
                elif item["status"] not in ("", "Salva"):
                    reason = "Em acompanhamento"
                elif count >= int(plan["cap"]):
                    reason = "Limite diário"
                if mode == "queue":
                    report["rows"].append(
                        dict(
                            id=job["id"],
                            company=job["company"],
                            title=job["title"],
                            recipient=job["recipient"],
                            url=job["url"],
                            reason=reason,
                            ticket=ticket if not reason else "",
                            score=job["score"],
                            analysis=fit.brief(prepared),
                            baseScore=job.get("baseScore"),
                        )
                    )
                    continue
                if not reason and not enabled:
                    reason = "Apto por e-mail · sem envio"
                if not reason:
                    reserved = False
                    version = None

                    def reserve(job=job, fingerprint=fingerprint):
                        nonlocal reserved, version
                        with self.connection() as db:
                            db.execute(
                                "INSERT INTO sent VALUES(?,?,?,?)",
                                (job["id"], fingerprint, now(), "Verificar envio"),
                            )
                            version = archive.record(
                                db,
                                job,
                                attachment,
                                plan.get("style"),
                                pdf,
                                now(),
                                "pending",
                                packet.get("autoSkills"),
                            )
                        reserved = True

                    try:
                        if approved and not prepared:
                            raise ValueError("Missing document review.")
                        packet = prepared or self.attachment(
                            resume, job, plan, terms(profile.get("extra", ""))
                        )
                        attachment = packet["text"]
                        if skill_tail.pending(
                            packet, approved or {"text": resume}, terms(profile.get("extra", "")), plan,
                        ):
                            raise ValueError("Review unconfirmed skills")
                        if (
                            plan.get("reorder")
                            or plan.get("tailored")
                            or plan.get("skillsOnly")
                        ):
                            pdf = export_pdf(attachment, plan.get("style"))
                        else:
                            pdf = pdf or export_pdf(resume, plan.get("style"))
                        delivery.deliver(
                            job,
                            languages.approved(job, plan, approved or {})[0],
                            secret,
                            pdf,
                            reserve,
                        )
                        with self.connection() as db:
                            db.execute(
                                "UPDATE versions SET origin='accepted' WHERE num=?",
                                (version,),
                            )
                            progress.award(db, "apply")
                            db.execute(
                                "UPDATE sent SET status='Aceito pelo servidor' WHERE id=?",
                                (job["id"],),
                            )
                            db.execute(
                                """INSERT INTO track VALUES(?,'Candidatura','','')
                                        ON CONFLICT(id) DO UPDATE SET status='Candidatura'""",
                                (job["id"],),
                            )
                            outcomes.record(
                                db, job, "Candidatura", now(), accepted=version
                            )
                        reason = "Aceito pelo servidor"
                        count += 1
                        report["sent"] += 1
                    except Exception as exc:
                        if reserved:
                            with self.connection() as db:
                                db.execute(
                                    "UPDATE versions SET origin='uncertain' WHERE num=?",
                                    (version,),
                                )
                        reason = (
                            "Envio incerto · verifique sua caixa de saída"
                            if reserved
                            else "Falha antes do envio · revise o SMTP"
                        )
                        if not reserved and str(exc) in (
                            TOO_LONG,
                            MISSING,
                            "Review unconfirmed skills",
                        ):
                            reason = str(exc)
                        else:
                            enabled = False
                        errors.append(reason)
                report["rows"].append(
                    dict(
                        id=job["id"],
                        company=job["company"],
                        title=job["title"],
                        reason=reason,
                        score=job["score"],
                        analysis=fit.brief(prepared),
                        baseScore=job.get("baseScore"),
                        url=job["url"],
                        recipient=job["recipient"],
                    )
                )
            if mode == "queue":
                return dict(
                    rows=report["rows"],
                    remaining=max(0, int(plan["cap"]) - count),
                    enabled=bool(plan["send"]),
                )
            if tickets is not None and len(report["rows"]) != len(tickets):
                errors.append(
                    "Some selected listings changed or expired. Review the queue."
                )
            report["rows"].sort(
                key=lambda row: (
                    row["reason"] != "Aceito pelo servidor",
                    not row["recipient"],
                )
            )
            with self.connection() as db:
                cursor = db.execute(
                    "INSERT INTO reports(at,data) VALUES(?,?)", (now(), encode(report))
                )
                self.index_report(db, cursor.lastrowid, report)
                db.execute(
                    "DELETE FROM reports WHERE id NOT IN (SELECT id FROM reports ORDER BY id DESC LIMIT 50)"
                )
                db.execute(
                    "DELETE FROM report_index WHERE id NOT IN (SELECT id FROM reports)"
                )
                db.execute("""DELETE FROM jobs WHERE active=0 AND id NOT IN (SELECT id FROM track)
                              AND id NOT IN (SELECT id FROM sent) AND id NOT IN (SELECT job FROM versions)""")
            return report
