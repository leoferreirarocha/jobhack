"""Calendar month goals based on locally recorded activity days."""

from datetime import date

# One point per active day and objective, regardless of repeated clicks.
GOALS = {"search": 6, "draft": 4, "practice": 4, "follow": 2}


def season(db, config):
    month = date.today().isoformat()[:7]
    done = dict(
        db.execute(
            "SELECT action,count(*) FROM milestones WHERE substr(day,1,7)=? GROUP BY action",
            (month,),
        )
    )
    goals = config.get("goals", {}) if isinstance(config, dict) else {}
    target = {
        k: goals.get(k, v)
        if isinstance(goals, dict) and type(goals.get(k)) is int and 1 <= goals[k] <= 28
        else v
        for k, v in GOALS.items()
    }
    path = config.get("specialty", "search")
    if not isinstance(path, str) or path not in GOALS:
        path = "search"
    return dict(
        specialty=path,
        trophies=config.get("trophies", []),
        equipped=config.get("equipped", ""),
        month=month,
        goals=target,
        done=done,
        completed=sum(done.get(k, 0) >= v for k, v in target.items()),
    )


def configure(service, db, data):
    goals = data["goals"]
    if set(goals) != set(GOALS) or any(
        type(x) is not int or not 1 <= x <= 28 for x in goals.values()
    ):
        raise ValueError("Choose 1 to 28 days per objective.")
    previous = service.get(db, "season", {})
    specialty = data.get("specialty", previous.get("specialty", "search"))
    if specialty not in GOALS:
        raise ValueError("Unknown specialty.")
    config = previous | dict(goals=goals, specialty=specialty)
    service.put(db, "season", config)
    return season(db, config)


def reward(service, db, data):
    config = service.get(db, "season", {})
    view = season(db, config)
    code = data["reward"]
    if code == "claim":
        path = view["specialty"]
        code = view["month"] + "/" + path
        if view["done"].get(path, 0) < max(2, view["goals"][path]):
            raise ValueError("Complete more days first.")
        if code not in view["trophies"]:
            config["trophies"] = [*view["trophies"], code]
    elif code and code not in view["trophies"]:
        raise ValueError("Locked.")
    config["equipped"] = code
    service.put(db, "season", config)
    return season(db, config)
