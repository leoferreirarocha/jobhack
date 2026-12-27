"""The runner: one worker takes tasks from the queue, whatever the channel.

Every step is committed before the next one starts, so a crash, a closed browser or a
restart of the computer continues from the last recorded point."""

import json
import time
from hashlib import sha256
from threading import Event, Lock, Thread

from .. import delivery, locks, outcomes, progress
from ..matching import terms
from ..onepage import export_pdf
from . import adapters, api, bank, browser, documents, health, logins, mail, policy, profile, queue, store, tidy
from .answers import Responder
from .attempt import Attempt, Paused, packet_digest

IDLE = 240
FOLLOW = 6 * 3600  # Seconds between searches for new jobs in a campaign that keeps looking.
OFFLINE = 60
TRANSIENT = (browser.Temporary, browser.Layout, browser.Refused)
TABS = 8  # Pages left open for the person at the same time.
TOUCH = 45  # Seconds without new applications after the person used one of them.
HOLD = 4 * 3600  # Longest time the window waits for the person.
# Real input of the person on a page JobHack left open.
WATCH = """() => { if (!window.__jhWatch) { window.__jhWatch = true; window.__jhTouch = 0;
  for (const kind of ["keydown", "pointerdown", "input"]) addEventListener(kind, e => { if (e.isTrusted) window.__jhTouch = Date.now(); }, true); }
  return window.__jhTouch ? Date.now() - window.__jhTouch : -1; }"""


class Hooks:
    """Writes of one attempt. Each call is its own short transaction."""

    def __init__(self, runner, task, job, opts, document, responder):
        self.runner, self.service = runner, runner.service
        self.task, self.job, self.opts = task, job, opts
        self.document, self.responder = document, responder
        self.last, self.clock, self.spent = "", time.monotonic(), {}

    def state(self, name):
        if name == self.last:
            return
        moment = time.monotonic()
        if self.last:
            self.spent[self.last] = round(self.spent.get(self.last, 0) + moment - self.clock, 2)
        self.last, self.clock = name, moment
        with self.service.connection() as db:
            queue.move(db, self.task["id"], name, timing=store.dump(self.spent))

    def point(self, **values):
        with self.service.connection() as db:
            queue.checkpoint(db, self.task["id"], **values)

    def save(self, key, question, found):
        sealed = question.category == "E"
        with self.service.connection() as db:
            db.execute(
                """INSERT INTO apply_answer(task,field,question,answer,sealed,category,intent,nature,source,rule,confidence,facts,at)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(task,field) DO UPDATE SET question=excluded.question,answer=excluded.answer,
                   sealed=excluded.sealed,category=excluded.category,intent=excluded.intent,nature=excluded.nature,source=excluded.source,
                   rule=excluded.rule,confidence=excluded.confidence,facts=excluded.facts,at=excluded.at""",
                (self.task["id"], key[:500], (question.text or question.norm)[:2000], store.seal(found.text) if sealed else store.dump(found.text), int(sealed), question.category, question.intent, found.nature, found.applied, found.rule, found.confidence, store.dump(found.facts[:12]), store.now()),
            )
            if question.category in "CF" and found.rule in ("composed",) and question.kind != "file":
                # Structure for later review. It is not reused as an approved answer.
                bank.learn(db, question, found.text, self.responder.context(question), approved=False, origin="engine", rule=found.rule, confidence=found.confidence)

    def ask(self, pending):
        with self.service.connection() as db:
            bank.ask(db, pending.question, pending.reason, self.responder.context(pending.question), self.task["id"], pending.draft)

    def file(self, kind, question):
        if kind == "resume":
            return self.document
        with self.service.connection() as db:
            if kind == "coverLetter":
                if not self.opts["letters"]:
                    return None
                saved = documents.read(self.service, db, kind)
                if saved:
                    return saved
                text = self.responder.composer(question.lang).compose(question)
                if not text:
                    return None
                pdf = export_pdf(text, None)
                return dict(name="Cover Letter.pdf" if question.lang == "en" else "Carta de Apresentacao.pdf", pdf=pdf, digest=sha256(pdf).hexdigest(), size=len(pdf), version=0)
            if kind in ("portfolio", "certificate"):
                return documents.read(self.service, db, kind)
        return None

    def before(self, rows, files):
        """Last checks before anything leaves the computer."""
        clash = documents.conflicts(self.document["text"], [(q, a) for q, a, _ in rows])
        if clash and self.responder.rules["openQuestions"]:
            # The autonomous mode goes on with what the profile says. The receipt shows it.
            self.point(clash=clash)
        elif clash:
            with self.service.connection() as db:
                accepted = queue.load(db, self.task["id"])["checkpoint"].get("accepted")
                if accepted != documents.signature(clash):
                    queue.checkpoint(db, self.task["id"], clash=clash)
            if accepted != documents.signature(clash):
                raise browser.Review("resume-mismatch")
        if any(f["kind"] == "resume" and f["digest"] != self.document["digest"] for f in files):
            raise browser.Review("document-invalid")
        if self.opts["pilot"]:
            digest = packet_digest(rows, files)
            with self.service.connection() as db:
                approved = queue.load(db, self.task["id"])["checkpoint"].get("approved") == digest
                if not approved:
                    queue.checkpoint(db, self.task["id"], preview=digest)
            # Raised after the commit: an error inside the block would undo it.
            if not approved:
                raise browser.Review("pilot-approval")
        with self.service.connection() as db:
            # Another program or an import may have recorded it in the meantime.
            earlier = queue.submitted(db, self.task["identity"], self.task["link"], self.task["id"])
            if earlier and earlier["exact"]:
                raise browser.Already("already-applied")

    def sending(self):
        self.state("submitting")
        with self.service.connection() as db:
            db.execute("UPDATE apply_task SET submitted_at=? WHERE id=?", (store.now(), self.task["id"]))

    def unsent(self):
        with self.service.connection() as db:
            db.execute("UPDATE apply_task SET submitted_at='' WHERE id=?", (self.task["id"],))

    def stopped(self):
        if self.runner.halt.is_set():
            return True
        with self.service.connection() as db:
            row = queue.campaign(db, self.task["campaign"])
            wanted = self.service.get(db, "applyAssist", {}).get("task")
        return row["status"] != "running" and wanted != self.task["id"] and self.task["id"] not in self.runner.helped

    def account(self, url):
        with self.service.connection() as db:
            return logins.find(self.service, db, url)

    def refused(self, account):
        with self.service.connection() as db:
            logins.refuse(self.service, db, account["site"])

    def learn(self, question, value):
        """What the person answered on the page counts as an answer given in JobHack."""
        with self.service.connection() as db:
            learned(db, question, value)


