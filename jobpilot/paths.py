"""Career workspaces. The account owns its old milestones and delivery plan."""

import re
from datetime import date, timedelta
from uuid import uuid4

from . import career, progress

SCHEMA = """
CREATE TABLE IF NOT EXISTS class_xp(
 hero TEXT, day TEXT, action TEXT, points INTEGER, PRIMARY KEY(hero,day,action)
);
CREATE TABLE IF NOT EXISTS attempts(
 hero TEXT, topic TEXT, hits INTEGER, misses INTEGER, retry INTEGER, variant INTEGER,
 PRIMARY KEY(hero,topic)
);
CREATE TABLE IF NOT EXISTS recovered(hero TEXT,topic TEXT,PRIMARY KEY(hero,topic));
CREATE TABLE IF NOT EXISTS applied_once(id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS totals(name TEXT PRIMARY KEY, n INTEGER);
INSERT OR IGNORE INTO totals SELECT 'versions', count(*) FROM versions;
INSERT OR IGNORE INTO applied_once SELECT id FROM track WHERE status='Candidatura';
INSERT OR IGNORE INTO applied_once SELECT id FROM sent WHERE status='Aceito pelo servidor';
CREATE TRIGGER IF NOT EXISTS count_version AFTER INSERT ON versions
BEGIN UPDATE totals SET n=n+1 WHERE name='versions'; END;
CREATE TRIGGER IF NOT EXISTS count_application AFTER INSERT ON track WHEN new.status='Candidatura'
BEGIN INSERT OR IGNORE INTO applied_once VALUES(new.id); END;
CREATE TRIGGER IF NOT EXISTS count_update AFTER UPDATE OF status ON track WHEN new.status='Candidatura'
BEGIN INSERT OR IGNORE INTO applied_once VALUES(new.id); END;
CREATE TRIGGER IF NOT EXISTS credit_class AFTER INSERT ON milestones WHEN EXISTS(SELECT 1 FROM kv WHERE k='activeClass' AND value!='""')
BEGIN
INSERT OR IGNORE INTO class_xp SELECT json_extract(value,'$'),new.day,new.action,new.points FROM kv WHERE k='activeClass';
END;
"""


def streak(days):
    dates = {date.fromisoformat(day) for day in days}
    best = n = 0
    prev = None
    for d in sorted(dates):
        n = n + 1 if prev and d == prev + timedelta(days=1) else 1
        best = max(n, best)
        prev = d
    return dict(
        best=best, current=n if prev and prev >= date.today() - timedelta(days=1) else 0
    )


def view(service, db):
    active = service.get(db, "activeClass", "")
    profiles = service.get(db, "roster", {})
    for key, item in profiles.items():
        item["xp"] = db.execute(
            "SELECT coalesce(sum(points),0) FROM class_xp WHERE hero=?", (key,)
        ).fetchone()[0]
        if key == active:
            item["look"] = appearance(service.get(db, "settings", {}))
    days = [r[0] for r in db.execute("SELECT DISTINCT day FROM milestones")]
    stats = dict(
        versions=db.execute("SELECT n FROM totals WHERE name='versions'").fetchone()[0],
        applied=db.execute("SELECT count(*) FROM applied_once").fetchone()[0],
        hits=db.execute("SELECT coalesce(sum(hits),0) FROM attempts").fetchone()[0],
        mastered=db.execute("SELECT count(*) FROM recovered").fetchone()[0],
        practice=streak(
            [
                r[0]
                for r in db.execute("SELECT day FROM milestones WHERE action='answers'")
            ]
        ),
        **streak(days),
    )
    attempts = {
        r["topic"]: dict(r)
        for r in db.execute("SELECT * FROM attempts WHERE hero=?", (active,))
    }
    return dict(
        active=active,
        examples=service.get(db, "examples:" + active, {}),
        profiles=profiles,
        stats=stats,
        attempts=attempts,
    )


def appearance(settings):
    opts = progress.options(settings)
    return {key: opts[key] for key in ("nickname", "avatar", "tint", "gear")}


