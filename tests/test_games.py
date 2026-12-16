"""Offline search, source and isolation checks. All job fixtures are fictional."""

from io import BytesIO
from urllib.error import HTTPError
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from jobpilot import delivery, outreach
from jobpilot.catalog import GAME_BOARDS
from jobpilot.gamefeeds import read_feed, studio
from jobpilot.games import intent, game_search
from jobpilot.matching import analyze, find
from jobpilot.service import Service, DEFAULT_FILTERS, DEFAULT_PLAN
from jobpilot.sources import listing


def item(
    title="Gameplay Programmer",
    text="Build a 2D platform game with Godot 4 and GDScript.",
    where="Brazil",
    source="lever:demo",
    key="a",
):
    return analyze(
        listing(
            source,
            "Example Studio",
            title,
            where,
            text,
            "https://example.org/" + key,
            "Remoto",
        )
    )


def matches(query, *jobs, **filters):
    return find(
        list(jobs),
        {"roles": query, **filters},
        "Experience\nGame developer\nGodot, Unity",
        gaming=True,
    )["items"]


class GameSearch(TestCase):
    def test_programming_aliases(self):
        for role in [
            "Desenvolvedora de jogos",
            "Game Developer",
            "Game Programmer",
            "programador de games",
            "programação de jogos",
            "Desenvolvedor de jogos",
            "gameplay engineer",
        ]:
            self.assertTrue(game_search([role]))
            self.assertEqual(len(matches(role, item())), 1)
        for query in [
            "Desenvolvedor Godot",
            "Godot Programmer",
            "programador de Godot",
            "Godot Game Developer",
            "desenvolvedora em Godot",
            "GDScript",
        ]:
            self.assertEqual(
                matches(query, item())[0]["gameMatch"], ("Godot", "description")
            )
        for query in [
            "Desenvolvedor Unity",
            "Unity Developer",
            "Unity3D Programmer",
            "Unity Game Developer",
        ]:
            self.assertTrue(
                matches(query, item("Software Engineer", "Ship games with Unity3D"))
            )
            self.assertFalse(matches(query, item()))
        self.assertTrue(
            matches("Desenvolvedor Unreal", item(text="Build models with UE5."))
        )
        self.assertFalse(intent("Senior Godot Developer"))
        self.assertFalse(matches("Senior Godot Developer", item()))

    def test_families_and_exclusions(self):
        for query, title in [
            ("Designer de jogos", "Level Designer"),
            ("QA de jogos", "SDET"),
            ("Arte de jogos", "Technical Artist"),
            ("Games", "Game Producer"),
            ("Game Art", "Sound Designer"),
        ]:
            self.assertTrue(matches(query, item(title)))
        for title in [
            "Game Marketing Lead",
            "Customer Success Manager",
            "Game Developer Advocate",
            "Sales Engineer",
            "Business Development Director",
            "Account Executive",
        ]:
            self.assertFalse(matches("Jogos", item(title)))
        self.assertFalse(matches("Game Developer", item("Unity SDET")))
        self.assertFalse(
            matches(
                "Game Developer",
                item("Software Developer", "We promote a sense of unity."),
            )
        )
        self.assertFalse(matches("Unity Developer", item("Unity Artist")))
        self.assertFalse(matches("Godot Developer", item("QA Engineer")))
        self.assertFalse(
            matches("Game Developer", item("Developer", "Payroll systems"))
        )

    def test_location_and_existing_filters(self):
        j = item()
        self.assertFalse(matches("Godot developer", j, modes=["Presencial"]))
        self.assertFalse(matches("Godot developer", j, companies="Example"))
        self.assertFalse(matches("Godot developer", j, required="Selenium"))
        self.assertFalse(matches("Godot developer", j, omit="Gameplay"))
        self.assertFalse(matches("Godot developer", j, paid=True))
        self.assertFalse(
            matches("Godot developer", j | dict(pay=2000, kind="CLT"), CLT=2500)
        )
        self.assertFalse(
            matches("Programador de jogos", item(where="United States"), place="Brazil")
        )
        self.assertFalse(
            matches(
                "Jogos", item(where="Anywhere in Germany"), place="Brazil, Anywhere"
            )
        )
        self.assertTrue(
            matches("Jogos", item(where="Worldwide"), place="Brazil, Worldwide")
        )
        self.assertFalse(
            matches("Jogos", item(where="Worldwide"), place="Curitiba", strict=True)
        )

    def test_studio_is_a_hint_and_does_not_change_mail_rules(self):
        j = item("Software Engineer", "Backend APIs", source="lever:larian")
        self.assertEqual(matches("Jogos", j)[0]["gameMatch"][1], "studio")
        self.assertFalse(matches("Jogos", j, directGames=True))
        self.assertFalse(matches("Desenvolvedor Godot", j))
        self.assertFalse(find([j], dict(roles="Game Developer"), "")["items"])

    def test_duplicate_preview_and_direct_listing(self):
        j = item()
        teaser = item(source="feed:remote", key="b") | dict(teaser=True)
        self.assertEqual([r["id"] for r in matches("Jogos", teaser, j)], [j["id"]])
        self.assertTrue(matches("Jogos", teaser, j | dict(stale=True))[0]["teaser"])

    def test_game_retry_once_and_respect_rate_limit(self):
        with (
            TemporaryDirectory() as t,
            patch("jobpilot.service.GAME_BOARDS", {"lever:larian": "Example Studio"}),
            patch("jobpilot.service.time.sleep"),
            patch("jobpilot.service.read_board") as reader,
        ):
            s = Service(t)
            reader.side_effect = [HTTPError("", 502, "unavailable", {}, None), []]
            self.assertFalse(s.action("syncGames", {})["errors"])
            self.assertEqual(reader.call_count, 2)
            reader.reset_mock()
            reader.side_effect = HTTPError("", 429, "rate limit", {}, None)
            self.assertTrue(s.action("syncGames", {})["errors"])
            self.assertEqual(reader.call_count, 1)

    def test_public_and_subscribed_sources_are_separate(self):
        with (
            TemporaryDirectory() as folder,
            patch("jobpilot.service.GAME_BOARDS", {"lever:larian": "Example Studio"}),
            patch("jobpilot.service.read_board") as reader,
        ):
            s = Service(folder)
            j = item("Godot Developer", source="lever:larian")
            reader.return_value = [j]
            plan = DEFAULT_PLAN | dict(send=True)
            profile = DEFAULT_FILTERS | dict(roles="Godot Developer")
            with s.connection() as db:
                s.put(db, "plan", plan)
                s.put(db, "subscription", profile)
            before = s.state()["boards"]
            self.assertFalse(s.action("syncGames", {})["errors"])
            after = s.state()
            self.assertEqual(after["plan"], plan)
            self.assertEqual(after["subscribed"], profile)
            self.assertEqual(after["boards"], before)
            self.assertEqual(
                len(s.action("search", dict(profile=profile, version=0))["items"]), 1
            )
            with s.connection() as db:
                self.assertFalse(s.search(db, profile)["items"])
            self.assertFalse(s.action("queue", {})["rows"])
            reader.side_effect = ValueError("offline")
            self.assertTrue(s.action("syncGames", {})["errors"])
            self.assertTrue(
                s.action("search", dict(profile=profile, version=0))["items"][0][
                    "stale"
                ]
            )
            s.action("reset", {})
            self.assertFalse(s.state()["gameUpdate"])


