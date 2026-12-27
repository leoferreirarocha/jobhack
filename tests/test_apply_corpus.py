"""The questions that portals ask most, answered with a complete fictitious profile. In
the autonomous mode every one has a right answer, or is one only the person can give."""

import re
import unittest

from jobpilot.apply import profile
from jobpilot.apply.answers import Answer, Pending, Responder, Skip
from tests import form_questions as corpus
from tests.test_apply_answers import TODAY, database, job, rules


def ask(mode, facts=corpus.FACTS, forms=None, place="São Paulo, Brazil"):
    db = database()
    profile.merge(db, profile.extract(corpus.RESUME))
    profile.save(db, {k: dict(value=v) for k, v in facts.items()})
    posting = job(
        "Product Senior Specialist",
        "We are a payments company. Work on product discovery, metrics, roadmap and SQL with squads. At least 3 years of experience in product management.",
        "Acme", place, mode="Remoto" if forms else "Híbrido",
    )
    for form in forms or corpus.forms():
        engine = Responder(db, profile.load(db), rules(mode), posting, resume=corpus.RESUME, today=TODAY, platform="greenhouse")
        fields = [dict(label=label, type=kind, options=options, name="", required=needed) for label, kind, options, needed, _ in form]
        for before, f in zip(fields, fields[1:]):
            f["after"] = before["label"]
        for (label, _, _, needed, wanted), question in zip(form, engine.read(fields)):
            yield label, wanted, question, engine.answer(question, needed)


class Corpus(unittest.TestCase):
    def test_autonomous_mode_answers_every_common_question(self):
        for label, wanted, question, found in ask("autonomous"):
            text = found.text if isinstance(found, Answer) else corpus.SKIP if isinstance(found, Skip) else corpus.ASK
            with self.subTest(label):
                self.assertTrue(text == wanted or isinstance(found, Answer) and wanted != corpus.ASK and re.search(wanted, text), text)

    def test_job_in_another_country(self):
        for place in ("Singapore", "Remote - Singapore"):
            for label, wanted, question, found in ask("autonomous", forms=[corpus.ABROAD], place=place):
                with self.subTest(label, place=place):
                    self.assertRegex(getattr(found, "text", repr(found)), wanted)
        # The same sentences for someone who already lives and may work there.
        local = corpus.FACTS | dict(country="Singapore", city="Singapore", workAuthorization="Singapore", sponsorship="")
        found = {label[:4]: answer.text for label, _, _, answer in ask("autonomous", local, [corpus.ABROAD], "Singapore")}
        self.assertRegex(found["Work"], "^I'm based in")
        self.assertRegex(found["What"], "permanent")
        self.assertEqual(found["Are "], "Yes")

    def test_two_languages_in_one_label(self):
        for label, wanted, question, found in ask("autonomous", forms=[corpus.BOTH], place="Campinas, SP"):
            with self.subTest(label):
                self.assertRegex(getattr(found, "text", repr(found)), wanted)

    def test_wordings_seen_in_real_forms(self):
        for label, wanted, question, found in ask("autonomous", forms=[corpus.SEEN], place="São Paulo, SP"):
            with self.subTest(label):
                if wanted == corpus.ASK:
                    self.assertIsInstance(found, Pending)
                else:
                    self.assertRegex(getattr(found, "text", repr(found)), wanted)

    def test_statements_missing_from_the_profile_are_asked(self):
        """The same forms for someone who filled no statement: none is made up."""
        bare = {k: v for k, v in corpus.FACTS.items() if profile.F[k]["category"] != "legal"}
        for label, wanted, question, found in ask("autonomous", bare, [corpus.SEEN], "São Paulo, SP"):
            if question.category == "E" and isinstance(found, Answer):
                with self.subTest(label):
                    self.assertIn(found.rule, ("decline", "statement-derived"))

    def test_place_of_a_remote_job(self):
        db = database()
        profile.save(db, dict(country=dict(value="Brazil")))
        for where, wanted in (
            ("Remote", "brazil"), ("Remoto - LATAM", "brazil"), ("Anywhere in the world", "brazil"), ("", "brazil"), ("Singapore", "singapore"), ("Remote - London", "united kingdom"),
            ("Remote (EMEA)", ""), ("Campinas, SP", "brazil"), ("Bengaluru", "india"), ("Atlantis", ""), ("Remote, USA", "united states"),
        ):
            with self.subTest(where):
                self.assertEqual(Responder(db, profile.load(db), rules("autonomous"), job("QA", "Work with us", "Acme", where, mode="Remoto"), today=TODAY).place(), wanted)

    def test_personal_statements_are_never_deduced(self):
        private = {k for k in corpus.FACTS if profile.F[k]["private"]}
        silent = {k: v for k, v in corpus.FACTS.items() if k not in private}
        for label, _, question, found in ask("autonomous", silent):
            if question.category == "E" and isinstance(found, Answer):
                with self.subTest(label):
                    # Only "I prefer not to say", which gives nothing away.
                    self.assertEqual(found.rule, "decline")

    def test_conservative_mode_estimates_nothing(self):
        for label, _, _, found in ask("conservative"):
            with self.subTest(label):
                self.assertNotIn(getattr(found, "rule", ""), ("estimated", "posting", "favorable", "salary-estimated"))


if __name__ == "__main__":
    unittest.main()
