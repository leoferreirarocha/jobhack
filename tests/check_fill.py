"""End-to-end test in a temporary Chromium profile with one synthetic job form."""

from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
import json

folder = Path(__file__).resolve().parents[1] / "extension"
assert "host_permissions" not in json.loads((folder / "manifest.json").read_text())
assert set(json.loads((folder / "manifest.json").read_text())["permissions"]) == {
    "activeTab",
    "scripting",
}
with TemporaryDirectory() as temp, sync_playwright() as p:
    fixture = folder
    ctx = p.chromium.launch_persistent_context(
        str(Path(temp) / "profile"),
        channel="chromium",
        headless=True,
        args=[
            f"--disable-extensions-except={fixture}",
            f"--load-extension={fixture}",
            "--enable-unsafe-extension-debugging",
        ],
    )
    try:
        page = ctx.pages[0]
        page.route(
            "https://application.example.org/**",
            lambda r: r.fulfill(
                content_type="text/html; charset=utf-8",
                body="""
        <form onsubmit="window.submitted=true;return false">
        <label>Nome completo *<input id="n"></label>
        <label>City<input id="filled" value="Already here"></label>
        <label>Email<input type="email" id="em"></label>
        <label>Telefone<input type="tel" id="phone"></label>
        <label>GitHub<input id="gh"></label>
        <label>Professional summary<textarea id="bio"></textarea></label>
        <span id="schoolName">Instituição de ensino</span>
        <input id="edu" aria-labelledby="schoolName">
        <input id="urls" name="urls[LinkedIn]">
        <input id="region" name="candidate_state">
        <label>Área de formação<input id="major"></label>
        <label hidden>Email<input></label>
        <label>Consent<input type="checkbox"></label>
        <label>Salary<input></label><label>Password<input type="hidden"></label>
        <label>Contact email<input readonly></label><input type="submit">
        </form>""",
            ),
        )
        page.goto("https://application.example.org/job")
        browser = ctx.browser.new_browser_cdp_session()
        eid = next(
            e["id"]
            for e in browser.send("Extensions.getExtensions")["extensions"]
            if e["name"] == "JobHack Fill"
        )
        print("Temporary extension installed", flush=True)
        tabs = browser.send("Target.getTargets", {"filter": [{"type": "tab"}]})[
            "targetInfos"
        ]
        target = next(t["targetId"] for t in tabs if t["url"] == page.url)
        browser.send("Extensions.triggerAction", dict(id=eid, targetId=target))
        page.wait_for_timeout(500)
        views = [v for v in ctx.pages if v.url.startswith("chrome-extension://")]
        if views:
            pop = views[-1]
        else:
            pop = ctx.new_page()
            pop.goto("chrome-extension://" + eid + "/popup.html")
            page.bring_to_front()
        pop.set_default_timeout(4000)
        for k, value in {
            "full": "Sample Example",
            "email": "test@example.org",
            "phone": "555-0000",
            "github": "https://example.org/demo",
            "pitch": "Fictional summary",
            "city": "New city",
            "region": "Example state",
            "school": "Example College",
            "field": "Design",
            "linkedin": "https://example.org/sample",
        }.items():
            pop.fill("#value-" + k, value)
        pop.click("#save")
        page.bring_to_front()
        pop.evaluate("document.querySelector('#scan').click()")
        pop.wait_for_timeout(250)
        print(pop.locator("#notice").inner_text())
        pop.wait_for_selector("#rows input")
        assert pop.locator("#rows input").count() == 9
        assert pop.locator("#rows input:checked").count() == 0
        assert page.input_value("#n") == ""
        for i in [0, 1, 2, 4, 5, 6, 7, 8]:
            pop.locator("#rows input").nth(i).check()
        page.evaluate("document.querySelector('#phone').value='Typed after review'")
        page.bring_to_front()
        pop.evaluate("document.querySelector('#fill').click()")
        pop.wait_for_selector("#notice:has-text('7 / 8')")
        assert page.input_value("#n") == "Sample Example"
        assert page.input_value("#em") == "test@example.org"
        assert page.input_value("#filled") == "Already here"
        assert page.input_value("#phone") == "Typed after review"
        assert page.input_value("#bio") == "Fictional summary"
        assert page.input_value("#gh") == ""
        assert page.input_value("#region") == "Example state"
        assert page.input_value("#edu") == "Example College"
        assert page.input_value("#major") == "Design"
        assert page.input_value("#urls") == "https://example.org/sample"
        assert not page.evaluate("!!window.submitted")
        assert not page.locator("input[type=checkbox]").is_checked()
        print("Extension fixture passed, no form submitted.")
    finally:
        ctx.close()
