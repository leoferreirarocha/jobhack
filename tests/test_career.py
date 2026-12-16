"""Exercise local career features on disposable data, with no outbound requests."""

from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from jobpilot import career
from jobpilot.service import Service, DEFAULT_FILTERS, DEFAULT_PLAN
from jobpilot.matching import analyze
from jobpilot.sources import listing

CV = """Sample Example
example@example.org
Experience
Software Developer · Sample · 2023 - 2025
- Implemented queries in SQL and tested Python utilities.
Skills
SQL, Python"""


def posting(i, description):
    return analyze(
        listing(
            "lever:sample",
            "Sample",
            "Software Developer",
            "Brazil",
            description,
            "https://example.org/" + str(i),
            "Remoto",
        )
    )


class CareerTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = Service(tmp.name)
        self.call = self.s.action
        self.profile = DEFAULT_FILTERS | dict(roles="Developer", place="")
        self.call("resume", {"text": CV})
        self.call("filters", {"profile": self.profile})
        self.j = posting(1, "SQL Python Docker")
        with self.s.connection() as db:
            self.s.save_jobs(db, [self.j, posting(2, "SQL Python"), posting(3, "SQL")])

    def test_collect_and_reopen_role_or_job(self):
        one = self.call("draft", {"id": self.j["id"]})
        self.assertEqual(
            one["version"], self.call("draft", {"id": self.j["id"]})["version"]
        )
        role = self.call("draft", {})
        self.assertTrue(role["job"].startswith("role:"))
        cards = self.call("deck", {})["cards"]
        self.assertEqual([c["origin"] for c in cards], ["base", "crafted", "crafted"])
        self.assertNotIn("body", cards[1])
        rev = self.call("saveVersion", dict(id=role["job"], text=CV + "\nDocker"))[
            "num"
        ]
        other = Service(self.s.folder)
        self.assertEqual(other.action("version", {"num": rev})["job"], role["job"])
        self.assertTrue(other.action("archivePdf", {"num": rev}).startswith(b"%PDF"))

    def test_equipping_is_persistent_and_separate_from_scheduled_search(self):
        plan = DEFAULT_PLAN | dict(threshold=80, tailored=True)
        with self.s.connection() as db:
            self.s.put(db, "plan", plan)
            self.s.put(db, "subscription", self.profile)
        n = self.call("saveVersion", dict(id=self.j["id"], text=CV + "\nDocker"))["num"]
        self.call("equipResume", {"num": n})
        other = Service(self.s.folder)
        state = other.state()
        self.assertEqual(state["equipped"], n)
        self.assertEqual(state["resume"], CV)
        self.assertEqual(state["plan"], plan)
        self.assertEqual(state["subscribed"], self.profile)

        def rating(result):
            return next(j["score"] for j in result["items"] if j["id"] == self.j["id"])

        self.assertEqual(
            rating(other.action("search", dict(profile=self.profile, version=n))), 100
        )
        with other.connection() as db:
            self.assertLess(rating(other.search(db, self.profile)), 100)
            db.execute(
                "INSERT INTO versions(job,company,title,created,origin,body,style,digest,pdf) SELECT job,company,title,created,'accepted',body,style,digest,pdf FROM versions WHERE num=?",
                (n,),
            )
        self.assertEqual([c["num"] for c in other.action("deck", {})["cards"]], [0, n])
        self.call("forgetVersion", {"num": n})
        self.assertEqual(self.s.state()["equipped"], 0)
        with self.assertRaises(ValueError):
            self.call("equipResume", {"num": n})

    def test_headline_does_not_create_experience(self):
        body = (
            "Sample Example\nDocker Developer\nexample@example.org\nSkills\nSQL, Python"
        )
        self.assertNotIn("Docker", career.facts(body, "Docker Developer"))
        self.assertIn("Python", career.facts(body, "Docker Developer"))

    def test_skill_order_and_rewards(self):
        def unlock(i):
            return self.call("skill", dict(index=i, branch="games"))["progress"]["xp"]

        start = self.s.state()["progress"]["xp"]
        with self.assertRaises(ValueError):
            unlock(1)
        self.assertEqual(unlock(0), start + 15)
        self.assertEqual(unlock(0), start + 15)
        self.assertEqual(unlock(1), start + 40)
        self.assertEqual(unlock(2), start + 80)
        self.assertEqual(Service(self.s.folder).state()["progress"]["xp"], start + 80)
        with self.assertRaises(ValueError):
            unlock(3)
        self.assertEqual(self.s.state()["resume"], CV)

    def test_week_freezes_edits_reset_and_rollover(self):
        with patch("jobpilot.career.monday", return_value="2026-12-14"):
            w = self.call("week", {})
            self.assertEqual(w["sample"], 3)
            self.assertEqual([x[1] for x in w["targets"]], [3, 2, 1])
            self.assertEqual(w["targets"][0][0].lower(), "sql")
            with self.s.connection() as db:
                self.s.save_jobs(db, [posting(4, "Docker")])
            data = dict(
                slot=0,
                week=w["week"],
                skill=w["targets"][0][0],
                plan="Compare two query plans",
                outcome="Identified missing index",
            )
            with self.assertRaises(ValueError):
                self.call("week", data | dict(plan="short"))
            done = self.call("week", data)
            self.assertEqual(done["sample"], 3)
            self.assertEqual(done["progress"]["xp"], w["progress"]["xp"] + 35)
            edited = self.call("week", data | dict(outcome="Verified the new plan"))
            self.assertEqual(done["progress"]["xp"], edited["progress"]["xp"])
            self.assertEqual(
                Service(self.s.folder).action("notes", {})["items"][0]["outcome"],
                "Verified the new plan",
            )
        with patch("jobpilot.career.monday", return_value="2026-12-21"):
            self.assertEqual(self.call("week", {})["sample"], 4)
            with self.assertRaises(ValueError):
                self.call("week", data)
        self.call("reset", {})
        self.assertFalse(self.call("notes", {})["items"])
        self.assertFalse(self.call("deck", {})["cards"])
        self.assertFalse(self.call("week", {})["targets"])

    def test_boss_award_once_per_posting(self):
        win = dict(job=self.j["id"], tier=4)
        start = self.s.state()["progress"]["xp"]
        first = self.call("practice", win)["progress"]["xp"]
        self.assertEqual(first - start, 20 + 40 + 30)
        self.assertEqual(self.call("practice", win)["progress"]["xp"], first)
        self.assertEqual(
            self.call("practice", win | dict(tier=3))["progress"]["xp"], first + 30
        )
