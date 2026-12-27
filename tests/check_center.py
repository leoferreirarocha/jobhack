"""Optional browser check of the Automation Center and the Application Profile Setup.
Fictitious candidate, fictitious portals served inside the test browser."""

import json
import os
import re
import sys
import tempfile
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
if not os.environ.get("JOBHACK_CHROMIUM") and Path("/opt/pw-browsers/chromium").exists():
    os.environ["JOBHACK_CHROMIUM"] = "/opt/pw-browsers/chromium"

from playwright.sync_api import sync_playwright  # noqa: E402

import app  # noqa: E402
from jobpilot.apply import attempt, center, engine, queue  # noqa: E402
from jobpilot.matching import analyze  # noqa: E402
from jobpilot.service import Service  # noqa: E402
from jobpilot.sources import listing  # noqa: E402
from tests.apply_site import LINKS, Site  # noqa: E402
from tests.test_apply_answers import RESUME  # noqa: E402

queue.FLOOR, attempt.CONFIRM = (0, 0, 0), 4
NAMES = ["greenhouse", "lever", "ashby", "workable", "generic", "steps"]


def launch(p):
    path = os.environ.get("JOBHACK_CHROMIUM")
    return p.chromium.launch(headless=True, **(dict(executable_path=path, args=["--no-sandbox"]) if path else dict(channel="msedge")))


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, sync_playwright() as p:
        shots = Path(os.environ.get("JOBHACK_SHOTS", td))
        shots.mkdir(parents=True, exist_ok=True)
        service, site = Service(Path(td) / "data"), Site()
        with service.connection() as db:
            service.put(db, "resume", RESUME)
            service.put(db, "language", "pt")
            service.put(db, "gameUpdate", {"at": "2026-01-01T00:00:00", "total": 1, "errors": []})
            db.execute("INSERT INTO reports(at,data) VALUES('2026-01-01',?)", (json.dumps(dict(rows=[], errors=[], mode="sync", scanned=0, sent=0)),))
            text = "We make mobile games with Unity and C#. At least 2 years of experience with Unity."
            service.save_jobs(db, [analyze(listing("lever:example", f"Acme Games {i}", "Unity Developer", "Brazil", text, LINKS[name], "Remoto")) for i, name in enumerate(NAMES)])
        runner = engine.Runner(service, hook=site, visible=False, sleep=lambda s: None)
        runner.browser.args = ["--host-resolver-rules=MAP * ~NOTFOUND", "--no-proxy-server"]
        center.RUNNERS[str(service.folder)] = runner
        server = ThreadingHTTPServer(("127.0.0.1", 0), app.Page)
        server.service, server.last, server.bundle_current = service, time.monotonic(), lambda: True
        server.replace = lambda start: None
        Thread(target=server.serve_forever, daemon=True).start()
        b = launch(p)
        page = b.new_page(viewport=dict(width=1360, height=900))
        page.set_default_timeout(9000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("dialog", lambda d: d.accept())
        page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 500 else None)
        try:
            page.goto(f"http://localhost:{server.server_port}/#{app.TOKEN}")
            page.wait_for_selector("#nav [data-id=setup]")

            def shot(name):
                page.wait_for_timeout(250)
                page.screenshot(path=shots / f"{name}.png", full_page=True)

            # Profile: imported from the resume, completed and saved in parts.
            page.click("#nav [data-id=setup]")
            page.wait_for_selector("#setupForm")
            assert page.input_value("[name='f:fullName']") == "Ana Souza Lima"
            shot("setup-personal")
            page.click(".setupNav [data-id=skills]")
            page.wait_for_selector("#list-skills .setupRow")
            page.click(".setupNav [data-id=legal]")
            page.fill("[name='f:workAuthorization']", "Brazil")
            page.select_option("[name='s:sponsorship']", "na")
            page.select_option("[name='f:consentPrivacy']", "yes")
            page.select_option("[name='f:consentTruth']", "yes")
            shot("setup-legal")
            page.click("#setupForm .primary")
            page.wait_for_selector("#toast.show")
            assert page.input_value("[name='s:sponsorship']") == "na"
            page.click(".setupNav [data-id=salary]")
            page.fill("[name='q:min']", "5000")
            page.fill("[name='q:ideal']", "6000")
            page.fill("[name='q:max']", "8000")
            page.click("[data-action=ap-salary]")
            page.select_option(".salaryRule [data-key=country]", "international")
            page.select_option(".salaryRule [data-key=currency]", "USD")
            page.fill(".salaryRule [data-key=ideal]", "3000")
            shot("setup-salary")
            page.click("#setupForm .primary")
            page.wait_for_selector("#toast:has-text('Salvo')")
            page.wait_for_timeout(300)
            assert page.input_value(".salaryRule [data-key=ideal]") == "3000"

            # A campaign cannot start before the answer rules are authorized.
            page.click("#nav [data-id=auto]")
            page.wait_for_selector("#campaign")
            page.check("#campaign [name=review][value=pilot]")
            page.fill("#campaign [name=pilotSize]", "5")
            page.press("#campaign [name=pilotSize]", "Tab")
            page.wait_for_selector("#acCount:has-text('5 de 6 vagas')")
            page.check("#campaign [name=review][value='']")
            page.check("#campaign [name=confirm]")
            shot("campaign-form")
            page.click("#campaign .primary")
            page.wait_for_selector("#toast.show")
            assert page.locator("#campaign").count()
            assert not site.posts

            page.click("#nav [data-id=setup]")
            page.click(".setupNav [data-id=rules]")
            page.check("[name=mode][value=balanced]")
            shot("setup-rules")
            page.click("#rulesForm .primary")
            page.wait_for_selector(".setupNav [data-id=rules] >> text=Autorizadas")
            page.click(".setupNav [data-id=test]")
            page.fill("#askForm [name=question]", "Quantos anos de experiência você possui com Unity?")
            page.select_option("#askForm [name=type]", "number")
            page.click("#askForm .primary")
            page.wait_for_selector("#askResult .acAnswers")
            shot("setup-test")

            # The queue runs against the fictitious portals and the page follows it.
            page.click("#nav [data-id=auto]")
            page.wait_for_selector("#campaign")
            page.check("#campaign [name=review][value='']")
            page.select_option("#campaign [name=speed]", "custom")
            page.select_option("#campaign [name=document]", "base")
            page.uncheck("#campaign [name=visible]", force=True) if page.locator("#campaign [name=visible]").is_visible() else page.evaluate("document.querySelector('#campaign [name=visible]').checked=false")
            for name in ("gapSite", "gapPlatform", "gapAny"):
                page.fill(f"#campaign [name={name}]", "0")
            page.check("#campaign [name=confirm]")
            page.click("#campaign .primary")
            page.wait_for_selector("#acNumber strong")
            assert "/ 6" in page.inner_text("#acNumber")
            page.wait_for_selector(".acCurrent", timeout=30000)
            shot("center-running")
            deadline = time.time() + 150
            while time.time() < deadline:
                text = page.inner_text("#acNumber strong")
                counters = page.evaluate("CENTER.data.campaign.counters")
                if counters["confirmed"] + counters["help"] + counters["failed"] + counters["uncertain"] == 6:
                    break
                page.wait_for_timeout(700)
            print(text, counters)
            shot("center-done")
            assert counters["confirmed"] >= 4, counters
            assert counters["uncertain"] == 0 and counters["failed"] == 0, counters

            page.click("#acCounters [data-id=confirmed]")
            page.wait_for_selector("#acRows .record")
            page.click("#acRows .record button")
            page.wait_for_selector(".receipt .acAnswers li")
            shot("receipt")
            assert "Unity" in page.inner_text(".receipt")
            page.keyboard.press("Escape")

            if counters["help"]:
                page.click("#acControls [data-action=ac-pending]")
                page.wait_for_selector("#acPending .acReview")
                shot("pending")
                page.keyboard.press("Escape")
            page.click("[data-action=ac-bank]")
            page.wait_for_selector("dialog[open] details")
            page.keyboard.press("Escape")
            page.click("[data-action=ac-export]")
            page.wait_for_selector(".acReport")
            shot("report")
            with page.expect_download() as got:
                page.click("dialog [data-action=ac-file]")
            body = Path(got.value.path()).read_text("utf8")
            assert re.search("Acme Games 0", body)
            page.keyboard.press("Escape")

            # Small screens and the English and light variants must not overflow.
            page.set_viewport_size(dict(width=390, height=844))
            shot("center-mobile")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "horizontal overflow"
            with service.connection() as db:
                service.put(db, "language", "en")
            page.set_viewport_size(dict(width=1360, height=900))
            page.reload()
            page.wait_for_selector("#nav [data-id=auto]")
            page.evaluate("state.settings.theme='light';updateWorld();refreshHud()")
            page.click("#nav [data-id=auto]")
            page.wait_for_selector("#acNumber strong")
            shot("center-light-en")
            assert not errors, errors
            print("OK")
        finally:
            b.close()
            runner.stop()
            server.shutdown()


if __name__ == "__main__":
    main()
