"""Persistent queue, reports, email channel and commands, at the size of real use.
Portals and mail servers are simulated; nothing leaves this computer."""

import base64
import csv
import gc
import hashlib
import io
import json
import smtplib
import tempfile
import time
import unittest
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from jobpilot import archive, delivery, launcher, vault
from jobpilot.apply import adapters, browser, center, engine, policy, profile, queue, report, store, tidy
from jobpilot.matching import analyze
from jobpilot.service import Service
from jobpilot.sources import listing
from tests.test_apply_answers import RESUME

QUESTIONS = [
    dict(label="First name", type="text"),
    dict(label="Email", type="email"),
    dict(label="How many years of experience do you have with Unity?", type="number"),
    dict(label="Do you have experience with C#?", type="radio", options=["Yes", "No"]),
    dict(label="Are you legally authorized to work in Brazil?", type="radio", options=["Yes", "No"]),
]
HOSTS = ["https://boards.greenhouse.io/org{o}/jobs/{n}", "https://jobs.lever.co/org{o}/0f0e0d0c-1111-4222-8333-{n:012d}", "https://org{o}.gupy.io/jobs/{n}", "https://careers{o}.example.org/jobs/{n}"]


def posting(n, **more):
    url = HOSTS[n % 4].format(o=n % 300, n=100000 + n)
    return analyze(listing("greenhouse:org", f"Studio {n}", "Unity Developer", "Brazil", "Unity and C#. 2 years of experience.", url, "Remoto")) | more


class Simulated(engine.Runner):
    """Everything of a real run except the page: answers, records and evidence are real."""

    def __init__(self, service, plan=lambda task: None):
        super().__init__(service, visible=False, sleep=lambda s: None)
        self.plan, self.sent, self.form = plan, [], QUESTIONS

    def official(self, task, responder, hooks):
        hooks.state("navigating")
        self.plan(task)
        hooks.state("answering")
        rows = []
        for i, q in enumerate(responder.read(self.form, "en")):
            found = responder.answer(q, True)
            hooks.point(question=q.text, rule=found.rule)
            hooks.save(str(i), q, found)
            rows.append((q, found, None))
        hooks.before(rows, [])
        hooks.sending()
        self.sent.append(task["identity"])
        return dict(kind="message", text="Thank you", at=store.now())


