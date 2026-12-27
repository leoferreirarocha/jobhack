"""One application in the browser, from the page to verifiable evidence."""

import re
import time
from hashlib import sha256
from urllib.parse import urlsplit, urlunsplit

from ..matching import fold
from . import adapters, browser, forms, logins, options, store
from .answers import Answer, Pending, Skip, contradictions

PAGES = 15
ROUNDS = 6
REPAIRS = 2  # Times a message of the page is answered before asking the person.
# Fields every application form has at least one of.
# Seconds to wait for a confirmation after the click.
CONFIRM = 25
CORE = {"fullName", "firstName", "lastName", "email", "phone", "resume", "linkedin", "coverLetter"}


class Paused(Exception):
    """The candidate paused or cancelled. Nothing was submitted."""


class Attempt:
    """hooks: state(name), point(**values), save(field, question, answer),
    ask(pending), file(kind) -> document or None, before(rows), sending(), unsent(),
    stopped() -> bool, account(url) -> saved account or None, refused(account),
    learn(question, value)."""

    def __init__(self, page, task, responder, hooks, *, assist=0, private=()):
        self.page = page
        self.task = task
        self.responder = responder
        self.hooks = hooks
        self.assist = assist
        self.private = private
        self.adapter = adapters.get(task["platform"])
        self.lang = ""
        self.rows = []
        self.files = []
        self.wants = ""
        self.sent = False
        self.ready = False  # Got past any sign-in, to the form itself.
        self.last = False  # Everything filled, only a check of the person was missing.
        self.forced = set()  # Optional fields the page then asked for.
        self.left = {}  # What each field held when the page was left to the person.
        self.waiting = []
        self.tried = False

    # ----------------------------------------------------------- navigation

    def run(self):
        self.hooks.state("navigating")
        self.open(self.adapter.target(self.task["url"]))
        self.enter()
        return self.steps()

    def again(self, responder, hooks):
        """Continue on the page that stayed open, keeping what the person did there."""
        self.responder, self.hooks = responder, hooks
        self.sent, self.waiting, self.forced, self.tried, self.last = False, [], set(), False, False
        self.hooks.state("navigating")
        start = 1
        if not self.obstacle() and not self.usable(self.read()[1]):
            # Many portals open the account, not the posting, after a sign-in.
            self.open(self.adapter.target(self.task["url"]))
            start = 0
        self.enter(start)
        return self.steps()

    def leave(self):
        """The page stays open for the person: remember how it is now."""
        try:
            self.first, self.text = self.page.url, fold(browser.text_of(self.page))
            _, data = self.read()
            self.left = {self.key(f): f.get("value") for f in data["fields"]}
        except Exception:
            return False
        self.now = dict(self.left)
        return True

    def notice(self):
        """Values of the page while the person works on it."""
        _, data = self.read()
        self.now |= {self.key(f): f.get("value") for f in data["fields"]}

    def typed(self):
        """What the person answered of the questions that were missing."""
        out = []
        for key, question in self.waiting:
            value = self.now.get(key)
            if value and value != self.left.get(key) and question.kind != "file":
                if question.options and question.kind != "multi" and isinstance(value, list):
                    value = value[0]
                out.append((question, value))
        return out

    def open(self, url):
        try:
            response = self.page.goto(url, wait_until="domcontentloaded")
        except Exception as err:
            if not re.search(r"ERR_ABORTED|interrupted by another navigation|frame was detached", str(err)):
                self.network(err)
            # The page was still going somewhere, as right after a sign-in: let it arrive.
            self.settle()
            try:
                response = self.page.goto(url, wait_until="domcontentloaded")
            except Exception as again:
                self.network(again)
        self.settle()
        self.status(response)

    def network(self, err):
        text = str(err)
        if re.search(r"ERR_INTERNET_DISCONNECTED|ERR_NETWORK_CHANGED|ERR_PROXY", text):
            raise browser.Temporary("offline") from None
        if re.search(r"ERR_NAME_NOT_RESOLVED|ERR_CONNECTION|ERR_ADDRESS|ERR_TIMED_OUT|ERR_EMPTY_RESPONSE|ERR_SSL|ERR_CERT", text):
            raise browser.Temporary("unavailable") from None
        if re.search(r"Timeout", text):
            raise browser.Temporary("timeout") from None
        raise err

    def status(self, response):
        if response is None:
            return
        code = response.status
        if code == 429 or code == 503 and response.headers.get("retry-after"):
            from .queue import retry_after

            raise browser.Limited("rate-limit", after=retry_after(response.headers.get("retry-after")))
        if code in (404, 410):
            raise browser.Closed("closed")
        if code >= 500:
            raise browser.Temporary("server-error")
        if code in (401, 403):
            if self.obstacle():
                return
            raise browser.Refused("refused")

    def settle(self, wait=2500):
        """Pages built by scripts: wait until the structure stops changing."""
        try:
            self.page.wait_for_load_state("load", timeout=15000)
        except Exception:
            pass
        end, last, still = time.monotonic() + wait / 1000, None, 0
        while time.monotonic() < end:
            try:
                size = self.page.evaluate("()=>[document.body?document.body.innerText.length:0,document.querySelectorAll('input,select,textarea,button').length].join()")
            except Exception:
                size = None
            still = still + 1 if size == last and size else 0
            if still >= 3:
                return
            last = size
            self.page.wait_for_timeout(120)

    def check(self):
        if self.hooks.stopped():
            raise Paused()

    def human(self, kind):
        """Pause for the person. With the page open for them, wait and continue."""
        if not self.assist:
            raise browser.Human(kind)
        self.hooks.point(help=kind)
        try:
            self.page.bring_to_front()
        except Exception:
            pass
        end = time.monotonic() + self.assist
        while time.monotonic() < end:
            if self.hooks.stopped():
                raise Paused()
            self.page.wait_for_timeout(700)
            if not self.obstacle():
                self.hooks.point(help="")
                self.settle()
                return
        raise browser.Human(kind)

    def obstacle(self):
        """What only the person can solve. A sign-in or a CAPTCHA next to a form that
        can already be filled is not an obstacle to it."""
        kind = browser.wall(self.page)
        if kind:
            return kind
        if self.adapter.login and re.search(self.adapter.login, self.page.url):
            return "login"
        _, data = self.read()
        if data["code"]:
            return "mfa"
        if self.usable(data):
            return ""
        if data["password"]:
            return "login"
        return "captcha" if browser.widget(self.page) and not data["fields"] else ""

    def usable(self, data):
        return self.core(data) >= 2 or any(f["type"] == "file" for f in data["fields"]) or self.ready and bool(data["fields"])

    def guard(self):
        kind = self.obstacle()
        if kind == "login":
            kind = self.signin()
        if kind:
            self.hooks.point(site=logins.host_of(self.page.url))
            self.human(kind)

    def signin(self):
        """Without an account when the page allows it, else with the one the candidate
        saved for this portal. "" when solved."""
        frame, data = self.read()
        button = forms.button(data, forms.GUEST)
        if button:
            self.click(frame, button)
            if self.obstacle() != "login":
                return ""
        account = None if self.tried else self.hooks.account(self.page.url)
        if not account:
            return "login"
        if browser.widget(self.page):
            return "captcha"
        self.tried = True
        self.hooks.point(help="signin")
        result = logins.enter(self.page, account, self.settle)
        self.hooks.point(help="")
        kind = browser.challenge(self.page)
        if kind:
            return kind
        if result == "refused":
            self.hooks.refused(account)
            return "login-refused"
        if result != "in":
            return "login"
        self.settle()
        if not self.obstacle():
            _, data = self.read()
            if not self.usable(data):
                # Many portals open the account, not the posting, after a sign-in.
                self.open(self.adapter.target(self.task["url"]))
        return self.obstacle()

    def scope(self, frame):
        for selector in self.adapter.scope:
            try:
                if frame.locator(selector).count() == 1:
                    return selector
            except Exception:
                continue
        return ""

    def read(self):
        frame, data = forms.read(self.page)
        chosen = self.scope(frame)
        if chosen:
            narrow = forms.scan(frame, chosen)
            if narrow["fields"]:
                data = narrow
        return frame, data

    def core(self, data):
        questions = self.responder.read(data["fields"], self.lang, self.adapter.hints)
        return len({q.intent for q in questions} & CORE)

    def gone(self):
        """Gupy and Greenhouse send a closed posting to the list of jobs of the company."""
        asked, now = urlsplit(self.adapter.target(self.task["url"])), urlsplit(self.page.url)
        whole, short = ([p for p in u.path.split("/") if p] for u in (asked, now))
        while whole and re.fullmatch(r"apply|application|candidatar", whole[-1]):
            whole.pop()
        return asked.hostname == now.hostname and len(short) < len(whole) and whole[: len(short)] == short

    def enter(self, start=0):
        """Reach the form: known address, apply button, or a login for the person."""
        for turn in range(start, start + 5):
            self.check()
            self.adapter = adapters.recognize(self.page, self.adapter)
            self.guard()
            text = fold(browser.text_of(self.page))
            frame, data = self.read()
            self.lang = self.lang or self.language()
            ready = self.core(data) >= (1 if turn else 2) or any(f["type"] == "file" for f in data["fields"])
            if not ready:
                if browser.APPLIED.search(text):
                    raise browser.Already("already-applied")
                if browser.CLOSED.search(text) or not turn and self.gone():
                    raise browser.Closed("closed")
            if ready:
                self.ready = True
                return
            button = forms.button(data, forms.GUEST) or forms.button(data, forms.ENTRY)
            if not button:
                if turn and data["fields"] and (forms.button(data, forms.NEXT) or forms.button(data, forms.SUBMIT)):
                    self.ready = True
                    return
                if turn < start + 1 and self.slow(data):
                    continue
                raise browser.Layout("no-form")
            self.click(frame, button)
        raise browser.Layout("no-form")

    def slow(self, data):
        """A page still empty after loading gets some more time."""
        before = forms.signature(data), len(data["buttons"])
        for _ in range(10):
            self.page.wait_for_timeout(400)
            _, data = self.read()
            if (forms.signature(data), len(data["buttons"])) != before:
                self.settle()
                return True
        return False

    def language(self):
        try:
            code = (self.page.evaluate("()=>document.documentElement.lang") or "")[:2].lower()
        except Exception:
            code = ""
        return code if code in ("pt", "en") else ""

    def click(self, frame, button):
        """Follow the page, including when the button opens another tab."""
        self.cookies()
        before = list(self.page.context.pages)
        target = forms.at(frame, button["ref"])
        try:
            target.click(timeout=5000)
        except Exception:
            try:
                target.evaluate("el => el.click()", timeout=3000)
            except Exception:
                raise browser.Temporary("button") from None
        self.page.wait_for_timeout(250)
        opened = [p for p in self.page.context.pages if p not in before]
        if opened:
            old, self.page = self.page, opened[-1]
            old.close()
        self.settle()

    def cookies(self):
        """A banner over the page: refuse optional cookies, never accept them."""
        rule = re.compile(r"^(?:reject(?: all)?|decline(?: all)?|refuse|only necessary|necessary only|rejeitar(?: tod[oa]s)?|recusar|apenas (?:os )?necessarios|somente necessarios)\b")
        for frame in forms.frames(self.page):
            try:
                for row in forms.scan(frame)["buttons"]:
                    if rule.search(fold(row["text"])):
                        forms.at(frame, row["ref"]).click(timeout=1500)
                        return
            except Exception:
                continue

    # --------------------------------------------------------------- steps

    def steps(self):
        seen, repairs = {}, 0
        for number in range(1, PAGES + 1):
            self.check()
            self.guard()
            self.hooks.state("reading")
            self.hooks.point(page=number)
            frame, data = self.read()
            mark = forms.signature(data) + "|" + self.page.url.split("#")[0]
            seen[mark] = seen.get(mark, 0) + 1
            if seen[mark] > 2 + repairs:
                raise browser.Review("page-error", message=self.errors(data))
            frame, data = self.complete(frame, data)
            following, final = forms.button(data, forms.NEXT), forms.button(data, forms.SUBMIT, inside=True)
            if following and not (final and final["submit"] and not following["submit"]):
                self.hooks.state("validating")
                try:
                    self.missing(frame, data)
                    self.click(frame, following)
                    _, after = self.read()
                    if forms.signature(after) == forms.signature(data) and after["errors"]:
                        raise browser.Review("page-error", message=self.errors(after))
                except browser.Review as stop:
                    if repairs >= REPAIRS or not self.repair(stop):
                        raise
                    repairs += 1
                continue
            if final:
                try:
                    return self.submit(frame, data, final)
                except browser.Review as stop:
                    # Only while the page still has everything: nothing was accepted.
                    if self.sent or repairs >= REPAIRS or not self.repair(stop):
                        raise
                    repairs += 1
                    continue
            raise browser.Layout("no-button")
        raise browser.Layout("too-many-pages")

    def repair(self, stop):
        """The page pointed at fields: answer the ones left blank as required."""
        if stop.reason not in ("page-error", "field-invalid"):
            return False
        _, data = self.read()
        said = fold(" ".join(data["errors"]))
        blank = [f for f in data["fields"] if f["type"] != "file" and (f.get("value") in ("", None, [], False) or isinstance(f.get("value"), str) and options.PLACEHOLDER.search(fold(f["value"])))]
        found = [f for f in blank if f.get("wrong") or len(fold(f["label"])) > 3 and fold(f["label"]).strip(" *:") in said]
        if not found and re.search(r"required|obrigator|preench|fill (?:in|out)|complete", said + fold(str(stop.more.get("message", "")))):
            found = blank
        fresh = {self.key(f) for f in found if not f["required"]} - self.forced
        self.forced |= fresh
        return bool(fresh)

    def errors(self, data):
        return browser.redact("; ".join(data["errors"]), self.private)

    def missing(self, frame, data):
        names = forms.invalid(frame)
        if names:
            raise browser.Review("field-invalid", message=browser.redact("; ".join(n for n in names if n), self.private))

    def complete(self, frame, data):
        """Fill what is on screen, then what the answers revealed."""
        done, waiting = {}, []
        for _ in range(ROUNDS):
            for before, f in zip([None, *data["fields"]], data["fields"]):
                f["after"] = before["label"] if before else ""
            fresh = [f for f in data["fields"] if self.key(f) not in done]
            if not fresh:
                break
            # Files first: several portals read the resume and overwrite the form.
            files = [f for f in data["fields"] if f["type"] == "file"]
            for f in [f for f in fresh if f["type"] == "file"]:
                self.check()
                done[self.key(f)] = self.attach(frame, f, waiting, len(files) == 1)
            fresh = [f for f in fresh if f["type"] != "file"]
            for f in fresh:
                if f["type"] == "combobox" and not f["options"]:
                    f["options"] = forms.expand(frame, f)
            self.hooks.state("answering")
            # A menu whose options depend on what is typed takes a text answer.
            shaped = [f | dict(type="text") if f["type"] == "combobox" and not f["options"] else f for f in fresh]
            questions = self.responder.read(shaped, self.lang, self.adapter.hints)
            # "I still work here" removes the end date, so it goes before the dates.
            for f, question in sorted(zip(fresh, questions), key=lambda x: x[1].intent != "ongoing"):
                self.check()
                done[self.key(f)] = found = self.field(frame, f, question, waiting)
                if question.intent == "ongoing" and found and found.value is True:
                    break
            self.page.wait_for_timeout(150)
            frame, data = self.read()
        if waiting:
            # Everything known was answered, so the person is asked once.
            for pending in waiting:
                self.hooks.ask(pending)
            self.waiting = [(p.field, p.question) for p in waiting if getattr(p, "field", "")]
            raise browser.Review(waiting[0].reason, count=len(waiting))
        self.left = {}  # From here on the values on the page are the ones just checked.
        self.verify(frame, data, done)
        return self.read()

    @staticmethod
    def key(f):
        return "|".join((f["name"] or f["id"], f["type"], fold(f["label"])[:200]))

    def mine(self, f, question, waiting):
        """The person filled or corrected this field on the open page: it stays."""
        key, value = self.key(f), f.get("value")
        if key not in self.left or value in ("", None, [], False) or value == self.left[key] or f["type"] == "password":
            return None
        text = ", ".join(value) if isinstance(value, list) else str(value)
        if any(k == key and forms.same(a.text, text) for _, a, k in self.rows):
            return None  # What JobHack itself had written.
        found = Answer(value if question.kind == "multi" or not isinstance(value, list) else text, text, "typed", question.category, question.intent, nature="fact")
        self.keep(f, question, found)
        self.hooks.learn(question, value[0] if isinstance(value, list) and question.kind != "multi" else value)
        return found

    def secret(self, frame, f):
        """The application itself creates the account of the portal."""
        account = self.hooks.account(self.page.url)
        if not account:
            self.hooks.point(site=logins.host_of(self.page.url))
            raise browser.Human("account")
        if not logins.safe(frame, forms.at(frame, f["ref"]), account):
            raise browser.Human("account")
        forms.fill(frame, f, Answer(account["password"], "", "profile", "A", "password"))

    def field(self, frame, f, question, waiting):
        if f["type"] == "password":
            return self.secret(frame, f)
        self.hooks.point(question=question.text[:300], rule="")
        found = self.mine(f, question, waiting)
        if found:
            return found
        needed = f["required"] or self.key(f) in self.forced
        found = self.responder.answer(question, needed)
        kept = f.get("value")
        if isinstance(found, Skip):
            return None
        if isinstance(found, Pending):
            if question.category == "A" and isinstance(kept, str) and kept.strip() and f["type"] in ("text", "email", "tel", "url", "textarea"):
                # Data the portal already holds for this account.
                found = Answer(kept, kept, "portal", "A", question.intent, facts=[dict(kind="portal", name=self.adapter.key, origin="portal")], nature="fact")
                self.keep(f, question, found)
                return found
            found.field = self.key(f)
            waiting.append(found)
            return None
        self.hooks.state("filling")
        self.hooks.point(question=question.text[:300], rule=found.rule)
        try:
            try:
                forms.fill(frame, f, found)
            except forms.FieldError:
                raise
            except Exception:
                if self.page.is_closed():
                    raise
                raise forms.FieldError("format", f["label"]) from None  # One field, not the whole form.
        except forms.FieldError as err:
            found = self.offered(frame, f, question, needed, err) or found
            if err.rows is not None:
                if not needed:
                    return None  # Optional, and the page takes no value like it.
                pending = Pending("no-option" if err.reason == "no-option" else "format", question, found.text)
                pending.field = self.key(f)
                waiting.append(pending)
                return None
        self.keep(f, question, found)
        return found

    def offered(self, frame, f, question, needed, err):
        """A menu without the answer still showed its choices: answer among them."""
        if err.reason != "no-option" or f["type"] != "combobox":
            return None
        rows = [r for r in err.rows or () if r.strip()]
        if not rows or len(rows) > 60:
            # Typing filtered everything out: the whole list may have it in other words.
            rows = forms.expand(frame, f, 400)
        if not rows:
            return None
        again = self.responder.read([f | dict(options=rows, type="combobox")], self.lang, self.adapter.hints)[0]
        found = self.responder.answer(again, needed)
        if not isinstance(found, Answer):
            return None
        try:
            forms.fill(frame, f, found)
        except forms.FieldError:
            return None
        err.rows = None  # Solved.
        return found

    def keep(self, f, question, found):
        self.rows = [r for r in self.rows if r[2] != self.key(f)] + [(question, found, self.key(f))]
        self.hooks.save(self.key(f), question, found)

    def attach(self, frame, f, waiting, alone=False):
        question = self.responder.read([f], self.lang, self.adapter.hints)[0]
        kind = question.intent
        others = {r["kind"] for r in self.files}
        if kind == "attachment" and "resume" not in others and (f["required"] or alone):
            kind = "resume"
        from . import documents

        document = self.hooks.file(kind, question)
        old = next((r for r in self.files if r["kind"] == kind), None)
        if document and old and old["digest"] == document["digest"] and (document["name"] in (f.get("value") or "") or fold(document["name"]) in fold(browser.text_of(self.page))):
            return Answer(document["name"], document["name"], "document", "A", kind, nature="document")  # Already on this page.
        if document is None:
            if f["required"]:
                waiting.append(Pending("document-missing", question))
            return None
        reason = documents.accept(f, document["name"], document["size"])
        if reason:
            raise browser.Review(reason)
        self.hooks.state("filling")
        try:
            proof = forms.upload(frame, f, document)
        except forms.FieldError as err:
            raise browser.Review(err.reason) from None
        row = dict(kind=kind, name=document["name"], digest=document["digest"], size=document["size"], version=document["version"], proof=proof)
        self.files = [r for r in self.files if r["kind"] != kind] + [row]
        found = Answer(document["name"], document["name"], "document", "A", kind, 1.0, facts=[dict(kind="document", name=str(document["version"] or document["name"]), origin="user")], nature="document")
        self.hooks.save(self.key(f), question, found)
        self.settle(1500)
        return found

    def verify(self, frame, data, done):
        """Late scripts may replace a value. Correct it once, then ask."""
        self.hooks.state("validating")
        for f in data["fields"]:
            found = done.get(self.key(f))
            if not isinstance(found, Answer) or not f["required"] and self.key(f) not in self.forced or f["type"] not in ("text", "email", "tel", "url", "textarea", "number"):
                continue
            if not forms.same(str(found.value), f.get("value") or ""):
                try:
                    forms.fill(frame, f, found)
                except forms.FieldError as err:
                    raise browser.Review("not-kept", message=err.label[:120]) from None

    # -------------------------------------------------------------- submit

    def submit(self, frame, data, button):
        self.hooks.state("validating")
        self.missing(frame, data)
        clash = contradictions([(q, a) for q, a, _ in self.rows])
        if clash and not self.responder.rules["openQuestions"]:
            raise browser.Review("contradiction", message=", ".join(clash))
        self.hooks.before(self.rows, self.files)
        kind = browser.challenge(self.page)
        if kind:
            self.last = True
            self.human(kind)
            frame, data = self.read()
            button = forms.button(data, forms.SUBMIT, inside=True) or button
        self.check()
        old = fold(browser.text_of(self.page))
        first = self.page.url
        writes, answers = [], []

        def asked(request):
            if request.method in ("POST", "PUT", "PATCH") and not browser.ANALYTICS.search(request.url):
                writes.append(request.url)

        def answered(response):
            if response.request.method in ("POST", "PUT", "PATCH") and not browser.ANALYTICS.search(response.url):
                answers.append((response.status, response.headers.get("retry-after", "")))

        context = self.page.context
        context.on("request", asked)
        context.on("response", answered)
        try:
            # Recorded before the click: a crash from here on is never repeated.
            self.hooks.sending()
            self.sent = True
            forms.at(frame, button["ref"]).click(timeout=5000, no_wait_after=True)
            return self.confirm(old, first, writes, answers)
        except browser.Stop:
            raise
        except Paused:
            raise
        except Exception as err:
            if not writes and "Timeout" in str(err):
                self.unsent()
                raise browser.Temporary("button") from None
            raise browser.Uncertain("unconfirmed") from None
        finally:
            context.remove_listener("request", asked)
            context.remove_listener("response", answered)

    def unsent(self):
        """Nothing left the page, so the task can safely run again."""
        self.sent = False
        self.hooks.unsent()

    def success(self, old, first):
        page = self.page
        url = page.url
        if self.adapter.success_url and url != first and re.search(self.adapter.success_url, url):
            return "page"
        for frame in forms.frames(page):
            for selector in self.adapter.success:
                try:
                    if frame.locator(selector).first.is_visible():
                        return "page"
                except Exception:
                    continue
            if self.adapter.success_url and frame is not page.main_frame and re.search(self.adapter.success_url, frame.url):
                return "page"
        text = fold(browser.text_of(page))
        hit = browser.SUCCESS.search(text)
        # Wording already on the page before the click proves nothing.
        return "message" if hit and hit[0] not in old else ""

    def confirm(self, old, first, writes, answers):
        end = time.monotonic() + CONFIRM
        challenged = False
        while time.monotonic() < end:
            self.page.wait_for_timeout(250)
            try:
                kind = self.success(old, first)
            except Exception:
                continue
            if kind:
                return self.evidence(kind)
            limits = [r for r in answers if r[0] == 429]
            if limits:
                from .queue import retry_after

                self.unsent()
                raise browser.Limited("rate-limit", after=retry_after(limits[-1][1]))
            check = browser.challenge(self.page)
            if check and not challenged:
                if not self.assist:
                    if not writes:
                        self.unsent()
                        self.last = True
                        raise browser.Human(check)
                    raise browser.Uncertain("challenge-after-submit")
                challenged = True
                self.human(check)
                end = time.monotonic() + 40
                continue
            if time.monotonic() > end - CONFIRM * 0.88 or answers:
                _, data = self.read()
                rejected = answers and 400 <= answers[-1][0] < 500
                if data["errors"] and (not writes or rejected):
                    # The form is still here with its messages: nothing was accepted.
                    self.unsent()
                    raise browser.Review("page-error", message=self.errors(data))
        if not writes:
            _, data = self.read()
            if data["fields"] and self.page.url == first:
                self.unsent()
                raise browser.Layout("no-reaction")
        raise browser.Uncertain("unconfirmed")

    def evidence(self, kind):
        text = browser.text_of(self.page)
        folded = [line.strip() for line in text.splitlines() if line.strip()]
        message = next((line for line in folded if browser.SUCCESS.search(fold(line))), "")
        code = browser.REFERENCE.search(text)
        parts = urlsplit(self.page.url)
        return dict(
            kind=kind, message=browser.redact(message, self.private),
            url=urlunsplit((parts.scheme, parts.netloc, parts.path, "", "")),
            reference=code[1] if code and re.search(r"\d", code[1]) else "", at=store.now(), files=self.files,
        )

    # ----------------------------------------------------------- reconcile

    def reconcile(self):
        """Read the posting again without touching the form."""
        self.open(self.task["url"])
        self.adapter = adapters.recognize(self.page, self.adapter)
        if browser.APPLIED.search(fold(browser.text_of(self.page))):
            return dict(kind="history", at=store.now(), url=self.page.url.split("?")[0], message="", reference="", files=self.files)
        return None


def packet_digest(rows, files):
    """Identity of what the candidate approved in the pilot: answers and documents."""
    body = [[q.norm, a.text] for q, a, _ in rows] + [[f["kind"], f["digest"]] for f in files]
    return sha256(store.dump(sorted(body)).encode()).hexdigest()
