"""Offline contract tests for the link importer and the optional browser companion."""

import json
import tempfile
import unittest
from unittest.mock import patch

from jobpilot import (
    languages,
    importer,
    public_web,
    signals,
    optimizer,
    launcher,
    delivery,
)
from jobpilot.service import Service
from jobpilot.sources import listing, read_board
from jobpilot.matching import analyze

URL = "https://jobs.example.org/data"
OFFER = {
    "@type": "JobPosting",
    "title": "[Job-33052] Data Engineer, Brazil",
    "description": "<p>Join our team. You will work with SQL and Python.</p>",
    "skills": ["SQL", "Azure", "Java"],
    "hiringOrganization": {"name": "Example &amp; Co."},
    "jobLocationType": "TELECOMMUTE",
    "applicantLocationRequirements": {"name": "Brazil"},
}
HTML = (
    '<script type="application/ld+json">'
    + json.dumps({"@graph": [OFFER]})
    + "</script>"
)
PT = "Alex Costa\nalex@example.org\nResumo profissional\nAnalista de sistemas com projetos de pesquisa em dados de vendas.\nHabilidades\nExcel"
EN = "Alex Costa\nalex@example.org\nSummary\nData engineer with experience in reporting.\nExperience\nBuilt a reporting platform using SQL and Python for analytics.\nSkills\nSQL, Python"


class PublicPages(unittest.TestCase):
    def test_cache_invalidates_with_description_and_terms(self):
        from jobpilot.ranking_cache import Requirements

        cache = Requirements(2)
        job = importer.parse(URL, HTML)[0]
        original = cache.priorities(job, [])
        self.assertTrue(original)
        self.assertEqual(cache.priorities(job, []), original)
        self.assertNotEqual(
            cache.priorities(job | dict(text="HTML and React"), []), original
        )
        cache.priorities(job, ["Custom skill"])
        self.assertEqual(len(cache.entries), 2)

    def test_public_ats(self):
        for url, key in [
            ("jobs.lever.co/company", "lever"),
            ("company.gupy.io", "gupy"),
            ("job-boards.greenhouse.io/company/jobs", "greenhouse"),
            ("apply.workable.com/company", "workable"),
            ("jobs.ashbyhq.com/company", "ashby"),
        ]:
            self.assertEqual(importer.board("https://" + url), (key, "company"))

    def test_scope_and_redirect_checks(self):
        for url in [
            "http://example.org",
            "https://local",
            "https://example.org:8000/",
            "https://user:pass@example.org",
            "https://a.local",
        ]:
            with self.assertRaises(ValueError):
                public_web.address(url)
        with patch(
            "socket.getaddrinfo", return_value=[(0, 0, 0, 0, ("127.0.0.1", 443))]
        ):
            with self.assertRaises(ValueError):
                public_web.read(URL)
        with (
            patch("http.client.HTTPSConnection") as https,
            patch(
                "socket.getaddrinfo",
                side_effect=[
                    [(0, 0, 0, 0, ("8.8.8.8", 443))],
                    [(0, 0, 0, 0, ("10.0.0.1", 443))],
                ],
            ),
        ):
            response = https.return_value.getresponse.return_value
            response.status = 302
            response.getheader.return_value = "https://internal.example.org/"
            with self.assertRaises(ValueError):
                public_web.read(URL)
            self.assertEqual(https.call_count, 1)

    def test_feed_is_not_a_mail_source(self):
        feed = "<rss><channel><item><title>Designer</title><link>https://jobs.example.org/1</link><description>Use Figma</description></item></channel></rss>"
        with patch.object(public_web, "read", return_value=(URL, feed)):
            job = read_board("web:" + URL, "Sample")[0]
        self.assertEqual(job["title"], "Designer")
        self.assertTrue(job["portal"])
        self.assertTrue(delivery.gate(job, {}))

    def test_greenhouse_titles_and_context(self):
        sample = """<html><title>Job Application for Analytics Engineer - Intelligence at Sample</title>
    <body><main><h1>Analytics Engineer - Intelligence</h1><p class="job__location">Brazil</p>
    <p>Join our team. We are looking for an engineer with experience in databases and networks, with a focus on reporting.</p>
    <div>Recruiter <a href="mailto:jobs@example.org">Contact</a></div></main>
    <footer>Contact <a href="mailto:support@example.org">Help</a></footer></body></html>"""
        row = importer.parse("https://job-boards.greenhouse.io/sample/jobs/1", sample)[
            0
        ]
        self.assertEqual(
            (row["title"], row["company"], row["location"]),
            ("Analytics Engineer - Intelligence", "Sample", "Brazil"),
        )
        self.assertEqual(signals.contacts(row), ["jobs@example.org"])

    def test_no_guesses_for_ambiguous_pages(self):
        with self.assertRaisesRegex(ValueError, "multiple-listings"):
            importer.parse(URL, HTML + HTML)
        with self.assertRaisesRegex(ValueError, "unreadable"):
            importer.parse(URL, "<html>Sign in</html>")

    def test_structured_graph(self):
        row = importer.parse(URL, HTML)[0]
        self.assertEqual(
            (row["company"], row["mode"], row["location"]),
            ("Example & Co.", "Remoto", "Brazil"),
        )
        self.assertIn("Azure", row["text"])

    def test_names_and_languages(self):
        self.assertEqual(
            languages.filename(EN, OFFER["title"]),
            "Alex Costa - Data Engineer - Resume.pdf",
        )
        self.assertEqual(
            languages.filename(PT, "Analista"), "Alex Costa - Analista - Curriculo.pdf"
        )
        self.assertEqual(
            languages.filename("alex@example.org\nSkills\nReact", ""), "Resume.pdf"
        )
        self.assertEqual(languages.detect("Python SQL"), "")
        for language, body in [
            ("de", "Wir suchen Sie für unsere Aufgaben und bieten eine Stelle"),
            ("es", "Buscamos un equipo con conocimientos y experiencia en el puesto"),
            ("fr", "Nous recherchons votre profil pour un poste avec notre équipe"),
        ]:
            self.assertEqual(languages.detect(body), language)

    def test_launcher_uses_no_uri_arguments(self):
        self.assertNotIn("%", launcher.command())
        self.assertTrue(launcher.command().endswith('" --open'))
        self.assertEqual(launcher.status(), "unsupported")


