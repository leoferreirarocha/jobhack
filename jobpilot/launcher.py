"""Optional per-user Windows deep link. The URI never reaches the command line."""

import sys
from pathlib import Path

KEY = r"Software\Classes\jobhack-preview"
COMMAND = r"\shell\open\command"
OWNER = "JobHack Preview 021"


def status():
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return "unsupported"
    import winreg as reg

    try:
        root = reg.OpenKey(reg.HKEY_CURRENT_USER, KEY)
    except FileNotFoundError:
        return "off"
    try:
        with root:
            if reg.QueryValueEx(root, "JobHackOwner")[0] != OWNER:
                return "occupied"
            return "on" if reg.QueryValue(root, COMMAND[1:]) == command() else "update"
    except FileNotFoundError:
        return "occupied"


def command():
    return f'"{Path(sys.executable).resolve()}" --open'


def configure(enable):
    current = status()
    if current in {"unsupported", "occupied"}:
        raise ValueError("JobHack shortcut unavailable.")
    import winreg as reg

    if enable:
        with reg.CreateKey(reg.HKEY_CURRENT_USER, KEY) as root:
            reg.SetValueEx(root, "", 0, reg.REG_SZ, "URL:JobHack")
            reg.SetValueEx(root, "URL Protocol", 0, reg.REG_SZ, "")
            reg.SetValueEx(root, "JobHackOwner", 0, reg.REG_SZ, OWNER)
            reg.SetValue(root, COMMAND[1:], reg.REG_SZ, command())
    elif current == "on":
        unlink()
    return status()


def unlink():
    import winreg as reg

    for suffix in (COMMAND, r"\shell\open", r"\shell", ""):
        reg.DeleteKey(reg.HKEY_CURRENT_USER, KEY + suffix)


RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "JobHackPreview021"


def startup_command():
    return f'"{Path(sys.executable).resolve()}" --background'


def startup_status():
    """Optional start after the Windows sign-in, for the current user only."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return "unsupported"
    import winreg as reg

    try:
        with reg.OpenKey(reg.HKEY_CURRENT_USER, RUN) as root:
            return "on" if reg.QueryValueEx(root, RUN_NAME)[0] == startup_command() else "update"
    except FileNotFoundError:
        return "off"


def startup(enable):
    current = startup_status()
    if current == "unsupported":
        raise ValueError("Available only in the installed Windows app.")
    import winreg as reg

    with reg.CreateKey(reg.HKEY_CURRENT_USER, RUN) as root:
        if enable:
            reg.SetValueEx(root, RUN_NAME, 0, reg.REG_SZ, startup_command())
        elif current != "off":
            reg.DeleteValue(root, RUN_NAME)
    return startup_status()


def relocate(service):
    """The app runs from a new folder: tasks and entries that were on follow it."""
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return
    from . import delivery

    here = str(Path(sys.executable).resolve())
    with service.connection() as db:
        if service.get(db, "exe", "") == here:
            return
        plan = service.get(db, "plan", {})
        summary = service.get(db, "daily", {})
    try:
        if status() == "update":
            configure(True)
        if startup_status() == "update":
            startup(True)
        if plan.get("cadence", "off") != "off":
            delivery.schedule(plan)
        if summary.get("on"):
            delivery.daily(summary["time"])
    except (OSError, ValueError, KeyError):
        return  # Tried again on the next start.
    with service.connection() as db:
        service.put(db, "exe", here)


def remove():
    """Uninstall: leave no task or entry behind. The data folder is not touched."""
    from . import daily, delivery

    for undo in (
        lambda: startup(False),
        lambda: status() in ("on", "update") and unlink(),
        lambda: delivery.schedule(dict(cadence="off")),
        lambda: delivery.daily(""),
        daily.forget,
    ):
        try:
            undo()
        except (OSError, ValueError):
            pass
