"""Authenticated, portable character saves. No SQL or executable objects in a save."""

import base64
import hashlib
import json
import os
from pathlib import Path
import re
import zlib
from datetime import datetime, timezone
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

from . import archive

MAGIC = b"JOBHACK\x01"
LIMIT = 128 * 1024 * 1024
EXPANDED = 256 * 1024 * 1024
TABLES = (
    "class_xp",
    "milestones",
    "attempts",
    "recovered",
    "practice_week",
    "learning_notes",
    "versions",
    "totals",
)
MERGE = ("applied_once", "sent", "introductions")
KEYS = {
    "resume",
    "languageBases",
    "language",
    "settings",
    "roster",
    "activeClass",
    "profile",
    "equipped",
    "searches",
    "workbench",
    "optimization",
    "season",
    "expertise",
    "ledgerOwner",
    "displayName",
    "practiceReviews",
    "applyProfile",
}


def allowed(key):
    return key in KEYS or re.fullmatch(r"(kit|desk|examples):[a-z_0-9]{0,40}", key)


def derive(password, salt):
    if not isinstance(password, str) or not 12 <= len(password) <= 256:
        raise ValueError("Use a passphrase of 12–256 characters.")
    return Argon2id(
        salt=salt, length=32, iterations=3, lanes=4, memory_cost=65536
    ).derive(password.encode("utf-8"))


WORKSPACE = {
    "jobs": 4,
    "discovery": 2,
    "track": 4,
    "outcomes": 8,
    "reports": 3,
    "report_index": 2,
    "feed_seen": 1,
    "vacancy_alerts": 6,
    "distinct_jobs": 1,
    "version_posting": 2,
}


def verify_workspace(work):
    from urllib.parse import urlsplit

    if not isinstance(work, dict) or set(work) != set(WORKSPACE):
        raise ValueError()
    for name, width in WORKSPACE.items():
        if not isinstance(work[name], list):
            raise ValueError()
        for row in work[name]:
            if (
                not isinstance(row, list)
                or len(row) != width
                or not all(isinstance(x, (int, str, type(None))) for x in row)
            ):
                raise ValueError()
            if name in ("jobs", "version_posting"):
                job = json.loads(row[2 if name == "jobs" else 1])
                if not isinstance(job, dict) or not all(
                    isinstance(job.get(k), str)
                    for k in ("id", "title", "company", "text")
                ):
                    raise ValueError()
                url = job.get("url")
                if url and (
                    urlsplit(url).scheme not in ("http", "https")
                    or not urlsplit(url).hostname
                ):
                    raise ValueError()
                if name == "jobs" and (row[0] != job["id"] or row[3] not in (0, 1, 2)):
                    raise ValueError()
            if name in ("reports", "report_index") and not isinstance(
                json.loads(row[-1]), dict
            ):
                raise ValueError()


def dump(db, workspace=False):
    if (
        db.execute("SELECT coalesce(sum(length(pdf)),0) FROM versions").fetchone()[0]
        > LIMIT
    ):
        raise ValueError("Resume archive exceeds the backup limit.")
    state = {
        "at": datetime.now(timezone.utc).isoformat(),
        "kv": {
            r[0]: json.loads(r[1])
            for r in db.execute("SELECT k,value FROM kv")
            if allowed(r[0])
        },
    }
    # Imported here: the engine depends on modules that read this one.
    from .apply import portable

    policy = db.execute("SELECT value FROM kv WHERE k='applyPolicy'").fetchone()
    state["kv"][portable.KEY] = portable.dump(policy and json.loads(policy[0]), db)
    for name in TABLES + MERGE:
        state[name] = [list(row) for row in db.execute("SELECT * FROM " + name)]
    if workspace:
        state["workspace"] = {
            name: [list(row) for row in db.execute("SELECT * FROM " + name)]
            for name in WORKSPACE
        }
        verify_workspace(state["workspace"])
    for row in state["versions"]:
        if not row[-1]:
            row[-1] = archive.redraw(db, row[0])
            row[-2] = hashlib.sha256(row[-1]).hexdigest()
        row[-1] = base64.b64encode(row[-1]).decode("ascii")
    return state


def encrypt(data, password):
    salt = os.urandom(16)
    nonce = os.urandom(12)
    header = MAGIC + salt + nonce
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    if len(raw) > EXPANDED:
        raise ValueError("Save too large.")
    result = header + AESGCM(derive(password, salt)).encrypt(
        nonce, zlib.compress(raw, 3), header
    )
    if len(result) > LIMIT:
        raise ValueError("Save too large.")
    return result