class LocalCompanion(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.service = Service(d.name)
        self.call = self.service.action
        self.call("resume", dict(text=PT, language="pt"))
        self.row = importer.parse(URL, HTML)[0]
        with self.service.connection() as db:
            db.execute("DELETE FROM boards")

    def test_url_import_is_idempotent_and_keeps_notes(self):
        with patch.object(public_web, "read", return_value=(URL, HTML)):
            first = self.call("importLink", dict(url=URL))
            self.call(
                "track", dict(id=first["id"], note="do not erase", status="Entrevista")
            )
            again = self.call("importLink", dict(url=URL))
        self.assertTrue(again["duplicate"]["exact"])
        self.assertEqual(self.call("job", first)["note"], "do not erase")
        self.assertEqual(
            len(self.call("search", dict(profile={}, tracked=True))["items"]), 1
        )

    def test_extension_routes_to_compatible_language(self):
        before = self.call("inspectListing", self.row)
        self.assertEqual((before["docLang"], before["postingLang"]), ("pt", "en"))
        n = self.call("setBaseLanguage", dict(language="en", text=EN))["en"]
        after = self.call("inspectListing", self.row)
        self.assertGreater(after["score"], before["score"])
        self.assertEqual(after["sourceNum"], n)
        out = self.call("extensionDraft", self.row)
        self.assertIn("Built a reporting", out["text"])
        self.assertNotIn("Azure", out["text"])
        self.assertIn("Azure", out["reviewSkills"])
        self.assertTrue(
            self.call("archivePdf", dict(num=out["version"])).startswith(b"%PDF")
        )
        self.assertEqual(
            self.call("fileName", dict(num=out["version"]))["name"],
            "Alex Costa - Data Engineer - Resume.pdf",
        )
        self.assertEqual(self.call("state", {})["resume"], PT)
        self.assertFalse(self.call("outcomes", {}))
        self.call("forgetVersion", dict(num=n))
        self.assertNotIn("en", self.call("state", {})["languageBases"])

    def test_foreign_identity_never_registered(self):
        with self.assertRaises(ValueError):
            self.call(
                "setBaseLanguage", dict(language="en", text=EN.replace("Alex", "Sam"))
            )
        self.assertFalse(self.call("versions", {})["items"])

    def test_pilot_uses_only_frozen_authorized_copy(self):
        n = self.call("setBaseLanguage", dict(language="en", text=EN))["en"]
        plan = dict(language="pt", style={})
        with self.service.connection() as db:
            cfg = dict(minimumBase=0, goal=1, strategy="skills", useLanguages=True)
            initial = optimizer.snapshot(self.service, db, cfg, plan)
            self.assertNotIn(n, initial["languages"].values())
            saved = optimizer.snapshot(
                self.service, db, cfg | dict(approvedIds=[n]), plan
            )
        self.call(
            "setBaseLanguage", dict(language="en", text=EN + "\nNew private changes")
        )
        draft, _, _ = optimizer.prepare(self.row, plan, saved, [], preview=True)
        self.assertEqual(draft["analysis"]["version"], n)
        self.assertIn("Built a reporting", draft["text"])
        self.assertNotIn("private changes", draft["text"])

    def test_duplicate_between_boards_and_interview_suggestions(self):
        a = analyze(
            listing(
                "lever:sample",
                "Example Inc",
                "Analyst",
                "Brazil",
                "Work with SQL and Python",
                "https://example.org/1",
            )
        )
        b = analyze(
            listing(
                "greenhouse:sample",
                "Example",
                "Analyst - Brazil",
                "Brazil",
                "Work with SQL and Python",
                "https://other.example.org/post",
            )
        )
        c = analyze(
            listing(
                "lever:other",
                "Other",
                "Analyst",
                "Brazil",
                "Work with SQL and Python",
                "https://example.org/2",
            )
        )
        with self.service.connection() as db:
            self.service.save_jobs(db, [a, b, c])
        self.assertFalse(
            self.call("search", dict(profile={"signals": True}))["recommended"]
        )
        self.call("track", dict(id=a["id"], status="Entrevista"))
        self.assertFalse(self.call("job", b)["duplicate"]["exact"])
        self.assertFalse(self.call("job", c)["duplicate"])
        self.assertTrue(list(self.service.review_jobs([b]))[0][-1])
        rec = self.call("search", dict(profile={"signals": True}))["recommended"]
        self.assertIn(c["id"], [r["id"] for r in rec])
