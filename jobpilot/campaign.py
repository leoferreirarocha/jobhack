"""Claimable account chapters backed by existing, persistent milestones."""

from . import career

CHAPTERS = (
    (("resume", "search"), 40),
    (("save", "draft"), 55),
    (("archive", "audit"), 70),
    (("practice", "follow"), 90),
)


def chapters(db):
    actions = {row[0] for row in db.execute("SELECT DISTINCT action FROM milestones")}
    open_now = True
    result = []
    for i, (tasks, xp) in enumerate(CHAPTERS):
        claimed = "chapter_" + str(i) in actions
        result.append(
            dict(
                tasks=tasks,
                xp=xp,
                claimed=claimed,
                available=open_now,
                ready=open_now and all(k in actions for k in tasks),
            )
        )
        open_now = claimed
    return result


def claim(db, number):
    db.execute("BEGIN IMMEDIATE")
    rows = chapters(db)
    if not 0 <= number < len(rows) or not rows[number]["ready"]:
        raise ValueError("Finish the chapter first.")
    career.once(db, "chapter_" + str(number), rows[number]["xp"])