def learned(db, question, value):
    bank.learn(db, question, value, dict(job={}), approved=True, origin="user", rule="typed", confidence=1)
    row = db.execute("SELECT id FROM apply_review WHERE normal=? AND kind=? AND status='open'", (bank.personalize(question.norm, {})[:2000], question.kind)).fetchone()
    if row:
        from .center import release

        db.execute("UPDATE apply_review SET status='answered' WHERE id=?", (row["id"],))
        release(db, row["id"])


class Parked:
    """A page left open for the person, with the application it belongs to."""

    def __init__(self, task, row, attempt, state, reason):
        self.task, self.row, self.attempt = task, row, attempt
        self.state, self.reason = state, reason
        self.since = self.touch = time.monotonic()
        self.posted, self.clear = 0, 0
        attempt.page.on("popup", self.follow)
        attempt.page.on("request", self.request)

    def follow(self, page):
        self.attempt.page = page
        page.on("request", self.request)

    def request(self, request):
        if request.method in ("POST", "PUT", "PATCH") and not browser.ANALYTICS.search(request.url):
            self.posted = time.monotonic()

    def used(self):
        """Seconds since the person last touched the page."""
        gone = self.attempt.page.evaluate(WATCH)
        if gone >= 0:
            self.touch = max(self.touch, time.monotonic() - gone / 1000)
        return time.monotonic() - self.touch if gone >= 0 else 1e9


