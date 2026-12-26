"""Updates from the public releases. Nothing about the candidate is sent, and an
installer runs only after a click, with the size and SHA-256 the release declares."""

import hashlib
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path
from threading import Lock, Thread
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .version import VERSION, parts

LATEST = "https://api.github.com/repos/leoferreirarocha/jobhack/releases/latest"
ASSET = "JobHack-Setup.exe"
HOSTS = {"api.github.com", "github.com", "objects.githubusercontent.com", "release-assets.githubusercontent.com"}
EVERY = 24 * 3600
LIMIT = 600_000_000
BUSY = Lock()
PROGRESS = {}  # folder -> state of the download in this session


class Strict(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        allowed(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def allowed(url):
    target = urlsplit(url)
    if target.scheme != "https" or target.hostname not in HOSTS or target.port not in (None, 443):
        raise ValueError("The update came from an unexpected address.")
    return url


def request(url, timeout=20):
    headers = {"User-Agent": "JobHack", "Accept": "application/vnd.github+json" if url == LATEST else "*/*"}
    return build_opener(Strict).open(Request(allowed(url), headers=headers), timeout=timeout)


def location():
    """Where this copy runs from: "installed", "portable" or "source"."""
    if not getattr(sys, "frozen", False):
        return "source"
    folder = Path(sys.executable).resolve().parent
    return "installed" if (folder / "unins000.exe").is_file() else "portable"


def extension():
    """The folder the browser loads. An update replaces its files in place."""
    base = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[1]
    folder = base / "extension"
    return str(folder) if (folder / "manifest.json").is_file() else ""


def release(data):
    """The parts of a release the app uses. ValueError when it cannot be verified."""
    if data.get("draft") or data.get("prerelease"):
        raise ValueError("No published version.")
    version = str(data.get("tag_name", "")).removeprefix("v")
    if not parts(version):
        raise ValueError("Unknown version number.")
    found = dict(version=version, page=str(data.get("html_url", "")), notes=str(data.get("body") or "")[:4000], at=str(data.get("published_at", ""))[:10])
    if not found["page"].startswith("https://github.com/leoferreirarocha/jobhack/"):
        found["page"] = ""
    asset = next((a for a in data.get("assets", []) if a.get("name") == ASSET), None)
    digest = str((asset or {}).get("digest") or "")
    if asset and re.fullmatch(r"sha256:[0-9a-f]{64}", digest) and 0 < int(asset.get("size", 0)) <= LIMIT:
        found.update(url=allowed(asset["browser_download_url"]), size=int(asset["size"]), digest=digest[7:])
    return found


def view(service, db):
    saved = service.get(db, "update", {})
    found = saved.get("found") or {}
    newer = (parts(found.get("version", "")) or (0,)) > parts(VERSION)
    return dict(
        version=VERSION,
        place=location(),
        extension=extension(),
        auto=saved.get("auto", True),
        checked=saved.get("checked", 0),
        error=saved.get("error", ""),
        found={k: found.get(k, "") for k in ("version", "page", "notes", "at", "size")} | dict(ready=bool(found.get("url"))) if newer else None,
        hidden=saved.get("hidden", "") == found.get("version") if newer else False,
        progress=PROGRESS.get(str(service.folder)),
    )


def save(service, **fields):
    with service.connection() as db:
        service.put(db, "update", service.get(db, "update", {}) | fields)


def check(service, force=False):
    with service.connection() as db:
        saved = service.get(db, "update", {})
    recent = time.time() - saved.get("checked", 0) < EVERY
    if force or (saved.get("auto", True) and not recent and location() != "source"):
        try:
            with request(LATEST) as answer:
                found = release(json.loads(answer.read(2_000_000)))
            save(service, checked=int(time.time()), found=found, error="")
        except (OSError, ValueError) as err:
            # Offline or rate limited: keep the last answer and try again tomorrow.
            save(service, checked=int(time.time()), error="offline" if isinstance(err, OSError) else str(err))


def clear(folder, keep=()):
    for old in folder.glob("JobHack-Setup*"):
        if old not in keep:
            old.unlink(missing_ok=True)


def verified(path, found):
    if not path.is_file() or path.stat().st_size != found["size"]:
        return False
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() == found["digest"]


def signer(path):
    """Publisher of a valid Windows signature, or "" for an unsigned file."""
    script = "$s=Get-AuthenticodeSignature -LiteralPath $env:JOBHACK_FILE; if($s.Status -eq 'Valid'){$s.SignerCertificate.Subject}elseif($s.Status -ne 'NotSigned'){'invalid'}"
    done = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        env=os.environ | dict(JOBHACK_FILE=str(path)), capture_output=True, text=True, timeout=60,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    if done.returncode:
        raise ValueError("Windows could not check the signature of the update.")
    return done.stdout.strip()


def publisher(path, current):
    """A signed copy accepts only updates signed by the same publisher."""
    theirs = signer(path)
    if theirs == "invalid" or (ours := signer(current)) and theirs != ours:
        raise ValueError("The update is not signed by the same publisher. It was not installed.")


def download(service, found):
    folder = service.folder / "updates"
    target = folder / f"JobHack-Setup-{found['version']}.exe"
    state = PROGRESS[str(service.folder)] = dict(state="downloading", done=0, size=found["size"], error="")
    try:
        folder.mkdir(parents=True, exist_ok=True)
        clear(folder, keep=(target,))
        if not verified(target, found):
            part = target.with_suffix(".part")
            with request(found["url"], timeout=60) as source, part.open("wb") as out:
                while chunk := source.read(1 << 20):
                    state["done"] += len(chunk)
                    if state["done"] > found["size"]:
                        raise ValueError("The download has the wrong size.")
                    out.write(chunk)
            if not verified(part, found):
                part.unlink(missing_ok=True)
                raise ValueError("The download does not match the published version. Try again.")
            os.replace(part, target)
        state.update(state="ready", done=found["size"])
        return target
    except (OSError, ValueError) as err:
        state.update(state="failed", error=str(err) if isinstance(err, ValueError) else "The download was interrupted. Try again.")
        return None


def backup(service):
    """A copy of the data from before the update, on this computer only."""
    target = service.folder / "updates" / "before-update.sqlite3"
    target.unlink(missing_ok=True)
    with closing(sqlite3.connect(service.path)) as a, closing(sqlite3.connect(target)) as b:
        a.backup(b)


def prepare(service, found, done):
    """Thread: download, verify and hand over to the installer. `done` ends the app."""
    try:
        target = download(service, found)
        if not target:
            return
        state = PROGRESS[str(service.folder)]
        try:
            if location() == "source":
                return
            publisher(target, sys.executable)
            state["state"] = "installing"
            backup(service)
            # The running queue stops at its checkpoint before the files are replaced.
            done(lambda: launch(target))
        except (OSError, ValueError, sqlite3.Error, subprocess.SubprocessError) as err:
            state.update(state="failed", error=str(err) if isinstance(err, ValueError) else "The update could not start. The current version keeps working.")
    finally:
        BUSY.release()


def launch(target):
    """Same folder, no questions, and JobHack opens again at the end."""
    subprocess.Popen(
        [str(target), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/RELAUNCH=1"],
        # The new copy must not take itself for a child of the bundle being replaced.
        env={k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEI"))},
        close_fds=True, creationflags=0x00000008 | 0x00000200,  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    )


def action(service, data, done):
    op = data.get("op")
    if op == "auto":
        save(service, auto=data.get("on") is True)
    elif op == "hide":
        save(service, hidden=str(data.get("version", ""))[:20])
    elif op == "check":
        check(service, data.get("force") is True)
    elif op == "install":
        with service.connection() as db:
            found = service.get(db, "update", {}).get("found") or {}
        if not found.get("url") or not (parts(found["version"]) or (0,)) > parts(VERSION):
            raise ValueError("No update to install.")
        if location() == "source":
            raise ValueError("Available only in the installed Windows app.")
        if BUSY.acquire(blocking=False):
            Thread(target=prepare, args=(service, found, done), daemon=True).start()
    elif op != "state":
        raise ValueError("Unknown action.")
    with service.connection() as db:
        return view(service, db)