def activate(service, db, data, defaults):
    profiles = service.get(db, "roster", {})
    active = service.get(db, "activeClass", "")
    key = str(data.get("key", ""))
    settings = service.get(db, "settings", {})
    filters = defaults | service.get(db, "profile", {})
    if key == "custom":
        key = "custom_" + uuid4().hex[:12]
    if key and key not in profiles:
        if (
            not re.fullmatch("[a-z][a-z0-9_]{0,32}", key)
            or key in {"constructor", "prototype"}
            or len(profiles) >= 60
        ):
            raise ValueError("Invalid career or roster full.")
        name = str(data.get("name", "")).strip()[:55]
        modules = data.get("modules", [])
        if key.startswith("custom_") and (
            not name
            or not isinstance(modules, list)
            or len(modules) != 3
            or not all(re.fullmatch("[a-z]+:[012]", str(m)) for m in modules)
            or len(set(modules)) != 3
        ):
            raise ValueError("Choose three different specialties and a name.")
        profiles[key] = dict(
            name=name,
            modules=modules if key.startswith("custom_") else [],
            look=appearance(data.get("look", {})) if profiles else appearance(settings),
        )
    if key != active:
        if active:
            profiles[active]["look"] = appearance(settings)
        service.put(
            db,
            "desk:" + active,
            dict(
                filters=filters,
                version=service.get(db, "equipped", 0),
                look=appearance(settings),
            ),
        )
        saved = service.get(db, "desk:" + key)
        if saved:
            filters = defaults | saved["filters"]
        elif (
            active
            or len(profiles) > 1
            or not filters.get("roles")
            or data.get("replaceTitles") is True
            or key.startswith("custom_")
        ):
            filters = defaults | {
                k: filters[k] for k in ("place", "modes", "CLT", "PJ", "paid", "strict")
            }
            filters["roles"] = str(data.get("roles", ""))[:500]
        if key != "games":
            filters["directGames"] = False
        version = (
            saved["version"]
            if saved
            else (
                service.get(db, "equipped", 0)
                if not active and len(profiles) == 1
                else 0
            )
        )
        if (
            version
            and not db.execute(
                "SELECT 1 FROM versions WHERE num=?", (version,)
            ).fetchone()
        ):
            version = 0
        service.put(db, "profile", filters)
        service.put(db, "equipped", version)
        service.put(db, "activeClass", key)
        service.put(
            db,
            "settings",
            progress.options(
                settings | (profiles[key]["look"] if key else saved["look"])
            ),
        )
        service.put(db, "roster", profiles)


def action(service, db, data, defaults):
    db.execute("BEGIN IMMEDIATE")
    active = service.get(db, "activeClass", "")
    if data.get("hero") != active:
        raise ValueError("The active career has changed. Reload the page.")
    if data.get("op") == "switch":
        activate(service, db, data, defaults)
    elif data.get("op") == "answer":
        topic = str(data["topic"])
        if not re.fullmatch(r"[a-z0-9:_-]{1,90}", topic):
            raise ValueError("Invalid topic.")
        hit = data["correct"] is True
        if data.get("stage") != 2:
            if hit:
                db.execute(
                    "INSERT OR IGNORE INTO recovered SELECT hero,topic FROM attempts WHERE hero=? AND topic=? AND retry=1",
                    (active, topic),
                )
            db.execute(
                """INSERT INTO attempts VALUES(?,?,?,?,?,?)
         ON CONFLICT(hero,topic) DO UPDATE SET hits=hits+excluded.hits,misses=misses+excluded.misses,
         retry=excluded.retry,variant=excluded.variant""",
                (
                    active,
                    topic,
                    int(hit),
                    int(not hit),
                    int(not hit),
                    int(data.get("variant", 0)) % 2,
                ),
            )
        if data.get("stage") != 2:
            db.execute(
                "INSERT OR IGNORE INTO milestones VALUES(?,?,?)",
                (date.today().isoformat(), "answers", 5),
            )
        if data.get("stage") == 2 and active and hit:
            note = str(data.get("note", "")).strip()
            if not 40 <= len(note) <= 1500:
                raise ValueError("Write 40–1500 characters.")
            service.put(
                db,
                "examples:" + active,
                service.get(db, "examples:" + active, {}) | {topic: note},
            )
        if hit and active and re.fullmatch("path:[012]", topic) and "stage" in data:
            stage = int(data["stage"])
            node = "path_" + active + "_" + topic[-1] + "_"
            if (
                stage not in (0, 1, 2)
                or stage
                and not db.execute(
                    "SELECT 1 FROM milestones WHERE action=?", (node + str(stage - 1),)
                ).fetchone()
            ):
                raise ValueError("Finish the previous step first.")
            career.once(db, node + str(stage), [15, 25, 40][stage])
    else:
        raise ValueError("Invalid command.")
    return dict(roster=view(service, db), progress=progress.status(db))
