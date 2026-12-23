"""Production pipeline tests. Temporary databases, synthetic candidates, no network."""

from dataclasses import replace
from io import BytesIO
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

from pypdf import PdfReader
from jobpilot import affinity, fit, optimizer, onepage, requirements, skill_tail
from jobpilot.service import Service
from jobpilot.sources import listing
from jobpilot.matching import analyze
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).parent))
from sector_cases import cases, run
from benchmark import inputs, similarity


class SectorTests(unittest.TestCase):
    def test_portfolio_and_alignment_matrix(self):
        with patch("socket.socket.connect", side_effect=AssertionError("offline")):
            for case in cases():
                with self.subTest(case=case.key):
                    d, pdf = run(case)
                    a = d["analysis"]
                    self.assertEqual(0, a["version"])
                    self.assertEqual(
                        a["before"],
                        affinity.inspect(
                            case.resume, a["market"], a["extra"], case.title
                        )["score"],
                    )
                    self.assertEqual(
                        a["after"],
                        affinity.inspect(
                            d["text"], a["market"], a["extra"], case.title
                        ),
                    )
                    self.assertGreaterEqual(
                        a["after"]["score"], a["before"] + (30 if case.other else 0)
                    )
                    self.assertLess(similarity(case.resume, d["text"]), 85)
                    self.assertGreaterEqual(a["trace"]["rewritten"], 1)
                    self.assertTrue(a["trace"]["featured"])
                    self.assertNotIn(a["trace"]["practice"], d["text"])
                    # Text coverage may be complete while evidence is still missing.
                    self.assertTrue(d["autoSkills"])
                    evidence = skill_tail.evidence_text(d["text"], d["autoSkills"])
                    self.assertNotEqual(evidence, d["text"])
                    self.assertTrue(
                        any(
                            not r["points"]
                            for r in affinity.inspect(
                                evidence, a["market"], a["extra"], case.title
                            )["reasons"]
                        )
                    )
                    for line in case.resume.splitlines():
                        if " | " in line or "@" in line:
                            self.assertIn(line, d["text"])
                    self.assertLess(
                        d["text"].find("Example A"), d["text"].find("Example B")
                    )
                    if case.other:
                        self.assertTrue(a["trace"]["recovered"])
                        self.assertIn(case.profile[0], d["text"])
                        self.assertIn(" | 2024", d["text"])
                    parsed = PdfReader(BytesIO(pdf))
                    self.assertEqual(len(parsed.pages), 1)
                    self.assertEqual(
                        onepage.compact(parsed.pages[0].extract_text()),
                        onepage.compact(d["text"]),
                    )

    def test_long_list_control(self):
        d, _ = run(list(inputs())[-1])
        a = d["analysis"]
        self.assertEqual(a["after"]["count"], 18)
        self.assertGreaterEqual(a["after"]["score"], a["before"])
        self.assertFalse(any(r["proof"] for r in a["after"]["reasons"]))

    def test_transfer_never_becomes_a_different_tool_or_role(self):
        source = "Taylor Demo\ntest@example.org\nExperience\nTeacher | Campus | 2022 - 2025\n- Planned lessons and taught classes for 80 students.\nSkills\nExcel"
        c = replace(
            next(cases()),
            title="Learning specialist",
            job="Required: staff training and Google Sheets",
            lang="en",
            resume=source,
            profile=[],
            other="",
        )
        d, _ = run(c)
        self.assertIn(["Ensino", "Training"], d["analysis"]["trace"]["related"])
        self.assertIn("Excel", d["text"])
        self.assertIn("Google Sheets", d["autoSkills"])
        evidence = skill_tail.evidence_text(d["text"], d["autoSkills"])
        self.assertNotIn("Google Sheets", evidence)
        self.assertNotIn("staff training", evidence)
        a = d["analysis"]
        self.assertEqual(
            0, affinity.inspect(evidence, a["market"], a["extra"], c.title)["score"]
        )

    def test_same_nominal_terms_no_keyword_stuffing(self):
        listing = "A\nExperience\n- SQL, Excel, SQL, Excel, SQL, Excel, SQL"
        a = affinity.inspect(listing, [("SQL", 4), ("Excel", 4)])
        self.assertEqual(55, a["score"])
        self.assertFalse(any(x["proof"] for x in a["reasons"]))

    def test_skip_contact_and_non_requirements(self):
        job = dict(
            title="Editor",
            text="Requirements\nSEO\nResponsibilities\nCreate dashboards\nBenefits\nExcel classes\nRecruiting team: jobs@example.org\nPreferred\nPython",
            tags=["Excel", "SEO", "Python"],
        )
        m = dict(fit.priorities(job))
        self.assertEqual({"SEO": 4, "Dashboards": 3, "Python": 1}, m)
        self.assertNotIn(
            "Limpeza",
            dict(
                fit.priorities(
                    dict(title="Analyst", text="Data cleaning", tags=["Limpeza"])
                )
            ),
        )
        self.assertTrue(
            requirements.conditions(
                dict(text="Requires 5 years and a bachelor's degree.")
            )
        )

    def test_measured_repair_after_context_loss(self):
        original = "Alex Example\ncv@example.org\nExperience\nAnalyst | Demo | 2025\n- Built reports with SQL for 4 teams.\nSkills\nSQL"
        actual = fit.generate

        def broken(*args, **kwargs):
            d = actual(*args, **kwargs)
            d["text"] = "Alex Example\ncv@example.org\nSummary\nOther work."
            d["analysis"]["after"] = affinity.inspect(d["text"], [("SQL", 4)])
            return d

        with patch("jobpilot.fit.generate", side_effect=broken):
            d = optimizer.optimize(
                {0: original},
                0,
                [],
                "Analyst",
                [("SQL", 4)],
                "en",
                None,
                [],
                {},
                pool=[],
            )
        self.assertEqual(d["analysis"]["after"]["score"], 100)
        self.assertIn("SQL", d["analysis"]["trace"]["lostInTrial"])
        self.assertEqual(original, d["text"])
        self.assertEqual("original", d["analysis"]["trace"]["repair"])
        long = original.replace(
            "\nSkills",
            "\n"
            + (
                "\n".join(
                    "- Handled routine requests for customer number " + str(i) + "."
                    for i in range(90)
                )
            )
            + "\nSkills",
        )
        with patch("jobpilot.fit.generate", side_effect=broken):
            fixed = optimizer.optimize(
                {0: long}, 0, [], "Analyst", [("SQL", 4)], "en", None, [], {}, pool=[]
            )
        self.assertEqual("compact", fixed["analysis"]["trace"]["repair"])
        self.assertEqual(fixed["analysis"]["after"]["score"], 100)
        self.assertIn("Analyst | Demo | 2025", fixed["text"])

    def test_new_custom_term_and_unknown_credentials(self):
        case = replace(
            next(cases()),
            job="Requisitos\nQField e OAB ativa\n5 anos de experiência",
            profile=["QField"],
            other="",
        )
        d, _ = run(case)
        self.assertIn("QField", d["text"])
        self.assertNotIn("OAB", d["text"])
        self.assertNotIn("5 anos", d["text"])
        self.assertEqual(2, len(d["analysis"]["trace"]["conditions"]))

    def test_main_deletion_does_not_erase_the_skill_ledger(self):
        with TemporaryDirectory() as tmp:
            s = Service(tmp)
            c = next(cases())
            s.action("resume", dict(text=c.resume))
            s.action("expertise", dict(skills=c.profile))
            s.action("resume", dict(text=""))
            self.assertEqual(c.profile, s.state()["expertise"])
            s.action("resume", dict(text=c.resume))
            self.assertEqual(c.profile, s.state()["expertise"])
            s.action("resume", dict(text=""))
            s.action(
                "resume", dict(text=c.resume.replace("Alex Demo", "Other Example"))
            )
            self.assertEqual([], s.state()["expertise"])

    def test_delete_invalidates_desks_and_survives_reopen(self):
        with TemporaryDirectory() as tmp:
            s = Service(tmp)
            c = next(cases())
            job = analyze(
                listing(
                    "lever:mock",
                    "Demo",
                    c.title,
                    "Brazil",
                    c.job,
                    "https://example.org/one",
                    "Remoto",
                )
            )
            with s.connection() as db:
                s.save_jobs(db, [job])
            s.action("resume", dict(text=c.resume))
            n = s.action("saveVersion", dict(id=job["id"], text=c.other))["num"]
            s.action("equipResume", dict(num=n))
            with s.connection() as db:
                s.put(db, "desk:test", dict(version=n))
            out = s.action("draft", dict(id=job["id"], sourceNum=0))
            self.assertEqual(c.resume, out["referenceText"])
            self.assertEqual(out["analysis"]["version"], 0)
            s.action("forgetVersion", dict(num=n))
            other = Service(tmp)
            self.assertEqual(other.state()["equipped"], 0)
            with other.connection() as db:
                self.assertEqual(0, other.get(db, "desk:test")["version"])
            self.assertTrue(other.action("archivePdf", dict(num=out["version"])))
            for cmd in ("version", "archivePdf", "forgetVersion"):
                with self.assertRaises(ValueError):
                    other.action(cmd, dict(num=n))
            with self.assertRaises(ValueError):
                other.action("draft", dict(id=job["id"], sourceNum=n))
