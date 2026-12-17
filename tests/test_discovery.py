import unittest
from datetime import date, timedelta
from tempfile import TemporaryDirectory
from unittest.mock import patch

from jobpilot.service import Service, DEFAULT_FILTERS
from jobpilot.matching import analyze, find
from jobpilot.onepage import audit
from jobpilot.sources import listing

TODAY = date.today()
CV = "Alex Sample\nsample@example.org\nExperience\nStudio | 2025\n- Built Unity levels.\n- No experience with Python."


def job(title="Game Designer", age=0, company="Example", key="A"):
    return analyze(
        listing(
            "lever:demo",
            company,
            title,
            "Brazil",
            "Prototype game mechanics in Unity. Python is a plus.",
            "https://example.org/" + key,
            "Remoto",
            str(TODAY - timedelta(days=age)),
        )
    )


class Discovery(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.s = Service(d.name)
        self.s.action("resume", dict(text=CV))
        with self.s.connection() as db:
            self.s.save_jobs(db, [job()])

    def test_titles_opt_in(self):
        j = job("Designer de jogos")
        self.assertEqual(find([j], {"roles": "Game Designer"}, CV)["items"], [])
        hits = find([j], dict(roles="Game Designer", equivalent=True), CV)["items"]
        self.assertTrue(hits[0]["alternative"])
        self.assertFalse(
            find([j], dict(roles="Senior Game Designer", equivalent=True), CV)["items"]
        )
        self.assertFalse(
            find(
                [job("Graphic Designer")],
                dict(roles="Game Designer", equivalent=True),
                CV,
            )["items"]
        )
        for actual, query in [
            ("Software Engineer", "Desenvolvedor de Software"),
            ("Programador", "Developer"),
            ("Analista de testes", "QA"),
        ]:
            self.assertTrue(
                find([job(actual)], dict(roles=query, equivalent=True), CV)["items"]
            )

    def test_filters_and_sorting(self):
        old = job(age=7, key="old")
        recent = job(age=6, key="recent")
        stale = job(key="stale") | {"stale": True}
        self.assertEqual(
            find([old, stale, recent], {}, CV)["items"][0]["id"], recent["id"]
        )
        self.assertFalse(find([old, job() | {"date": ""}], {"days": "7"}, CV)["items"])
        self.assertFalse(find([recent], {"companies": "Example"}, CV)["items"])
        self.assertFalse(find([recent], {"minMatch": 99}, CV)["items"])
        self.assertFalse(
            find([recent | {"status": "Salva"}], {"untracked": True}, CV)["items"]
        )

    def test_first_seen_stable(self):
        self.assertEqual(
            len(self.s.action("search", {"profile": {"newOnly": True}})["items"]), 1
        )
        with self.s.connection() as db:
            db.execute("UPDATE discovery SET first_seen='2020-01-01'")
            self.s.save_jobs(db, [job()])
        self.assertFalse(
            self.s.action("search", {"profile": {"newOnly": True}})["items"]
        )

    def test_search_library(self):
        self.s.action(
            "filters", dict(profile=DEFAULT_FILTERS | dict(roles="Developer"))
        )
        self.s.action("saveSearch", {"name": "Tech"})
        self.s.action("filters", dict(profile=DEFAULT_FILTERS | dict(roles="Designer")))
        self.assertEqual(self.s.state()["searches"]["Tech"]["roles"], "Developer")
        self.assertFalse(self.s.state()["subscribed"])
        self.s.action("saveSearch", {"name": "Tech", "remove": True})
        self.assertFalse(self.s.state()["searches"])

    def test_negation_and_portuguese_context(self):
        item = find([job()], {}, CV)["items"][0]
        self.assertIn("Python", item["gaps"])
        self.assertIn("Unity", item["common"])
        self.assertIn(
            "Python", find([job()], {}, "Usei Python no projeto de dados")["mine"]
        )
        self.assertIn(
            "Python", find([job()], {}, "Machine Learning with Python")["mine"]
        )

    def test_evidence(self):
        pairs = {
            x["term"]: x
            for x in self.s.action("evidence", {"id": job()["id"]})["pairs"]
        }
        self.assertTrue(pairs["Python"]["review"])
        self.assertIn("Built Unity", pairs["Unity"]["source"])
        self.assertIn("Prototype", pairs["Unity"]["listing"])
        self.assertFalse(pairs["Game mechanics"]["source"])

    def test_audit_does_not_change_original(self):
        inspection = self.s.action("audit", {"text": CV})
        self.assertIn("Unity", inspection["extracted"])
        self.assertFalse(inspection["error"])
        self.assertIn("email", audit("Example\nSkills\nSQL")["issues"])
        long = audit(CV + "\n- Checked one level." * 150)
        self.assertFalse(long["error"])
        self.assertGreater(long["pages"], 1)
        self.assertEqual(150, long["extracted"].count("Checked one level."))
        self.assertEqual(CV, self.s.state()["resume"])

    def test_lazy_report(self):
        with patch.object(self.s, "refresh", return_value=[]):
            self.s.cycle("sync")
        row = self.s.state()["reports"][0]
        self.assertNotIn("rows", row)
        self.assertEqual(len(self.s.action("report", row)["rows"]), row["matched"])
