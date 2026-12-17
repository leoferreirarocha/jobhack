from datetime import date
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from pypdf import PdfReader
from jobpilot.onepage import tailor, export_pdf
from jobpilot.service import Service
from jobpilot.structure import clean_title
from jobpilot.sources import listing
from jobpilot.matching import analyze

TITLE = "[Job-64873] Master DevOps, Brazil"
PROFILE = f"""Sample Person
Recife
person@example.org
Desenvolvimento · Sistemas
Desenvolvimento de sistemas em Python com foco em automatizar processos internos de
relatórios, integração com APIs e validação de dados.
Experiência profissional
Analista · Example Ltd
2022–2025
Desenvolvi o módulo de integração com a base de dados e o sistema que exportava
os relatórios em SQL.
Projetos selecionados
Painel · Python e SQL
Criei consultas SQL para apresentar a quantidade de atendimentos em cada região.
Formação
Bacharelado em Sistemas
Universidade Exemplo · {date.today().year}
Idiomas
Inglês e português"""


class FormatTests(TestCase):
    def test_real_world_posting_shapes(self):
        self.assertEqual(clean_title(TITLE), "Master DevOps")
        self.assertEqual(
            clean_title("[REF-4] Senior C# Developer | Remote"), "Senior C# Developer"
        )
        self.assertEqual(
            clean_title("Req 1234: C++ Developer (Hybrid)"), "C++ Developer"
        )
        self.assertEqual(
            clean_title("Full-Stack .NET Engineer, Brazil"), "Full-Stack .NET Engineer"
        )
        self.assertEqual(
            clean_title("Job-12345 | QA Analyst - São Paulo, BR"), "QA Analyst"
        )

    def test_one_language_and_no_job_reference(self):
        d = tailor(PROFILE, TITLE, [("Python", 2), ("SQL", 1)], "en")
        text = d["text"]
        self.assertEqual(text.splitlines()[1], "Master DevOps")
        for forbidden in (
            "Target role",
            "Objetivo profissional",
            "Experience",
            "64873",
            "Brazil",
        ):
            self.assertNotIn(forbidden, text)
        self.assertEqual(text.count("Experiência profissional"), 1)
        self.assertLess(text.index("Formação"), text.index("Experiência profissional"))
        self.assertIn("internos de relatórios", text)
        self.assertIn("exportava os relatórios", text)
        self.assertIn("Projetos selecionados", text)
        self.assertNotIn("os relatórios em SQL.", d["omitted"])

    def test_replace_old_headlines_and_retain_skills(self):
        base = PROFILE.replace("Recife", "Desenvolvedor de software pleno")
        base += "\nCompetências técnicas\nPython, C#, Git, GitHub, SQL"
        result = tailor(base, TITLE, [("SQL", 3), ("Inglês", 2)], "en")
        text = result["text"]
        self.assertEqual(
            text.splitlines()[:3],
            ["Sample Person", "Master DevOps", "person@example.org"],
        )
        self.assertNotIn("Desenvolvedor de software pleno", text)
        self.assertNotIn("Desenvolvimento · Sistemas", text)
        self.assertIn("SQL | Python | C# | Git | GitHub", text)
        self.assertEqual(text.count("Inglês"), 1)
        self.assertNotIn("GitHub", result["matched"])

    def test_position_override(self):
        d = tailor(PROFILE, TITLE, [], "pt", {"order": "experience", "title": False})
        self.assertNotIn("Master DevOps", d["text"])
        self.assertLess(
            d["text"].index("Experiência profissional"), d["text"].index("Formação")
        )

    def test_bilingual_duplicate(self):
        data = PROFILE.replace(
            "Experiência profissional", "Experience\nExperiência profissional"
        )
        text = tailor(data, TITLE, [], "en")["text"]
        self.assertEqual(text.count("Experiência profissional"), 1)
        self.assertNotIn("\nExperience\n", text)

    def test_all_presets(self):
        for font in ("sans", "serif", "humanist"):
            for color in ("ink", "navy", "teal", "berry"):
                style = dict(font=font, accent=color)
                d = tailor(PROFILE, TITLE, [], "pt", style)
                pdf = PdfReader(BytesIO(export_pdf(d["text"], style)))
                self.assertEqual(len(pdf.pages), 1)
                self.assertIn("person@example.org", pdf.pages[0].extract_text())
                self.assertIn("Formação", pdf.pages[0].extract_text())


class ProgressTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.s = Service(temp.name)
        self.job = analyze(
            listing(
                "manual",
                "Studio",
                "Role",
                "Brazil",
                "Python",
                "https://example.org/job",
            )
        )
        with self.s.connection() as db:
            self.s.save_jobs(db, [self.job])

    @patch("jobpilot.delivery.transmit")
    def test_rewards_once_and_no_mail(self, smtp):
        for _ in range(3):
            self.s.action("resume", {"text": PROFILE})
            self.s.action("practice", {})
            self.s.action("track", {"id": self.job["id"], "status": "Salva"})
        self.assertEqual(self.s.state()["progress"]["xp"], 60)
        self.s.action(
            "track",
            {"id": self.job["id"], "status": "Candidatura", "follow": "2026-11-11"},
        )
        self.assertEqual(self.s.state()["progress"]["level"], 2)
        smtp.assert_not_called()
        self.assertFalse(self.s.state()["plan"]["send"])

    def test_no_spurious_credit(self):
        self.s.action("resume", {"text": ""})
        from jobpilot.onepage import MISSING

        with patch("jobpilot.onepage.document", side_effect=ValueError(MISSING)):
            failed = self.s.action("audit", {"text": PROFILE})
        self.assertEqual(failed["error"], MISSING)
        self.assertEqual(self.s.state()["progress"]["xp"], 0)

    def test_cosmetics_are_private_and_persistent(self):
        self.s.action("resume", {"text": PROFILE})
        settings = self.s.action(
            "settings",
            dict(
                nickname="Shadow", theme="light", sound=True, style={"accent": "berry"}
            ),
        )
        self.assertEqual(
            Service(self.s.folder).state()["settings"], settings["settings"]
        )
        self.assertNotIn(
            "Shadow", self.s.action("draft", {"id": self.job["id"]})["text"]
        )
        self.s.action("reset", {})
        self.assertEqual(self.s.state()["progress"]["xp"], 0)
        self.assertEqual(self.s.state()["settings"]["theme"], "dark")
        self.assertTrue(self.s.state()["settings"]["sound"])

    def test_old_plan_remains_opt_in(self):
        self.s.action("settings", dict(avatar="fox", shake=True))
        self.assertEqual(self.s.state()["plan"]["cadence"], "off")
        self.assertFalse(self.s.state()["plan"]["send"])
