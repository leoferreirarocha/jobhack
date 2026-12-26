"""Small daily milestones. No penalties, recipient data or auto-send triggers."""

from datetime import date
from .structure import preferences

POINTS = {
    "archive": 15,
    "practice": 20,
    "resume": 25,
    "search": 10,
    "save": 15,
    "draft": 20,
    "audit": 15,
    "follow": 15,
    "apply": 25,
    "message": 15,
    "interview": 30,
    "offer": 35,
}


GEAR = {
    "base": None,
    "orbit": "save",
    "crown": "practice",
    "wing": "archive",
    "nova": "craft",
    "comet": "level",
}


def inventory(db):
    done = {r[0] for r in db.execute("SELECT DISTINCT action FROM milestones")}
    if (
        db.execute("SELECT coalesce(sum(points),0) FROM milestones").fetchone()[0]
        >= 200
    ):
        done.add("level")
    return [key for key, event in GEAR.items() if event is None or event in done]


def options(raw):
    return {
        "nickname": " ".join(str(raw.get("nickname", "")).split())[:22],
        "avatar": raw.get("avatar")
        if raw.get("avatar") in ("pilot", "cat", "bot", "fox", "owl", "ghost")
        else "pilot",
        "tint": raw.get("tint")
        if raw.get("tint") in ("pink", "cyan", "lime", "gold", "violet")
        else "pink",
        "scene": raw.get("scene")
        if raw.get("scene") in ("tide", "ember", "bloom")
        else "city",
        "theme": "light" if raw.get("theme") == "light" else "dark",
        "sound": raw.get("sound") is not False,
        "motion": raw.get("motion") is not False,
        "shake": raw.get("shake") is not False,
        "performance": raw.get("performance")
        if raw.get("performance") in {"lite", "mid", "full"}
        else "full",
        "guide": raw.get("guide") is not False,
        "game": raw.get("game") is not False,
        "gear": raw.get("gear") if raw.get("gear") in GEAR else "base",
        "style": preferences(raw.get("style")),
    }


def award(db, key):
    db.execute(
        "INSERT OR IGNORE INTO milestones VALUES(?,?,?)",
        (str(date.today()), key, POINTS[key]),
    )

    current = {
        r[0]
        for r in db.execute(
            "SELECT action FROM milestones WHERE day=?", (str(date.today()),)
        )
    }
    for name, needed, bonus in [
        ("route", {"save", "draft", "audit", "practice"}, 35),
        ("craft", {"draft", "archive", "audit"}, 30),
        ("scout", {"save", "search"}, 15),
        ("ready", {"practice", "follow"}, 25),
    ]:
        if needed <= current:
            db.execute(
                "INSERT OR IGNORE INTO milestones VALUES(?,?,?)",
                (str(date.today()), name, bonus),
            )


def status(db):
    from .campaign import chapters

    day = str(date.today())
    total = db.execute("SELECT coalesce(sum(points),0) FROM milestones").fetchone()[0]
    today = [
        row[0]
        for row in db.execute("SELECT action FROM milestones WHERE day=?", (day,))
    ]
    paths = {
        r[0]: r[1]
        for r in db.execute("SELECT action,count(*) FROM milestones GROUP BY action")
    }
    return dict(
        chapters=chapters(db),
        level=total // 100 + 1,
        xp=total,
        today=today,
        paths=paths,
        inventory=inventory(db),
        points=POINTS,
        day=day,
    )
