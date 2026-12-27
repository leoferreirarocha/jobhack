"""What happens around the person: accounts of portals, sign-ins that are optional,
pages left open and applications finished by hand. Local fixtures only."""

import traceback
import unittest

from jobpilot.apply import bank, center, logins, policy, profile, queue, store
from tests.test_apply_browser import FAST, READY, Case

LOGIN = """<html lang=pt-BR><body><h1>Entrar</h1><form action="/enter"><label>CPF ou e-mail<input name="username" id="u"></label>%s<button>%s</button></form>
<script>document.querySelector("form").onsubmit=async e=>{e.preventDefault();%s}</script></body></html>"""
FIRST = LOGIN % ("", "Continuar", "location.href='https://login.gupy.io/candidates/password'")
SECOND = LOGIN % (
    '<label>Senha<input type="password" id="p"></label>', "Acessar conta",
    """await fetch("/enter",{method:"POST",body:document.getElementById("u").value+"|"+document.getElementById("p").value});
    if(document.getElementById("p").value==="right"){document.cookie="s=1;domain=.gupy.io;path=/";localStorage.signed=1;location.href="https://acme.gupy.io/home"}""",
)


@unittest.skipUnless(READY, "Playwright and a browser are required")
class Person(Case):
    def setUp(self):
        super().setUp()
        with self.service.connection() as db:
            policy.save(self.service, db, dict(mode="autonomous", authorize=True))
            profile.save(db, {k: dict(value=v) for k, v in dict(
                disability="yes", disabilityType="visual", disabilityDescription="Baixa visão", accommodationNeeded="no", github="https://github.com/ana-example",
            ).items()})

    def account(self, password="right"):
        with self.service.connection() as db:
            return logins.save(self.service, db, dict(site="https://login.gupy.io/x", user="ana@example.org", password=password))

    def gupy(self):
        self.site.on("GET", r"^login\.gupy\.io/candidates/signin", 200, FIRST)
        self.site.on("GET", r"^login\.gupy\.io/candidates/password", 200, SECOND)
        self.site.on("GET", r"^acme\.gupy\.io/home", 200, "<html lang=pt-BR><body><h1>Minhas candidaturas</h1></body></html>")
        self.site.on("GET", r"^acme\.gupy\.io/jobs/", 200, """<html lang=pt-BR><body><h1>Desenvolvedor Unity</h1><button id=go>Candidatar-se</button><script>
        go.onclick=()=>{location.href=document.cookie.includes("s=1")?"https://acme.gupy.io/candidates/application/1":"https://login.gupy.io/candidates/signin"}</script></body></html>""")

    def live(self, act, turns=40):
        """The window of the person: act(runner, turn) runs between two steps."""
        runner = self.make()
        runner.keep = True
        count = [0]

        def sleep(_):
            count[0] += 1
            if act(runner, count[0]) or count[0] > turns:
                runner.halt.set()
            else:
                for held in list(runner.parked.values())[:1]:
                    held.attempt.page.wait_for_timeout(250)

        stopped, self.trouble = runner.stopped, []

        def noted(*args):
            self.trouble.append(traceback.format_exc())
            return stopped(*args)

        runner.sleep, runner.stopped = sleep, noted
        runner.serve()
        return runner

    # ------------------------------------------------------------ the form

    def test_optional_sign_in_and_conditional_statements(self):
        self.start("person")
        self.run_once()
        self.assertEqual(self.state(), ("confirmed", ""), self.task()["checkpoint"])
        body = self.site.sent(r"^hr\.example\.org/send")[0][1].decode("utf8", "replace")
        for name, value in dict(d="Sim", t="Visual", a="Não").items():
            self.assertIn(f'name="{name}"\r\n\r\n{value}', body)
        # The dates of the last job come from the resume. It ended, so the end is there.
        self.assertRegex(body, r'name="sy"\r\n\r\n20\d\d')
        self.assertRegex(body, r'name="ey"\r\n\r\n20\d\d')
        self.assertNotIn('name="cur"', body)
        found = self.answers()
        self.assertEqual({found[k]["rule"] for k in ("disability", "disabilityType", "accommodation")}, {"statement"})

    def test_current_job_has_no_end_date(self):
        with self.service.connection() as db:
            text = self.service.get(db, "resume", "").replace("06/2023 - 05/2026", "06/2023 - Present")
            self.service.put(db, "resume", text)
            profile.save(db, {"experiences": dict(value=[dict(company="Sample Studio", title="Game Developer", start="2023-06", current=True)])})
        self.start("person")
        self.run_once()
        self.assertEqual(self.state(), ("confirmed", ""), self.task()["checkpoint"])
        body = self.site.sent(r"^hr\.example\.org/send")[0][1].decode("utf8", "replace")
        self.assertIn('name="cur"\r\n\r\n1', body)
        self.assertIn('name="sm"\r\n\r\nJunho', body)
        self.assertNotIn('name="ey"', body)

    def test_field_the_page_asks_for_is_answered(self):
        self.site.flags = dict(github=True)
        self.start("person")
        self.run_once()
        self.assertEqual(self.state(), ("confirmed", ""), self.task()["checkpoint"])

    # ------------------------------------------------------------ accounts

    def test_account_enters_and_the_application_goes_on(self):
        self.gupy()
        self.assertEqual(self.account(), "gupy.io")
        self.start("gupy")
        self.run_once()
        self.assertEqual(self.state(), ("confirmed", ""), self.task()["checkpoint"])
        self.assertEqual(self.site.sent(r"^login\.gupy")[0][1], b"ana@example.org|right")
        # The password is in no table that a report, a backup or the screen reads.
        with self.service.connection() as db:
            self.assertNotIn("right", store.dump(logins.view(self.service, db)))
            for table in store.TABLES:
                self.assertNotIn("right|", store.dump([list(r) for r in db.execute(f"SELECT * FROM {table}")]))

    def test_refused_password_is_tried_once(self):
        self.gupy()
        self.account("wrong")
        self.start("gupy", "https://acme.gupy.io/jobs/778900")
        self.run_once()
        self.assertEqual(self.state(1), ("auth", "login-refused"))
        self.assertEqual(self.state(2), ("auth", "login"))
        self.assertEqual(len(self.site.sent(r"^login\.gupy")), 1)
        with self.service.connection() as db:
            self.assertTrue(logins.view(self.service, db)[0]["refused"])
        # The corrected account gives every application of the portal another turn.
        with self.service.connection() as db:
            logins.save(self.service, db, dict(site="gupy.io", user="ana@example.org", password="right"))
            self.assertEqual(queue.entered(db, "gupy.io"), 2)
        self.run_once()
        self.assertEqual([self.state(i) for i in (1, 2)], [("confirmed", "")] * 2, "\n".join(self.trouble))

    def test_account_is_typed_only_on_its_own_site(self):
        self.account()
        with self.service.connection() as db:
            self.assertIsNone(logins.find(self.service, db, "https://gupy.io.example.org/login"))
            self.assertIsNone(logins.find(self.service, db, "http://login.gupy.io/"))
            self.assertIsNone(logins.find(self.service, db, "https://notgupy.io/"))
            self.assertEqual(logins.find(self.service, db, "https://login.gupy.io/a")["site"], "gupy.io")
        for bad in ("com.br", "localhost", "", "myworkdayjobs.com"):
            with self.assertRaises(ValueError):
                logins.site(bad)
        # A form that posts somewhere else never receives it.
        self.gupy()
        self.site.on("GET", r"^login\.gupy\.io/candidates/password", 200, SECOND.replace('action="/enter"', 'action="https://evil.example.org/x"'))
        self.start("gupy")
        self.run_once()
        self.assertEqual(self.state(), ("auth", "login"))
        self.assertEqual(self.site.sent(r"^login\.gupy|evil"), [])

    def test_session_survives_the_window(self):
        web = self.runner.browser
        page = web.start(False).page()
        page.goto("https://hr.example.org/apply")
        page.evaluate("document.cookie='sid=abc;path=/'")
        web.close()
        self.assertTrue(web.session.exists())
        page = web.start(False).page()
        page.goto("https://hr.example.org/apply")
        self.assertIn("sid=abc", page.evaluate("document.cookie"))

    # ----------------------------------------------------- pages left open

    def test_application_sent_by_hand_is_recognized_and_learned(self):
        self.site.flags = dict(unknown=True)
        self.start("person", "https://hr.example.org/apply?job=2")
        seen = []

        def act(runner, turn):
            if self.state(1)[0] == "confirmed" and not seen:
                seen.append(turn)
            if self.state(1)[0] == "review" and self.state(2)[0] == "review" and 1 in runner.parked:
                page = runner.parked[1].attempt.page
                if not page.locator("#u").count():
                    return False
                if not page.locator("#u").input_value():
                    page.fill("#u", "MTB 1234")
                    runner.held = 0
                else:
                    page.click("text=Enviar candidatura")
            return self.state(2)[0] == "confirmed"

        self.live(act)
        self.assertEqual(self.state(1), ("confirmed", "sent-by-user"))
        self.assertEqual(self.task(1)["evidence"]["by"], "user")
        self.assertEqual(self.task(1)["evidence"]["reference"], "HR-7001")
        # The same question of the other application is answered with what was typed.
        self.assertEqual(self.state(2), ("confirmed", ""))
        self.assertIn(b"MTB 1234", self.site.sent(r"/send")[1][1])
        with self.service.connection() as db:
            self.assertEqual(db.execute("SELECT status FROM track WHERE id='job0'").fetchone()[0], "Candidatura")
            self.assertEqual(bank.pending(db), [])

    def test_sign_in_on_the_open_page_continues_the_queue(self):
        self.gupy()
        self.start("gupy", "https://acme.gupy.io/jobs/778900")

        def act(runner, turn):
            if self.state(1) == ("auth", "login") and 1 in runner.parked:
                page = runner.parked[1].attempt.page
                if page.url.endswith("signin"):
                    page.goto("https://login.gupy.io/candidates/password")
                    page.fill("#u", "ana@example.org")
                    page.fill("#p", "right")
                    page.click("button")
            return all(self.state(i)[0] == "confirmed" for i in (1, 2))

        self.live(act, 90)
        self.assertEqual([self.state(i) for i in (1, 2)], [("confirmed", "")] * 2)

    def test_answer_in_jobhack_continues_on_the_same_page(self):
        self.site.flags = dict(unknown=True)
        self.start("person", options=FAST)

        def act(runner, turn):
            if self.state()[0] == "review" and runner.parked:
                with self.service.connection() as db:
                    center.answer_review(self.service, db, dict(id=bank.pending(db)[0]["id"], answer="MTB 9"))
            return self.state()[0] == "confirmed"

        self.live(act)
        self.assertEqual(self.state(), ("confirmed", ""))
        self.assertEqual(len([v for v in self.site.visits if "hr.example.org" in v]), 1)

    def test_person_says_it_was_sent(self):
        self.site.flags = dict(unknown=True)
        self.start("person")
        self.run_once()
        self.assertEqual(self.state()[0], "review")
        center.action(self.service, "applyReconcile", dict(task=1, result="applied"))
        self.assertEqual(self.state(), ("confirmed", "confirmed-by-user"))
        self.assertTrue(self.task()["submitted_at"])
        with self.service.connection() as db:
            self.assertEqual(center.pending(db)["items"], [])
        with self.assertRaises(ValueError):
            center.action(self.service, "applyReconcile", dict(task=1, result="missing"))


if __name__ == "__main__":
    unittest.main()
