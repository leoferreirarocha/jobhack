"""The first use, from an empty app to a running pilot. The portals are fixtures and
nothing is sent without the authorization of each application."""

import os
import re
import sys
import tempfile
import time
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app  # noqa: E402
from jobpilot.apply import attempt, center, engine, queue  # noqa: E402
from jobpilot.matching import analyze  # noqa: E402
from jobpilot.service import Service  # noqa: E402
from jobpilot.sources import listing  # noqa: E402
from tests.apply_site import LINKS, Site  # noqa: E402
from tests.check_center import launch  # noqa: E402
from tests.test_apply_answers import RESUME  # noqa: E402

queue.FLOOR, attempt.CONFIRM = (0, 0, 0), 4


def main():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td, sync_playwright() as p:
        shots = Path(os.environ.get("JOBHACK_SHOTS", td))
        shots.mkdir(parents=True, exist_ok=True)
        service, site = Service(Path(td) / "data"), Site()
        with service.connection() as db:
            service.put(db, "language", "pt")
            db.execute("DELETE FROM boards")
            text = "We make mobile games with Unity and C#. At least 2 years of experience with Unity."
            service.save_jobs(db, [analyze(listing("lever:example", f"Acme Games {i}", "Unity Developer", "Brazil", text, LINKS[name], "Remoto")) for i, name in enumerate(("greenhouse", "lever"))])
        runner = engine.Runner(service, hook=site, visible=False, sleep=lambda s: None)
        runner.browser.args = ["--host-resolver-rules=MAP * ~NOTFOUND", "--no-proxy-server"]
        center.RUNNERS[str(service.folder)] = runner
        server = ThreadingHTTPServer(("127.0.0.1", 0), app.Page)
        server.service, server.last, server.bundle_current = service, time.monotonic(), lambda: True
        server.replace = lambda start: None
        Thread(target=server.serve_forever, daemon=True).start()
        b = launch(p)
        page = b.new_page(viewport=dict(width=1280, height=900))
        page.set_default_timeout(9000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: errors.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        page.on("dialog", lambda d: d.accept())

        def shot(name):
            page.wait_for_timeout(400)
            page.screenshot(path=str(shots / f"guide-{name}.png"), full_page=True)
            for width in (390, 1280):
                page.set_viewport_size(dict(width=width, height=900))
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), (name, width)

        try:
            page.goto(f"http://localhost:{server.server_port}/#{app.TOKEN}")
            page.wait_for_selector("#guideResume")
            shot("resume")
            assert page.locator(".guideSteps button:disabled").count() == 3
            file = Path(td) / "resume.txt"
            file.write_text(RESUME, "utf8")
            page.set_input_files("#guideFile", str(file))
            page.wait_for_function("() => document.querySelector('#guideText').value.length > 50")
            page.click("#guideResume .primary")

            page.wait_for_selector("#guideProfile")
            assert "@" in page.input_value("[name='f:email']")
            # A legal answer is never filled in for the person.
            assert page.input_value("[name='f:workAuthorization']") == ""
            page.fill("[name='f:workAuthorization']", "Brazil")
            # Which disability and what it needs are asked only after a "yes".
            assert page.is_hidden("[name='f:disabilityType']")
            page.select_option("[name='f:disability']", "yes")
            page.select_option("[name='f:disabilityType']", "hearing")
            page.select_option("[name='f:accommodationNeeded']", "no")
            shot("profile")
            page.click("#guideProfile .primary")

            page.wait_for_selector("#guideRoot #rulesForm")
            shot("rules")
            page.click("#rulesForm .primary")

            page.wait_for_selector("#guidePilot")
            page.wait_for_selector("#guideCount:has-text('2 vagas')")
            page.fill("#guidePilot [name=roles]", "Astronaut")
            page.press("#guidePilot [name=roles]", "Tab")
            page.wait_for_selector("#guideCount:has-text('Nenhuma vaga')")
            page.fill("#guidePilot [name=roles]", "Unity")
            page.press("#guidePilot [name=roles]", "Tab")
            page.wait_for_selector("#guideCount:has-text('2 vagas')")
            shot("pilot")
            page.click("#guidePilot .primary")
            page.wait_for_selector("#toast.show")
            assert page.locator("#guidePilot").count()
            page.check("#guidePilot [name=confirm]")
            page.check("#guidePilot [name=review][value=pilot]")
            page.click("#guidePilot .primary")

            page.wait_for_selector("#acNumber strong")
            page.wait_for_selector("#acControls [data-action=ac-pending]", timeout=40000)
            page.wait_for_selector("#acControls [data-action=ac-approveall]")
            shot("center")
            page.click("#acControls [data-action=ac-accounts]")
            page.fill("#acAccount [name=site]", "https://login.gupy.io/candidates")
            page.fill("#acAccount [name=user]", "ana@example.org")
            page.fill("#acAccount [name=password]", "not a real one")
            shot("account")
            page.click("#acAccount .primary")
            page.wait_for_selector("#acAccounts .record:has-text('gupy.io')")
            assert "not a real one" not in page.content()
            page.click("dialog [data-action=close]")
            assert not [x for x in site.posts if re.search("submit|apply|jobs", x[0])], site.posts
            page.reload()
            page.wait_for_selector("#search")
            assert not errors, errors
            print("Resume, profile, rules and pilot in one sequence. Nothing was sent.")
        finally:
            b.close()
            server.shutdown()
            center.stop(service)


if __name__ == "__main__":
    main()
