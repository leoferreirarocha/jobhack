"""Mailbox, portal check and daily summary. No server, portal or notification is real."""

import imaplib
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from email.message import EmailMessage
from email.utils import format_datetime
from unittest.mock import patch

from jobpilot import daily, inbox, outcomes
from jobpilot.apply import center, health, queue
from jobpilot.matching import analyze
from jobpilot.service import Service
from jobpilot.sources import listing

APPLIED = (datetime.now() - timedelta(days=5)).isoformat(timespec="seconds")
KINDS = [
    ("Thank you for applying to Acme", "Hi Robin,\n\nWe received your application. If you are selected, we will schedule an interview with you.", "confirmation"),
    ("Your application", "Thanks for applying. We will contact you to schedule an interview if your profile matches.", "confirmation"),
    ("Recebemos sua candidatura", "Olá!\n\nSua candidatura foi recebida. Caso seu perfil seja selecionado, vamos agendar uma entrevista.", "confirmation"),
    ("Next steps", "Thank you for applying. We would like to invite you to an interview on May 12, please let me\nknow if it works.", "interview"),
    ("Próxima etapa", "Olá, Robin! Gostaríamos de convidar você para uma entrevista\ncom o time. Escolha um horário.", "interview"),
    ("Entrevista agendada", "Sua entrevista está confirmada para quinta-feira.", "interview"),
    ("Update", "Thank you for your interest. Unfortunately, we will not be moving forward with your application.", "rejection"),
    ("Update", "Thanks for the interview last week. We have decided to move forward with other candidates.", "rejection"),
    ("Retorno do processo", "Obrigado por se candidatar. Infelizmente não seguiremos com a sua candidatura neste momento.", "rejection"),
    ("Processo seletivo", "Neste momento, optamos por seguir com outros candidatos para a entrevista.", "rejection"),
    ("Job alert: Unity jobs", "Schedule an interview today", ""),
    ("Lunch", "See you at noon", ""),
]


def message(sender, subject, text, ident, *, html=False, days=1):
    m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Message-ID"] = sender, "robin@example.org", subject, f"<{ident}@test>"
    m["Date"] = format_datetime(datetime.now().astimezone() - timedelta(days=days))
    m.set_content(text, subtype="html") if html else m.set_content(text)
    return m.as_bytes()


class Box:
    """The part of an IMAP server that is used. It fails if anything is written."""

    mail, password, log = [], "app-password", []

    def __init__(self, host, port, **more):
        Box.log.append(("open", host, port))

    def login(self, user, password):
        if password != Box.password:
            raise imaplib.IMAP4.error("no")

    def select(self, name, readonly=False):
        assert readonly
        return "OK", [b"1"]

    def uid(self, command, *args):
        assert command in ("SEARCH", "FETCH")
        if command == "SEARCH":
            return "OK", [b" ".join(str(i + 1).encode() for i in range(len(Box.mail)))]
        assert "BODY.PEEK" in args[1]
        full = "BODY.PEEK[]" in args[1]
        out = []
        for uid in args[0].split(","):
            raw = Box.mail[int(uid) - 1]
            if full:
                Box.log.append(("read", int(uid)))
            out += [(b"1 (UID " + uid.encode() + b" BODY[] {9}", raw if full else raw.split(b"\n\n")[0] + b"\n\n"), b")"]
        return "OK", out

    def logout(self):
        pass


