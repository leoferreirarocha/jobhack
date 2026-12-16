"""Small daily milestones. No streaks, penalties, recipient data or auto-send triggers."""

from datetime import date
from .structure import preferences

POINTS = {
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


def options(raw):
    return {
        "nickname": " ".join(str(raw.get("nickname", "")).split())[:22],
        "avatar": raw.get("avatar")
        if raw.get("avatar") in ("pilot", "cat", "bot", "fox", "owl", "ghost")
        else "pilot",
        "tint": raw.get("tint")
        if raw.get("tint") in ("pink", "cyan", "lime", "gold", "violet")
        else "pink",
        "theme": "light" if raw.get("theme") == "light" else "dark",
        "sound": raw.get("sound") is True,
        "motion": raw.get("motion") is not False,
        "shake": raw.get("shake") is True,
        "game": raw.get("game") is not False,
        "style": preferences(raw.get("style")),
    }


def award(db, key):
    db.execute(
        "INSERT OR IGNORE INTO milestones VALUES(?,?,?)",
        (str(date.today()), key, POINTS[key]),
    )


def status(db):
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
        level=total // 100 + 1,
        xp=total,
        today=today,
        paths=paths,
        points=POINTS,
        day=day,
    )
