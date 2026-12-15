"""Local repository, search indexes and application cycles."""

import json
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from threading import Lock
from urllib.error import HTTPError

from . import delivery
from .documents import MAX_TEXT, draft, export_pdf
from .matching import analyze, channels, find, terms
from .sources import DEFAULT_BOARDS, listing, read_board

DEFAULT_FILTERS = dict(
    roles="",
    required="",
    omit="",
    place="Brasil",
    extra="",
    CLT="",
    PJ="",
    modes=[],
    levels=[],
    kinds=[],
    strict=False,
    paid=False,
)
DEFAULT_PLAN = dict(
    cadence="off",
    day="MON",
    interval=6,
    time="17:00",
    threshold=60,
    cap=5,
    domains="",
    sender="",
    host="smtp.gmail.com",
    name="",
    send=False,
    reorder=False,
)
TRACK = ["Salva", "Candidatura", "Entrevista", "Proposta", "Encerrada", "Oculta"]
LOCK = Lock()


def encode(data):
    return json.dumps(data, ensure_ascii=False)


def now():
    return datetime.now().isoformat(timespec="seconds")


class Service:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.path = self.folder / "jobpilot.sqlite3"
        with self.connection() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS boards(id TEXT PRIMARY KEY, name TEXT, updated TEXT DEFAULT '', error TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,source TEXT,body TEXT, active INTEGER);
            CREATE TABLE IF NOT EXISTS track(id TEXT PRIMARY KEY, status TEXT, note TEXT, follow TEXT);
            CREATE TABLE IF NOT EXISTS sent(id TEXT PRIMARY KEY, fingerprint TEXT UNIQUE, at TEXT, status TEXT);
            CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY, at TEXT, data TEXT);
            """)
            if not self.get(db, "ready"):
                db.executemany(
                    "INSERT OR IGNORE INTO boards(id,name) VALUES(?,?)",
                    DEFAULT_BOARDS.items(),
                )
                self.put(db, "ready", True)

    @contextmanager
    def connection(self):
        with closing(sqlite3.connect(self.path, timeout=10)) as db, db:
            db.row_factory = sqlite3.Row
            yield db

    def get(self, db, key, default=None):
        row = db.execute("SELECT value FROM kv WHERE k=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def put(self, db, key, value):
        db.execute("INSERT OR REPLACE INTO kv VALUES(?,?)", (key, encode(value)))

    def state(self):
        with self.connection() as db:
            boards = [
                dict(row)
                for row in db.execute("""SELECT boards.*,
                       (SELECT count(*) FROM jobs WHERE source=boards.id AND active=1) AS total
                       FROM boards ORDER BY name""")
            ]
            reports = [
                dict(id=row[0], at=row[1], **json.loads(row[2]))
                for row in db.execute("SELECT * FROM reports ORDER BY id DESC LIMIT 50")
            ]
            return dict(
                profile=self.get(db, "profile", DEFAULT_FILTERS),
                resume=self.get(db, "resume", ""),
                plan=self.get(db, "plan", DEFAULT_PLAN),
                hasSecret=bool(self.get(db, "secret")),
                boards=boards,
                reports=reports,
                folder=str(self.folder),
                subscribed=self.get(db, "subscription", {}),
            )

    def job(self, db, ident):
        row = db.execute("SELECT body,active FROM jobs WHERE id=?", (ident,)).fetchone()
        if not row:
            raise ValueError("Vaga indisponível. Atualize a lista.")
        job = json.loads(row[0])
        recipient = delivery.recipient(job)
        contacts = channels(job)
        if recipient and recipient not in contacts:
            contacts.insert(0, recipient)
        return job | dict(contacts=contacts, active=bool(row[1]), recipient=recipient)

    def save_jobs(self, db, jobs):
        db.executemany(
            "INSERT OR REPLACE INTO jobs VALUES(?,?,?,1)",
            [(j["id"], j["source"], encode(j)) for j in jobs],
        )

    def search(self, db, profile, tracked=False):
        where = (
            "t.id IS NOT NULL OR s.id IS NOT NULL"
            if tracked
            else "j.active=1 AND COALESCE(t.status,'')!='Oculta'"
        )
        rows = db.execute(
            """SELECT j.body,j.active,t.status,t.note,t.follow,b.error,s.status AS delivery
                           FROM jobs j LEFT JOIN boards b ON j.source=b.id
                           LEFT JOIN track t ON j.id=t.id LEFT JOIN sent s ON s.id=j.id WHERE """
            + where
        )
        jobs = [
            json.loads(r[0])
            | dict(
                status=r[2] or "",
                note=r[3] or "",
                follow=r[4] or "",
                stale=bool(r[5]) or not r[1],
                delivery=r[6] or "",
            )
            for r in rows
        ]
        return find(jobs, {} if tracked else profile, self.get(db, "resume", ""))

    def action(self, cmd, data):
        if cmd == "state":
            return self.state()
        if cmd in ("sync", "simulate", "run"):
            return self.cycle(cmd)
        if cmd in ("plan", "board", "remove", "reset", "resume"):
            with self.exclusive():
                return self.change(cmd, data)
        with self.connection() as db:
            if cmd == "search":
                return self.search(db, data["profile"], data.get("tracked"))
            if cmd == "filters":
                self.put(db, "profile", data["profile"])
            elif cmd == "job":
                return self.job(db, data["id"])
            elif cmd == "preview":
                job = self.job(db, data["id"])
                resume = self.get(db, "resume", "")
                if not resume:
                    raise ValueError("Salve o currículo base para gerar uma prévia.")
                plan = self.get(db, "plan", DEFAULT_PLAN)
                extra = self.get(db, "subscription", {}).get("extra", "")
                match = find([job], {"extra": extra}, resume)["items"][0]
                if plan.get("reorder"):
                    resume = draft(
                        resume, job["title"], match["common"], reorder_only=True
                    )
                return {
                    "text": resume,
                    "message": delivery.message_for(job, plan["name"]),
                }
            elif cmd == "draft":
                return {
                    "text": draft(
                        self.get(db, "resume", ""), data["target"], data["terms"][:25]
                    )
                }
            elif cmd == "track":
                self.job(db, data["id"])
                if data["status"] in TRACK:
                    db.execute(
                        "INSERT OR REPLACE INTO track VALUES(?,?,?,?)",
                        (
                            data["id"],
                            data["status"],
                            data.get("note", "")[:4000],
                            data.get("follow", "")[:10],
                        ),
                    )
                else:
                    db.execute("DELETE FROM track WHERE id=?", (data["id"],))
            elif cmd == "manual":
                if not data["text"].strip():
                    raise ValueError("Cole a descrição.")
                job = analyze(
                    listing(
                        "manual",
                        data["company"],
                        data["title"],
                        data["location"],
                        data["text"],
                        data["url"],
                        data["mode"],
                        now(),
                    )
                )
                self.save_jobs(db, [job])
                return job
            elif cmd == "delete":
                db.execute(
                    "UPDATE jobs SET active=0 WHERE id=? AND source='manual'",
                    (data["id"],),
                )
            else:
                raise ValueError("Ação desconhecida.")
        return {}

    @contextmanager
    def exclusive(self):
        import msvcrt

        if not LOCK.acquire(blocking=False):
            raise ValueError(
                "Já existe uma operação em andamento. Aguarde a conclusão."
            )
        try:
            with (self.folder / "cycle.lock").open("a+b") as fp:
                fp.seek(0)
                try:
                    msvcrt.locking(fp.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError:
                    raise ValueError(
                        "Outra instância está atualizando as vagas."
                    ) from None
                yield
        finally:
            LOCK.release()

    def change(self, cmd, data):
        with self.connection() as db:
            if cmd == "resume":
                if len(data["text"]) > MAX_TEXT:
                    raise ValueError("Limite de 60 mil caracteres.")
                self.put(db, "resume", data["text"].strip())
                plan = self.get(db, "plan", DEFAULT_PLAN.copy())
                plan["send"] = False
                self.put(db, "plan", plan)
            if cmd == "board":
                slug = data["slug"].strip()
                provider = data["provider"]
                if provider not in ("lever", "greenhouse") or not re.fullmatch(
                    r"[\w-]{1,70}", slug, re.ASCII
                ):
                    raise ValueError(
                        "Use apenas o identificador da empresa, sem a URL."
                    )
                if db.execute("SELECT count(*) FROM boards").fetchone()[0] >= 30:
                    raise ValueError("Limite de 30 fontes por perfil.")
                db.execute(
                    "INSERT OR IGNORE INTO boards(id,name) VALUES(?,?)",
                    (provider + ":" + slug, data["name"].strip()[:100] or slug),
                )
            if cmd == "remove":
                db.execute("DELETE FROM boards WHERE id=?", (data["id"],))
                db.execute(
                    "UPDATE jobs SET active=0 WHERE source=? AND source!='manual'",
                    (data["id"],),
                )
            if cmd == "plan":
                plan = {k: data.get(k, v) for k, v in DEFAULT_PLAN.items()}
                profile = self.get(db, "profile", DEFAULT_FILTERS)
                if (
                    not 1 <= int(plan["interval"]) <= 23
                    or not 1 <= int(plan["cap"]) <= 50
                    or not 1 <= int(plan["threshold"]) <= 100
                ):
                    raise ValueError("Confira frequência, limite e cobertura.")
                if data.get("password"):
                    self.put(db, "secret", delivery.protect(data["password"]))
                old = self.get(db, "plan", DEFAULT_PLAN)
                if (old["host"], old["sender"]) != (
                    plan["host"],
                    plan["sender"],
                ) and not data.get("password"):
                    self.put(db, "secret", "")
                if plan["send"]:
                    if (
                        not self.get(db, "resume")
                        or not terms(profile["roles"])
                        or not terms(profile["place"])
                    ):
                        raise ValueError(
                            "Salve o currículo, os cargos e a região antes de ativar envios."
                        )
                    if not (
                        terms(plan["domains"])
                        and plan["name"].strip()
                        and delivery.EMAIL.fullmatch(plan["sender"])
                        and self.get(db, "secret")
                        and re.fullmatch(r"[a-zA-Z0-9.-]+\.[a-zA-Z]+", plan["host"])
                    ):
                        raise ValueError(
                            "Confira nome, e-mail, senha de aplicativo, servidor e domínios."
                        )
                    if not data.get("approved"):
                        raise ValueError("Confirme a autorização de envio.")
                if plan["cadence"] != "off" or old["cadence"] != "off":
                    delivery.schedule(plan)
                self.put(db, "plan", plan)
                self.put(db, "subscription", profile)
            if cmd == "reset":
                if self.get(db, "plan", DEFAULT_PLAN)["cadence"] != "off":
                    delivery.schedule({"cadence": "off"})
                db.execute("PRAGMA secure_delete=ON")
                for table in ("kv", "boards", "jobs", "track", "sent", "reports"):
                    db.execute("DELETE FROM " + table)
                db.executemany(
                    "INSERT INTO boards(id,name) VALUES(?,?)", DEFAULT_BOARDS.items()
                )
                self.put(db, "ready", True)
        return {}

    def refresh(self):
        with self.connection() as db:
            sources = list(db.execute("SELECT id,name FROM boards"))
        errors = []
        with ThreadPoolExecutor(max_workers=5) as pool:
            tasks = {
                pool.submit(read_board, source, name): (source, name)
                for source, name in sources
            }
            for future in as_completed(tasks):
                source, name = tasks[future]
                try:
                    rows = [analyze(j) for j in future.result()]
                except Exception as err:
                    reason = (
                        f"HTTP {err.code}"
                        if isinstance(err, HTTPError)
                        else "Sem conexão ou resposta incompatível"
                    )
                    errors.append(name + " · " + reason)
                    with self.connection() as db:
                        db.execute(
                            "UPDATE boards SET error=? WHERE id=?", (reason, source)
                        )
                    continue
                with self.connection() as db:
                    db.execute("UPDATE jobs SET active=0 WHERE source=?", (source,))
                    self.save_jobs(db, rows)
                    db.execute(
                        "UPDATE boards SET error='',updated=? WHERE id=?",
                        (now(), source),
                    )
        return errors

    def cycle(self, mode):
        with self.exclusive():
            with self.connection() as db:
                plan = self.get(db, "plan", DEFAULT_PLAN)
                if mode == "scheduled" and plan["cadence"] == "off":
                    return {}
                profile = self.get(db, "subscription") or self.get(
                    db, "profile", DEFAULT_FILTERS
                )
                if mode == "sync":
                    profile = self.get(db, "profile", DEFAULT_FILTERS)
                secret = self.get(db, "secret")
                resume = self.get(db, "resume", "")
            errors = self.refresh()
            with self.connection() as db:
                result = self.search(db, profile)
                scanned = db.execute(
                    "SELECT count(*) FROM jobs WHERE active=1"
                ).fetchone()[0]
                count = db.execute(
                    "SELECT count(*) FROM sent WHERE substr(at,1,10)=?", (now()[:10],)
                ).fetchone()[0]
            report = dict(mode=mode, scanned=scanned, errors=errors, rows=[], sent=0)
            enabled = mode in ("run", "scheduled") and plan["send"]
            pdf = None
            for item in result["items"]:
                with self.connection() as db:
                    job = self.job(db, item["id"]) | item
                    fingerprint = delivery.fingerprint(job)
                    previous = db.execute(
                        "SELECT status FROM sent WHERE id=? OR fingerprint=?",
                        (job["id"], fingerprint),
                    ).fetchone()
                reason = delivery.gate(job, plan)
                if previous:
                    reason = "Já registrado · " + previous[0]
                elif item["status"] not in ("", "Salva"):
                    reason = "Em acompanhamento"
                elif count >= int(plan["cap"]):
                    reason = "Limite diário"
                elif not reason and not enabled:
                    reason = "Apto por e-mail · sem envio"
                if not reason:
                    reserved = False

                    def reserve():
                        nonlocal reserved
                        with self.connection() as db:
                            db.execute(
                                "INSERT INTO sent VALUES(?,?,?,?)",
                                (job["id"], fingerprint, now(), "Verificar envio"),
                            )
                        reserved = True

                    try:
                        if plan.get("reorder"):
                            pdf = export_pdf(
                                draft(
                                    resume,
                                    job["title"],
                                    job["common"],
                                    reorder_only=True,
                                )
                            )
                        else:
                            pdf = pdf or export_pdf(resume)
                        delivery.deliver(job, plan, secret, pdf, reserve)
                        with self.connection() as db:
                            db.execute(
                                "UPDATE sent SET status='Aceito pelo servidor' WHERE id=?",
                                (job["id"],),
                            )
                            db.execute(
                                """INSERT INTO track VALUES(?,'Candidatura','','')
                                        ON CONFLICT(id) DO UPDATE SET status='Candidatura'""",
                                (job["id"],),
                            )
                        reason = "Aceito pelo servidor"
                        count += 1
                        report["sent"] += 1
                    except Exception:
                        reason = (
                            "Envio incerto · verifique sua caixa de saída"
                            if reserved
                            else "Falha antes do envio · revise o SMTP"
                        )
                        errors.append(reason)
                        enabled = False
                report["rows"].append(
                    dict(
                        id=job["id"],
                        company=job["company"],
                        title=job["title"],
                        reason=reason,
                        score=job["score"],
                        url=job["url"],
                        recipient=job["recipient"],
                    )
                )
            report["rows"].sort(
                key=lambda row: (
                    row["reason"] != "Aceito pelo servidor",
                    not row["recipient"],
                )
            )
            with self.connection() as db:
                db.execute(
                    "INSERT INTO reports(at,data) VALUES(?,?)", (now(), encode(report))
                )
                db.execute(
                    "DELETE FROM reports WHERE id NOT IN (SELECT id FROM reports ORDER BY id DESC LIMIT 50)"
                )
                db.execute("""DELETE FROM jobs WHERE active=0 AND id NOT IN (SELECT id FROM track)
                              AND id NOT IN (SELECT id FROM sent)""")
            return report