class Base(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        floor, queue.FLOOR = queue.FLOOR, (0, 0, 0)
        self.addCleanup(setattr, queue, "FLOOR", floor)
        self.service = Service(Path(temp.name))
        self.addCleanup(center.RUNNERS.pop, str(self.service.folder), None)
        with self.service.connection() as db:
            self.service.put(db, "resume", RESUME)
            profile.merge(db, profile.extract(RESUME))
            profile.save(db, dict(workAuthorization=dict(value="Brazil")))
            policy.save(self.service, db, dict(mode="balanced", authorize=True))

    def options(self, **more):
        return queue.options(dict(speed="custom", interval=[0, 0, 0], document="base") | more)

    def start(self, rows, **more):
        with self.service.connection() as db:
            self.service.save_jobs(db, rows)
            ident = queue.create(db, "Test", self.options(**more), rows, adapters.identify)
            queue.control(db, ident, "start")
        return ident

    def progress(self, ident=1):
        with self.service.connection() as db:
            return queue.progress(db, ident)


class Scale(Base):
    TOTAL = 4200

    def setUp(self):
        super().setUp()
        original = self.service.connection

        @contextmanager
        def quick():
            # Commits stay real; only the wait for the physical disk is skipped.
            with original() as db:
                db.commit()
                db.execute("PRAGMA synchronous=OFF")
                yield db

        self.service.connection = quick

    def test_4200_jobs(self):
        rows = [posting(n) for n in range(self.TOTAL)]
        # Twenty postings of the same address collected by another source.
        for n in range(20):
            rows[4000 + n] = rows[n] | dict(id=f"mirror{n}")
        failures = {}

        def plan(task):
            number = task["id"]
            if number % 97 == 0:
                # Not "login": a portal with one account for all companies holds its other jobs.
                raise browser.Human("captcha")
            if number % 101 == 0 and failures.setdefault(number, 0) < 1:
                failures[number] += 1
                raise browser.Temporary("unavailable")
            if number == 1500 and not failures.get("crash"):
                failures["crash"] = 1
                raise KeyboardInterrupt

        began = time.perf_counter()
        ident = self.start(rows)
        created = time.perf_counter() - began
        self.assertLess(created, 15)
        runner = Simulated(self.service, plan)
        runner.form = QUESTIONS[2:3]
        with self.assertRaises(KeyboardInterrupt):
            runner.serve(once=True)
        before = self.progress()
        self.assertGreater(before["done"], 1000)
        self.assertLess(before["done"], self.TOTAL - 1000)

        # The process died in the middle. A new one continues from the same point.
        again = Simulated(self.service, plan)
        again.form = QUESTIONS[2:3]
        polls = []
        original = again.process

        def watched(task, row, assist=0):
            original(task, row, assist)
            if task["id"] % 60 == 0:
                clock = time.perf_counter()
                with self.service.connection() as db:
                    state = center.overview(self.service, db)["campaign"]
                polls.append(time.perf_counter() - clock)
                self.assertEqual(state["total"], self.TOTAL)
            if task["id"] in (1700, 3900):
                gc.collect()
                objects.append(len(gc.get_objects()))

        objects = []
        again.process = watched
        result = again.serve(once=True)
        while result == "waiting" or self.progress()["states"].get("retry"):
            with self.service.connection() as db:
                db.execute("UPDATE apply_task SET next_at=0 WHERE state='retry'")
                db.execute("UPDATE apply_domain SET blocked=0")
            result = again.serve(once=True)
        end = self.progress(ident)
        help_ = self.TOTAL // 97
        sent = runner.sent + again.sent
        self.assertEqual(len(sent), len(set(sent)), "an application was repeated")
        self.assertEqual(end["counters"]["confirmed"], len(sent))
        self.assertEqual(end["counters"]["duplicates"], 20)
        self.assertEqual(end["counters"]["failed"], 0)
        self.assertEqual(end["counters"]["uncertain"], 0)
        self.assertLessEqual(end["counters"]["help"], help_)
        self.assertEqual(sum(end["states"].values()), self.TOTAL)
        self.assertEqual(end["done"], self.TOTAL - end["counters"]["help"])
        self.assertEqual(end["eta"]["state"], "help")
        self.assertLess(sorted(polls)[int(len(polls) * 0.9)], 0.25)
        self.assertLess(objects[-1], objects[0] * 1.1 + 2000, "objects accumulate during the run")

        with self.service.connection() as db:
            body = report.export(db, ident, "csv")
            data = json.loads(report.export(db, ident, "json"))
        table = list(csv.reader(io.StringIO(body.lstrip("\ufeff"))))
        self.assertEqual(sum(len(r) == len(report.COLUMNS) for r in table), self.TOTAL + 1)
        self.assertEqual(len(data["applications"]), self.TOTAL)
        self.assertEqual(data["report"]["confirmed"], len(sent))

        # A second campaign over the same postings sends nothing again.
        with self.service.connection() as db:
            queue.control(db, ident, "cancel")
            other = queue.create(db, "Again", self.options(limit=300), rows, adapters.identify)
            queue.control(db, other, "start")
        third = Simulated(self.service)
        third.serve(once=True)
        self.assertEqual(set(third.sent) & set(sent), set())
        self.assertGreater(self.progress(other)["counters"]["duplicates"], 290)


class Commands(Base):
    def act(self, cmd, **data):
        return self.service.action(cmd, data)

    def jobs(self, count=3, **more):
        rows = [posting(n, **more) for n in range(count)]
        with self.service.connection() as db:
            self.service.save_jobs(db, rows)
        self.worker = Simulated(self.service)
        self.worker.ensure = lambda: None
        center.RUNNERS[str(self.service.folder)] = self.worker
        return [r["id"] for r in rows]

    def test_start_needs_confirmation_and_authorization(self):
        ids = self.jobs()
        opts = dict(speed="custom", interval=[0, 0, 0], document="base")
        with self.assertRaisesRegex(ValueError, "Confirm"):
            self.act("applyStart", options=opts, ids=ids)
        self.act("applyPolicy", revoke=True)
        with self.assertRaisesRegex(ValueError, "Authorize"):
            self.act("applyStart", options=opts, ids=ids, confirm=True)
        self.act("applyPolicy", mode="balanced", authorize=True)
        started = self.act("applyStart", options=opts, ids=ids, confirm=True)
        with self.assertRaisesRegex(ValueError, "Pause the other"):
            self.act("applyStart", options=opts, ids=ids, confirm=True)
        # Revoking in the middle stops before the next application.
        self.act("applyPolicy", revoke=True)
        self.worker.serve(once=True)
        self.assertEqual(self.worker.sent, [])
        state = self.act("applyCenter")["campaign"]
        self.assertEqual((state["status"], state["reason"]), ("paused", "not-authorized"))
        self.act("applyPolicy", mode="balanced", authorize=True)
        self.act("applyControl", id=started["id"], action="resume")
        self.worker.serve(once=True)
        state = self.act("applyCenter")["campaign"]
        self.assertEqual((state["status"], state["done"]), ("finished", 3))

    def test_pause_resume_cancel(self):
        ids = self.jobs(4)
        ident = self.act("applyStart", options=dict(speed="custom", interval=[0, 0, 0], document="base"), ids=ids, confirm=True)["id"]
        while not self.worker.sent:
            self.worker.step()
        self.act("applyControl", id=ident, action="pause")
        self.assertIsNone(self.worker.step())
        self.assertEqual(self.act("applyCenter")["campaign"]["eta"]["state"], "paused")
        self.act("applyControl", id=ident, action="cancel")
        with self.assertRaises(ValueError):
            self.act("applyControl", id=ident, action="resume")
        self.assertEqual(len(self.worker.sent), 1)

    def test_campaign_keeps_looking_with_the_authorized_filters(self):
        self.jobs(3)
        with self.service.connection() as db:
            self.service.put(db, "profile", self.service.get(db, "profile", {}) | dict(roles="Unity Developer"))
        opts = dict(speed="custom", interval=[0, 0, 0], document="base", follow=True, limit=6)
        ident = self.act("applyStart", options=opts, confirm=True)["id"]
        self.worker.serve(once=True)
        state = self.act("applyCenter")["campaign"]
        # Everything is done, but the campaign stays open.
        self.assertEqual((state["status"], state["reason"], state["done"], state["eta"]["state"]), ("running", "watching", 3, "watching"))
        self.assertNotIn("filters", state["options"])
        with self.service.connection() as db:
            # A later search on the screen must not change what was authorized.
            self.service.put(db, "profile", self.service.get(db, "profile", {}) | dict(roles="Nurse"))
            self.service.save_jobs(db, [posting(n) for n in range(10, 12)] + [analyze(listing("greenhouse:org", "Clinic", "Nurse", "Brazil", "Hospital care", "https://boards.greenhouse.io/clinic/jobs/77", ""))])
        self.worker.once = False
        calls = []
        self.service.refresh = lambda: calls.append(1) or []
        self.assertEqual(self.worker.follow(), 0, "not due yet")
        self.assertEqual(calls, [])
        with self.service.connection() as db:
            self.service.put(db, "applyFollow", self.service.get(db, "applyFollow") | dict(next=0))
        self.assertEqual((self.worker.follow(), calls), (2, [1]))
        self.assertEqual(self.worker.follow(), 0)
        self.worker.serve(once=True)
        state = self.act("applyCenter")["campaign"]
        self.assertEqual((state["done"], state["follow"]["added"]), (5, 2))
        self.assertEqual(len(self.worker.sent), 5)
        # The total authorized at the start is never exceeded.
        with self.service.connection() as db:
            self.service.save_jobs(db, [posting(n) for n in range(20, 25)])
        self.assertEqual(self.worker.follow(due=True), 1)
        self.worker.serve(once=True)
        self.act("applyFollow", id=ident)
        self.worker.serve(once=True)
        state = self.act("applyCenter")["campaign"]
        self.assertEqual((state["status"], state["total"]), ("finished", 6))

    def test_failed_refresh_is_tried_again_soon(self):
        self.jobs(1)
        self.act("applyStart", options=dict(speed="custom", interval=[0, 0, 0], document="base", follow=True), confirm=True)
        self.worker.serve(once=True)
        self.service.refresh = lambda: ["Board · Sem conexão"] * 500
        self.assertEqual(self.worker.follow(due=True), 0)
        with self.service.connection() as db:
            self.assertLess(self.service.get(db, "applyFollow")["next"], time.time() + 700)

    def test_pilot_and_chosen_lists_do_not_follow(self):
        ids = self.jobs(2)
        opts = dict(speed="custom", interval=[0, 0, 0], document="base", follow=True)
        self.assertFalse(queue.options(opts | dict(pilot=5))["follow"])
        self.act("applyStart", options=opts, ids=ids, confirm=True)
        self.assertNotIn("follow", self.act("applyCenter")["campaign"])

    def test_answer_against_the_resume_waits_for_the_person(self):
        ids = self.jobs(1)
        with self.service.connection() as db:
            profile.save(db, dict(currentCompany=dict(value="Another Employer")))
        self.worker.form = QUESTIONS[:1] + [dict(label="Current company", type="text")]
        self.act("applyStart", options=dict(speed="custom", interval=[0, 0, 0], document="base"), ids=ids, confirm=True)
        self.worker.serve(once=True)
        task = self.act("applyTask", id=1)
        self.assertEqual((task["state"], task["reason"], self.worker.sent), ("review", "resume-mismatch", []))
        self.assertEqual((task["clash"][0]["answer"], "Sample Studio" in task["clash"][0]["resume"]), ("Another Employer", True))
        self.act("applyAccept", task=1)
        self.worker.serve(once=True)
        self.assertEqual((self.act("applyTask", id=1)["state"], len(self.worker.sent)), ("confirmed", 1))

    def test_resume_for_the_form_open_in_the_browser(self):
        self.jobs(1)
        url = posting(0)["url"]
        asked = [dict(label="Resume/CV", type="file"), dict(label="Photo", type="file")]
        found = self.act("applyAsk", url=url, fields=asked)["answers"]
        self.assertEqual((found[0]["status"], bool(found[0]["document"]), found[1]["document"]), ("file", True, None))
        first = self.act("applyDocument", url=url)
        self.assertTrue(base64.b64decode(first["data"]).startswith(b"%PDF"))
        # A job of the queue gets the exact version of its receipt.
        self.act("applyStart", options=dict(speed="custom", interval=[0, 0, 0], document="base"), confirm=True)
        self.worker.serve(once=True)
        task = self.act("applyTask", id=1)
        again = self.act("applyDocument", url=url)
        self.assertEqual((again["version"], hashlib.sha256(base64.b64decode(again["data"])).hexdigest()), (task["resume"], task["digest"]))
        with self.service.connection() as db:
            self.service.put(db, "resume", "")
        self.assertIn("note", self.act("applyDocument", url="https://careers.example.org/other"))

    def test_receipt_hides_protected_answers_in_exports(self):
        ids = self.jobs(1)
        ident = self.act("applyStart", options=dict(speed="custom", interval=[0, 0, 0], document="base"), ids=ids, confirm=True)["id"]
        self.worker.serve(once=True)
        receipt = self.act("applyTask", id=1)
        legal = next(a for a in receipt["answers"] if "authorized" in a["question"])
        self.assertEqual((legal["answer"], bool(legal["private"])), ("Yes", True))
        public = json.loads(self.act("applyExport", id=ident, kind="json")["body"])
        legal = next(a for a in public["applications"][0]["answers"] if "authorized" in a["question"])
        self.assertIsNone(legal["answer"])
        private = json.loads(self.act("applyExport", id=ident, kind="json", private=True)["body"])
        self.assertEqual(next(a for a in private["applications"][0]["answers"] if "authorized" in a["question"])["answer"], "Yes")
        raw = (self.service.folder / "jobhack.db").read_bytes() if (self.service.folder / "jobhack.db").exists() else b""
        self.assertNotIn(b'"workAuthorization"', raw)

    def test_csv_never_starts_a_formula(self):
        self.jobs(0)
        self.start([posting(1, company="=HYPERLINK(1)", title="+cmd")])
        body = self.act("applyExport", id=1, kind="csv")["body"]
        cells = [c for row in csv.reader(io.StringIO(body.lstrip("\ufeff"))) for c in row]
        self.assertFalse([c for c in cells if c[:1] in "=+-@" and c[:1]])

    def test_review_answer_releases_and_is_reused(self):
        ids = self.jobs(3)
        extra = dict(label="Do you own a graphics tablet?", type="radio", options=["Yes", "No"])
        QUESTIONS.append(extra)
        self.addCleanup(QUESTIONS.remove, extra)

        class Asking(Simulated):
            def official(self, task, responder, hooks):
                question = responder.read([extra], "en")[0]
                found = responder.answer(question, True)
                if not hasattr(found, "rule"):
                    hooks.ask(found)
                    raise browser.Review(found.reason)
                return super().official(task, responder, hooks)

        self.worker = Asking(self.service)
        self.worker.ensure = lambda: None
        center.RUNNERS[str(self.service.folder)] = self.worker
        self.act("applyStart", options=dict(speed="custom", interval=[0, 0, 0], document="base"), ids=ids, confirm=True)
        self.worker.serve(once=True)
        found = self.act("applyPending")
        rows = found["items"]
        self.assertEqual((found["total"], rows[0]["kind"], self.act("applyCenter")["pending"]), (1, "question", 1))
        self.assertEqual((len(rows), rows[0]["tasks"]), (1, 3))
        self.assertEqual(self.act("applyAnswer", id=rows[0]["id"], answer="Yes", scope="")["released"], 3)
        self.worker.serve(once=True)
        state = self.act("applyCenter")["campaign"]
        self.assertEqual((state["counters"]["confirmed"], state["counters"]["bank"]), (3, 3))

    def test_pending_is_one_list_in_order_of_urgency(self):
        self.jobs(0)
        self.start([posting(n) for n in range(7)])
        with self.service.connection() as db:
            db.execute("UPDATE apply_task SET domain='one.example.org',platform='generic' WHERE id IN (2,3)")
            for task, state, reason in ((1, "review", "layout"), (2, "auth", "login"), (3, "auth", "login"), (4, "review", "pilot-approval"), (5, "uncertain", "unconfirmed"), (6, "review", "question"), (7, "review", "question")):
                queue.move(db, task, state, reason)
            for n, task in enumerate((6, 7, 7)):
                db.execute(
                    "INSERT OR IGNORE INTO apply_review(id,normal,kind,question,options,lang,category,intent,reason,at) VALUES(?,?,'text','Q','[]','en','F','','unknown','')", (1 + n // 2, str(n // 2)),
                )
                db.execute("INSERT OR IGNORE INTO apply_waiting VALUES(?,?)", (1 + n // 2, task))
            queue.move(db, 6, "review", "question")
        found = self.act("applyPending")
        kinds = [r["kind"] for r in found["items"]]
        self.assertEqual(kinds, ["signin", "approve", "uncertain", "question", "question", "look"])
        self.assertEqual((found["items"][0]["tasks"], found["items"][-1]["task"]), (2, 1))
        self.assertEqual((found["total"], self.service.state()["pending"]), (6, 6))

    def test_pilot_goes_through_every_portal(self):
        rows = [dict(id=n, url=url) for n, url in enumerate(["https://boards.greenhouse.io/a/jobs/%d" % n for n in range(4)] + ["https://jobs.lever.co/a/%d" % n for n in range(2)])]
        self.assertEqual([r["id"] for r in center.alternate(rows)], [0, 4, 1, 5, 2, 3])
        self.assertEqual(center.settings(dict(options=dict(pilot=50)))["limit"], 50)
        with self.assertRaises(ValueError):
            center.settings(dict(options=dict(pilot=51)))

    def test_page_state_and_manual_submission(self):
        self.jobs(0)
        row = posting(0)
        self.start([row])
        with self.service.connection() as db:
            queue.move(db, 1, "auth", "login")
        found = self.act("applyPage", url=row["url"] + "?utm_source=x")
        self.assertEqual((found["platform"], found["task"]["open"]), ("greenhouse", True))
        self.assertIsNone(self.act("applyPage", url="https://other.example.org/")["task"])
        self.assertFalse(self.act("applyPage", url=row["url"], sent=True)["task"]["open"])
        with self.service.connection() as db:
            self.assertEqual(db.execute("SELECT status FROM track WHERE id=?", (row["id"],)).fetchone()[0], "Candidatura")

    def test_erasing_data_covers_the_engine(self):
        ids = self.jobs(2)
        self.act("applyStart", options=dict(speed="custom", interval=[0, 0, 0], document="base"), ids=ids, confirm=True)
        self.worker.serve(once=True)
        (self.service.folder / "browser").mkdir(exist_ok=True)
        self.act("reset", confirm=True)
        with self.service.connection() as db:
            for table in store.TABLES:
                self.assertEqual(db.execute(f"SELECT count(*) FROM {table}").fetchone()[0], 0, table)
            self.assertFalse(policy.load(self.service, db).get("authorized"))
        self.assertFalse((self.service.folder / "browser").exists())

    def test_backup_carries_answers_without_protected_data(self):
        with self.service.connection() as db:
            profile.save(db, dict(city=dict(value="Santos"), gender=dict(value="Woman")))
            body = vault.dump(db)
        self.assertNotIn("Woman", json.dumps(body))
        blob = vault.export(self.service, "a long enough passphrase")
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            other = Service(Path(folder))
            seen = vault.import_file(other, blob, "a long enough passphrase")
            vault.import_file(other, blob, "a long enough passphrase", seen["digest"])
            with other.connection() as db:
                facts = profile.load(db)
                self.assertEqual((facts.value("city"), facts.value("gender")), ("Santos", None))
                self.assertFalse(policy.load(other, db)["authorized"])
        body["kv"]["applyProfile"]["facts"].append(["gender", '"x"', "known", "user"])
        with self.assertRaises(ValueError):
            vault.unlock(vault.encrypt(body, "a long enough passphrase"), "a long enough passphrase")

    def test_startup_only_in_the_installed_app(self):
        self.assertEqual(self.act("applyStartup")["state"], "unsupported")
        with self.assertRaises(ValueError):
            self.act("applyStartup", enable=True)
        self.assertIn("--background", launcher.startup_command())


class Room(Base):
    """Resumes written in bulk do not stay on the disk for ever."""

    def round(self, **more):
        def plan(task):
            if task["id"] == 2:
                raise browser.Closed("closed")

        rows = [posting(n) for n in range(3)]
        self.start(rows, **dict(dict(document="adapted"), **more))
        Simulated(self.service, plan).serve(once=True)

    def files(self):
        with self.service.connection() as db:
            return [(r["num"], len(r["pdf"])) for r in db.execute("SELECT num,pdf FROM versions ORDER BY num")]

    def test_light_keeps_the_text_of_what_was_sent(self):
        self.round()
        with self.service.connection() as db:
            tasks = [queue.load(db, n) for n in (1, 2, 3)]
            self.assertEqual([t["state"] for t in tasks], ["confirmed", "ineligible", "confirmed"])
            self.assertEqual([size for _, size in self.files()], [0, 0])
            # The same file is drawn again from its text, also inside a backup.
            pdf = archive.lookup(db, tasks[0]["version"], True)
            self.assertEqual(hashlib.sha256(pdf).hexdigest(), tasks[0]["digest"])
            body = vault.dump(db)
            self.assertEqual(tidy.usage(self.service, db)["count"], 0)
        vault.unlock(vault.encrypt(body, "a long enough passphrase"), "a long enough passphrase")

    def test_all_and_keep(self):
        self.round(cleanup="keep")
        self.assertEqual(len(self.files()), 3)
        self.assertTrue(all(size for _, size in self.files()))
        found = center.action(self.service, "applyCenter", {})["storage"]
        self.assertEqual(found["count"], 3)
        with self.service.connection() as db:
            self.service.put(db, "equipped", 3)  # In use on other screens.
        freed = center.action(self.service, "applyTidy", dict(mode="all"))
        self.assertEqual((freed["count"], len(self.files())), (2, 1))
        receipt = center.action(self.service, "applyTask", dict(id=1))
        self.assertTrue(receipt["document"] and receipt["digest"])
        self.assertEqual(receipt["resume"], 0)
        with self.assertRaises(ValueError):
            center.action(self.service, "applyTidy", dict(mode="everything"))

    def test_an_open_application_keeps_its_file(self):
        def plan(task):
            if task["id"] == 1:
                raise browser.Review("unknown")

        self.start([posting(n) for n in range(2)], document="adapted")
        Simulated(self.service, plan).serve(once=True)
        with self.service.connection() as db:
            self.assertEqual(tidy.clean(self.service, db, "all")["count"], 1)
            self.assertTrue(queue.load(db, 1)["version"])
            ident = queue.campaign(db)["id"]
        center.action(self.service, "applyControl", dict(id=ident, action="cancel"))
        self.assertEqual(self.files(), [])


class Mail(Base):
    PLAN = dict(sender="ana@example.org", host="smtp.example.org", domains="example.org", name="Ana Souza Lima", send=False, language="en")

    def setUp(self):
        super().setUp()
        self.row = analyze(listing("greenhouse:org", "Acme", "Unity Developer", "Brazil", "Unity and C#. Send your resume to jobs@example.org", "https://example.org/1", "Remoto")) | dict(recipient="jobs@example.org")
        with self.service.connection() as db:
            self.service.put(db, "plan", self.PLAN)
            self.service.put(db, "secret", delivery.protect("password"))

    def run_with(self, smtp):
        self.start([self.row], emails=True)
        runner = Simulated(self.service)
        runner.serve(once=True)
        with self.service.connection() as db:
            return queue.load(db, 1), runner

    @patch("jobpilot.delivery.smtplib.SMTP_SSL")
    def test_accepted_is_not_delivered(self, smtp):
        task, runner = self.run_with(smtp)
        self.assertEqual((task["state"], task["evidence"]["kind"]), ("smtp", "smtp"), task["reason"])
        self.assertIn("delivery unknown", report.CONFIRMATION["smtp"][0])
        send = smtp.return_value.__enter__.return_value.send_message
        self.assertEqual(send.call_args.args[0]["To"], "jobs@example.org")
        self.assertEqual(send.call_count, 1)
        runner.serve(once=True)
        self.assertEqual(send.call_count, 1)

    @patch("jobpilot.delivery.smtplib.SMTP_SSL")
    def test_lost_connection_is_uncertain(self, smtp):
        send = smtp.return_value.__enter__.return_value.send_message
        send.side_effect = TimeoutError
        task, runner = self.run_with(smtp)
        self.assertEqual(task["state"], "uncertain")
        runner.serve(once=True)
        self.assertEqual(send.call_count, 1)

    @patch("jobpilot.apply.mail.smtplib.SMTP_SSL")
    def test_connection_test_sends_nothing(self, smtp):
        session = smtp.return_value.__enter__.return_value
        session.noop.return_value = (250, b"ok")
        self.assertEqual(self.service.action("applyTestMail", {})["result"], "connected")
        session.send_message.assert_not_called()
        session.login.side_effect = smtplib.SMTPAuthenticationError(535, b"no")
        self.assertEqual(self.service.action("applyTestMail", {})["result"], "password")


if __name__ == "__main__":
    unittest.main()
