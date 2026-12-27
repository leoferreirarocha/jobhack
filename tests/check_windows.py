"""Install, open, update and remove JobHack on a disposable Windows. It uses the real
folders of the account, so it runs only where JOBHACK_CLEAN_WINDOWS says it may."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

if os.name != "nt" or os.getenv("JOBHACK_CLEAN_WINDOWS") != "1":
    raise SystemExit("Only on a disposable Windows computer")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from jobpilot import daily, delivery, launcher, updates  # noqa: E402
from jobpilot.version import VERSION  # noqa: E402

LOCAL = Path(os.environ["LOCALAPPDATA"])
APP, DATA = LOCAL / "Programs" / "JobHack", LOCAL / "JobHackPreview021"
SETUP = ROOT / "dist" / "JobHack-Setup.exe"


def shell(command):
    return subprocess.run(["powershell.exe", "-NoProfile", "-Command", command], capture_output=True, text=True, timeout=60).stdout.strip()


def task(name):
    return subprocess.run(["schtasks.exe", "/Query", "/TN", name], capture_output=True).returncode == 0


def wait(what, check, seconds=60):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if found := check():
            print("ok", what, flush=True)
            return found
        time.sleep(0.5)
    raise SystemExit("Failed: " + what)


def ports():
    out = shell("Get-Process JobHack -ErrorAction SilentlyContinue | ForEach-Object { Get-NetTCPConnection -State Listen -OwningProcess $_.Id -ErrorAction SilentlyContinue } | ForEach-Object LocalPort")
    return [int(p) for p in out.split()]


def page():
    for port in ports():
        try:
            with urlopen(f"http://localhost:{port}/", timeout=5) as answer:
                return b"JobHack" in answer.read()
        except OSError:
            pass
    return False


def close():
    subprocess.run(["taskkill.exe", "/F", "/IM", "JobHack.exe"], capture_output=True)


# Tasks of the current user, created and removed by the real scheduler.
delivery.schedule(dict(cadence="weekly", day="MON", time="17:00", interval=6))
assert task(delivery.TASK)
delivery.schedule(dict(cadence="off"))
assert not task(delivery.TASK)
delivery.daily("08:40")
assert task(delivery.TASK + "-Daily")
print("ok scheduled tasks", flush=True)

# Start with Windows and the link of the extension, in the real registry.
sys.frozen = True
assert launcher.startup(True) == "on" and launcher.startup(False) == "off"
assert launcher.configure(True) == "on" and launcher.configure(False) == "off"
launcher.startup(True)
del sys.frozen
print("ok startup entry and link", flush=True)

# Windows accepts the notification under the name of the app.
assert daily.toast("JobHack", ["1 enviada, 0 pendências <&>", "ação"]), "The notification was refused"
print("ok notification", flush=True)

# Signing requires the same product name and version in every file.
for path in (SETUP, SETUP.with_name("JobHack.exe")):
    script = "$v=(Get-Item -LiteralPath $env:JOBHACK_FILE).VersionInfo; $v.ProductName.Trim()+'|'+$v.ProductVersion.Trim()"
    details = delivery.powershell("-Command", script, JOBHACK_FILE=str(path)).stdout.strip()
    assert details == f"JobHack|{VERSION}", (path.name, details)
print("ok file details", flush=True)

subprocess.run([str(SETUP), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"], check=True, timeout=180)
exe = APP / "JobHack.exe"
assert exe.is_file() and (APP / "unins000.exe").is_file()
assert (APP / "LICENSE.txt").is_file() and (APP / "PRIVACY.md").is_file()
assert json.loads((APP / "extension" / "manifest.json").read_text())["name"] == "JobHack Fill"
print("ok silent installation", flush=True)

subprocess.Popen([str(exe), "--background"])
wait("the installed app answers", page, 120)
assert (DATA / "jobpilot.sqlite3").is_file()
# The daily run ends by itself while the app is open.
assert subprocess.run([str(exe), "--daily"], timeout=90).returncode == 0
print("ok daily run", flush=True)

print("signature:", updates.signer(exe) or "none", "/", updates.signer(SETUP) or "none", flush=True)
updates.publisher(SETUP, exe)

# The update of the app: the installer waits for the running copy and opens the new one.
(APP / "extension" / "manifest.json").unlink()
before = exe.stat().st_ctime_ns, exe.stat().st_mtime_ns
updates.launch(SETUP)
time.sleep(8)
assert not (APP / "extension" / "manifest.json").exists(), "It replaced files of a running app"
print("ok the installer waits for the app to close", flush=True)
close()
wait("files replaced", lambda: (APP / "extension" / "manifest.json").is_file(), 90)
wait("the updated app opened by itself", page, 120)
close()
time.sleep(2)

subprocess.run([str(APP / "unins000.exe"), "/VERYSILENT", "/SUPPRESSMSGBOXES"], check=True, timeout=180)
wait("uninstalled", lambda: not exe.exists(), 60)
assert not task(delivery.TASK + "-Daily"), "The daily task was left behind"
sys.frozen = True
assert launcher.startup_status() == "off", "The startup entry was left behind"
assert (DATA / "jobpilot.sqlite3").is_file(), "The candidate's data must stay"
print("Installed, opened, updated and removed. The data stayed.")
