"""No downloads, outside model calls, or recruiter contact in this suite."""

from datetime import date, timedelta
import tempfile
import unittest
from unittest.mock import patch
from jobpilot.service import Service, DEFAULT_FILTERS
from jobpilot import radar, paths, toolkit
from jobpilot.sources import listing
from jobpilot.matching import analyze


class CareerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.s = Service(temp.name)
        self.job = analyze(
            listing(
                "lever:demo",
                "School",
                "Teacher",
                "Worldwide",
                "Remote teaching and tutoring, freelance",
                "https://example.org/post",
                "Remoto",
            )
        )
        with self.s.connection() as db:
            db.execute("DELETE FROM boards")
            db.execute("INSERT INTO boards(id,name) VALUES('lever:demo','School')")

    def switch(self, hero, key, **more):
        return self.s.action("career", dict(op="switch", hero=hero, key=key, **more))

    def test_scoped_filters_and_practice(self):
        with self.s.connection() as db:
            self.s.put(db, "subscription", {"roles": "private"})
            db.execute(
                "INSERT INTO milestones VALUES(?,?,?)", ("2025-01-01", "resume", 25)
            )
            self.s.save_jobs(db, [self.job])
        self.switch("", "education")
        self.s.action(
            "filters", {"profile": DEFAULT_FILTERS | dict(roles="Teacher", place="")}
        )
        first = self.s.action("week", {})
        self.assertIn(["Ensino", 1], first["targets"])
        self.s.action(
            "career",
            dict(op="answer", hero="education", topic="path:1", correct=True, stage=0),
        )
        with self.assertRaises(ValueError):
            self.s.action(
                "career",
                dict(
                    op="answer",
                    hero="education",
                    topic="path:1",
                    correct=True,
                    stage=2,
                    note="x" * 60,
                ),
            )
        self.s.action("settings", {"nickname": "Tutor"})
        self.switch("education", "law", roles="Lawyer")
        new = self.s.state()
        self.assertEqual(new["subscribed"], {"roles": "private"})
        self.assertEqual(new["progress"]["xp"], 45)
        self.assertEqual(new["roster"]["profiles"]["law"]["xp"], 0)
        self.assertEqual(new["roster"]["profiles"]["education"]["xp"], 20)
        self.assertEqual(new["roster"]["stats"]["hits"], 1)
        self.assertFalse(new["roster"]["attempts"])
        self.assertFalse(self.s.action("week", {})["targets"])
        self.assertEqual(new["profile"]["roles"], "Lawyer")
        self.switch("law", "education")
        self.assertEqual(first["week"], self.s.action("week", {})["week"])
        self.assertEqual(self.s.state()["settings"]["nickname"], "Tutor")
        self.assertEqual(self.s.state()["profile"]["roles"], "Teacher")
        with self.assertRaises(ValueError):
            self.switch("law", "custom")

    def test_custom_and_reset(self):
        state = self.switch(
            "",
            "custom",
            name="Museum guide",
            modules=["art:2", "education:0", "general:1"],
        )
        self.assertTrue(state["roster"]["active"].startswith("custom_"))
        self.s.action("reset", {})
        self.assertFalse(self.s.state()["roster"]["profiles"])
        self.assertEqual(self.s.state()["roster"]["stats"]["versions"], 0)

    def test_activity(self):
        today = date.today()
        days = [(today - timedelta(days=i)).isoformat() for i in [0, 1, 4, 5, 6, 6]]
        self.assertEqual(paths.streak(days), dict(current=2, best=3))
        with self.s.connection() as db:
            self.s.save_jobs(db, [self.job])
        for status in ["Salva", "Candidatura", "Entrevista", "Candidatura"]:
            self.s.action(
                "track",
                {"id": self.job["id"], "note": "", "follow": "", "status": status},
            )
        self.assertEqual(self.s.state()["roster"]["stats"]["applied"], 1)

    def test_transitions(self):
        with patch(
            "jobpilot.service.read_board",
            side_effect=[
                [self.job],
                OSError(),
                [],
                [self.job],
                [self.job, self.job | dict(id="new")],
                [self.job, self.job | dict(id="new")],
            ],
        ):
            self.s.refresh()
            self.assertFalse(self.s.state()["alerts"])
            self.s.refresh()
            self.assertFalse(self.s.state()["alerts"])
            self.s.refresh()
            self.assertEqual(self.s.state()["alerts"][0]["kind"], "closed")
            self.s.refresh()
            self.s.refresh()
            self.s.refresh()
            self.assertEqual(
                [a["kind"] for a in self.s.state()["alerts"]], ["new", "reopened"]
            )
            with self.s.connection() as db:
                radar.observe(db, "community:demo", [self.job], "now")
                self.s.save_jobs(db, [self.job | dict(source="community:demo")])
                radar.observe(db, "community:demo", [], "now")
            self.assertEqual(self.s.state()["alerts"][0]["kind"], "missing")

    def test_region_signals(self):
        for place, text, expected in [
            ("Worldwide", "Remote worldwide", "wide"),
            ("LATAM", "Except Brazil", "restricted"),
            ("Remote", "US only", "restricted"),
            ("Worldwide", "Candidates must reside in Canada", "restricted"),
            ("Global", "Hiring in Brazil", "br"),
            ("Brazil", "English required", "br"),
            ("Germany", "Our customers are in Brazil", ""),
        ]:
            self.assertEqual(
                radar.signals(self.job | dict(location=place, text=text))["scope"],
                expected,
            )
        self.assertTrue(radar.signals(self.job)["freelance"])

    def test_workbench_records(self):
        def save(**kwargs):
            return self.s.action("toolkit", dict(op="save", hero="", **kwargs))

        person = save(card=dict(kind="person", name="Taylor", due="2026-12-01"))[
            "items"
        ][0]
        self.assertEqual(
            save(id=person["id"], card=person | dict(name="Sam"))["items"][0]["name"],
            "Sam",
        )
        card = dict(kind="project", name="Design", url="https://example.org")
        self.assertEqual(len(save(card=card)["items"]), 2)
        with self.assertRaises(ValueError):
            self.s.action("toolkit", dict(op="import", hero="", cards=[person]))
        # Records of the retired freelance board stay stored and out of the way.
        with self.s.connection() as db:
            old = self.s.get(db, "workbench") + [card | dict(kind="gig", id="0" * 32)]
            self.s.put(db, "workbench", old)
        self.assertEqual(len(self.s.action("state", {})["tools"]["items"]), 2)
        with self.assertRaises(ValueError):
            save(card=card | dict(kind="gig"))
        with self.assertRaises(ValueError):
            save(card=card | dict(url="javascript:void(0)"))
        with self.assertRaises(ValueError):
            save(
                card=dict(
                    kind="quiz",
                    name="Example",
                    answer="A",
                    b="A",
                    c="B",
                    variant="Alt",
                    text="Why",
                )
            )
        with self.assertRaises(ValueError):
            save(card=dict(kind="person", name="Example", due="tomorrow"))

    def test_ollama_explicit_only(self):
        with self.s.connection() as db:
            self.s.save_jobs(db, [self.job])
            self.s.put(db, "resume", "Teacher demo@example.org")
        models = {
            "models": [
                dict(name="sample", size=100),
                dict(name="sample-cloud", size=100),
                dict(name="other", size=100, remote_host="external"),
            ]
        }
        with patch(
            "jobpilot.toolkit.local_api",
            side_effect=[models, models, {"response": "feedback"}],
        ) as api:
            self.assertEqual(toolkit.models(), ["sample"])
            result = self.s.action(
                "toolkit",
                dict(op="coach", model="sample", job=self.job["id"], mode="resume"),
            )
            self.assertEqual(result, {"feedback": "feedback"})
            self.assertNotIn("demo@example.org", api.call_args.args[1]["prompt"])
