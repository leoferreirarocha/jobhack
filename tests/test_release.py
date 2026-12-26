"""Offline release checks. No mail leaves these tests."""

import unittest
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from pypdf import PdfReader
from jobpilot.onepage import export_pdf, tailor
from jobpilot.service import Service, DEFAULT_PLAN, DEFAULT_FILTERS
from jobpilot.matching import analyze
from jobpilot.sources import listing, read_board
from jobpilot.outreach import contacts

RESUME = """Sample Candidate
test@example.org | example.org/portfolio
Experience
Game Developer
Sample Studio | 2023 - 2025
- Queried SQL tables and wrote Python reports.
- Built Unity prototypes in C# for level design.
- Ran playtests with players.
Education
BA in Design | 2022
Skills
SQL, Python, Unity, C#
No professional Rust experience."""


def ad(title="Game Developer", key="1", terms="Unity C#"):
    return analyze(
        listing(
            "lever:studio",
            "Sample Studio",
            title,
            "Brazil",
            terms
            + "\nRecruiter: team@example.org\nHiring manager: manager@example.org",
            "https://example.org/job/" + key,
            "Remoto",
        )
    )


class ResumeTests(unittest.TestCase):
    def test_target_and_weights(self):
        game = tailor(RESUME, "Game Designer", [("SQL", 1), ("Unity", 5), ("Rust", 7)])
        data = tailor(RESUME, "Database Developer", [("SQL", 5), ("Unity", 1)])
        self.assertEqual(game["matched"], ["Unity", "SQL"])
        self.assertIn("Rust", game["gaps"])
        self.assertNotIn("Rust", game["text"])
        self.assertLess(game["text"].index("- Built"), game["text"].index("- Queried"))
        self.assertLess(data["text"].index("- Queried"), data["text"].index("- Built"))
        self.assertIn("Game Developer\nSample Studio | 2023 - 2025", game["text"])

    def test_large_input_reduced_but_manual_edits_never_silently_dropped(self):
        source = RESUME.replace(
            "Education",
            "\n".join(
                "- Reviewed version " + str(i) + " of the tutorial." for i in range(100)
            )
            + "\nEducation",
        )
        result = tailor(source, "Game Designer", [("Unity", 6), ("C#", 4)])
        self.assertGreater(len(result["omitted"]), 30)
        pdf = PdfReader(BytesIO(export_pdf(result["text"])))
        self.assertEqual(len(pdf.pages), 1)
        text = pdf.pages[0].extract_text()
        for phrase in [
            "test@example.org",
            "BA in Design",
            "Built Unity",
            "Game Developer",
            "Sample Studio",
        ]:
            self.assertIn(phrase, text)
        manual = PdfReader(BytesIO(export_pdf(source)))
        self.assertGreater(len(manual.pages), 1)
        self.assertIn(
            "version 99", "".join(page.extract_text() for page in manual.pages)
        )
        with self.assertRaises(ValueError):
            export_pdf(source, single_page=True)

    def test_portuguese_and_wrapping(self):
        result = tailor(
            "Exemplo\nexemplo@example.org\nExperiência\nEmpresa | 2022\n- Usei Python para\nanálise de dados.\n- Sem experiência em C#.\nFormação\nGraduação",
            "Desenvolvedor",
            [("Python", 1), ("C#", 1)],
            "pt",
        )
        self.assertNotIn("Objetivo profissional", result["text"])
        self.assertIn("Desenvolvedor", result["text"])
        self.assertEqual(result["matched"], ["Python"])
        self.assertIn("para análise de dados.", result["text"])


