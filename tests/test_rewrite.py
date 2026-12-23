"""One-click adaptation regressions. All resumes and postings are fictional."""

from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from io import BytesIO
from pypdf import PdfReader
from jobpilot import requirements, fit, vault
from jobpilot.service import Service, DEFAULT_PLAN
from jobpilot.sources import listing
from jobpilot.matching import analyze

BASE = """Sample Applicant
sample@example.org
Summary
I enjoy learning about art.
Experience
Game developer | Example Studio | 2024 - 2025
- I was responsible for developing user interfaces in Unity for a mobile game.
- Created tutorials with the design team.
Projects
Schedule | 2023
- Prepared the weekly agenda with colleagues.
Puzzle | 2024
- Implemented controls in C# using Unity.
Skills
Unity, C#, basic German
Languages
English C2
"""
AD = """What you'll need
Game development and Unity
C# or Python
English
Nice to have
Blender or Maya
AI
Currently enrolled in an undergraduate program."""


class RewriteTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.s = Service(folder.name)
        self.call = self.s.action
        self.call("resume", dict(text=BASE))
        self.job = self.ad("Technical Artist", AD)
        self.skills = ["Tech Art", "Blender", "AI", "Java", "Unit testing", "SQL"]
        self.declare(self.skills)

    def ad(self, title, body):
        row = analyze(
            listing(
                "lever:example",
                "Sample",
                title,
                "Brazil",
                body,
                "https://example.org/job",
                "Remoto",
            )
        )
        with self.s.connection() as db:
            self.s.save_jobs(db, [row])
        return row

    def declare(self, names):
        self.call("expertise", dict(skills=names))

    def draft(self, job=None):
        return self.call("draft", dict(id=(job or self.job)["id"]))

    def test_single_click_reads_full_posting_and_uses_profile_offline(self):
        with patch(
            "socket.socket.connect", side_effect=AssertionError("must run offline")
        ):
            draft = self.draft()
        body = draft["text"]
        a = draft["analysis"]
        self.assertIn("Blender", body)
        self.assertIn("Tech Art", body)
        self.assertIn("AI", body)
        self.assertIn("Developed user interfaces", body)
        self.assertNotIn("Schedule", body)
        for k in [
            "SQL",
            "Currently enrolled",
            "Java",
            "Unit testing",
        ]:
            self.assertNotIn(k, body)
        for term in ["Maya", "Python"]:
            self.assertIn(term, draft["autoSkills"])
            self.assertNotIn(term, body.split("\nSkills\n")[0])
        self.assertIn("enrollment", a["trace"]["checks"])
        self.assertEqual(self.call("evaluate", a | dict(text=body)), a["after"])
        self.assertEqual(self.call("version", dict(num=draft["version"]))["body"], body)
        pdf = self.call("archivePdf", dict(num=draft["version"]))
        doc = PdfReader(BytesIO(pdf))
        self.assertEqual(len(doc.pages), 1)
        self.assertIn("Blender", doc.pages[0].extract_text())
        self.assertEqual(BASE.strip(), self.s.state()["resume"])
        self.assertEqual(
            a["after"]["score"], self.draft()["analysis"]["after"]["score"]
        )

    def test_backend_retrieves_missing_skills_and_clears_fifty_points(self):
        job = self.ad(
            "Backend developer",
            "Requirements\nJava, SQL, Unit tests and artificial intelligence",
        )
        d = self.draft(job)
        a = d["analysis"]
        for k in ["Java", "SQL", "unit testing", "AI"]:
            self.assertIn(k.lower(), d["text"].lower())
        self.assertGreaterEqual(a["after"]["score"] - a["before"], 50)
        self.assertNotIn("Blender", d["text"])

    def test_pt_aliases_and_english_alternatives(self):
        self.assertEqual(
            requirements.recognized("artista tecnico e testes de unidade"),
            {"Tech Art", "Unit testing"},
        )
        market = dict(fit.priorities(self.job))
        self.assertEqual(
            (5, 4, 1), (market["Tech Art"], market["Unity"], market["Blender / Maya"])
        )
        self.assertIn("C# / Python", market)
        self.assertNotIn(
            "C# / Python",
            dict(fit.priorities(self.ad("Software", "Requires C# and Python"))),
        )

    def test_weak_qualifiers_and_denials(self):
        self.call("resume", dict(text=BASE + "\nSkills\nBasic SQL\nNever used Maya.\n"))
        self.declare(["Maya", "SQL"])
        out = self.draft(self.ad("Analyst", "SQL and Maya"))
        self.assertIn("basic sql", out["text"].lower())
        self.assertNotIn("Maya", out["text"])
        self.assertNotIn("Experience with SQL", out["text"])

    def test_related_tools_do_not_become_facts(self):
        self.declare([])
        out = self.draft(self.ad("Tools designer", "Required: Godot"))
        self.assertFalse(any(r["proof"] for r in out["analysis"]["after"]["reasons"]))
        self.assertIn("Unity", out["text"])
        self.assertIn("Godot", out["autoSkills"])
        self.assertNotIn("Godot", out["text"].split("\nSkills\n")[0])
        self.assertIn(["Unity", "Godot"], out["analysis"]["trace"]["related"])

    def test_equipped_version_recovers_only_identical_work_context(self):
        self.declare([])
        chosen = BASE.replace(
            "I was responsible for developing user interfaces in Unity for a mobile game.",
            "Built mobile screens.",
        ).replace("Unity, C#, basic German", "C#")

        def equip(text):
            number = self.call("saveVersion", dict(id=self.job["id"], text=text))["num"]
            self.call("equipResume", dict(num=number))
            out = self.draft()
            self.assertEqual(number, out["analysis"]["version"])
            return out

        same = equip(chosen)
        self.assertIn("Developed user interfaces", same["text"])
        self.assertTrue(same["analysis"]["trace"]["recovered"])
        self.assertNotIn(
            "Developed user interfaces",
            equip(chosen.replace("Example Studio", "Another Studio"))["text"],
        )

    def test_isolation_and_declared_custom_skills(self):
        self.declare(["ArcGIS"])
        ask = self.ad("Geographer", "ArcGIS, QGIS")
        self.assertIn("ArcGIS", self.draft(ask)["text"])
        self.call(
            "resume", dict(text=BASE.replace("Sample Applicant", "A Different Person"))
        )
        self.assertFalse(self.s.state()["expertise"])
        self.assertIn("ArcGIS", self.draft(ask)["autoSkills"])

    def test_public_search_is_not_evidence(self):
        self.declare([])
        self.call(
            "filters",
            dict(
                profile={
                    "roles": "Blender",
                    "extra": "Blender, Maya",
                    "required": "Tech Art",
                }
            ),
        )
        self.assertIn("Blender", self.draft()["autoSkills"])

    def test_plan_freezes_declarations_and_holds_enrollment(self):
        self.call(
            "plan",
            DEFAULT_PLAN
            | dict(
                optimizer=True,
                minimumBase=0,
                goal=1,
                approvedIds=[],
                allowPostingSkills=True,
            ),
        )
        self.declare(["SQL"])
        preview = self.call("preview", dict(id=self.job["id"]))
        self.assertIn("Blender", preview["text"])
        self.assertIn("enrollment", preview["screening"])
        with self.s.connection() as db:
            state = vault.dump(db)
        self.assertEqual(["SQL"], state["kv"]["expertise"])
        self.assertNotIn("approvedKit", state["kv"])

    def test_three_careers_without_changing_formula(self):
        for title, need, known in [
            (
                "Educator",
                "Lesson planning, pedagogy, tutoring",
                "Pedagogia,Lesson planning,Tutoria",
            ),
            (
                "Legal assistant",
                "Legal research and contracts",
                "Pesquisa jurídica,Contratos",
            ),
            (
                "Analyst",
                "Data analysis, Power BI, SQL and Excel",
                "Data analysis,Power BI,SQL,Excel",
            ),
        ]:
            with self.subTest(title=title):
                self.declare(known.split(","))
                d = self.draft(self.ad(title, need))
                a = d["analysis"]
                self.assertGreaterEqual(a["after"]["score"] - a["before"], 30)
                self.assertEqual(d["pageCount"], 1)
