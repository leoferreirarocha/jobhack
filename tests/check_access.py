"""Browser accessibility-tree and responsive checks, using a disposable local fixture."""

import ast
import hashlib
from pathlib import Path
import os
import subprocess
import sys
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
fixture = ast.parse((root / "tests/check_companion.py").read_text(encoding="utf-8"))
setup = next(
    ast.literal_eval(stmt.value)
    for stmt in fixture.body
    if isinstance(stmt, ast.Assign) and stmt.targets[0].id == "setup"
)


def install_simulator(page):
    """Use a pinned, local, test-only bundle in the disposable page."""
    path = os.getenv("JOBHACK_VIRTUAL_READER")
    if not path:
        return False
    bundle = Path(path).read_bytes()
    expected = "461e696a21808af0d8c58846573305f278471dc72b0287d90545f08488dd8c7b"
    if hashlib.sha256(bundle).hexdigest() != expected:
        raise ValueError("Expected Guidepup Virtual Screen Reader 0.33.0 browser.js")
    page.route(
        "**/__guidepup__.mjs",
        lambda route: route.fulfill(body=bundle, content_type="text/javascript"),
    )
    page.evaluate(
        "async () => { window.reader = (await import('/__guidepup__.mjs')).virtual }"
    )
    return True


def readout(container, steps, *required):
    phrases = container.evaluate(
        """async (el, steps) => {
            await reader.start({container: el});
            try {
                for (let i = 0; i < steps; i++) await reader.next();
                return await reader.spokenPhraseLog();
            } finally {
                await reader.stop();
            }
        }""",
        steps,
    )
    for phrase in required:
        assert phrase in phrases, (phrase, phrases)
    print("Simulated reading", " / ".join(required))


with TemporaryDirectory() as temp, sync_playwright() as pw:
    app = subprocess.Popen(
        [os.getenv("JOBHACK_PYTHON", sys.executable), "-c", setup, "--test", temp],
        cwd=root,
        stdout=subprocess.PIPE,
        text=True,
    )
    browser = pw.chromium.launch(channel="chromium", headless=True)
    try:
        page = browser.new_page(
            viewport=dict(width=1366, height=768), reduced_motion="reduce"
        )
        page.set_default_timeout(8500)
        errors = []
        page.on("pageerror", lambda err: errors.append(str(err)))
        page.goto(app.stdout.readline().strip())
        page.wait_for_selector(".card[data-job]")
        for w, h in [(1366, 768), (960, 768), (640, 800), (390, 844), (320, 568)]:
            page.set_viewport_size(dict(width=w, height=h))
            page.wait_for_timeout(550)
            sizes = page.evaluate(
                """()=>[...document.querySelectorAll('.card[data-job]')].slice(0,2).map(el=>Math.round(el.getBoundingClientRect().bottom))"""
            )
            assert page.evaluate(
                "document.documentElement.scrollWidth<=innerWidth+1"
            ), w
            print(w, h, "card bottoms", sizes, flush=True)
            assert page.locator(".card button[data-action=detail]").first.evaluate(
                "el => el.getBoundingClientRect().height >= 28"
            ), w
            assert page.locator("#sync").evaluate(
                "el => parseFloat(getComputedStyle(el).fontSize) >= 13"
            ), w
            if w in [1366, 390, 320]:
                assert sizes[int(w == 1366)] <= h
        page.set_viewport_size(dict(width=1280, height=800))
        simulate = install_simulator(page)
        for language, label in [("pt", "Ajustar habilidades"), ("en", "Adjust skills")]:
            first = page.locator(".card").first
            for action in ("detail", "save"):
                name = first.locator(f"button[data-action={action}]").get_attribute(
                    "aria-label"
                )
                assert "Data Engineer" in name and "Example Data" in name, name
            second = page.locator(".card").nth(1)
            second_name = second.locator("button[data-action=detail]").get_attribute(
                "aria-label"
            )
            assert "Data Engineer" in second_name and "River Labs" in second_name, (
                second_name
            )
            if simulate:
                readout(first, 5, "button, Data Engineer · Example Data")
                readout(second, 5, "button, Data Engineer · River Labs")
            target = first.locator("button[data-action=detail]")
            target.focus()
            page.keyboard.press("Enter")
            page.wait_for_selector("#briefCV")
            tree = page.locator("dialog").aria_snapshot()
            assert label in tree and 'dialog "Data Engineer"' in tree, tree[:180]
            if simulate:
                readout(
                    page.locator("dialog"),
                    12,
                    "dialog, Data Engineer",
                    "heading, Example Data, level 3",
                    "button, Fechar" if language == "pt" else "button, Close",
                )
            page.keyboard.press("Tab")
            assert page.evaluate(
                "document.querySelector('dialog').contains(document.activeElement)"
            )
            # A stale desktop must explain recovery without losing the job context.
            page.route(
                "**/api/draft",
                lambda route: route.fulfill(
                    status=409, json={"error": "restart-required"}
                ),
                times=1,
            )
            page.locator("dialog .briefDock [data-action=adapt]").first.click()
            alert = page.locator("dialog [role=alert]")
            feedback = alert.inner_text()
            assert "JobHack.exe" in feedback and "Fill" in feedback, feedback
            assert (
                "Copie as edições" if language == "pt" else "Copy any unsaved"
            ) in feedback
            if simulate:
                readout(alert, 3, "alert", feedback)
            page.keyboard.press("Escape")
            page.wait_for_selector("dialog", state="hidden")
            page.wait_for_selector(".card :focus", timeout=2000)
            assert target.evaluate("el => el === document.activeElement")
            if simulate:
                readout(first, 5, "button, Data Engineer · Example Data")
            assert page.evaluate("labelOf('login-required')").startswith(
                "Fonte" if language == "pt" else "Restricted"
            )
            if language == "pt":
                page.click("#lang")
                page.wait_for_selector('html[lang^="en"] .card')
        assert not errors, errors
        print(
            "PT and EN accessibility tree, keyboard entry, focus containment, escape and return passed."
        )
    finally:
        browser.close()
        app.terminate()
        app.wait(timeout=10)
