"""Only fictional applications and mocked transports."""

from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from jobpilot import affinity, optimizer, fit, progress, vault
from jobpilot.service import Service, DEFAULT_FILTERS, DEFAULT_PLAN
from jobpilot.sources import listing
from jobpilot.matching import analyze

HEAD = "Example Candidate\ncv@example.org\n"
MAIN = (
    HEAD
    + """Experience
Analyst | Sample Studio | 2024
- Produced weekly Excel reports for school directors.
Skills
Excel"""
)
DATA = (
    HEAD
    + """Experience
Analyst | Data Studio | 2024
- Automated SQL reporting and reconciled Excel workbooks.
Skills
Excel, SQL"""
)
DESIGN = (
    HEAD
    + """Projects
Site audit
- Designed landing pages in Figma and tested the new layouts.
Skills
Figma, Excel"""
)


def job(name, requirements, number):
    return analyze(
        listing(
            "lever:sample",
            "Example Corp",
            name,
            "Brazil",
            "Requirements:\n" + requirements + "\nSend your resume to jobs@example.org",
            f"https://example.org/jobs/{number}",
            "Remoto",
        )
    )


class OptimizerTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.s = Service(temp.name)
        self.call = self.s.action
        self.call("resume", dict(text=MAIN))
        self.a = job("Analyst", "SQL and Excel", 1)
        self.b = job("Designer", "Figma and Excel", 2)
        self.filters = DEFAULT_FILTERS | dict(
            roles="Analyst, Designer", affinityMode="equipped"
        )
        self.call("filters", dict(profile=self.filters))
        with self.s.connection() as db:
            self.s.save_jobs(db, [self.a, self.b])
            self.s.put(db, "secret", "mocked")
            self.s.put(db, "plan", DEFAULT_PLAN | dict(sender="person@example.org"))
        self.data = self.save(DATA)
        self.design = self.save(DESIGN)
        self.plan = DEFAULT_PLAN | dict(
            name="Example",
            sender="person@example.org",
            domains="example.org",
            optimizer=True,
            minimumBase=30,
            goal=75,
            approvedIds=[self.data, self.design],
            strategy="max",
            send=True,
            approved=True,
        )
        self.net = patch.object(self.s, "refresh", return_value=[])
        self.net.start()
        self.addCleanup(self.net.stop)
        transport = patch(
            "jobpilot.delivery.transmit", side_effect=lambda m, p, s, reserve: reserve()
        )
        self.tx = transport.start()
        self.addCleanup(transport.stop)

    def save(self, text):
        return self.call("saveVersion", dict(id=self.a["id"], text=text))["num"]

    def test_same_terms_different_evidence(self):
        market = fit.priorities(self.a)
        weak = affinity.inspect(HEAD + "Skills\nExcel, SQL", market)
        strong = affinity.inspect(DATA, market)
        self.assertEqual(strong["count"], weak["count"])
        self.assertEqual(strong["score"], 100)
        self.assertEqual(weak["score"], 65)
        self.assertEqual(
            weak["score"],
            affinity.inspect(HEAD + "Skills\nExcel, SQL, SQL, SQL", market)["score"],
        )
        self.assertEqual(
            0,
            affinity.inspect(
                HEAD + "SQL Analyst\nSummary\nNever used SQL or Excel.",
                market,
                title="SQL Analyst",
            )["score"],
        )
        self.assertIsNone(affinity.inspect(DATA, [])["score"])

    def test_leading_skills_have_their_own_slots(self):
        body = (
            HEAD
            + "Summary\nJava, Ruby, JavaScript, React, Python, Docker, C#.\nSkills\nSQL, Excel"
        )
        self.assertEqual(65, affinity.inspect(body, fit.priorities(self.a))["score"])

    def test_edits_explain_when_terms_stay_the_same(self):
        body = DATA.replace(
            "- Automated",
            "- Helped a team document progress.\n- Wrote a monthly report.\n- Presented findings to customers.\n- Automated",
        )
        draft = fit.generate(
            dict(text=body, version=0, items=[]),
            self.a["title"],
            fit.priorities(self.a),
            "en",
            None,
            focused=True,
        )
        result = draft["analysis"]
        self.assertEqual(
            result["initial"]["coverage"], result["after"]["parts"]["coverage"]
        )
        self.assertGreater(result["after"]["score"], result["before"])
        self.assertTrue(result["edits"]["omitted"])
        self.assertIn("SQL", result["edits"]["promoted"])

    def test_each_search_mode_and_score_consistency(self):
        def run(mode):
            return self.call(
                "search",
                dict(
                    profile=self.filters | dict(affinityMode=mode, minMatch=70),
                    version=self.data,
                ),
            )

        self.assertFalse(run("base")["items"])
        self.assertEqual([j["id"] for j in run("equipped")["items"]], [self.a["id"]])
        rows = run("best")["items"]
        self.assertEqual(
            {j["id"]: j["sourceNum"] for j in rows},
            {self.a["id"]: self.data, self.b["id"]: self.design},
        )
        for item in rows:
            text = DATA if item["id"] == self.a["id"] else DESIGN
            self.assertEqual(
                item["score"], affinity.inspect(text, item["weights"])["score"]
            )

    def test_market_gaps_and_tracking_follow_the_selected_mode(self):
        profile = self.filters | dict(affinityMode="best")
        result = self.call("search", dict(profile=profile, version=self.data))
        self.assertEqual([], result["insights"])
        self.call("track", dict(id=self.b["id"], status="Salva"))
        tracked = self.call(
            "search",
            dict(profile=profile | dict(minMatch=100), version=self.data, tracked=True),
        )
        self.assertEqual(self.design, tracked["items"][0]["sourceNum"])
        self.assertEqual(
            next(j["score"] for j in result["items"] if j["id"] == self.b["id"]),
            tracked["items"][0]["score"],
        )

    def test_optimizer_picks_a_different_source_per_job(self):
        for post, n in [(self.a, self.data), (self.b, self.design)]:
            out = self.call("draft", dict(id=post["id"]))
            grade = out["analysis"]
            self.assertEqual(grade["version"], n)
            self.assertGreater(grade["after"]["score"], grade["base"])
            self.assertEqual(out["pageCount"], 1)
            self.assertNotIn("Figma" if n == self.data else "SQL", out["text"])
        self.assertEqual(self.s.state()["resume"], MAIN)

    def test_email_rechecks_exact_sources_and_final_documents(self):
        self.call("plan", self.plan)
        first = self.s.cycle("queue")["rows"]
        self.assertEqual(
            {r["analysis"]["selected"] for r in first}, {self.design, self.data}
        )
        self.assertTrue(all(r["ticket"] for r in first))
        self.assertEqual(self.s.cycle("simulate")["sent"], 0)
        self.tx.assert_not_called()
        preview = {
            j["id"]: self.call("preview", dict(id=j["id"]))["text"]
            for j in (self.a, self.b)
        }
        self.save(DATA.replace("Data Studio", "Not approved"))
        self.assertEqual(
            self.s.cycle("selected", {r["ticket"] for r in first})["sent"], 2
        )
        self.assertEqual(self.s.cycle("run")["sent"], 0)
        self.assertEqual(self.tx.call_count, 2)
        with self.s.connection() as db:
            saved = dict(
                db.execute("SELECT job,body FROM versions WHERE origin='accepted'")
            )
        self.assertEqual(preview, saved)

    def test_floor_stops_before_any_pdf_generation(self):
        self.call("plan", self.plan | dict(minimumBase=60))
        with patch(
            "jobpilot.fit.generate", side_effect=AssertionError("expensive operation")
        ):
            rows = self.s.cycle("queue")["rows"]
            self.assertEqual(len(rows), 2)
            self.assertTrue(
                all(r["reason"] == "Below the main resume minimum" for r in rows)
            )
            self.assertEqual(self.s.cycle("run")["sent"], 0)
        self.tx.assert_not_called()

    def test_unreachable_goal_is_never_sent(self):
        self.call("plan", self.plan | dict(approvedIds=[]))
        rows = self.s.cycle("queue")["rows"]
        self.assertTrue(
            all(
                not r["ticket"] and r["reason"] == "Final PDF below affinity target"
                for r in rows
            )
        )
        self.assertFalse(self.s.cycle("run")["sent"])
        self.tx.assert_not_called()

    def test_remove_approved_document_pauses_pilot(self):
        self.call("plan", self.plan)
        self.call("forgetVersion", dict(num=self.data))
        self.assertFalse(self.s.state()["plan"]["send"])
        with self.s.connection() as db:
            self.assertFalse(self.s.get(db, "approvedKit"))

    def test_bad_identity_or_unapproved_plan(self):
        n = self.save(DATA.replace("cv@example.org", "unrelated@example.org"))
        for update in (
            dict(approvedIds=[n]),
            dict(approved=False),
            dict(goal="101"),
            dict(minimumBase=83, goal=70),
        ):
            with self.assertRaises(ValueError):
                self.call("plan", self.plan | update)
        self.assertFalse(self.s.state()["plan"]["send"])

    def test_role_draft_deduplicates_and_plateaus(self):
        draft = optimizer.optimize(
            {0: MAIN, 1: MAIN, 2: MAIN},
            0,
            [],
            "Analyst",
            [("Excel", 4), ("SQL", 4)],
            "en",
            {},
            [],
            dict(strategy="max", goal=98),
        )
        self.assertEqual(len(draft["analysis"]["trials"]), 2)
        self.assertFalse(draft["analysis"]["met"])
        self.assertNotIn("SQL", draft["text"])

    def test_one_off_recipe_leaves_equipment_and_plan_untouched(self):
        items = self.call(
            "kit",
            dict(
                hero="",
                op="add",
                kind="project",
                name="Roster",
                detail="Designed SQL reports for 40 teachers.",
                confirm=True,
            ),
        )
        self.call("plan", self.plan)
        recipe = dict(version=0, goal=85, hero="", items=[items[0]["id"]])
        doc = self.call("draft", dict(id=self.a["id"], recipe=recipe))
        self.assertIn("Roster", doc["text"])
        self.assertFalse(self.s.state()["kit"][0]["on"])
        self.assertNotIn("Roster", self.call("preview", dict(id=self.a["id"]))["text"])

    def test_career_route_contact_log_and_save(self):
        with self.assertRaises(ValueError):
            self.call("chapter", {"number": 1})
        with self.s.connection() as db:
            progress.award(db, "search")
        one = self.call("chapter", {"number": 0})
        two = self.call("chapter", {"number": 0})
        self.assertEqual(one["progress"]["xp"], two["progress"]["xp"])
        self.assertTrue(two["progress"]["chapters"][1]["available"])
        item = self.call(
            "toolkit",
            dict(op="save", hero="", card=dict(kind="person", name="Sample recruiter")),
        )["items"][0]
        key = item["id"]
        self.call(
            "toolkit",
            dict(
                op="log",
                hero="",
                kind="reply",
                note="Agreed date",
                id=key,
                due="2027-02-12",
            ),
        )
        self.call("toolkit", dict(op="save", hero="", id=key, card=item))
        self.call("optimization", dict(strategy="max", goal=92))
        with self.s.connection() as db:
            state = vault.dump(db)
        vault.validate(state)
        self.assertEqual(
            state["kv"]["workbench"][0]["history"][0]["note"], "Agreed date"
        )
        self.assertEqual(state["kv"]["optimization"]["goal"], 92)