class Runner:
    def __init__(self, service, *, hook=None, call=api.request, sleep=None, visible=None, keep=None):
        self.keep = keep  # Leave the pages that wait for the person open. None: when they are visible.
        self.service = service
        self.call = call
        self.halt = Event()
        self.wake = Event()
        self.thread = None
        self.guard = Lock()
        self.browser = browser.Browser(service.folder, True, hook)
        self.visible = visible
        self.sleep = sleep or self.pause
        self.message = ""
        self.active = 0.0
        self.offline = 0
        self.once = False
        self.parked = {}
        self.helped = set()  # Opened by the person, so they go on even with the campaign paused.
        self.held = 0.0
        self.freed = 0

    # ------------------------------------------------------------- lifecycle

    def pause(self, seconds):
        self.wake.wait(max(0.05, seconds))
        self.wake.clear()

    def ensure(self):
        """Start the worker if there is something to do. Safe to call at any time."""
        with self.guard:
            self.wake.set()
            if self.thread and self.thread.is_alive():
                return
            self.halt.clear()
            self.thread = Thread(target=self.serve, name="jobhack-apply", daemon=True)
            self.thread.start()

    def stop(self, timeout=15):
        self.halt.set()
        self.wake.set()
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout)

    def busy(self):
        """Keeps the desktop server alive while a campaign can still advance."""
        return bool(self.thread and self.thread.is_alive() and time.monotonic() - self.active < 120)

    def serve(self, once=False, patience=1e9):
        self.service.folder.mkdir(parents=True, exist_ok=True)
        with (self.service.folder / "automation.lock").open("a+b") as held:
            try:
                locks.acquire(held)
            except OSError:
                self.message = "other-instance"
                return "other-instance"
            self.message = ""
            try:
                with self.service.connection() as db:
                    queue.recover(db)
                return self.loop(once, patience)
            finally:
                self.parked.clear()
                self.helped.clear()
                self.browser.stop()

    def loop(self, once, patience):
        quiet = time.monotonic()
        self.once = once
        if once:
            # Task Scheduler refreshed the sources just before this run.
            self.follow(refresh=False, due=True)
        while not self.halt.is_set():
            try:
                result = self.watch()
                if result is None:
                    result = self.assist()
                if result is None:
                    result = self.examine()
                if result is None:
                    result = self.step()
            except browser.Missing as err:
                self.message = str(err)
                self.halted("browser")
                result = None
            except Exception as err:
                # Never a personal value: only the kind of failure is recorded.
                self.message = "error:" + type(err).__name__
                self.halted("internal-" + type(err).__name__)
                result = None
            if self.freed and tidy.compact(self.service, self.freed):
                self.freed = 0
            if result is None:
                if once:
                    return self.message or "idle"
                if self.parked:
                    if time.monotonic() - max(p.touch for p in self.parked.values()) < HOLD:
                        self.sleep(1.5)
                        continue
                    self.parked.clear()
                if time.monotonic() - quiet > 45:
                    self.browser.close()
                if time.monotonic() - quiet > IDLE:
                    return "idle"
                self.sleep(1.5)
                continue
            quiet = time.monotonic()
            if once and result > patience:
                return "waiting"
            if result:
                self.active = quiet
                # Wake often enough to notice pause and assistance requests.
                self.sleep(min(result, 5))
                if result > 90 and not self.parked:
                    self.browser.close()
            else:
                self.active = quiet
        return "stopped"

    def halted(self, reason):
        """Unexpected problem: stop the campaign with a clear reason, keep the queue."""
        with self.service.connection() as db:
            row = queue.running(db)
            queue.recover(db)
            if row:
                queue.control(db, row["id"], "pause", reason)

    # ------------------------------------------------------ pages left open

    def park(self, task, row, attempt, state, reason):
        """Leave the page of a stopped application open, where the person can finish it."""
        page = attempt.page
        if self.once or not (self.browser.visible if self.keep is None else self.keep) or state not in queue.HELP or reason in ("refused", "closed") or page.is_closed() or not attempt.leave():
            return False
        while len(self.parked) >= TABS:
            self.leave(min(self.parked, key=lambda k: self.parked[k].touch))
        self.parked[task["id"]] = Parked(task, row, attempt, state, reason)
        self.browser.kept.add(page)
        page.evaluate(WATCH)
        return True

    def leave(self, ident, close=True):
        held = self.parked.pop(ident, None)
        if held:
            self.browser.kept.discard(held.attempt.page)
            if close:
                try:
                    held.attempt.page.close()
                except Exception:
                    pass
        return held

    def watch(self):
        """Look at the pages that wait for the person: an application they sent, a
        sign-in or a check they solved. None: nothing changed."""
        out = None
        for ident, held in list(self.parked.items()):
            with self.service.connection() as db:
                task = queue.load(db, ident)
            if task["state"] in queue.DONE:
                self.leave(ident)
                continue
            try:
                if held.attempt.page.is_closed():
                    self.leave(ident)
                    continue
                self.browser.kept.add(held.attempt.page)
                gone = held.used()
                kind = held.attempt.success(held.attempt.text, held.attempt.first)
                if kind:
                    self.completed(held, kind)
                    out = 0
                    continue
                held.attempt.notice()
                if gone < TOUCH:
                    self.held = time.monotonic() + TOUCH - gone
                    self.active = time.monotonic()  # Closing the app now would lose their work.
                if held.state == "auth" and task["state"] == "auth" and self.solved(held, gone):
                    with self.service.connection() as db:
                        queue.move(db, ident, "waiting", "resolved", next_at=0, attempts=0)
                        if held.reason.startswith("login"):
                            queue.signed(db, task)
                    self.browser.remember()
                    self.resume(ident)
                    out = 0
            except Exception:
                if held.attempt.page.is_closed():
                    self.leave(ident)
                # Changing page: look again on the next turn.
        return out

    def solved(self, held, gone):
        attempt = held.attempt
        if attempt.obstacle() or attempt.last and browser.challenge(attempt.page):
            held.clear = 0
            return False
        held.clear = held.clear or time.monotonic()
        # The person may be about to press the button, or the portal may send by itself.
        wait = 8 if attempt.last else 2
        if attempt.last and held.posted > held.since:
            return False
        return time.monotonic() - held.clear > wait and gone > 1.5

    def completed(self, held, kind):
        """Sent by the person on the page JobHack left open."""
        found = held.attempt.evidence(kind) | dict(by="user")
        with self.service.connection() as db:
            for question, value in held.attempt.typed():
                learned(db, question, value)
            confirm(self.service, db, held.task["id"], "sent-by-user", found)
        self.browser.remember()
        self.leave(held.task["id"], close=False)
        self.held = 0

    def resume(self, ident):
        """Go on at once with an application whose page is open and ready."""
        with self.service.connection() as db:
            task = queue.load(db, ident)
            row = queue.campaign(db, task["campaign"])
            if row["status"] != "running" and ident not in self.helped or task["state"] not in queue.READY:
                return False
            if not policy.load(self.service, db).get("authorized") or not queue.claim(db, ident, "runner"):
                return False
        self.process(task, row)
        return True

    # ------------------------------------------------------------ one step

    def step(self):
        """None: nothing to do. 0: advanced. Seconds: wait."""
        with self.service.connection() as db:
            row = queue.running(db)
            if not row:
                return None
            opts = row["options"]
            if not policy.load(self.service, db).get("authorized"):
                queue.control(db, row["id"], "pause", "not-authorized")
                return None
        if self.held > time.monotonic():
            return self.held - time.monotonic()  # The person is working in the window.
        if opts["follow"] and not self.once:
            self.follow()
        with self.service.connection() as db:
            row = queue.running(db)
            if not row:
                return None
            opts = row["options"]
            states = dict(db.execute("SELECT state,count(*) FROM apply_task WHERE campaign=? GROUP BY state", (row["id"],)))
            ready = sum(states.get(s, 0) for s in queue.READY)
            if states.get("found") and ready < 100:
                queue.screen(db, row["id"], opts)
                return 0
            if not ready:
                if states.get("found"):
                    return 0
                if opts["follow"]:
                    # Everything known is handled. The campaign stays open for new jobs.
                    wanted = "help" if any(states.get(s) for s in queue.HELP) else "watching"
                    if row["reason"] != wanted:
                        self.tidy(db, row)
                        db.execute("UPDATE apply_campaign SET reason=? WHERE id=?", (wanted, row["id"]))
                    return None if self.once else max(1, self.next_search(row["id"], db) - time.time())
                if not any(states.get(s) for s in queue.HELP):
                    self.tidy(db, row)
                    db.execute("UPDATE apply_campaign SET status='finished',reason='',finished=? WHERE id=?", (store.now(), row["id"]))
                elif row["reason"] != "help":
                    db.execute("UPDATE apply_campaign SET reason='help' WHERE id=?", (row["id"],))
                return None
            if opts["daily"] and queue.sent_today(db, row["id"]) >= opts["daily"]:
                db.execute("UPDATE apply_campaign SET reason='daily-limit' WHERE id=?", (row["id"],))
                return 60
            task, wait = queue.next_task(db, row["id"], opts["interval"])
            if not task:
                if wait and wait > 1e9:
                    db.execute("UPDATE apply_campaign SET reason='blocked' WHERE id=?", (row["id"],))
                    return None
                return wait if wait is not None else 1
            last = queue.domain(db, "all")["last"]
            if task["channel"] != "simulated" and last + opts["interval"][2] > time.time():
                return last + opts["interval"][2] - time.time()
            if row["reason"]:
                db.execute("UPDATE apply_campaign SET reason='' WHERE id=?", (row["id"],))
            if self.gated(db, task):
                # Same portal, same account: it would only stop at the same sign-in.
                queue.move(db, task["id"], "auth", "login")
                return 0
            if not queue.claim(db, task["id"], "runner"):
                return 0
            queue.started(db, task)
            queue.put_domain(db, queue.domain(db, "all") | dict(last=time.time()))
        self.process(task, row)
        return self.offline

    def tidy(self, db, row):
        """End of a round: the resumes written for it follow the choice of the person."""
        self.freed += tidy.clean(self.service, db, row["options"].get("cleanup", "light"), row["id"])["bytes"]

    def gated(self, db, task):
        site = logins.SHARED.get(task["platform"])
        if not site or task["id"] in self.parked:
            return False
        waiting = db.execute(
            "SELECT 1 FROM apply_task WHERE campaign=? AND platform=? AND state='auth' AND reason IN ('login','login-refused') LIMIT 1", (task["campaign"], task["platform"])
        ).fetchone()
        return bool(waiting) and not logins.find(self.service, db, "https://" + site)

    def next_search(self, ident, db):
        last = self.service.get(db, "applyFollow", {})
        return last["next"] if last.get("campaign") == ident else 0

    def follow(self, refresh=True, due=False):
        """Add new jobs that match the filters authorized when the campaign started."""
        with self.service.connection() as db:
            row = queue.running(db)
            if not row or not row["options"]["follow"]:
                return 0
            last = self.service.get(db, "applyFollow", {})
            if last.get("campaign") != row["id"]:
                # The first list was built from a search made just before the start.
                last = dict(campaign=row["id"], next=time.time() + FOLLOW, at="", added=0)
                self.service.put(db, "applyFollow", last)
            if not due and time.time() < last["next"]:
                return 0
        errors = False
        if refresh:
            try:
                with self.service.exclusive(reading=True):
                    self.active = time.monotonic() + 900
                    failed = self.service.refresh()
                    with self.service.connection() as db:
                        errors = bool(failed) and len(failed) >= db.execute("SELECT count(*) FROM boards").fetchone()[0]
            except ValueError:
                errors = True  # Another refresh is running: its result is read next time.
            self.active = time.monotonic()
        from .center import selected

        with self.service.connection() as db:
            # The person may have stopped the campaign during the refresh.
            row = queue.running(db)
            if not row or row["id"] != last["campaign"]:
                return 0
            added = 0 if errors else queue.extend(db, row, selected(self.service, db, row["options"]), adapters.identify)
            last = dict(
                campaign=row["id"], at=last["at"] if errors else store.now(), added=last["added"] + added,
                next=time.time() + (600 if errors else FOLLOW),
            )
            self.service.put(db, "applyFollow", last)
        return added

    def assist(self):
        """A person asked to open one task, or a portal, to sign in or solve a check."""
        with self.service.connection() as db:
            wanted = self.service.get(db, "applyAssist", {})
            if not wanted:
                return None
            task = row = None
            if wanted.get("task"):
                task = queue.load(db, wanted["task"])
                row = queue.campaign(db, task["campaign"])
                if task["state"] not in queue.READY or not queue.claim(db, task["id"], "runner"):
                    self.service.put(db, "applyAssist", {})
                    return 0
        try:
            if task and not self.once:
                # The page stays open and the queue goes on: watch() sees the result.
                self.helped.add(task["id"])
                self.process(task, row, show=True)
            elif task:
                self.process(task, row, assist=row["options"]["assist"] * 60 or 600)
            else:
                self.portal(wanted["url"])
        finally:
            with self.service.connection() as db:
                self.service.put(db, "applyAssist", {})
        return 0

    def examine(self):
        """Portal check asked for by the candidate, or due before a campaign."""
        with self.service.connection() as db:
            if not self.service.get(db, health.KEY, {}).get("run"):
                return None
        try:
            health.run(
                self.service, lambda: self.browser.start(None if self.browser.context else False), self.halt.is_set,
                lambda: setattr(self, "active", time.monotonic()),
            )
        finally:
            if not self.halt.is_set():
                with self.service.connection() as db:
                    health.ask(self.service, db, False)
        return 0

    def portal(self, url):
        """Manual sign-in. The page stays open until the person closes it."""
        self.browser.start(True if self.visible is None else self.visible)
        page = self.browser.page()
        page.goto(url, wait_until="domcontentloaded")
        end = time.monotonic() + 1200
        while time.monotonic() < end and not self.halt.is_set() and not page.is_closed():
            self.active = time.monotonic()
            try:
                page.wait_for_timeout(700)
            except Exception:
                break
            with self.service.connection() as db:
                if not self.service.get(db, "applyAssist", {}):
                    break
        self.browser.remember()
        with self.service.connection() as db:
            # Every application that waited for this portal gets another turn.
            queue.entered(db, logins.host_of(url))

    # -------------------------------------------------------------- a task

    def process(self, task, row, assist=0, show=False):
        start = time.monotonic()
        attempt = None
        self.offline = 0
        opts = row["options"]
        try:
            job = self.posting(task)
            document, responder, hooks = self.prepare(task, job, row)
            if task["channel"] == "email":
                evidence, state = self.email(task, job, document, hooks), "smtp"
            else:
                evidence = self.official(task, responder, hooks)
                state = "confirmed"
                if evidence is None:
                    show = show or opts["visible"] or bool(assist)
                    self.browser.start(show if self.visible is None else self.visible)
                    held = self.leave(task["id"], close=False)
                    if held and not held.attempt.page.is_closed():
                        attempt = held.attempt
                        if show:
                            attempt.page.bring_to_front()
                        evidence = attempt.again(responder, hooks)
                    else:
                        attempt = Attempt(self.browser.page(), task, responder, hooks, assist=assist, private=self.private(responder))
                        evidence = attempt.run()
                    if opts["screenshots"]:
                        evidence["screenshot"] = self.screenshot(attempt.page, task)
            with self.service.connection() as db:
                record(db, job, document["version"], state)
                queue.move(db, task["id"], state, evidence=store.dump(evidence), seconds=time.monotonic() - start, next_at=0)
                queue.checkpoint(db, task["id"], question="", rule="", help="")
                queue.outcome(db, task, True)
                if attempt:
                    queue.signed(db, task)
            if attempt:
                self.browser.remember()
        except Paused:
            self.finish(task, start, "uncertain" if attempt and attempt.sent else "waiting", "paused", attempts=max(0, task["attempts"]))
        except documents.Unavailable as err:
            self.finish(task, start, "review", str(err))
        except browser.Missing:
            self.finish(task, start, "waiting", "browser", attempts=task["attempts"])
            raise
        except browser.Stop as stop:
            state = self.stopped(task, start, stop, opts, attempt)
            if attempt:
                self.browser.remember()
                if attempt.ready:
                    with self.service.connection() as db:
                        queue.signed(db, task)
                self.park(task, row, attempt, state, stop.reason)
        except Exception as err:
            if attempt and attempt.sent:
                self.finish(task, start, "uncertain", "interrupted-after-submit")
            elif "closed" in str(err).lower() or "crash" in str(err).lower():
                # The window was closed or the browser died: reopen on the next task.
                self.browser.stop()
                self.stopped(task, start, browser.Temporary("browser-closed"), opts, attempt)
            else:
                self.stopped(task, start, browser.Temporary("page-" + type(err).__name__), opts, attempt)

    def finish(self, task, start, state, reason, **columns):
        with self.service.connection() as db:
            queue.move(db, task["id"], state, reason, seconds=time.monotonic() - start, **columns)

    def stopped(self, task, start, stop, opts, attempt):
        state, reason, columns = stop.state, stop.reason, {}
        if attempt and attempt.sent and state != "uncertain":
            state = "uncertain"
        tries = task["attempts"] + 1
        with self.service.connection() as db:
            if isinstance(stop, browser.Limited):
                wait = stop.more.get("after") or queue.backoff(tries, 300)
                queue.limited(db, task, wait)
                columns = dict(next_at=time.time() + wait)
                # The portal asked to slow down: not an error of this application.
                if tries > opts["attempts"] + 5:
                    state = "failed"
            elif reason == "offline":
                self.offline = OFFLINE
                state, columns = "waiting", dict(attempts=task["attempts"], next_at=time.time() + OFFLINE)
            elif isinstance(stop, TRANSIENT):
                queue.outcome(db, task, False, "layout" if isinstance(stop, browser.Layout) else reason)
                if state == "retry":
                    if tries >= opts["attempts"]:
                        state = "failed"
                    else:
                        columns = dict(next_at=time.time() + queue.backoff(tries))
            elif state in ("review", "duplicate"):
                queue.outcome(db, task, True)
            if stop.more.get("message"):
                queue.checkpoint(db, task["id"], message=stop.more["message"][:300])
            queue.move(db, task["id"], state, reason, seconds=time.monotonic() - start, **columns)
        return state

    def posting(self, task):
        """The current posting. Partial index entries are completed first."""
        with self.service.connection() as db:
            row = db.execute("SELECT body,active FROM jobs WHERE id=?", (task["job"],)).fetchone()
        if not row or not row["active"]:
            raise browser.Closed("closed")
        job = json.loads(row["body"])
        if job.get("partialIndex"):
            from .. import brazil

            try:
                brazil.hydrate(self.service, task["job"])
                with self.service.connection() as db:
                    job = json.loads(db.execute("SELECT body FROM jobs WHERE id=?", (task["job"],)).fetchone()[0])
            except Exception:
                pass  # The page itself still decides whether the posting is open.
        return job

    def prepare(self, task, job, row):
        opts = row["options"]
        with self.service.connection() as db:
            queue.move(db, task["id"], "preparing")
            facts = profile.load(db)
            name = facts.name() or (self.service.get(db, "plan", {}) or {}).get("name", "")
            document = documents.prepare(self.service, db, job, task, opts, name)
            filters = self.service.get(db, "subscription", {}) or self.service.get(db, "profile", {}) or {}
            db.execute(
                "UPDATE apply_task SET version=?,document=?,digest=? WHERE id=?",
                (document["version"], document["name"], document["digest"], task["id"]),
            )
        # The responder reads the bank during the whole attempt, on its own connection.
        responder = Responder(
            Bank(self.service), facts, None, job, resume=document["text"], platform=task["platform"],
            campaign=row["id"], extra=terms(filters.get("extra", "")), letters=opts["letters"],
        )
        with self.service.connection() as db:
            responder.rules = policy.load(self.service, db)
            db.execute("UPDATE apply_task SET family=? WHERE id=?", ((responder.families or ("",))[0], task["id"]))
        return document, responder, Hooks(self, task, job, opts, document, responder)

    @staticmethod
    def private(responder):
        p = responder.profile
        return [v for v in (p.name(), p.value("street"), p.value("preferredName")) if v]

    def official(self, task, responder, hooks):
        ident = adapters.identify(task["url"])
        with self.service.connection() as db:
            secret = api.key(self.service, db, task["platform"], ident["org"])
        if not secret:
            return None
        try:
            found = api.submit(task, ident, secret, responder, hooks, self.call)
            with self.service.connection() as db:
                db.execute("UPDATE apply_task SET channel='api' WHERE id=?", (task["id"],))
            return found
        except api.Unusable:
            return None

    def email(self, task, job, document, hooks):
        with self.service.connection() as db:
            plan = self.service.get(db, "plan", {}) or {}
            secret = self.service.get(db, "secret")
            approved = self.service.get(db, "approvedKit", {}) if plan.get("smart") else {}
            if db.execute("SELECT 1 FROM sent WHERE id=? OR fingerprint=?", (job["id"], delivery.fingerprint(job))).fetchone():
                raise browser.Already("already-applied")
        address, kind, reason = mail.destination(job, plan)
        if reason:
            raise browser.Review(reason)
        if not secret:
            raise browser.Review("email-account")
        hooks.state("validating")
        log = [dict(kind="resume", name=document["name"], digest=document["digest"], size=document["size"], version=document["version"], proof="attachment")]
        hooks.before([], log)

        def reserve():
            with self.service.connection() as db:
                db.execute("INSERT INTO sent VALUES(?,?,?,?)", (job["id"], delivery.fingerprint(job), store.now(), "Verificar envio"))
            hooks.sending()

        result = mail.send(job, plan, approved, secret, document, reserve)
        if result == "accepted":
            return dict(kind="smtp", message="", url="", reference="", address=kind, at=store.now(), files=log)
        if result == "uncertain":
            raise browser.Uncertain("unconfirmed")
        if result == "password":
            raise browser.Review("email-account")
        if result == "refused":
            # The server refused the recipient, so nothing was delivered.
            hooks.unsent()
            with self.service.connection() as db:
                db.execute("DELETE FROM sent WHERE id=? AND status='Verificar envio'", (job["id"],))
            raise browser.Review("address-refused")
        raise browser.Temporary("smtp-connection")

    def screenshot(self, page, task):
        """Optional. Form values are masked before the picture is taken."""
        folder = self.service.folder / "evidence"
        folder.mkdir(exist_ok=True)
        name = f"task-{task['id']}.png"
        try:
            page.screenshot(path=str(folder / name), mask=[page.locator("input,textarea,select")])
            return name
        except Exception:
            return ""


