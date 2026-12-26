import unittest
from io import BytesIO
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

from jobpilot import delivery
from jobpilot.documents import draft, export_pdf, extract
from jobpilot.matching import analyze, channels, find, salary
from jobpilot.service import DEFAULT_FILTERS, DEFAULT_PLAN, Service
from jobpilot.sources import clean, listing

CV = "Pessoa Exemplo\nCampinas\nExperiência\nPython e SQL aplicados em automação."
AD = "Python, SQL.\nSalário CLT R$ 3.200,00 + bônus R$ 100\nEnvie seu currículo para vagas@example.org."
PROFILE = DEFAULT_FILTERS | dict(roles="Analista", place="Campinas", CLT=2600, PJ=3700)
PLAN = DEFAULT_PLAN | dict(
    domains="example.org",
    sender="dev@example.org",
    name="Exemplo",
    send=True,
    approved=True,
    password="teste",
)


def job(title="Analista", body=AD, url="https://example.org/1"):
    return analyze(
        listing("lever:example", "Empresa", title, "Brasil", body, url, "Remoto")
    )


class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.s = Service(self.tmp.name)
        self.s.action("resume", {"text": CV})
        self.s.action("filters", {"profile": PROFILE})
        with self.s.connection() as db:
            db.execute("DELETE FROM boards")
            db.execute("INSERT INTO boards(id,name) VALUES('lever:example','Empresa')")
            self.s.save_jobs(db, [job()])

    def test_hard_filters(self):
        for j in [
            job("Vendedor"),
            job(body="Salário CLT R$ 2.050 + vale R$ 800"),
            job(body="Salário R$ 2.800"),
            job(body="Salário PJ R$ 3.000"),
            job() | {"mode": "Híbrido", "location": "São Paulo, Brasil"},
        ]:
            self.assertFalse(find([j], PROFILE, CV)["items"])
        self.assertTrue(find([job(body="SQL")], PROFILE, CV)["items"])
        self.assertFalse(
            find([job(body="SQL")], PROFILE | dict(paid=True), CV)["items"]
        )
        self.assertFalse(
            find([job()], PROFILE | dict(required="Python, Ruby"), CV)["items"]
        )
        self.assertFalse(find([job()], PROFILE | dict(strict=True), CV)["items"])

    def test_salary_period(self):
        self.assertTrue(salary("Salário R$ 40/h")[1])
        self.assertEqual(salary("Salário CLT R$ 2.500,00 + vale R$ 700")[0], 2500)
        self.assertTrue(salary("Salário até R$ 7 mil")[1])
        self.assertTrue(salary("Salário USD 5000")[1])

    def test_mail_rules(self):
        j = job() | dict(score=95, common=["SQL", "Python"])
        self.assertEqual(delivery.gate(j, PLAN), "")
        self.assertTrue(delivery.gate(j | dict(stale=True), PLAN))
        self.assertTrue(delivery.gate(j | dict(source="manual"), PLAN))
        self.assertTrue(delivery.gate(j | dict(text=AD + " com assunto X"), PLAN))
        self.assertTrue(delivery.gate(j, PLAN | dict(domains="example.com")))
        self.assertFalse(
            delivery.recipient(job(body="Não envie currículo para vagas@example.org"))
        )
        self.assertFalse(delivery.recipient(job(body=AD + " ou rh@example.org")))
        self.assertFalse(
            channels(job(body="Privacidade do recrutamento: dpo@example.org"))
        )

    def test_market(self):
        res = find([job(), job()], PROFILE, CV)
        self.assertEqual(len(res["items"]), 1)
        self.assertEqual(res["items"][0]["score"], 100)
        self.assertEqual(dict(res["market"])["SQL"], 1)

    def test_export(self):
        original = draft(CV, "Analista", ["Python", "SQL", "Oracle"])
        self.assertNotIn("Oracle", original)
        text = extract("file.pdf", export_pdf(original))
        self.assertIn("Experiência", text)
        self.assertIn("Automação".lower(), text.lower())
        self.assertEqual(clean("&lt;p&gt;Oi&lt;/p&gt;"), "Oi")
        doc = BytesIO()
        with ZipFile(doc, "w") as z:
            z.writestr(
                "word/document.xml",
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:p><w:r><w:t>Experiência</w:t></w:r></w:p></w:document>',
            )
        self.assertEqual(extract("teste.docx", doc.getvalue()), "Experiência")

    @patch("jobpilot.service.read_board", side_effect=OSError)
    @patch("jobpilot.delivery.deliver")
    def test_offline(self, mail, feed):
        self.s.action("plan", PLAN)
        report = self.s.cycle("run")
        self.assertTrue(report["errors"])
        self.assertEqual(len(report["rows"]), 1)
        mail.assert_not_called()

    @patch("jobpilot.service.read_board", return_value=[job()])
    @patch("jobpilot.delivery.smtplib.SMTP_SSL")
    def test_mail_and_dedupe(self, smtp, feed):
        self.s.action("plan", PLAN)
        self.assertEqual(self.s.cycle("simulate")["sent"], 0)
        smtp.assert_not_called()
        self.assertEqual(self.s.cycle("run")["sent"], 1)
        self.assertEqual(self.s.cycle("run")["sent"], 0)
        message = smtp.return_value.__enter__.return_value.send_message.call_args.args[
            0
        ]
        self.assertEqual(message["To"], "vagas@example.org")
        self.assertEqual(len(list(message.iter_attachments())), 1)
        self.assertEqual(smtp.call_count, 1)
        self.s.action("resume", {"text": "Novo texto"})
        self.assertFalse(self.s.state()["plan"]["send"])

    @patch("jobpilot.service.read_board", return_value=[job()])
    @patch("jobpilot.delivery.smtplib.SMTP_SSL")
    def test_uncertain(self, smtp, feed):
        smtp.return_value.__enter__.return_value.send_message.side_effect = TimeoutError
        self.s.action("plan", PLAN)
        self.assertIn("incerto", self.s.cycle("run")["rows"][0]["reason"])
        self.assertIn("Verificar envio", self.s.cycle("run")["rows"][0]["reason"])
        self.assertEqual(smtp.call_count, 1)

    def test_history(self):
        self.s.action("track", dict(id=job()["id"], status="Entrevista", note="terça"))
        with patch("jobpilot.service.read_board", return_value=[]):
            self.s.cycle("sync")
        self.assertFalse(self.s.action("search", dict(profile=PROFILE))["items"])
        self.assertEqual(
            self.s.action("search", dict(profile={}, tracked=True))["items"][0]["note"],
            "terça",
        )

    def test_automatic_draft_preserves_each_role(self):
        cv = """Pessoa Exemplo
Cargo A
- Planilhas
- SQL e Python

Cargo B
- Python"""
        self.s.action("resume", {"text": cv})
        self.assertEqual(
            draft(cv, job()["title"], ["Python", "SQL"], reorder_only=True),
            """Pessoa Exemplo
Cargo A
- SQL e Python
- Planilhas

Cargo B
- Python""",
        )
        # The routine attaches the original unless tailoring is chosen.
        self.s.action("plan", PLAN)
        self.assertEqual(self.s.action("preview", {"id": job()["id"]})["text"], cv)
        self.assertEqual(self.s.state()["resume"], cv)
        self.assertNotIn("password", self.s.state()["plan"])

    @patch(
        "jobpilot.service.read_board",
        return_value=[job(), job(title="Analista II", url="https://example.org/2")],
    )
    @patch("jobpilot.delivery.smtplib.SMTP_SSL")
    def test_daily_cap(self, smtp, feed):
        self.s.action("plan", PLAN | {"cap": 1})
        self.assertEqual(self.s.cycle("run")["sent"], 1)
        self.assertEqual(self.s.cycle("run")["sent"], 0)
        self.assertEqual(smtp.call_count, 1)

    def test_manual_listing_and_reset(self):
        manual = self.s.action(
            "manual",
            dict(
                company="Empresa",
                title="Analista",
                text=AD,
                location="Brasil",
                mode="Remoto",
                url="",
            ),
        )
        self.assertTrue(delivery.gate(manual, PLAN))
        self.s.action("reset", {})
        self.assertFalse(self.s.state()["resume"])
        self.assertEqual(self.s.state()["reports"], [])
