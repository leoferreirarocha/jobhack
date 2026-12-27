"""Simulated applications against local fixtures. No real portal is contacted.
Skipped where Playwright or a browser is not installed."""

import json
import os
import re
import tempfile
import time
import unittest
from pathlib import Path

from jobpilot.apply import adapters, api, attempt, bank, center, documents, engine, health, policy, profile, queue, report, store
from jobpilot.service import Service
from tests.apply_site import LINKS, Site
from tests.test_apply_answers import RESUME

if not os.environ.get("JOBHACK_CHROMIUM") and Path("/opt/pw-browsers/chromium").exists():
    os.environ["JOBHACK_CHROMIUM"] = "/opt/pw-browsers/chromium"
try:
    import playwright.sync_api  # noqa: F401

    READY = os.name == "nt" or bool(os.environ.get("JOBHACK_CHROMIUM"))
except ImportError:
    READY = False
FAST = dict(speed="custom", interval=[0, 0, 0], visible=False, attempts=2, document="base")
FACTS = dict(
    workAuthorization="Brazil", sponsorship="", consentPrivacy="yes", hybrid="yes", startMode="notice", noticeDays="30",
    city="São Paulo", country="Brazil",
    salary=dict(min=5000, ideal=6000, max=8000, currency="BRL", period="month"),
)


