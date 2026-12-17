from hashlib import sha256
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from PIL import Image
from pypdf import PdfReader
from jobpilot.service import Service, DEFAULT_FILTERS, DEFAULT_PLAN
from jobpilot.archive import preview, preview_pages
from jobpilot.delivery import recipient
from jobpilot.onepage import (
    export_pdf,
    audit,
    compact,
    paginate,
    lines_of,
    MARGIN,
    HEIGHT,
    WIDTH,
    pdfmetrics,
)
from jobpilot.sources import listing
from jobpilot.matching import analyze

CV = """Example Person
person@example.org
Experience
Software Developer · ABC · 2023 - 2025
- Maintained SQL database tools written in Python.
Skills
SQL, Python"""


def post(suffix="1"):
    return analyze(
        listing(
            "lever:example",
            "Example",
            "Software Developer " + suffix,
            "Brazil",
            "Python SQL\nSend your resume to jobs@example.org",
            "https://example.org/job/" + suffix,
            "Remoto",
        )
    )


class RevisionTests(TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.s = Service(tmp.name)
        self.j = post()
        self.id = self.j["id"]
        self.call = self.s.action
        self.call("resume", {"text": CV})
        with self.s.connection() as db:
            self.s.save_jobs(db, [self.j, post("2")])
            self.s.put(db, "subscription", DEFAULT_FILTERS | dict(roles="Developer"))
            self.s.put(
                db,
                "plan",
                DEFAULT_PLAN
                | dict(
                    send=True,
                    domains="example.org",
                    sender="demo@example.org",
                    name="Sample",
                    threshold=1,
                    tailored=True,
                    language="en",
                ),
            )
            self.s.put(db, "secret", "mock")
        noNetwork = patch.object(self.s, "refresh", return_value=[])
        self.refresh = noNetwork.start()
        self.addCleanup(noNetwork.stop)
        fake = patch(
            "jobpilot.delivery.transmit",
            side_effect=lambda message, plan, secret, reserve: reserve(),
        )
        self.mail = fake.start()
        self.addCleanup(fake.stop)

    def test_store_and_read_exact_bytes(self):
        item = dict(id=self.id, text=CV, style={"font": "serif"})
        num = self.call("saveVersion", item)["num"]
        self.assertEqual(self.call("saveVersion", item)["num"], num)
        self.call("saveVersion", item | dict(text=CV + "\nC#"))
        self.call("resume", {"text": "A different base"})
        data = {"num": num}
        rev = self.call("version", data)
        self.assertEqual(rev["body"], CV)
        self.assertEqual(rev["style"]["font"], "serif")
        self.assertEqual(
            sha256(self.call("archivePdf", data)).hexdigest(), rev["digest"]
        )
        self.assertEqual(len(self.call("versions", {"id": self.id})["items"]), 2)
        self.assertEqual(
            len(self.call("versions", {"id": post("2")["id"]})["items"]), 0
        )
        self.call("forgetVersion", data)
        with self.assertRaises(ValueError):
            self.call("archivePdf", data)
        self.call("reset", {})
        self.assertFalse(self.call("versions", {})["items"])
        self.mail.assert_not_called()

    def test_wrapped_recipient_and_excluded_contacts(self):
        for verb in (
            "Envie o currículo para:",
            "Forward your CV to",
            "E-mail your resume to:",
        ):
            self.assertEqual(
                recipient({"text": verb + "\njobs@example.org"}), "jobs@example.org"
            )
        for body in (
            "Send your CV online. Questions? help@example.org",
            "Envie seu currículo pelo site. Dúvidas? ajuda@example.org",
            "Do not send your resume to team@example.org",
            "Envie o currículo para:\nMore info at other@example.org",
        ):
            self.assertFalse(recipient({"text": body}))

    def test_render_and_save_overflow(self):
        png = preview(CV, {})
        self.assertGreater(Image.open(BytesIO(png)).width, 900)
        self.assertNotEqual(png, preview(CV + "\nGit", {}))
        self.assertEqual(export_pdf(CV), export_pdf(CV))
        text = "\n".join([CV] * 12)
        pages = preview_pages(text, {})
        self.assertGreater(pages["count"], 1)
        self.assertTrue(preview(text, {}, pages["count"] - 1).startswith(b"\x89PNG"))
        with self.assertRaises(ValueError):
            preview(text, {}, pages["count"])
        rev = self.call("saveVersion", dict(id=self.id, text=text))
        pdf = self.call("archivePdf", rev)
        self.assertEqual(pdf, export_pdf(text))
        self.assertEqual(pages["count"], len(PdfReader(BytesIO(pdf)).pages))
        self.assertEqual(compact(text), compact(audit(text)["extracted"]))

    def test_two_and_three_pages_across_layouts(self):
        for fmt, font in [
            ("editorial", "sans"),
            ("classic", "serif"),
            ("minimal", "humanist"),
        ]:
            for n, expected in [(48, 2), (86, 3)]:
                style = {"layout": fmt, "font": font}
                text = (
                    "Alex Example\nExperience\nSample Studio | 2024\n"
                    + "\n".join(
                        f"- Developed dashboards in SQL for team {i}." for i in range(n)
                    )
                    + "\nSkills\n.NET | API | React"
                )
                with self.subTest(style=style, count=expected):
                    report = audit(text, style)
                    self.assertEqual(expected, report["pages"])
                    self.assertEqual(compact(text), compact(report["extracted"]))
                    pages = paginate(lines_of(text), style)
                    self.assertEqual(len(pages), expected)
                    for page in pages:
                        self.assertFalse(page[-1][-1])
                        for x, y, line, face, pt, _, _ in page:
                            self.assertGreaterEqual(y, MARGIN - 0.001)
                            self.assertLessEqual(y + pt, HEIGHT - MARGIN + 0.001)
                            self.assertLessEqual(
                                x + pdfmetrics.stringWidth(line, face, pt),
                                WIDTH - MARGIN + 0.1,
                            )

    def test_long_url_is_wrapped_without_text_loss(self):
        text = CV + "\nhttps://example.org/" + "a" * 400
        self.assertEqual(compact(text), compact(audit(text)["extracted"]))

    def choose(self):
        queue = self.call("queue", {})
        ready = [r for r in queue["rows"] if r["ticket"]]
        self.assertEqual(len(ready), 2, queue)
        self.mail.assert_not_called()
        return dict(confirm=True, tickets=[ready[0]["ticket"]])

    def test_dispatch_archive_and_deduplication(self):
        request = self.choose()
        with self.assertRaises(ValueError):
            self.call("dispatch", request | dict(confirm=False))
        result = self.call("dispatch", request)
        self.assertEqual(result["sent"], 1, result)
        row = self.call("versions", {})["items"][0]
        self.assertEqual(row["origin"], "accepted")
        pdf = next(self.mail.call_args.args[0].iter_attachments()).get_payload(
            decode=True
        )
        self.assertEqual(pdf, self.call("archivePdf", row))
        self.call("forgetVersion", row)
        self.assertEqual(self.call("dispatch", request)["sent"], 0)
        self.assertEqual(self.mail.call_count, 1)

    def test_changed_listing_is_not_sent(self):
        request = self.choose()
        with self.s.connection() as db:
            for j in (self.j, post("2")):
                self.s.save_jobs(db, [j | dict(text=j["text"] + "\nChange")])
        self.assertEqual(self.call("dispatch", request)["sent"], 0)
        self.mail.assert_not_called()

    def test_delivery_uncertain_stops_and_keeps_pdf(self):
        def disconnect(msg, plan, secret, reserve):
            reserve()
            raise TimeoutError

        self.mail.side_effect = disconnect
        self.s.cycle("simulate")
        self.mail.assert_not_called()
        self.s.cycle("run")
        self.assertEqual(self.mail.call_count, 1)
        record = self.call("versions", {})["items"][0]
        self.assertEqual(record["origin"], "uncertain")
        self.assertTrue(self.call("archivePdf", record).startswith(b"%PDF"))
        self.assertFalse(
            next(r for r in self.call("queue", {})["rows"] if r["id"] == record["job"])[
                "ticket"
            ]
        )

    def test_scheduled_plan_archives_and_limits(self):
        with self.s.connection() as db:
            plan = self.s.get(db, "plan") | dict(cadence="daily", cap=1)
            self.s.put(db, "plan", plan)
        first = self.s.cycle("scheduled")
        second = self.s.cycle("scheduled")
        self.assertEqual((first["sent"], second["sent"]), (1, 0))
        self.assertEqual(self.mail.call_count, 1)
        self.assertEqual(self.call("versions", {})["items"][0]["origin"], "accepted")

    def test_location_change_requires_new_selection(self):
        request = self.choose()
        with self.s.connection() as db:
            self.s.save_jobs(
                db,
                [j | dict(location="Other city, Brazil") for j in (self.j, post("2"))],
            )
        self.assertEqual(self.call("dispatch", request)["sent"], 0)
        self.mail.assert_not_called()

    def test_integrity_failure_never_returns_wrong_document(self):
        key = self.call("saveVersion", dict(id=self.id, text=CV))
        with self.s.connection() as db:
            db.execute("UPDATE versions SET pdf=?", (b"invalid",))
        with self.assertRaises(ValueError):
            self.call("archivePdf", key)

    def test_game_contracts_and_equipment(self):
        options = self.s.state()["settings"]
        self.assertTrue(all(options[k] for k in ("sound", "game", "motion", "shake")))
        self.assertEqual(
            self.call("settings", {"gear": "nova"})["settings"]["gear"], "base"
        )
        self.call("draft", {"id": self.id})
        self.call("audit", {"text": CV})
        self.call("saveVersion", dict(id=self.id, text=CV))
        p = self.call("settings", {"gear": "nova"})
        self.assertIn("craft", p["progress"]["today"])
        self.assertIn("wing", p["progress"]["inventory"])
        self.assertEqual(p["settings"]["gear"], "nova")
        self.call("settings", {"sound": False, "motion": False})
        self.assertFalse(self.s.state()["settings"]["sound"])
        self.mail.assert_not_called()
