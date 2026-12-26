"""JobHack Fill answering a fictitious form with the desktop engine. Nothing is submitted."""

import json
import os
import sys
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

import app  # noqa: E402
from jobpilot.apply import adapters, policy, profile, queue  # noqa: E402
from jobpilot.matching import analyze  # noqa: E402
from jobpilot.service import Service  # noqa: E402
from jobpilot.sources import listing  # noqa: E402
from tests.test_apply_answers import RESUME  # noqa: E402

manifest = json.loads((ROOT / "extension/manifest.json").read_text())
assert "host_permissions" not in manifest and manifest["optional_host_permissions"] == ["https://*/*"]
URL = "https://boards.greenhouse.io/acme/jobs/4001234"
FORM = """<html lang="en"><title>Unity Developer</title><h1>Unity Developer</h1><form onsubmit="window.sent=true;return false">
<label>First Name *<input id="first" required></label>
<label>Email *<input id="email" type="email" required value="typed@example.org"></label>
<label>How many years of experience do you have with Unity? *<input id="years" type="number" required></label>
<label>Experience with C#<select id="range"><option value="">Select</option><option value="a">0-1 years</option><option value="b">2-4 years</option><option value="c">5+ years</option></select></label>
<fieldset><legend>Do you have experience with Unity? *</legend><label><input type="radio" name="u" value="1">Yes</label><label><input type="radio" name="u" value="0">No</label></fieldset>
<label>What is your gender?<select id="gender"><option value="">Select</option><option>Woman</option><option>Man</option></select></label>
<label>What is your favorite engine shortcut? *<input id="odd" required></label>
<div><p>Attach your resume or CV *</p><button type="button">Choose</button><input type="file" id="cv" accept=".pdf,.docx" hidden></div><button>Submit</button></form></html>"""

with TemporaryDirectory(ignore_cleanup_errors=True) as temp, sync_playwright() as p:
    service = Service(Path(temp) / "data")
    with service.connection() as db:
        service.put(db, "resume", RESUME)
        db.execute("DELETE FROM boards")
        profile.merge(db, profile.extract(RESUME))
        policy.save(service, db, dict(mode="balanced", authorize=True))
        job = analyze(listing("greenhouse:acme", "Acme", "Unity Developer", "Brazil", "Unity and C#", URL, "Remoto"))
        service.save_jobs(db, [job])
        camp = queue.create(db, "Test", queue.options({}), [job], adapters.identify)
        queue.move(db, 1, "review", "profile-missing")
    server = ThreadingHTTPServer(("127.0.0.1", 0), app.Page)
    server.service, server.last, server.bundle_current = service, time.monotonic(), lambda: True
    Thread(target=server.serve_forever, daemon=True).start()
    ctx = p.chromium.launch_persistent_context(
        str(Path(temp) / "browser"), channel="chromium", headless=True,
        args=[f"--disable-extensions-except={ROOT / 'extension'}", f"--load-extension={ROOT / 'extension'}", "--enable-unsafe-extension-debugging",
              "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost", "--no-proxy-server"],
    )
    try:
        page = ctx.pages[0]
        ctx.route("https://**/*", lambda r: r.fulfill(content_type="text/html", body=FORM))
        page.goto(URL)
        browser = ctx.browser.new_browser_cdp_session()
        eid = next(e["id"] for e in browser.send("Extensions.getExtensions")["extensions"] if e["name"] == "JobHack Fill")
        desk = ctx.new_page()
        desk.goto(f"http://localhost:{server.server_port}/#{app.TOKEN}")
        desk.wait_for_selector("html[data-jobhack-desk]", timeout=12000)

        def grant(tab):
            tab.bring_to_front()
            tabs = browser.send("Target.getTargets", {"filter": [{"type": "tab"}]})["targetInfos"]
            browser.send("Extensions.triggerAction", dict(id=eid, targetId=next(t["targetId"] for t in tabs if t["url"] == tab.url)))
            tab.wait_for_timeout(350)
            tab.bring_to_front()

        errors = []
        panel = ctx.new_page()
        panel.on("pageerror", lambda e: errors.append(str(e)))
        panel.set_default_timeout(6000)
        panel.goto(f"chrome-extension://{eid}/popup.html")

        def press(name):
            panel.evaluate("id=>document.getElementById(id).click()", name)

        grant(desk)
        press("pair")
        panel.wait_for_selector("#shortcuts", state="visible")
        grant(page)
        press("engine")
        panel.wait_for_selector(".engineRow")
        rows = panel.locator(".engineRow").all_inner_texts()
        print(rows)
        assert len(rows) == 7 and any("Attach my resume" in r for r in rows) and not any("typed@example.org" in r for r in rows)
        assert page.input_value("#first") == "", "nothing is written before the click"
        gender = next(r for r in rows if "gender" in r)
        assert "Woman" not in gender and "Man" not in gender
        if os.environ.get("JOBHACK_SHOTS"):
            panel.set_viewport_size(dict(width=400, height=900))
            panel.screenshot(path=Path(os.environ["JOBHACK_SHOTS"]) / "fill.png", full_page=True)
        press("engineFill")
        panel.wait_for_selector("#notice:has-text('Filled')")
        print(panel.inner_text("#notice"))
        assert "Resume: " in panel.inner_text("#notice") and "Filled 5 / 5" in panel.inner_text("#notice")
        name, head = page.evaluate("""async () => { const f = document.querySelector('#cv').files[0]; return [f.name, (await f.text()).slice(0, 4)] }""")
        print(name)
        assert name.endswith(".pdf") and head == "%PDF"
        assert page.input_value("#first") == "Ana"
        assert float(page.input_value("#years")) >= 1
        assert page.input_value("#range") in ("b", "c")
        assert page.is_checked("[name=u][value='1']")
        assert page.input_value("#email") == "typed@example.org"
        assert page.input_value("#odd") == "" and page.input_value("#gender") == ""
        assert not page.evaluate("!!window.sent")

        # Queue state of the open address, and the person's own submission.
        page.bring_to_front()
        panel.evaluate("enginePage()")
        panel.wait_for_selector("#enginePage:has-text('In the queue')")
        assert "Greenhouse" in panel.inner_text("#enginePage")
        press("engineSent")
        panel.wait_for_selector("#notice:has-text('Recorded')")
        with service.connection() as db:
            task = queue.load(db, 1)
        assert (task["state"], task["evidence"]["kind"]) == ("confirmed", "user"), task
        assert not panel.evaluate("chrome.permissions.contains({origins:['https://boards.greenhouse.io/*']})")
        assert not errors, errors
        print("OK")
    finally:
        ctx.close()
        server.shutdown()