class Case(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        floor, queue.FLOOR = queue.FLOOR, (0, 0, 0)
        self.addCleanup(setattr, queue, "FLOOR", floor)
        self.service = Service(Path(temp.name))
        with self.service.connection() as db:
            self.service.put(db, "resume", RESUME)
            self.service.put(db, "plan", dict(name="Ana Souza Lima", language="en"))
            profile.merge(db, profile.extract(RESUME))
            profile.save(db, {k: dict(value=v) if v else dict(state="na") for k, v in FACTS.items()})
            policy.save(self.service, db, dict(mode="balanced", authorize=True))
        wait, attempt.CONFIRM = attempt.CONFIRM, 4
        self.addCleanup(setattr, attempt, "CONFIRM", wait)
        self.site = Site()
        self.call = None
        self.runner = self.make()

    def make(self):
        runner = engine.Runner(self.service, hook=self.site, visible=False, call=lambda *a: self.call(*a), sleep=lambda s: None)
        # Fixtures only: no name is resolved, not even for a speculative connection.
        runner.browser.args = ["--host-resolver-rules=MAP * ~NOTFOUND", "--no-proxy-server"]
        self.addCleanup(runner.stop)
        return runner

    def jobs(self, *names, **more):
        rows = []
        for i, name in enumerate(names):
            url = LINKS.get(name, name)
            rows.append(dict(
                id=f"job{i}", source="manual", company=f"Acme Games {i}" if len(names) > 1 else "Acme Games", title="Unity Developer", location="Brazil", mode="Remoto",
                text="We make mobile games with Unity and C#. At least 2 years of experience with Unity.", url=url, date="2026-06-01", pay=None, level="",
            ) | more)
        with self.service.connection() as db:
            self.service.save_jobs(db, rows)
        return rows

    def start(self, *names, options=None, **more):
        rows = self.jobs(*names, **more)
        with self.service.connection() as db:
            ident = queue.create(db, "Test", queue.options(FAST | (options or {})), rows, adapters.identify)
            queue.control(db, ident, "start")
        return ident

    def run_once(self, runner=None):
        return (runner or self.runner).serve(once=True, patience=5)

    def task(self, number=1):
        with self.service.connection() as db:
            return queue.load(db, number)

    def answers(self, number=1):
        with self.service.connection() as db:
            return {a["intent"]: a for a in report.answers(db, number)}

    def state(self, number=1):
        row = self.task(number)
        return row["state"], row["reason"]


@unittest.skipUnless(READY, "Playwright and a browser are required")
class Portals(Case):
    def apply(self, name, **more):
        self.start(name, **more)
        self.run_once()
        row = self.task()
        self.assertEqual((row["state"], row["reason"]), ("confirmed", ""), (row["checkpoint"], self.runner.message))
        self.assertEqual(self.site.blocked, [])
        return row

    def test_greenhouse(self):
        row = self.apply("greenhouse")
        self.assertEqual(row["platform"], "greenhouse")
        self.assertEqual(row["evidence"]["reference"], "GH-20931")
        found = self.answers()
        self.assertEqual(found["skillYears"]["answer"], "3-5 years")
        self.assertEqual(found["skillYears"]["rule"], "calculated")
        self.assertEqual(found["authorization"]["answer"], "Yes")
        body = self.site.sent()[0][1]
        self.assertEqual(len(self.site.sent()), 1)
        self.assertIn(b"3-5 years", body)
        # The honeypot stays empty and the optional letter is not attached.
        self.assertRegex(body, rb'name="website_hp"\r\n\r\n\r\n')
        self.assertRegex(body, rb'name="cover_letter"; filename=""')
        # The attached file is the recorded one, byte for byte.
        with self.service.connection() as db:
            from jobpilot import archive

            pdf = archive.lookup(db, row["version"], True)
            self.assertIn(pdf, body)
            self.assertEqual(db.execute("SELECT status FROM track WHERE id='job0'").fetchone()[0], "Candidatura")
        self.assertEqual(row["evidence"]["files"][0]["digest"], row["digest"])

    def test_greenhouse_conditional_question(self):
        self.site.flags = dict(conditional=True)
        self.start("greenhouse")
        self.run_once()
        self.assertEqual(self.task()["state"], "review")
        self.assertEqual(self.site.sent(), [])
        with self.service.connection() as db:
            rows = bank.pending(db)
            self.assertEqual([r["question"] for r in rows], ["Which authorization do you hold? *"])
            center.answer_review(self.service, db, dict(id=rows[0]["id"], answer="Citizen"))
        self.assertEqual(self.task()["state"], "waiting")
        self.run_once()
        self.assertEqual(self.state(), ("confirmed", ""))
        self.assertIn(b"Citizen", self.site.sent()[0][1])

    def test_embedded_greenhouse(self):
        row = self.apply("embed")
        self.assertEqual(row["platform"], "greenhouse")

    def test_lever(self):
        row = self.apply("lever")
        body = self.site.sent()[0][1].decode("utf8", "replace")
        # The name overwritten by the portal was corrected.
        self.assertIn("Ana Souza Lima", body)
        self.assertNotIn("PARSED WRONG NAME", body)
        self.assertRegex(body, r'cards\[1\]\[field0\]"\r\n\r\nYes')
        self.assertNotIn("CryEngine", body)
        self.assertIn("Unreal Engine", body)
        self.assertTrue(row["evidence"]["url"].endswith("/thanks"))
        self.assertEqual(self.answers()["contribution"]["nature"], "composed")

    def test_ashby(self):
        self.apply("ashby")
        body = json.loads(self.site.sent()[0][1])
        self.assertEqual(body, dict(name="Ana Souza Lima", visa="No", loc="São Paulo, São Paulo, Brazil", sal="6000"))

    def test_autocomplete_that_redraws_its_rows(self):
        # A slow search answers each letter late and replaces the rows every time.
        page = (Path(__file__).parent / "apply_fixtures" / "ashby.html").read_text("utf8")
        self.site.on("GET", r"^jobs\.ashbyhq\.com/", 200, page.replace('setTimeout(()=>{q("#locs")', 'const draw=()=>{q("#locs")').replace("},150)};", "};for(let ms=150;ms<1500;ms+=20)setTimeout(draw,ms)};"))
        self.apply("ashby")

    def test_workable(self):
        self.apply("workable")
        body = json.loads(self.site.sent()[0][1])
        self.assertEqual(body["hybrid"], "true")
        self.assertRegex(body["start"], r"^\d\d/\d\d/\d{4}$")
        self.assertTrue(self.answers()["consentPrivacy"]["private"])

    def test_gupy_in_steps(self):
        self.site.flags = dict(signed=True)
        row = self.apply("gupy")
        body = json.loads(self.site.sent("finish")[0][1])
        self.assertEqual((body["p1"], body["s"]), ("s", "6000"))
        self.assertTrue(body["curriculo"].endswith(".pdf"))
        self.assertGreater(len(body["w"]), 60)
        self.assertEqual(row["evidence"]["reference"], "BR-55821")

    def test_generic_with_banner_and_new_tab(self):
        row = self.apply("generic")
        self.assertEqual(self.answers()["skillHas"]["answer"], "No")
        self.assertEqual(row["evidence"]["reference"], "EX-1009")
        self.assertNotIn("ana@example.org", store.dump(row["evidence"]))

    def test_several_pages_files_and_conditional(self):
        with self.service.connection() as db:
            documents.attach(self.service, db, "portfolio", "folio.pdf", b"%PDF-1.4 example")
        row = self.apply("steps")
        self.assertEqual([f["kind"] for f in row["evidence"]["files"]], ["resume", "portfolio"])
        self.assertEqual(self.answers()["skillYears"]["answer"], "3")

    def test_letter_only_when_enabled(self):
        row = self.apply("greenhouse", options=dict(letters=True))
        self.assertEqual({f["kind"] for f in row["evidence"]["files"]}, {"resume", "coverLetter"})


@unittest.skipUnless(READY, "Playwright and a browser are required")
class Problems(Case):
    def test_unknown_question_waits_and_is_asked_once(self):
        self.site.flags = dict(unknown=True)
        self.start("generic", "https://careers.example.org/jobs/other", "steps")
        self.run_once()
        self.assertEqual([self.task(i)["state"] for i in (1, 2, 3)], ["review", "review", "confirmed"])
        with self.service.connection() as db:
            rows = bank.pending(db)
            self.assertEqual((len(rows), rows[0]["tasks"]), (1, 2))
            center.answer_review(self.service, db, dict(id=rows[0]["id"], answer="No"))
        self.run_once()
        self.assertEqual([self.task(i)["state"] for i in (1, 2)], ["confirmed"] * 2)
        self.assertEqual(self.answers(2)["unknown"]["rule"], "bank")

    def test_login_pauses_only_that_task(self):
        self.start("gupy", "steps")
        self.run_once()
        self.assertEqual(self.state(1), ("auth", "login"))
        self.assertEqual(self.state(2), ("confirmed", ""))
        # Signed in by the person: the same task continues.
        self.site.flags = dict(signed=True)
        with self.service.connection() as db:
            self.assertEqual(queue.requeue(db, 1, task=1), 1)
        self.run_once()
        self.assertEqual(self.state(1), ("confirmed", ""))

    def test_assist_continues_after_the_person_signs_in(self):
        self.start("gupy")
        self.run_once()
        # The login page moves on by itself, as it does after a manual sign-in.
        self.site.on("GET", r"^login\.gupy\.io", 200, "<html lang=pt-BR><body>Entrar<input type=password><script>setTimeout(()=>location.href='https://acme.gupy.io/candidates/application/1',900)</script></body></html>")
        with self.service.connection() as db:
            center.open_task(self.service, db, 1)
        self.run_once()
        self.assertEqual(self.state(), ("confirmed", ""))

    def test_captcha_is_never_answered(self):
        self.start("generic")
        self.site.on("GET", r"^careers\.example\.org/form", 200, "<html><body><h1>Just a moment...</h1><p>Verify you are human</p></body></html>")
        self.run_once()
        self.assertEqual(self.state(), ("auth", "captcha"))
        self.assertEqual(self.site.posts, [])

    def test_missing_confirmation_is_uncertain_and_never_repeated(self):
        self.site.flags = dict(silent=True)
        self.start("greenhouse")
        self.run_once()
        self.assertEqual(self.state(), ("uncertain", "unconfirmed"))
        self.run_once()
        self.assertEqual(len(self.site.sent()), 1)
        with self.service.connection() as db:
            self.assertEqual(queue.requeue(db, 1, task=1), 0)
            queue.reconcile(db, 1, "applied")
        self.assertEqual(self.task()["evidence"]["kind"], "user")

    def test_portal_messages_and_server_errors(self):
        self.site.flags = dict(refuse=True)
        self.start("generic")
        self.run_once()
        self.assertEqual(self.state(), ("review", "page-error"))
        self.assertIn("salary field", self.task()["checkpoint"]["message"])
        self.assertEqual(self.task()["submitted_at"], "")

    def test_failed_submit_is_uncertain(self):
        self.site.on("POST", r"^careers\.example\.org/form/submit", 500, "error")
        self.start("generic")
        self.run_once()
        self.assertEqual(self.state()[0], "uncertain")

    def test_unavailable_closed_and_already_applied(self):
        self.site.on("GET", r"^careers\.example\.org/jobs/gone", 404, "Not found")
        self.site.on("GET", r"^careers\.example\.org/jobs/closed", 200, "<html><body><h1>This position is no longer available</h1></body></html>")
        self.site.on("GET", r"^careers\.example\.org/jobs/again", 200, "<html><body><p>You have already applied to this job</p></body></html>")
        self.site.on("GET", r"^down\.example\.org", "abort", "connectionrefused")
        base = "https://careers.example.org/jobs/"
        self.site.on("GET", r"^acme\.gupy\.io/job/", 200, "<script>location.replace('https://acme.gupy.io/')</script>")
        self.site.on("GET", r"^acme\.gupy\.io/$", 200, "<html><body><h1>Acme</h1><a href='/jobs/77'>Desenvolvedor Unity</a></body></html>")
        self.start(base + "gone", base + "closed", base + "again", "https://down.example.org/jobs/1", "https://acme.gupy.io/job/abc")
        self.run_once()
        self.assertEqual([self.state(i) for i in (1, 2, 3)], [("ineligible", "closed"), ("ineligible", "closed"), ("duplicate", "already-applied")])
        self.assertEqual(self.state(4), ("retry", "unavailable"))
        self.assertEqual(self.state(5), ("ineligible", "closed"))
        self.assertGreater(self.task(4)["next_at"], time.time())

    def test_rate_limit_pauses_the_domain(self):
        self.addCleanup(self.runner.browser.stop)
        self.site.on("GET", r"^boards\.greenhouse\.io", 429, "slow down", {"retry-after": "120"})
        self.start("greenhouse", "https://boards.greenhouse.io/acme/jobs/99")
        with self.service.connection() as db:
            campaign = queue.running(db)
            queue.screen(db, campaign["id"], campaign["options"])
        self.assertEqual(self.runner.step(), 0)
        wait = self.runner.step()
        self.assertGreater(wait, 100)
        self.assertEqual(self.state(1), ("retry", "rate-limit"))
        self.assertEqual(self.task(2)["attempts"], 0)

    def test_unknown_layout_opens_the_circuit(self):
        self.site.on("GET", r"^boards\.greenhouse\.io", 200, "<html><body><h1>New design</h1><p>Nothing here</p></body></html>")
        self.start(*[f"https://boards.greenhouse.io/acme/jobs/{i}000" for i in range(1, 6)], "steps")
        self.run_once()
        states = [self.task(i)["state"] for i in range(1, 7)]
        self.assertEqual(states, ["blocked"] * 3 + ["eligible"] * 2 + ["confirmed"])
        with self.service.connection() as db:
            self.assertEqual(queue.progress(db, 1)["eta"]["state"], "blocked")
            queue.release(db, "p:greenhouse")
            self.assertIsNotNone(queue.next_task(db, 1, [0, 0, 0])[0])

    def test_interruption_during_the_form_resumes(self):
        self.start("greenhouse")
        original = engine.Hooks.save

        class Crash(BaseException):
            pass

        def crash(hooks, key, question, found):
            original(hooks, key, question, found)
            if question.intent == "skillYears":
                raise Crash()

        engine.Hooks.save = crash
        try:
            with self.assertRaises(Crash):
                self.run_once()
        finally:
            engine.Hooks.save = original
        row = self.task()
        self.assertIn(row["state"], queue.ACTIVE)
        self.assertTrue(row["version"])
        self.run_once(self.make())
        again = self.task()
        self.assertEqual((again["state"], again["version"]), ("confirmed", row["version"]))
        self.assertEqual(len(self.site.sent()), 1)

    def test_interruption_after_the_click_is_not_repeated(self):
        self.start("greenhouse")
        original = engine.Hooks.sending

        class Crash(BaseException):
            pass

        def crash(hooks):
            original(hooks)
            raise Crash()

        engine.Hooks.sending = crash
        try:
            with self.assertRaises(Crash):
                self.run_once()
        finally:
            engine.Hooks.sending = original
        self.run_once(self.make())
        self.assertEqual(self.state(), ("uncertain", "interrupted-after-submit"))
        self.assertEqual(self.site.sent(), [])

    def test_closed_window_is_retried(self):
        self.interrupt(lambda: self.runner.browser.context.close())

    @unittest.skipIf(os.name == "nt", "Uses /proc")
    def test_dead_driver_is_started_again(self):
        self.interrupt(self.kill_driver)

    def kill_driver(self):
        # The Playwright driver is the only direct child of this process.
        for path in Path("/proc").glob("[0-9]*/stat"):
            try:
                if path.read_text().rsplit(")", 1)[1].split()[1] == str(os.getpid()):
                    os.kill(int(path.parent.name), 9)
            except OSError:
                pass

    def interrupt(self, act):
        self.start("greenhouse")
        original = engine.Hooks.state
        closed = []

        def close(hooks, name):
            original(hooks, name)
            if name == "filling" and not closed:
                closed.append(1)
                act()

        engine.Hooks.state = close
        try:
            self.run_once()
        finally:
            engine.Hooks.state = original
        self.assertEqual(self.state(), ("retry", "browser-closed"))
        with self.service.connection() as db:
            db.execute("UPDATE apply_task SET next_at=0")
        self.run_once()
        self.assertEqual(self.state(), ("confirmed", ""))

    def test_pilot_asks_before_each_submission(self):
        self.start("greenhouse", options=dict(pilot=5))
        self.run_once()
        self.assertEqual(self.state(), ("review", "pilot-approval"))
        self.assertEqual(self.site.sent(), [])
        with self.service.connection() as db:
            center.approve(self.service, db, 1)
        self.run_once()
        self.assertEqual(self.state(), ("confirmed", ""))

    def test_pilot_approval_does_not_cover_changed_answers(self):
        self.start("greenhouse", options=dict(pilot=5))
        self.run_once()
        with self.service.connection() as db:
            center.approve(self.service, db, 1)
            profile.save(db, dict(linkedin=dict(value="https://www.linkedin.com/in/other-example")))
        self.run_once()
        self.assertEqual(self.state(), ("review", "pilot-approval"))

    def test_pause_keeps_the_task(self):
        ident = self.start("greenhouse")
        original = engine.Hooks.state

        def pause(hooks, name):
            original(hooks, name)
            if name == "answering":
                with self.service.connection() as db:
                    if queue.campaign(db, ident)["status"] == "running":
                        queue.control(db, ident, "pause")

        engine.Hooks.state = pause
        try:
            self.run_once()
        finally:
            engine.Hooks.state = original
        self.assertEqual(self.state(), ("waiting", "paused"))
        with self.service.connection() as db:
            self.assertEqual(queue.progress(db, ident)["eta"], dict(state="paused"))
            queue.control(db, ident, "resume")
        self.run_once()
        self.assertEqual(self.state(), ("confirmed", ""))
        self.assertEqual(self.task()["attempts"], 1)


class Official(Case):
    QUESTIONS = dict(questions=[
        dict(label="First Name", required=True, fields=[dict(name="first_name", type="input_text", values=[])]),
        dict(label="Last Name", required=True, fields=[dict(name="last_name", type="input_text", values=[])]),
        dict(label="Email", required=True, fields=[dict(name="email", type="input_text", values=[])]),
        dict(label="Resume", required=True, fields=[dict(name="resume", type="input_file", values=[]), dict(name="resume_text", type="textarea", values=[])]),
        dict(label="Do you have at least 2 years of experience with Unity?", required=True, fields=[dict(name="question_1", type="multi_value_single_select", values=[dict(label="No", value=0), dict(label="Yes", value=1)])]),
    ])

    def configure(self):
        with self.service.connection() as db:
            api.configure(self.service, db, "greenhouse", "acme", "example-key")

    def test_api_is_preferred_and_keeps_the_same_evidence(self):
        self.configure()
        calls = []

        def call(method, url, headers, body=None):
            calls.append((method, url, headers, body))
            return (200, {}, json.dumps(self.QUESTIONS if method == "GET" else dict(success="ok", id=7788)).encode())

        self.call = call
        self.start("greenhouse")
        self.run_once()
        row = self.task()
        self.assertEqual((row["state"], row["channel"], row["evidence"]["kind"], row["evidence"]["reference"]), ("confirmed", "api", "api", "7788"))
        self.assertRegex(calls[1][3], rb'name="question_1"\r\n\r\n1\r\n')
        self.assertNotIn("example-key", store.dump([row, self.site.posts]))

    def test_lost_reply_is_uncertain(self):
        self.configure()

        def call(method, url, headers, body=None):
            if method == "POST":
                raise OSError("lost")
            return 200, {}, json.dumps(self.QUESTIONS).encode()

        self.call = call
        self.start("greenhouse")
        self.run_once()
        self.assertEqual(self.state(), ("uncertain", "unconfirmed"))

    @unittest.skipUnless(READY, "Playwright and a browser are required")
    def test_refused_key_falls_back_to_the_browser(self):
        self.configure()
        self.call = lambda method, url, headers, body=None: (200, {}, json.dumps(self.QUESTIONS).encode()) if method == "GET" else (401, {}, b"")
        self.start("greenhouse")
        self.run_once()
        row = self.task()
        self.assertEqual((row["state"], row["channel"]), ("confirmed", "portal"))


@unittest.skipUnless(READY, "Playwright and a browser are required")
class PortalCheck(Case):
    def look(self):
        with self.service.connection() as db:
            health.ask(self.service, db)
        self.run_once()
        self.assertEqual((self.site.sent(), self.site.blocked, self.runner.message), ([], [], ""))
        with self.service.connection() as db:
            found = health.view(self.service, db)
            self.assertEqual((found["run"], bool(found["done"]), health.due(self.service, db)), (False, True, False))
        return {r["platform"]: r["state"] for r in found["portals"]}

    def test_every_known_form_is_recognized_and_nothing_is_filled(self):
        typed = []
        plain = health.forms.fill
        health.forms.fill = lambda *a, **k: typed.append(a) or plain(*a, **k)
        self.addCleanup(setattr, health.forms, "fill", plain)
        self.jobs("greenhouse", "lever", "ashby", "workable", "gupy", "generic", source="lever:x")
        found = self.look()
        self.assertEqual({k: v for k, v in found.items() if k != "gupy"}, dict(greenhouse="ok", lever="ok", ashby="ok", workable="ok"))
        self.assertIn(found["gupy"], ("ok", "login"))
        self.assertEqual(typed, [])

    def test_a_changed_form_is_reported_before_the_campaign(self):
        self.jobs("lever", "ashby", source="lever:x")
        self.assertEqual(self.look(), dict(lever="ok", ashby="ok"))
        self.site.on("GET", r"^jobs\.lever\.co/", body="<html><body><h1>Unity Developer</h1><p>A new page.</p></body></html>")
        self.site.on("GET", r"^jobs\.ashbyhq\.com/", 404, "<p>Not found</p>")
        self.assertEqual(self.look(), dict(lever="changed", ashby="closed"))
        with self.service.connection() as db:
            self.assertTrue(next(r for r in health.view(self.service, db)["portals"] if r["platform"] == "lever")["ok"])
            self.service.put(db, "profile", dict(self.service.get(db, "profile", {}), roles="Unity", modes=[], levels=[], kinds=[]))
            shown = center.preview(self.service, db, dict(options=dict(FAST), ids=["job0", "job1"]))
        self.assertEqual(shown["changed"], ["lever"])


class Links(unittest.TestCase):
    def test_identify(self):
        rows = dict(greenhouse=("acme", "4001234"), lever=("acme", None), ashby=("acme", None), workable=("acme", "ABCD123456"), gupy=("acme", "778899"))
        for name, (org, number) in rows.items():
            found = adapters.identify(LINKS[name])
            self.assertEqual((found["platform"], found["org"]), (name, org))
            if number:
                self.assertEqual(found["id"], number)
        self.assertEqual(adapters.identify(LINKS["embed"])["platform"], "greenhouse")
        self.assertEqual(adapters.identify("https://greenhouse.io.example.org/acme/jobs/1")["platform"], "generic")
        self.assertTrue(re.search("/apply$", adapters.get("lever").target(LINKS["lever"])))


if __name__ == "__main__":
    unittest.main()