def record(db, job, version, state):
    """Same history the manual flow uses, so search and outcomes agree."""
    if state == "smtp":
        db.execute("UPDATE sent SET status='Aceito pelo servidor' WHERE id=?", (job["id"],))
    # The unchanged resume is shared by many applications and keeps its origin.
    db.execute("UPDATE versions SET origin='accepted' WHERE num=? AND job=?", (version, job["id"]))
    progress.award(db, "apply")
    db.execute(
        """INSERT INTO track VALUES(?,'Candidatura','','') ON CONFLICT(id) DO UPDATE SET status='Candidatura'
           WHERE status NOT IN ('Entrevista','Proposta')""",
        (job["id"],),
    )
    outcomes.record(db, job, "Candidatura", store.now(), accepted=version or None)


def confirm(service, db, ident, note, found):
    """An application the person finished: same result and history as the engine's."""
    task = queue.load(db, ident)
    queue.move(
        db, ident, "smtp" if task["channel"] == "email" else "confirmed", note, submitted_at=task["submitted_at"] or store.now(),
        evidence=store.dump(task["evidence"] | found), next_at=0,
    )
    queue.checkpoint(db, ident, question="", rule="", help="")
    queue.answered(db, ident)
    job = db.execute("SELECT body FROM jobs WHERE id=?", (task["job"],)).fetchone()
    if job:
        record(db, json.loads(job[0]), task["version"], "smtp" if task["channel"] == "email" else "confirmed")
    return queue.load(db, ident)


class Bank:
    """Minimal connection used by the responder: one short transaction per query."""

    def __init__(self, service):
        self.service = service

    def execute(self, sql, values=()):
        with self.service.connection() as db:
            cursor = db.execute(sql, values)
            rows = cursor.fetchall() if cursor.description else []
        return Rows(rows)


class Rows(list):
    def fetchall(self):
        return self

    def fetchone(self):
        return self[0] if self else None