class Watch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.service = Service(folder.name)
        self.addCleanup(center.stop, self.service)
        Box.mail, Box.log = [], []
        mock = patch("jobpilot.inbox.imaplib.IMAP4_SSL", Box)
        mock.start()
        self.addCleanup(mock.stop)
        self.ids = {}
        with self.service.connection() as db:
            for company, title in (("Acme Games Ltda", "Unity Developer"), ("Orbit", "Game Designer"), ("Orbit", "QA Analyst")):
                job = analyze(listing("lever:x", company, title, "Brazil", "Unity and C#", f"https://jobs.lever.co/x/{len(self.ids)}", "Remoto"))
                self.service.save_jobs(db, [job])
                self.ids[title] = job["id"]
                outcomes.record(db, job, "Candidatura", APPLIED)
                db.execute("INSERT INTO track VALUES(?,'Candidatura','mine','')", (job["id"],))

    def on(self):
        return daily.action(self.service, dict(op="mail", on=True, user="robin@gmail.com", password="app-password"))

    def status(self, title):
        with self.service.connection() as db:
            return tuple(db.execute("SELECT t.status,o.interview_at,t.note FROM track t LEFT JOIN outcomes o ON o.job=t.id WHERE t.id=?", (self.ids[title],)).fetchone())

    def test_meaning_of_messages(self):
        for subject, body, kind in KINDS:
            with self.subTest(body=body[:50]):
                self.assertEqual(inbox.classify(subject, body), kind)

    def test_sure_answers_move_the_application_and_can_be_undone(self):
        Box.mail = [
            message("Ana <ana@friends.example>", "Lunch", "Friday?", 1),
            message("Acme Games <no-reply@hire.lever.co>", "Next steps", "<p>We would like to invite you to an interview.</p>", 2, html=True),
        ]
        found = self.on()
        self.assertEqual((found["count"], found["pending"], [r["kind"] for r in found["mail"]["recent"]]), (1, 0, ["interview"]))
        # Only the message about an application had its text read, and nothing was marked.
        self.assertEqual([r for r in Box.log if r[0] == "read"], [("read", 2)])
        self.assertEqual(Box.log[0], ("open", "imap.gmail.com", 993))
        status, interview, note = self.status("Unity Developer")
        self.assertEqual((status, bool(interview), note), ("Entrevista", True, "mine"))
        self.assertEqual(daily.action(self.service, dict(op="read"))["count"], 0)
        ident = found["mail"]["recent"][0]["id"]
        self.assertEqual(daily.action(self.service, dict(op="signal", id=ident, choice="undo"))["mail"]["recent"], [])
        self.assertEqual(self.status("Unity Developer"), ("Candidatura", None, "mine"))
        self.assertEqual(daily.action(self.service, dict(op="read"))["count"], 0)

    def test_doubtful_answers_wait_for_the_candidate(self):
        Box.mail = [
            message("Orbit <jobs@orbit.example>", "Update", "Unfortunately, we will not be moving forward with your application.", 1),
            message("Orbit <jobs@orbit.example>", "Game Designer", "Your interview is confirmed.", 2),
            message("Someone <x@mail.example>", "Interview with Acme Games", "Your interview is confirmed.", 3),
            message("Orbit <jobs@orbit.example>", "QA Analyst", "Your interview is confirmed.", 4, days=20),
        ]
        found = self.on()
        self.assertEqual((found["count"], found["pending"]), (3, 2))
        self.assertEqual(self.status("Game Designer")[0], "Entrevista")
        self.assertEqual((self.status("QA Analyst")[0], self.status("Unity Developer")[0]), ("Candidatura", "Candidatura"))
        with self.service.connection() as db:
            rows = center.pending(db)["items"]
        self.assertEqual([(r["kind"], r["said"], r["company"]) for r in rows], [("mail", "interview", "Acme Games Ltda"), ("mail", "rejection", "Orbit")])
        daily.action(self.service, dict(op="signal", id=rows[0]["id"], choice="confirm"))
        daily.action(self.service, dict(op="signal", id=rows[1]["id"], choice="dismiss"))
        self.assertEqual(self.status("Unity Developer")[0], "Entrevista")
        with self.assertRaises(ValueError):
            daily.action(self.service, dict(op="signal", id=rows[1]["id"], choice="confirm"))

    def test_a_confirmation_settles_an_uncertain_application_only_when_accepted(self):
        job = analyze(listing("lever:x", "Nimbus", "Producer", "Brazil", "Unity", "https://jobs.lever.co/x/9", "Remoto"))
        with self.service.connection() as db:
            self.service.save_jobs(db, [job])
            queue.create(db, "one", queue.options({}), [job | dict(recipient="", active=True, score=50)], lambda url: dict(platform="lever", org="x", id="9"))
            db.execute("UPDATE apply_task SET state='uncertain',submitted_at=?", (APPLIED,))
        Box.mail = [message("Nimbus <no-reply@hire.lever.co>", "Thank you for applying to Nimbus", "We received your application.", 1)]
        found = self.on()
        self.assertEqual((found["count"], found["mail"]["recent"][0]["status"]), (1, "suggested"))
        daily.action(self.service, dict(op="signal", id=found["mail"]["recent"][0]["id"], choice="confirm"))
        with self.service.connection() as db:
            self.assertEqual(db.execute("SELECT state FROM apply_task").fetchone()[0], "confirmed")
            self.assertEqual(db.execute("SELECT status FROM track WHERE id=?", (job["id"],)).fetchone()[0], "Candidatura")

    def test_account_is_tested_protected_and_forgotten(self):
        for data in (dict(user="robin@outlook.com", password="x"), dict(user="robin@studio.example", password="x"), dict(user="nobody", password="x"), dict(user="robin@gmail.com", password="wrong")):
            with self.subTest(data=data), self.assertRaises(ValueError):
                daily.action(self.service, dict(op="mail", on=True) | data)
        self.on()
        state = self.service.state()
        self.assertTrue(state["watch"]["mail"]["on"])
        self.assertNotIn("app-password", json.dumps(state, default=str))
        Box.password = "changed"
        self.addCleanup(setattr, Box, "password", "app-password")
        self.assertEqual(daily.action(self.service, dict(op="read"))["mail"]["error"], "password")
        daily.action(self.service, dict(op="mail", on=False))
        with self.service.connection() as db:
            self.assertEqual((self.service.get(db, inbox.KEY, {}), self.service.get(db, inbox.SECRET, "")), ({}, ""))

    def test_summary(self):
        with self.service.connection() as db:
            job = json.loads(db.execute("SELECT body FROM jobs WHERE id=?", (self.ids["QA Analyst"],)).fetchone()[0])
            job_at = datetime.now().isoformat(timespec="seconds")
            outcomes.record(db, job, "Entrevista", job_at)
            self.service.put(db, health.KEY, dict(portals=dict(lever=dict(state="changed"), ashby=dict(state="ok"))))
            found = daily.summary(self.service, db)
        self.assertEqual(found, dict(sent=0, pending=0, interviews=1, changed=["Lever"]))
        self.assertEqual(daily.words(found, "pt")[1], ["0 enviadas, 0 pendências, 1 nova entrevista", "O formulário mudou: Lever"])
        with self.assertRaises(ValueError):
            daily.action(self.service, dict(op="summary", on=True, time="18:30"))
        with patch("jobpilot.daily.toast", return_value=True) as shown:
            self.assertIsNone(daily.run(self.service))
            with self.service.connection() as db:
                self.service.put(db, daily.KEY, dict(on=True, time="18:30"))
                self.service.put(db, health.KEY, dict(done=9e12))
            self.assertTrue(daily.run(self.service)["shown"])
            self.assertEqual(shown.call_count, 1)
        with self.service.connection() as db:
            # The clock may have moved on since the interview was recorded.
            self.service.put(db, daily.KEY, dict(on=True, time="18:30", last=job_at))
            self.assertEqual(daily.summary(self.service, db)["interviews"], 1)


if __name__ == "__main__":
    unittest.main()
