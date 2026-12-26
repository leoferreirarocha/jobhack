"""One Windows notification a day: applications sent, decisions waiting and interviews.
The same run reads the mailbox and looks at the portals, when those are on."""

import base64
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta
from xml.sax.saxutils import escape, quoteattr

from . import delivery, inbox, launcher
from .apply import adapters, center, health, store

KEY = "daily"
NAME = "JobHack"
ENTRY = r"Software\Classes\AppUserModelId" + "\\" + NAME
SCRIPT = """$ErrorActionPreference='Stop'
[void][Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]
[void][Windows.Data.Xml.Dom.XmlDocument,Windows.Data.Xml.Dom.XmlDocument,ContentType=WindowsRuntime]
$x=New-Object Windows.Data.Xml.Dom.XmlDocument
$x.LoadXml([Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($env:JOBHACK_TOAST)))
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($env:JOBHACK_ID).Show([Windows.UI.Notifications.ToastNotification]::new($x))"""


def supported():
    return sys.platform == "win32" and bool(getattr(sys, "frozen", False))


def configure(service, data):
    time = str(data.get("time") or "18:30")
    on = data.get("on") is True
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", time):
        raise ValueError("Choose the time.")
    if on and not supported():
        raise ValueError("Available only in the installed Windows app.")
    if supported():
        delivery.daily(time if on else "")
    with service.connection() as db:
        service.put(db, KEY, service.get(db, KEY, {}) | dict(on=on, time=time))


def view(service, db):
    conf = service.get(db, KEY, {})
    return dict(
        supported=supported(), on=bool(conf.get("on")), time=conf.get("time", "18:30"), last=conf.get("last", ""),
        mail=inbox.view(service, db), portals=health.view(service, db),
    )


def summary(service, db):
    conf = service.get(db, KEY, {})
    day = (datetime.now() - timedelta(days=1)).isoformat(timespec="seconds")
    since = max(conf["last"], (datetime.now() - timedelta(days=7)).isoformat(timespec="seconds")) if conf.get("last") else day
    sent = db.execute("SELECT count(DISTINCT job) FROM apply_task WHERE state IN ('confirmed','smtp') AND finished>=?", (since,)).fetchone()[0]
    sent += db.execute(
        "SELECT count(*) FROM sent WHERE status='Aceito pelo servidor' AND at>=? AND id NOT IN (SELECT job FROM apply_task WHERE state='smtp')", (since,)
    ).fetchone()[0]
    return dict(
        sent=sent, pending=center.pending_count(db),
        interviews=db.execute("SELECT count(*) FROM outcomes WHERE interview_at>=?", (since,)).fetchone()[0],
        changed=[adapters.get(k).name for k in health.changed(service, db)],
    )


def words(found, lang):
    """Title and lines of the notification."""
    pt = lang == "pt"
    count = lambda n, one, many: f"{n} {one if n == 1 else many}"
    lines = [
        ", ".join((
            count(found["sent"], "enviada", "enviadas") if pt else f"{found['sent']} sent",
            count(found["pending"], "pendência", "pendências") if pt else f"{found['pending']} pending",
            count(found["interviews"], "nova entrevista", "novas entrevistas") if pt else count(found["interviews"], "new interview", "new interviews"),
        ))
    ]
    if found["changed"]:
        lines.append(("O formulário mudou: " if pt else "The form changed: ") + ", ".join(found["changed"]))
    return ("Suas candidaturas hoje" if pt else "Your applications today"), lines


def toast(title, lines):
    """Shown by Windows under the name of the app. False when Windows refuses."""
    if sys.platform != "win32":
        return False
    import winreg as reg

    with reg.CreateKey(reg.HKEY_CURRENT_USER, ENTRY) as root:
        reg.SetValueEx(root, "DisplayName", 0, reg.REG_SZ, NAME)
    opens = f" activationType=\"protocol\" launch={quoteattr('jobhack-preview://open')}" if launcher.status() == "on" else ""
    body = "".join(f"<text>{escape(line[:200])}</text>" for line in (title, *lines[:2]))
    xml = f"<toast{opens}><visual><binding template=\"ToastGeneric\">{body}</binding></visual></toast>"
    try:
        return not subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", base64.b64encode(SCRIPT.encode("utf-16-le")).decode()],
            env=os.environ | dict(JOBHACK_TOAST=base64.b64encode(xml.encode()).decode(), JOBHACK_ID=NAME),
            capture_output=True, timeout=60, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).returncode
    except (OSError, subprocess.SubprocessError):
        return False


def forget():
    """Uninstall: remove the name registered for notifications."""
    import winreg as reg

    reg.DeleteKey(reg.HKEY_CURRENT_USER, ENTRY)


def show(service, mark=False):
    with service.connection() as db:
        title, lines = words(summary(service, db), service.get(db, "language", "en"))
    done = toast(title, lines)
    if mark:
        with service.connection() as db:
            service.put(db, KEY, service.get(db, KEY, {}) | dict(last=store.now()))
    return dict(shown=done, title=title, lines=lines)


def run(service):
    """Task Scheduler, once a day."""
    with service.connection() as db:
        if not service.get(db, KEY, {}).get("on"):
            return None
        weekly = health.due(service, db)
    inbox.read(service)
    if weekly:
        center.examine(service)
    return show(service, mark=True)


def action(service, data):
    op, extra = data.get("op"), {}
    if op == "summary":
        configure(service, data)
    elif op == "show":
        extra = dict(shown=show(service))
    elif op == "mail":
        inbox.configure(service, data)
        if data.get("on") is True:
            extra = dict(count=inbox.read(service))
    elif op == "read":
        extra = dict(count=inbox.read(service))
    elif op == "open":
        with service.connection() as db:
            late = inbox.due(service.get(db, inbox.KEY, {}))
        if late:
            extra = dict(count=inbox.read(service))
    elif op == "signal":
        with service.connection() as db:
            inbox.decide(service, db, data.get("id"), data.get("choice"))
    elif op != "state":
        raise ValueError("Unknown action.")
    with service.connection() as db:
        return view(service, db) | extra | dict(pending=center.pending_count(db))
