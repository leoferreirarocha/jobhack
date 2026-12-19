"""Synthetic local outcomes, reusable posting drafts and progression."""

from tempfile import TemporaryDirectory
from unittest import TestCase
from datetime import date
from jobpilot.service import Service
from jobpilot import progress


class OutcomeTests(TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.s = Service(root.name)
        self.call = self.s.action
        self.data = dict(
            title="Senior Lab Analyst",
            company="Demo Lab",
            location="London",
            text="Research and statistics",
            mode="Remoto",
            url="https://example.org/job/24",
        )
        self.id = self.call("manual", self.data)["id"]

    def track(self, status, **rest):
        self.call("track", dict(id=self.id, status=status, **rest))

    def test_timeline_and_reimport(self):
        self.track("Salva")
        self.assertEqual(self.call("outcomes", {}), [])
        self.track("Candidatura", usedResume="0", profession="Research")
        self.track("Entrevista")
        self.track("Proposta")
        self.track("Encerrada", note="Reviewed", follow="2026-06-01")
        updated = self.call("manual", self.data | dict(text="Updated description"))
        self.assertTrue(updated["alreadyTracked"])
        self.assertEqual(self.call("job", {"id": self.id})["note"], "Reviewed")
        (row,) = self.call("outcomes", {})
        self.assertEqual(
            (row["version"], row["role"], row["status"]), (0, "Research", "Encerrada")
        )
        self.assertTrue(row["offer_at"] and row["interview_at"])
        self.assertNotIn("note", row)

    def test_no_fake_interviews_or_versions(self):
        self.track("Proposta")
        (row,) = self.call("outcomes", {})
        self.assertIsNone(row["interview_at"])
        self.assertIsNone(row["version"])
        self.assertEqual(row["role"], "Lab Analyst")
        with self.assertRaises(ValueError):
            self.track("Candidatura", usedResume=900001)

    def test_old_track_rows_have_no_guessed_dates(self):
        with self.s.connection() as db:
            db.execute("DELETE FROM kv WHERE k='outcomes_v1'")
            db.execute("INSERT INTO track VALUES(?,'Entrevista','','')", (self.id,))
        for _ in range(2):
            (row,) = Service(self.s.path.parent).action("outcomes", {})
            self.assertFalse(row["first_at"])
            self.assertEqual(row["interview_at"], "unknown")
            self.assertIsNone(row["version"])

    def test_goals_and_unlocks(self):
        self.assertEqual(
            self.call("settings", {"scene": "tide"})["settings"]["scene"], "city"
        )
        goals = dict(search=2, draft=3, practice=1, follow=5)
        self.call("season", {"goals": goals})
        with self.assertRaises(ValueError):
            self.call("season", {"goals": dict(goals, practice=29)})
        with self.s.connection() as db:
            db.execute("INSERT INTO milestones VALUES('2001-11-15','practice',120)")
            progress.award(db, "practice")
            progress.award(db, "practice")
        result = self.call("season", {})
        self.assertEqual(result["month"], date.today().isoformat()[:7])
        self.assertEqual(result["goals"], goals)
        self.assertEqual(result["done"]["practice"], 1)
        self.assertEqual(result["completed"], 1)
        self.assertEqual(
            self.call("settings", {"scene": "tide"})["settings"]["scene"], "tide"
        )
