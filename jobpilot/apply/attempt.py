"""One application in the browser, from the page to verifiable evidence."""

import re
import time
from hashlib import sha256
from urllib.parse import urlsplit, urlunsplit

from ..matching import fold
from . import adapters, browser, forms, store
from .answers import Answer, Pending, Skip, contradictions

PAGES = 15
ROUNDS = 6
# Fields every application form has at least one of.
# Seconds to wait for a confirmation after the click.
CONFIRM = 25
CORE = {"fullName", "firstName", "lastName", "email", "phone", "resume", "linkedin", "coverLetter"}


class Paused(Exception):
    """The candidate paused or cancelled. Nothing was submitted."""


class Attempt:
    """hooks: state(name), point(**values), save(field, question, answer),
    ask(pending), file(kind) -> document or None, before(rows), sending(), unsent(),
    stopped() -> bool."""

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

    # ----------------------------------------------------------- navigation

    def run(self):
        self.hooks.state("navigating")
        self.open(self.adapter.target(self.task["url"]))
        self.enter()
        return self.steps()

    def open(self, url):
        try:
            response = self.page.goto(url, wait_until="domcontentloaded")
        except Exception as err:
            self.network(err)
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
            self.guard()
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
        kind = browser.challenge(self.page)
        if kind:
            return kind
        if self.adapter.login and re.search(self.adapter.login, self.page.url):
            return "login"
        _, data = self.read()
        if data["password"]:
            return "login"
        return "mfa" if data["code"] else ""

    def guard(self):
        kind = self.obstacle()
        if kind:
            self.human(kind)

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

    def enter(self):
        """Reach the form: known address, apply button, or a login for the person."""
        for turn in range(4):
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
                if browser.CLOSED.search(text):
                    raise browser.Closed("closed")
            if ready:
                return
            button = forms.button(data, forms.ENTRY)
            if not button:
                if turn and data["fields"] and (forms.button(data, forms.NEXT) or forms.button(data, forms.SUBMIT)):
                    return
                raise browser.Layout("no-form")
            self.click(frame, button)
        raise browser.Layout("no-form")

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
        seen = {}
        for number in range(1, PAGES + 1):
            self.check()
            self.guard()
            self.hooks.state("reading")
            self.hooks.point(page=number)
            frame, data = self.read()
            mark = forms.signature(data) + "|" + self.page.url.split("#")[0]
            seen[mark] = seen.get(mark, 0) + 1
            if seen[mark] > 2:
                raise browser.Review("page-error", message=self.errors(data))
            frame, data = self.complete(frame, data)
            following, final = forms.button(data, forms.NEXT), forms.button(data, forms.SUBMIT, inside=True)
            if following and not (final and final["submit"] and not following["submit"]):
                self.hooks.state("validating")
                self.missing(frame, data)
                self.click(frame, following)
                _, after = self.read()
                if forms.signature(after) == forms.signature(data) and after["errors"]:
                    raise browser.Review("page-error", message=self.errors(after))
                continue
            if final:
                return self.submit(frame, data, final)
            raise browser.Layout("no-button")
        raise browser.Layout("too-many-pages")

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
            fresh = [f for f in data["fields"] if self.key(f) not in done]
            if not fresh:
                break
            # Files first: several portals read the resume and overwrite the form.
            for f in [f for f in fresh if f["type"] == "file"]:
                self.check()
                done[self.key(f)] = self.attach(frame, f, waiting)
            fresh = [f for f in fresh if f["type"] != "file"]
            for f in fresh:
                if f["type"] == "combobox" and not f["options"]:
                    f["options"] = forms.expand(frame, f)
            self.hooks.state("answering")
            # A menu whose options depend on what is typed takes a text answer.
            shaped = [f | dict(type="text") if f["type"] == "combobox" and not f["options"] else f for f in fresh]
            questions = self.responder.read(shaped, self.lang, self.adapter.hints)
            for f, question in zip(fresh, questions):
                self.check()
                done[self.key(f)] = self.field(frame, f, question, waiting)
            self.page.wait_for_timeout(150)
            frame, data = self.read()
        if waiting:
            # Everything known was answered, so the person is asked once.
            for pending in waiting:
                self.hooks.ask(pending)
            raise browser.Review(waiting[0].reason, count=len(waiting))
        self.verify(frame, data, done)
        return self.read()

    @staticmethod
    def key(f):
        return "|".join((f["name"] or f["id"], f["type"], fold(f["label"])[:200]))

    def field(self, frame, f, question, waiting):
        self.hooks.point(question=question.text[:300], rule="")
        found = self.responder.answer(question, f["required"])
        kept = f.get("value")
        if isinstance(found, Skip):
            return None
        if isinstance(found, Pending):
            if question.category == "A" and isinstance(kept, str) and kept.strip() and f["type"] in ("text", "email", "tel", "url", "textarea"):
                # Data the portal already holds for this account.
                found = Answer(kept, kept, "portal", "A", question.intent, facts=[dict(kind="portal", name=self.adapter.key, origin="portal")], nature="fact")
                self.keep(f, question, found)
                return found
            waiting.append(found)
            return None
        self.hooks.state("filling")
        self.hooks.point(question=question.text[:300], rule=found.rule)
        try:
            forms.fill(frame, f, found)
        except forms.FieldError as err:
            waiting.append(Pending("no-option" if err.reason == "no-option" else "format", question, found.text))
            return None
        self.keep(f, question, found)
        return found

    def keep(self, f, question, found):
        self.rows = [r for r in self.rows if r[2] != self.key(f)] + [(question, found, self.key(f))]
        self.hooks.save(self.key(f), question, found)

    def attach(self, frame, f, waiting):
        question = self.responder.read([f], self.lang, self.adapter.hints)[0]
        kind = question.intent
        others = {r["kind"] for r in self.files}
        if kind == "attachment" and "resume" not in others and f["required"]:
            kind = "resume"
        from . import documents

        document = self.hooks.file(kind, question)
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
            if not isinstance(found, Answer) or f["type"] not in ("text", "email", "tel", "url", "textarea", "number"):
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
        if clash:
            raise browser.Review("contradiction", message=", ".join(clash))
        self.hooks.before(self.rows, self.files)
        kind = browser.challenge(self.page)
        if kind:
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