class Flows(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = Service(tmp.name)
        self.s.action("resume", {"text": RESUME})
        self.s.action(
            "filters",
            {"profile": DEFAULT_FILTERS | {"roles": "Developer", "place": ""}},
        )
        self.s.action(
            "plan",
            DEFAULT_PLAN
            | dict(
                name="Test",
                sender="test@example.org",
                password="dummy",
                domains="example.org",
            ),
        )
        with self.s.connection() as db:
            db.execute("DELETE FROM boards")
            db.execute(
                "INSERT INTO boards(id,name) VALUES('lever:studio','Sample Studio')"
            )
            self.s.save_jobs(
                db,
                [
                    ad(),
                    ad("Web Developer", "2", "Python SQL"),
                    ad("Web Developer", "3", "SQL"),
                ],
            )

    def test_market_uses_current_filters_and_keeps_base(self):
        d = self.s.action("draft", {})
        self.assertEqual(d["sample"], 3)
        self.assertEqual(d["matched"][0], "SQL")
        j = self.s.action("draft", {"id": ad()["id"]})
        self.assertNotIn("SQL", j["matched"])
        self.assertEqual(self.s.state()["resume"], RESUME)
        self.assertEqual(self.s.state()["language"], "en")
        self.s.action("language", {"lang": "pt"})
        self.assertEqual(Service(self.s.folder).state()["language"], "pt")

    def payload(self):
        listings = self.s.action("contacts", {})["items"]
        return dict(
            approved=True,
            items=[
                dict(
                    id=j["id"],
                    address=j["address"],
                    subject="About the role",
                    body="Which project would be the priority?",
                )
                for j in listings
            ],
        )

    @patch("jobpilot.delivery.smtplib.SMTP_SSL")
    def test_approval_and_preflight(self, smtp):
        data = self.payload()
        self.assertEqual(len(data["items"]), 2)
        with self.assertRaises(ValueError):
            self.s.action("introduce", data | dict(approved=False))
        data["items"][-1]["address"] = "different@example.org"
        with self.assertRaises(ValueError):
            self.s.action("introduce", data)
        smtp.assert_not_called()
        self.s.action(
            "plan",
            DEFAULT_PLAN
            | dict(sender="test@example.org", name="Test", domains="test.invalid"),
        )
        with self.assertRaises(ValueError):
            self.s.action("introduce", self.payload())
        smtp.assert_not_called()

    @patch("jobpilot.delivery.smtplib.SMTP_SSL")
    def test_individual_and_no_repeat(self, smtp):
        data = self.payload()
        self.s.action("introduce", data)
        with self.assertRaises(ValueError):
            self.s.action("introduce", data)
        calls = smtp.return_value.__enter__.return_value.send_message.call_args_list
        self.assertEqual(len(calls), 2)
        for call in calls:
            message = call.args[0]
            self.assertNotIn(",", message["To"])
            self.assertFalse(list(message.iter_attachments()))
        self.assertEqual(self.payload()["items"], [])
        self.assertEqual(len(self.s.state()["introductions"]), 2)

    @patch("jobpilot.delivery.smtplib.SMTP_SSL")
    def test_uncertain_stops_batch(self, smtp):
        smtp.return_value.__enter__.return_value.send_message.side_effect = TimeoutError
        receipt = self.s.action("introduce", self.payload())
        self.assertEqual(receipt["receipts"][0][1], "Uncertain")
        self.assertEqual(len(self.payload()["items"]), 1)
        self.assertEqual(smtp.call_count, 1)

    @patch("jobpilot.delivery.smtplib.SMTP_SSL")
    def test_no_outreach_on_regular_run(self, smtp):
        with patch("jobpilot.service.read_board", return_value=[ad()]):
            self.s.cycle("simulate")
            self.s.cycle("run")
        smtp.assert_not_called()
        self.assertFalse(self.s.state()["introductions"])

    def test_exclude_bad_purposes(self):
        for body in (
            "Recruitment accommodations: jobs@example.org",
            "Do not contact us.\nRecruiter: hr@example.org",
            "Privacy questions: jobs@example.org",
        ):
            self.assertFalse(list(contacts(dict(text=body))))

    @patch("jobpilot.sources.fetch")
    def test_connectors(self, fetch):
        self.assertGreaterEqual(len(self.s.state()["catalog"]), 90)
        self.s.action("catalog", {"ids": ["ashby:linear"]})
        with self.assertRaises(ValueError):
            self.s.action("catalog", {"ids": ["ashby:../wrong"]})
        fetch.return_value = {
            "jobs": [
                {"isListed": False},
                {
                    "title": "Artist",
                    "location": "Paris",
                    "descriptionPlain": "Art",
                    "jobUrl": "https://example.org/jobs/1",
                    "isRemote": True,
                },
            ]
        }
        self.assertEqual(read_board("ashby:sample", "Example")[0]["mode"], "Remoto")
        fetch.return_value = {
            "jobs": [
                {
                    "title": "Artist",
                    "shortcode": "abc",
                    "city": "Recife",
                    "country": "Brazil",
                    "description": "<p>Art</p>",
                    "url": "https://example.org/abc",
                }
            ]
        }
        self.assertEqual(
            read_board("workable:sample", "Example")[0]["location"], "Recife, Brazil"
        )

    def test_first_run_starts_from_a_copy_of_the_previous_edition(self):
        import json
        from pathlib import Path

        import app

        with self.s.connection() as db:
            self.s.put(db, "plan", self.s.get(db, "plan", {}) | dict(send=True, cadence="daily"))
        old, new = self.s.folder, self.s.folder / "next"
        before = (old / "jobpilot.sqlite3").read_bytes()
        self.assertTrue(app.inherit(new, old))
        state = Service(new).action("state", {})
        self.assertEqual(state["resume"], RESUME)
        self.assertEqual((state["plan"]["send"], state["plan"]["cadence"]), (False, "off"))
        # The previous edition keeps working and later runs never overwrite the new data.
        self.assertEqual((old / "jobpilot.sqlite3").read_bytes(), before)
        self.assertFalse(app.inherit(new, old))
        broken = Path(self.s.folder) / "broken"
        broken.mkdir()
        (broken / "jobpilot.sqlite3").write_text(json.dumps("not a database"))
        self.assertFalse(app.inherit(broken / "next", broken))
        self.assertEqual(list((broken / "next").iterdir()), [])

    def test_resume_can_be_saved_while_sources_refresh(self):
        with self.s.exclusive(reading=True):
            self.s.action("resume", {"text": RESUME + "\nGodot"})
            with self.assertRaises(ValueError):
                self.s.action("board", dict(slug="x", provider="lever", name="x"))
        with self.s.exclusive(), self.assertRaises(ValueError):
            self.s.action("resume", {"text": RESUME})
        self.assertIn("Godot", self.s.action("state", {})["resume"])


if __name__ == "__main__":
    unittest.main()