def validate(state):
    """Reject malformed keys, foreign links and incompatible careers before any write."""
    from . import toolkit, workkit

    kv = state["kv"]
    if not isinstance(kv, dict) or any(not allowed(k) for k in kv):
        raise ValueError()
    if not all(
        isinstance(state[name], list) and all(isinstance(x, list) for x in state[name])
        for name in TABLES + MERGE
    ):
        raise ValueError()
    datetime.fromisoformat(state["at"])
    if (
        not isinstance(kv.get("displayName", ""), str)
        or len(kv.get("displayName", "")) > 80
    ):
        raise ValueError()
    if not isinstance(kv.get("practiceReviews", {}), dict):
        raise ValueError()
    for r in kv.get("practiceReviews", {}).values():
        if (
            not isinstance(r, dict)
            or r.get("variant") not in (0, 1)
            or not isinstance(r.get("note"), str)
        ):
            raise ValueError()
        datetime.fromisoformat(r["due"])
    if "applyProfile" in kv:
        from .apply import portable

        portable.validate(kv["applyProfile"])
    if "expertise" in kv:
        from .knowledge import validate as validate_skills

        kv["expertise"] = validate_skills(kv["expertise"])
    if "optimization" in kv:
        from .optimizer import options

        if not isinstance(kv["optimization"], dict):
            raise ValueError()
        kv["optimization"] = options(kv["optimization"])
    roster = kv.get("roster", {})
    if (
        not isinstance(roster, dict)
        or len(roster) > 60
        or kv.get("activeClass", "") not in ("", *roster)
    ):
        raise ValueError()
    if not isinstance(kv.get("resume", ""), str) or kv.get("language", "en") not in (
        "pt",
        "en",
    ):
        raise ValueError()
    for name in ("settings", "profile", "searches"):
        if not isinstance(kv.get(name, {}), dict):
            raise ValueError()
    for key, p in roster.items():
        if (
            not re.fullmatch("[a-z][a-z0-9_]{0,32}", key)
            or key in ("prototype", "constructor")
            or not isinstance(p, dict)
            or not isinstance(p["name"], str)
            or not isinstance(p["look"], dict)
        ):
            raise ValueError()
        parts = p["modules"]
        if (
            not isinstance(parts, list)
            or len(parts) != (3 if key.startswith("custom_") else 0)
            or not all(re.fullmatch("[a-z]+:[012]", m) for m in parts)
        ):
            raise ValueError()
    if isinstance(kv.get("workbench"), list):
        # Backups from earlier versions can carry the retired freelance board.
        kv["workbench"] = [
            x
            for x in kv["workbench"]
            if not isinstance(x, dict) or x.get("kind") != "gig"
        ]
    for card in kv.get("workbench", []):
        if not isinstance(card, dict) or not re.fullmatch("[0-9a-f]{32}", card["id"]):
            raise ValueError()
        toolkit.clean(card, card["hero"])
    for key, entries in kv.items():
        if not key.startswith("kit:"):
            continue
        if not isinstance(entries, list) or len(entries) > 80:
            raise ValueError()
        for entry in entries:
            if (
                not isinstance(entry, dict)
                or not re.fullmatch("[0-9a-f]{32}", entry["id"])
                or entry["kind"] not in workkit.KINDS
                or not isinstance(entry["on"], bool)
            ):
                raise ValueError()
            workkit.check_item(entry["name"], entry["detail"])
        if sum(e["on"] for e in entries) > 8:
            raise ValueError()
    from .languages import TOKENS

    season = kv.get("season", {})
    if (
        not isinstance(season, dict)
        or not isinstance(season.get("trophies", []), list)
        or any(
            not isinstance(t, str)
            or len(t) > 30
            or t.split("/")[-1] not in {"search", "draft", "practice", "follow"}
            for t in season.get("trophies", [])
        )
        or (
            season.get("equipped")
            and season["equipped"] not in season.get("trophies", [])
        )
    ):
        raise ValueError("Invalid season.")
    bases = kv.get("languageBases", {})
    valid = {0, *(row[0] for row in state["versions"])}
    if not isinstance(bases, dict) or any(
        code not in TOKENS or type(n) != int or n not in valid
        for code, n in bases.items()
    ):
        raise ValueError("Invalid language bases.")
    if kv.get("equipped") and not any(
        row[0] == kv["equipped"] for row in state["versions"]
    ):
        raise ValueError()


