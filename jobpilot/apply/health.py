"""Weekly look at one open job of each portal: is the form still the one JobHack
knows? The page is opened and read. No field is filled and nothing is sent."""

import time

from . import adapters, browser, forms, store
from .attempt import Attempt
from .questions import interpret

EVERY = 7 * 86400
SAMPLES = 3
KEY = "applyHealth"


class Reader:
    """Only names the fields. It holds no answer, so nothing can be filled."""

    def read(self, fields, lang="", hints=None):
        return [interpret(f, lang=lang or "en", hints=hints) for f in fields]


class Still:
    def __init__(self, halted):
        self.stopped = halted

    def state(self, name):
        pass

    def point(self, **values):
        pass

    def account(self, url):
        return None  # A check never signs in.


def samples(db):
    """The newest open jobs of each known portal."""
    out = {}
    for (url,) in db.execute("SELECT json_extract(body,'$.url') FROM jobs WHERE active=1 AND source!='manual' ORDER BY rowid DESC"):
        key = adapters.identify(url or "")["platform"]
        if key != "generic" and len(out.setdefault(key, [])) < SAMPLES:
            out[key].append(url)
    return out


def inspect(page, url, platform, halted=lambda: False):
    """How the form of one job looks: ok, changed, login, person, closed or unavailable."""
    probe = Attempt(page, dict(url=url, platform=platform), Reader(), Still(halted))
    try:
        probe.open(probe.adapter.target(url))
        probe.enter()
        _, data = probe.read()
        if not probe.core(data):
            return "changed", "no-fields"
        if not (forms.button(data, forms.NEXT) or forms.button(data, forms.SUBMIT, inside=True)):
            return "changed", "no-button"
        return "ok", ""
    except browser.Human as stop:
        return ("login" if stop.reason == "login" else "person"), stop.reason
    except browser.Closed:
        return "closed", "closed"
    except browser.Layout as stop:
        return "changed", stop.reason
    except browser.Stop as stop:
        return "unavailable", stop.reason


def run(service, start, halted=lambda: False, active=lambda: None):
    """start() gives the shared browser. A portal is reported as changed only when none
    of its sampled jobs shows the form."""
    with service.connection() as db:
        rows = samples(db)
    for platform, urls in rows.items():
        found = ("closed", "closed")
        for url in urls:
            if halted():
                return
            active()
            page = start().page()
            try:
                state = inspect(page, url, platform, halted)
            except Exception as err:
                state = ("unavailable", type(err).__name__)
            if found[0] != "changed" or state[0] == "ok":
                found = state
            if state[0] in ("ok", "login", "person"):
                found = state
                break
        with service.connection() as db:
            saved = service.get(db, KEY, {})
            old = saved.setdefault("portals", {}).get(platform, {})
            saved["portals"][platform] = dict(
                state=found[0], reason=found[1], at=store.now(), ok=store.now() if found[0] == "ok" else old.get("ok", ""),
            )
            service.put(db, KEY, saved)
    with service.connection() as db:
        saved = service.get(db, KEY, {})
        saved["portals"] = {k: v for k, v in saved.get("portals", {}).items() if k in rows}
        service.put(db, KEY, saved | dict(done=int(time.time())))


def ask(service, db, on=True):
    service.put(db, KEY, service.get(db, KEY, {}) | dict(run=on))


def due(service, db):
    return time.time() - service.get(db, KEY, {}).get("done", 0) > EVERY


def changed(service, db):
    return sorted(k for k, v in service.get(db, KEY, {}).get("portals", {}).items() if v["state"] == "changed")


def view(service, db):
    saved = service.get(db, KEY, {})
    return dict(
        run=bool(saved.get("run")), done=saved.get("done", 0),
        portals=[dict(platform=k, **{n: v.get(n, "") for n in ("state", "at", "ok")}) for k, v in sorted(saved.get("portals", {}).items())],
    )