class GameFeeds(TestCase):
    def test_catalog(self):
        self.assertGreaterEqual(len(GAME_BOARDS), 42)
        self.assertIn("studio:67bits", GAME_BOARDS)

    def test_atom_is_a_hint_even_when_queried_by_engine(self):
        body = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><title>Software Engineer at Example</title><id>https://gamejobs.co/fixture</id><updated>2026-01-05T10:00:00Z</updated></entry></feed>'
        with patch("jobpilot.gamefeeds.urlopen", return_value=BytesIO(body)):
            j = analyze(next(read_feed("godot", "Example")))
        r = matches("Godot Developer", j)[0]
        self.assertEqual(r["gameMatch"], ("Godot", "feed"))
        self.assertEqual(r["date"], "")
        self.assertEqual(r["updatedAt"], "2026-01-05")
        self.assertIsNone(r["score"])
        self.assertNotIn("Godot", r["tags"])
        self.assertNotIn("Godot", r["common"])
        self.assertFalse(matches("Godot Developer", j, directGames=True))
        j["text"] = "Send your resume to jobs@example.org"
        self.assertFalse(delivery.recipient(j))
        self.assertFalse(list(outreach.contacts(j)))
        self.assertTrue(delivery.gate(j, {}))

    def test_indies_checks_open_index(self):
        entries = "".join(
            f"<item><title>Sample is hiring a Godot Developer to work from Anywhere</title><link>https://www.workwithindies.com/careers/{key}</link></item>"
            for key in ("open", "closed")
        )
        with patch(
            "jobpilot.gamefeeds.urlopen",
            side_effect=[
                BytesIO(("<rss><channel>" + entries + "</channel></rss>").encode()),
                BytesIO(b'<a href="/careers/open">Sample</a>'),
            ],
        ):
            jobs = list(read_feed("indies", "Example"))
        self.assertEqual(len(jobs), 1)
        self.assertTrue(jobs[0]["url"].endswith("/open"))
        self.assertEqual(jobs[0]["mode"], "Remoto")

    def test_studio_cards_share_url_not_id(self):
        content = b"<p>Current Job Openings</p><p>Developer (Unity)</p><p>Remote - Brazil</p><p>Game Designer</p><p>Remote - Brazil</p>"
        with patch("jobpilot.gamefeeds.urlopen", return_value=BytesIO(content)):
            jobs = [analyze(j) for j in studio("67bits", "Demo")]
        self.assertEqual(len(matches("Jogos", *jobs)), 2)
        self.assertEqual(len(matches("Desenvolvedor Unity", *jobs)), 1)
        self.assertTrue(all(j["mode"] == "Remoto" for j in jobs))

    def test_contractor_pool_requires_review(self):
        html = b'<div><a href="/careers/godot-developer-open-application">Godot Developer</a></div><p>CategoryGame DevelopmentTypeIndependent contractorLocationRemote, worldwidePayPHP</p><p>GDScript</p><p>View job</p>'
        with patch("jobpilot.gamefeeds.urlopen", return_value=BytesIO(html)):
            j = analyze(next(studio("datal", "Example")))
        self.assertTrue(j["pool"] and j["review"])
        self.assertEqual(j["location"], "Worldwide")
        self.assertFalse(matches("Godot Developer", j, PJ=3500))

    def test_no_external_links_or_entities(self):
        for text in [
            b"<!DOCTYPE test><rss/>",
            b"<rss><channel><item><title>Example is hiring Dev</title><link>https://other.example/jobs</link></item></channel></rss>",
        ]:
            with (
                patch("jobpilot.gamefeeds.urlopen", return_value=BytesIO(text)),
                self.assertRaises(ValueError),
            ):
                list(read_feed("remote", "Remote Game Jobs"))