def unlock(blob, password):
    n = len(MAGIC)
    if not blob.startswith(MAGIC) or not n + 44 <= len(blob) <= LIMIT:
        raise ValueError("Unrecognized JobHack backup.")
    key = derive(password, blob[n : n + 16])
    try:
        compressed = AESGCM(key).decrypt(
            blob[n + 16 : n + 28], blob[n + 28 :], blob[: n + 28]
        )
        dec = zlib.decompressobj()
        raw = dec.decompress(compressed, EXPANDED + 1)
        if not dec.eof or dec.unused_data or len(raw) > EXPANDED:
            raise ValueError()
        data = json.loads(raw)
        if "workspace" in data:
            verify_workspace(data["workspace"])
        if set(data) - {"workspace"} != set(TABLES + MERGE + ("kv", "at")):
            raise ValueError()
        validate(data)
        for row in data["versions"]:
            row[-1] = base64.b64decode(row[-1], validate=True)
            if (
                not row[-1].startswith(b"%PDF")
                or hashlib.sha256(row[-1]).hexdigest() != row[-2]
            ):
                raise ValueError()
        return data
    except (
        InvalidTag,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
        zlib.error,
        RecursionError,
    ):
        raise ValueError("Incorrect passphrase or damaged backup.") from None


def export(service, password, workspace=False):
    with service.exclusive(), service.connection() as db:
        db.execute("BEGIN")
        return encrypt(dump(db, workspace), password)


def import_file(service, blob, password, confirm=""):
    data = unlock(blob, password)
    digest = hashlib.sha256(blob).hexdigest()
    summary = dict(
        at=data["at"],
        workspace="workspace" in data,
        jobs=len(data.get("workspace", {}).get("jobs", [])),
        tracked=len(data.get("workspace", {}).get("track", [])),
        digest=digest,
        characters=len(data["kv"].get("roster", {})),
        versions=len(data["versions"]),
        xp=sum(x[2] for x in data["milestones"]),
    )
    if not confirm:
        return summary
    if digest != confirm:
        raise ValueError("Preview this file again.")
    with service.exclusive(), service.connection() as db:
        db.execute("BEGIN IMMEDIATE")
        # A restore never imports provider credentials, source subscriptions or sending rights.
        original = encrypt(dump(db, "workspace" in data), password)
        path = Path(service.folder) / ("before-restore-" + os.urandom(8).hex() + ".jhs")
        with path.open("xb") as stream:
            stream.write(original)
            stream.flush()
            os.fsync(stream.fileno())
        for row in db.execute("SELECT k FROM kv").fetchall():
            if allowed(row[0]):
                db.execute("DELETE FROM kv WHERE k=?", (row[0],))
        for name in TABLES:
            db.execute("DELETE FROM " + name)
        # No active character while importing milestones. Restore counters after PDF triggers.
        for name in TABLES + MERGE:
            size = len(db.execute("PRAGMA table_info(" + name + ")").fetchall())
            db.executemany(
                "INSERT OR IGNORE INTO "
                + name
                + " VALUES("
                + ",".join("?" * size)
                + ")",
                data[name],
            )
            if name in TABLES and db.execute("SELECT count(*) FROM " + name).fetchone()[
                0
            ] != len(data[name]):
                raise ValueError("Backup contains inconsistent rows.")
        db.execute("DELETE FROM version_posting")
        db.execute("DELETE FROM kv WHERE k='linkedOwner'")
        if "workspace" in data:
            for name, width in WORKSPACE.items():
                db.execute("DELETE FROM " + name)
                db.executemany(
                    "INSERT INTO " + name + " VALUES(" + ",".join("?" * width) + ")",
                    data["workspace"][name],
                )
        service.pages.clear()
        for key, value in data["kv"].items():
            if key == "applyProfile":
                from .apply import portable

                portable.restore(service, db, value)
                continue
            service.put(db, key, value)
        plan = service.get(db, "plan")
        if plan:
            service.put(
                db,
                "plan",
                plan | dict(send=False, smart=False, optimizer=False, approvedIds=[]),
            )
        service.put(db, "approvedKit", {})
        summary["safety"] = path.name
    return summary


def unpack(body):
    header, _, blob = body.partition(b"\n")
    if len(header) > 4096 or not blob:
        raise ValueError("Invalid backup request.")
    return json.loads(header), blob
