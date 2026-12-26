"""Offline contracts for career saves, screening and employer pages."""

from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from jobpilot import brazil, fit, vault, delivery, progress
from jobpilot.service import Service, DEFAULT_FILTERS, DEFAULT_PLAN
from jobpilot.matching import analyze, find
from jobpilot.sources import listing, read_board

CV = """Example Person
contact@example.org
Experience
Developer | Sample | 2025
- Created Python reports for 35 teams.
Skills
Python, Basic Excel
Languages
French C1"""
PASS = "demo only passphrase"


class Station(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.s = Service(folder.name)
        self.call = self.s.action
        self.job = analyze(
            listing(
                "lever:example",
                "Example",
                "Developer",
                "Brazil",
                "Requirements:\nPython and SQL\nNice to have:\nRuby\nSend your resume to jobs@example.org",
                "https://example.org/role",
                "Remoto",
            )
        )
        self.call("resume", dict(text=CV))
        with self.s.connection() as db:
            self.s.save_jobs(db, [self.job])
            self.s.put(
                db, "profile", DEFAULT_FILTERS | dict(roles="Developer", minMatch="75")
            )
        self.id = self.job["id"]

    def equip(self, hero=""):
        item = dict(
            kind="project",
            name="Quarterly report",
            detail="Developed SQL queries for 25 stores.",
            hero=hero,
            op="add",
        )
        with self.assertRaises(ValueError):
            self.call("kit", item)
        key = self.call("kit", item | dict(confirm=True))[-1]["id"]
        self.call("kit", dict(hero=hero, op="toggle", id=key))
        self.call("kit", item | dict(op="edit", confirm=True, id=key))
        self.assertIn("SQL", self.call("deck", {})["gearKeys"])
        return key

    def test_weighted_coverage_and_context(self):
        market = dict(fit.priorities(self.job))
        self.assertEqual((market["SQL"], market["Ruby"]), (4, 1))
        data = fit.inspect(
            "Example\nSQL Developer\nSkills\nPython\nNever used SQL.",
            list(market.items()),
            title="SQL Developer",
        )
        self.assertEqual(data["count"], 1)
        self.assertLess(data["score"], 50)
        before = self.call("draft", dict(id=self.id))
        self.equip()
        d = self.call("draft", dict(id=self.id))
        self.assertIn("Ruby", d["autoSkills"])
        self.assertNotIn("Ruby", d["text"].split("Skills\n")[0])
        self.assertIn("Basic Excel", d["text"])
        self.assertIn("Quarterly report", d["text"])
        self.assertGreater(
            d["analysis"]["after"]["score"], before["analysis"]["after"]["score"]
        )
        self.assertEqual(
            d["analysis"]["after"],
            self.call("evaluate", d["analysis"] | dict(text=d["text"])),
        )
        self.assertIn(
            "SQL", " ".join(self.call("contactFacts", dict(id=self.id))["examples"])
        )

    def test_all_styles_reserve_space_for_distinct_examples(self):
        repeated = "\n".join(
            f"- Automated Python reporting for {i + 2} regional departments in a network of schools."
            for i in range(49)
        )
        cv = (
            "Sample Person\nsample@example.org\nExperience\nTeacher | School | 2025\n"
            + repeated
            + "\n- Taught SQL workshops to staff.\nEducation\nTeaching degree | 2024"
        )
        for layout in ("minimal", "classic", "editorial"):
            with self.subTest(layout=layout):
                draft = fit.generate(
                    dict(items=[], version=0, text=cv),
                    "[Job-123] Teacher, Brazil",
                    [("SQL", 4), ("Python", 4)],
                    "en",
                    dict(layout=layout),
                )
                self.assertIn("Taught SQL workshops", draft["text"])
                self.assertNotIn("Job-123", draft["text"])
                self.assertEqual(draft["pageCount"], 1)
                self.assertEqual(draft["analysis"]["after"]["score"], 100)

    def test_untrusted_save_fails_before_restore(self):
        with self.s.connection() as db:
            bad = vault.dump(db)
        bad["kv"]["workbench"] = [
            dict(
                id="1" * 32,
                hero="",
                kind="person",
                name="Example",
                url="file:///folder",
            )
        ]
        with self.assertRaises(ValueError):
            vault.unlock(vault.encrypt(bad, PASS), PASS)
        self.assertEqual(self.s.state()["resume"], CV)

    def test_smart_snapshot_and_delivery(self):
        key = self.equip()
        with self.s.connection() as db:
            self.s.put(db, "secret", "mock-only")
            self.s.put(db, "plan", DEFAULT_PLAN | dict(sender="person@example.org"))
        plan = DEFAULT_PLAN | dict(
            send=True,
            optimizer=True,
            minimumBase=0,
            goal=1,
            allowPostingSkills=True,
            domains="example.org",
            name="Example",
            sender="person@example.org",
        )
        with self.assertRaises(ValueError):
            self.call("plan", plan)
        self.call("plan", plan | dict(approved=True))
        self.call("kit", dict(hero="", op="remove", id=key))
        sample = self.call("preview", dict(id=self.id))
        self.assertIn("SQL", sample["message"])
        self.assertIn("Quarterly report", sample["text"])
        self.assertNotIn(
            "Quarterly report", self.call("draft", dict(id=self.id))["text"]
        )
        with (
            patch.object(self.s, "refresh", return_value=[]),
            patch(
                "jobpilot.delivery.transmit",
                side_effect=lambda message, plan, secret, reserve: reserve(),
            ) as tx,
        ):
            row = self.s.cycle("queue")["rows"][0]
            self.assertEqual(row["reason"], "")
            self.assertEqual(row["analysis"]["proof"], 2)
            self.assertEqual(self.s.cycle("simulate")["sent"], 0)
            tx.assert_not_called()
            self.assertEqual(self.s.cycle("selected", {row["ticket"]})["sent"], 1)
            self.assertEqual(self.s.cycle("run")["sent"], 0)
            tx.assert_called_once()
            with self.s.connection() as db:
                self.assertEqual(
                    db.execute(
                        "SELECT body FROM versions WHERE origin='accepted'"
                    ).fetchone()[0],
                    sample["text"],
                )

    def test_keywords_without_examples_stay_in_review(self):
        self.call(
            "resume",
            dict(text="Example\ncontact@example.org\nSkills\nPython, SQL, Ruby"),
        )
        self.call("plan", dict(optimizer=True, minimumBase=0, goal=1))
        row = self.s.cycle("queue")["rows"][0]
        self.assertEqual(row["analysis"]["proof"], 0)
        self.assertFalse(row["ticket"])

    def test_characters_and_safety_copy(self):
        self.call("career", dict(hero="", op="switch", key="education"))
        self.equip("education")
        num = self.call("draft", dict(id=self.id))["version"]
        self.call("equipResume", dict(num=num))
        self.call("career", dict(hero="education", op="switch", key="law"))
        self.assertFalse(self.s.state()["kit"])
        with self.s.connection() as db:
            self.s.put(db, "secret", "never transfer")
            self.s.put(db, "plan", DEFAULT_PLAN | dict(send=True, smart=True))
            db.execute("INSERT INTO sent VALUES('job','one','0','accepted')")
        blob = vault.export(self.s, PASS)
        self.assertNotEqual(blob, vault.export(self.s, PASS))
        self.assertNotIn("secret", vault.unlock(blob, PASS)["kv"])
        self.assertNotIn("plan", vault.unlock(blob, PASS)["kv"])
        self.assertNotIn(b"Quarterly report", blob)
        with self.assertRaises(ValueError):
            vault.import_file(self.s, blob, "incorrect password")
        with self.assertRaises(ValueError):
            vault.import_file(self.s, blob[:-1] + bytes([blob[-1] ^ 1]), PASS)
        with TemporaryDirectory() as dest:
            t = Service(dest)
            with t.connection() as db:
                t.put(db, "resume", "Existing profile")
                t.put(db, "plan", DEFAULT_PLAN | dict(send=True))
                db.execute("INSERT INTO sent VALUES('other','two','0','pending')")
            check = vault.import_file(t, blob, PASS)
            self.assertEqual(check["characters"], 2)
            self.assertEqual(t.state()["resume"], "Existing profile")
            with self.assertRaises(ValueError):
                vault.import_file(t, blob, PASS, "different digest")
            result = vault.import_file(t, blob, PASS, check["digest"])
            self.assertEqual(
                vault.unlock((t.folder / result["safety"]).read_bytes(), PASS)["kv"][
                    "resume"
                ],
                "Existing profile",
            )
            self.assertFalse(t.state()["plan"]["send"])
            self.assertFalse(t.state()["hasSecret"])
            self.assertEqual(t.state()["roster"], self.s.state()["roster"])
            with t.connection() as db:
                self.assertEqual(
                    db.execute("SELECT count(*) FROM sent").fetchone()[0], 2
                )
            t.action("career", dict(hero="law", op="switch", key="education"))
            self.assertEqual(t.state()["equipped"], num)
            self.assertEqual(t.state()["kit"][0]["name"], "Quarterly report")
            self.assertEqual(
                t.action("archivePdf", dict(num=num)),
                self.call("archivePdf", dict(num=num)),
            )

    def test_portal_details_stay_manual(self):
        raw = {
            "id": 44,
            "title": "Professor",
            "workplace": {
                "workplaceType": "on-site",
                "address": {"city": "Example", "country": "Brasil"},
            },
        }
        with patch.object(brazil, "page", return_value=dict(jobs=[raw])):
            job = analyze(read_board("gupy:example", "Example")[0])
        self.assertIsNone(find([job], {}, CV)["items"][0]["score"])
        waiting = find([job], dict(signals=True, minMatch="60", required="Excel"), CV)
        self.assertFalse(waiting["items"])
        self.assertEqual(waiting["pendingBatch"][0]["id"], job["id"])
        with self.s.connection() as db:
            self.s.save_jobs(db, [job])
        body = dict(
            status="published",
            name=raw["title"],
            id=44,
            prerequisites="<p>Excel</p><p>Envie seu currículo a jobs@example.org</p>",
        )
        with patch.object(brazil, "page", return_value=dict(job=body)) as fetch:
            for _ in range(2):
                self.call("posting", dict(id=job["id"]))
            fetch.assert_called_once()
        with self.s.connection() as db:
            cached = brazil.reuse(db, job["source"], [job])[0]
            self.assertIn("Excel", cached["tags"])
            self.assertFalse(cached["partialIndex"])
            self.assertTrue(delivery.gate(cached, {}))
            with self.assertRaises(ValueError):
                brazil.page("bad/slug")

    def test_route_rewards_once(self):
        with self.s.connection() as db:
            for key in ["save", "draft", "audit", "practice"] * 2:
                progress.award(db, key)
            self.assertEqual(
                db.execute(
                    "SELECT sum(points) FROM milestones WHERE action='route'"
                ).fetchone()[0],
                35,
            )
