"""Regression cases for the review branch. Offline, with a fresh database per test."""

from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from jobpilot import vault, signals, skill_tail, optimizer, languages, documents
from jobpilot.matching import analyze
from jobpilot.sources import listing
from jobpilot.service import Service

CV = """Alex Example
alex@example.org
Summary
I build small games using Unity.
Experience
Developer | Demo | 2023
- Created interactive environments with Unity.
- No experience with Azure.
Skills
Unity, Python"""
PT = """Alex Example
alex@example.org
Resumo profissional
Analista de dados com experiência em SQL, Python e Power BI.
Experiência profissional
Analista | Example | 2023 - 2024
- Criei relatórios em SQL para análise de dados com Python e Power BI.
Habilidades
SQL, Python, Excel, Power BI"""
BODY = "We are looking for a data analyst with experience in Excel, Python, SQL and Power BI.\nRequired skills: Azure, SQL, Excel, Python, Power BI, Docker."
ROW = dict(
    title="Data Analyst",
    company="Demo",
    location="Brazil",
    text=BODY,
    url="https://example.org/careers/100",
    mode="Remoto",
)
PASS = "test-workspace-restore-012345"


class ReviewBranch(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.s = Service(folder.name)
        self.act = self.s.action
        self.act("resume", dict(text=CV, language="en"))
        self.job = analyze(
            listing(
                "lever:demo",
                "Demo",
                "Data Analyst",
                "Brazil",
                BODY,
                ROW["url"],
                "Remoto",
            )
        )
        with self.s.connection() as db:
            self.s.save_jobs(db, [self.job])

    def test_choice_and_language(self):
        self.act("setBaseLanguage", dict(language="pt", text=PT))
        for mode in ["best", "bestLanguage", "base", "equipped"]:
            with self.s.connection() as db:
                self.s.put(db, "profile", dict(affinityMode=mode))
            item = self.act(
                "search", dict(profile=dict(affinityMode=mode, signals=True), version=0)
            )["items"][0]
            panel = self.act("inspectListing", ROW)
            self.assertEqual(
                (item["sourceNum"], item["score"]), (panel["sourceNum"], panel["score"])
            )
            self.assertEqual(item["sourceNum"], int(mode == "best"))
        self.assertEqual(languages.detect("SQL Java Python"), "")

    def test_confirmation_and_negation_survive_pdf(self):
        draft = self.act("extensionDraft", ROW)
        self.assertNotIn("Azure", draft["reviewSkills"])
        self.assertIn("Docker", draft["reviewSkills"])
        pdf = documents.extract(
            "test.pdf", self.act("archivePdf", dict(num=draft["version"]))
        )
        self.assertIn("Docker", pdf)
        self.assertEqual(pdf.count("Azure"), 1)
        updated = self.act(
            "confirmSkills", dict(text=draft["text"], skills=["Docker"], language="en")
        )
        self.assertIn("Docker", updated["text"])
        after = self.act("extensionDraft", ROW)
        self.assertIn("Docker", after["text"])
        self.assertEqual(after["text"], draft["text"])
        self.assertNotIn("Docker", after["autoSkills"])
        self.assertEqual(updated["text"].count("Docker"), 1)
        self.assertEqual(self.act("state", {})["expertise"], ["Docker"])

    def test_snapshot_changed_listing_and_archive(self):
        v = self.act("extensionDraft", ROW)
        v2 = self.act(
            "extensionDraft",
            dict(
                ROW,
                title="Second title",
                text="Design a new tool with SQL for reporting.",
            ),
        )
        self.assertNotEqual(v["job"], v2["job"])
        snap = self.act("version", dict(num=v["version"]))["postingSnapshot"]
        self.assertEqual(snap["text"], BODY)
        with self.assertRaisesRegex(ValueError, "changed-listing"):
            self.act("manual", dict(ROW, title="Changed"))
        for key in ("truncated", "closed"):
            with self.assertRaises(ValueError):
                self.act("extensionDraft", dict(ROW, **{key: True}))

    def test_pilot_final_gate(self):
        src = dict(text=CV, expertise=["Excel"])
        self.assertIn("Azure", skill_tail.review_attachment(CV + ", Azure", src))
        self.assertIn("Docker", skill_tail.review_attachment(CV + ", Docker", src))
        self.assertFalse(skill_tail.review_attachment(CV + ", Excel", src))
        for strategy in ("skills", "max"):
            plan = dict(language="en", style={}, domains="example.org")
            with self.s.connection() as db:
                packet = optimizer.snapshot(
                    self.s, db, dict(minimumBase=0, goal=1, strategy=strategy), plan
                )
            draft, _, _ = optimizer.prepare(self.job, plan, packet, [], preview=True)
            self.assertIn("Docker", draft["text"])
            self.assertNotIn("Azure", " ".join(skill_tail.split(draft["text"])[2]))

    def test_scoped_owner_override(self):
        foreign = PT.replace("Alex Example", "Alex Other")
        with self.assertRaises(ValueError):
            self.act("setBaseLanguage", dict(language="pt", text=foreign))
        linked = self.act(
            "setBaseLanguage", dict(language="pt", text=foreign, sameOwner=True)
        )
        self.assertTrue(linked["pt"])
        self.assertTrue(
            next(x for x in self.act("deck", {})["cards"] if x["num"] == linked["pt"])[
                "compatible"
            ]
        )

    def test_workspace_roundtrip_clean_machine(self):
        self.act(
            "track", dict(id=self.job["id"], status="Entrevista", note="Demo note")
        )
        v = self.act("extensionDraft", ROW)
        with self.s.connection() as db:
            self.s.put(db, "secret", "do-not-transfer")
        blob = vault.export(self.s, PASS, workspace=True)
        with TemporaryDirectory() as temp:
            clean = Service(temp)
            summary = vault.import_file(clean, blob, PASS)
            self.assertTrue(summary["workspace"])
            self.assertEqual(summary["tracked"], 1)
            self.assertEqual(clean.action("search", dict(profile={}))["items"], [])
            vault.import_file(clean, blob, PASS, summary["digest"])
            self.assertFalse(clean.state()["hasSecret"])
            self.assertFalse(clean.state()["plan"]["send"])
            self.assertEqual(
                clean.action("search", dict(profile={}, tracked=True))["items"][0][
                    "note"
                ],
                "Demo note",
            )
            self.assertTrue(clean.action("outcomes", {}))
            self.assertEqual(
                clean.action("version", dict(num=v["version"]))["postingSnapshot"][
                    "text"
                ],
                BODY,
            )
            self.assertEqual(
                clean.action("archivePdf", dict(num=v["version"])),
                self.act("archivePdf", dict(num=v["version"])),
            )
        with self.assertRaises(ValueError):
            vault.verify_workspace({"other": []})

    def test_paged_search_order_and_bounded_memory(self):
        with self.s.connection() as db:
            self.s.save_jobs(
                db,
                [
                    self.job
                    | dict(
                        id=str(i),
                        company="Sample " + str(i),
                        url="https://example.org/jobs/" + str(i),
                    )
                    for i in range(150)
                ],
            )
        opts = dict(profile=dict(signals=True, affinityMode="equipped"), version=0)
        full = self.act("search", opts)
        page = self.act("search", dict(opts, pageSize=32))
        self.assertEqual(len(page["items"]), 32)
        self.assertEqual(page["total"], len(full["items"]))
        ids = [row[0] for row in page["index"][:20]]
        self.assertEqual(
            self.act("searchPage", dict(cursor=page["cursor"], ids=ids))["items"],
            full["items"][32:52],
        )
        for i in range(3):
            self.act("search", dict(opts, pageSize=20))
        self.assertTrue(
            self.act("searchPage", dict(cursor=page["cursor"], ids=ids))["expired"]
        )

    def test_linkedin_canonical_and_city(self):
        self.assertEqual(
            signals.url_key("https://br.linkedin.com/jobs/view/role-12345/"),
            signals.url_key("https://www.linkedin.com/jobs/search/?currentJobId=12345"),
        )
        base = self.job | dict(location="Curitiba", status="Entrevista")
        prior = signals.Applications([base])
        other = self.job | dict(
            id="b",
            title="Analista de dados",
            source="greenhouse:demo",
            url="https://example.net/jobs/1",
        )
        self.assertIsNone(signals.duplicate(other | dict(location="Recife"), prior))
        self.assertFalse(
            signals.duplicate(other | dict(location="Curitiba"), prior)["exact"]
        )
        prior.exceptions = {"b|" + base["id"]}
        self.assertIsNone(signals.duplicate(other, prior))

    def test_review_persists(self):
        self.act(
            "practiceReview",
            dict(hero="", topic="logic:1", variant=1, note="Look for edge cases"),
        )
        restarted = Service(self.s.folder)
        self.assertEqual(
            restarted.state()["practiceReviews"][":logic:1"]["note"],
            "Look for edge cases",
        )
        self.assertFalse(
            restarted.action(
                "practiceReview", dict(hero="", topic="logic:1", clear=True)
            )
        )

    def test_public_title_and_unavailable_body(self):
        from jobpilot.importer import parse

        html = (
            "<html><head><title>QA Analyst na empresa Sample — Brasil | LinkedIn Jobs</title></head><body><h1>QA Analyst</h1><main>"
            + BODY
            + "<h2>Similar jobs</h2>Teacher</main></body></html>"
        )
        row = parse("https://www.linkedin.com/jobs/view/123456789", html)[0]
        self.assertEqual(row["company"], "Sample")
        self.assertNotIn("Teacher", row["text"])

    def test_exclusion_accounting(self):
        with self.s.connection() as db:
            self.s.save_jobs(
                db,
                [
                    self.job | dict(id="2", title="Other", url="https://example.org/2"),
                    self.job
                    | dict(
                        id="3",
                        location="Canada",
                        mode="Presencial",
                        url="https://example.org/3",
                    ),
                ],
            )
        resp = self.act(
            "search",
            dict(profile=dict(roles="Data Analyst", place="Brazil", strict=True)),
        )
        self.assertEqual(
            len(resp["items"]) + sum(r["count"] for r in resp["cuts"].values()), 3
        )
        self.assertEqual(resp["cuts"]["role"]["count"], 1)
        self.assertEqual(resp["cuts"]["location"]["count"], 1)

    def test_aggregator_and_employer(self):
        from jobpilot.delivery import gate

        job = self.act(
            "manual",
            ROW
            | dict(
                company="Agency",
                employer="End client",
                url="https://br.linkedin.com/jobs/view/123456/",
                method="clip",
            ),
        )
        self.assertEqual(
            (job["platform"], job["advertiser"], job["employer"]),
            ("br.linkedin.com", "Agency", "End client"),
        )
        self.assertEqual(gate(job, {}), "Portal ou instruções manuais")
        self.assertEqual(job["importMethod"], "clip")
        self.assertTrue(job["capturedAt"])
        self.assertEqual(
            analyze(self.job | dict(text="Registro profissional e graduação."))[
                "credentialMention"
            ],
            "Registro profissional",
        )

    def test_import_login(self):
        with patch(
            "jobpilot.public_web.read",
            return_value=("https://example.org/login", "<html></html>"),
        ):
            with self.assertRaisesRegex(ValueError, "login-required"):
                self.act("importLink", ROW)
