"""Optional Windows smoke test with a disposable profile and fictional listings."""

from pathlib import Path
import os
import subprocess
import sys
import tempfile
from playwright.sync_api import sync_playwright

os.chdir(Path(__file__).resolve().parents[1])
with tempfile.TemporaryDirectory() as td, sync_playwright() as p:
    work = Path(td)
    py = Path(os.environ.get("JOBHACK_PYTHON", sys.executable)).resolve()
    subprocess.run(
        [
            str(py),
            "-c",
            """from jobpilot.service import Service,DEFAULT_FILTERS
from jobpilot.sources import listing
from jobpilot.matching import analyze
import sys
s=Service(sys.argv[1])
s.action("resume",{"text":'''Alex Example
alex@example.org | London, UK | example.org/portfolio
Professional Summary
Game designer with experience tuning player progression, prototyping levels in Unity and analyzing playtest feedback.
Experience
Game Designer | Sample Studio | 2023 - 2026
- Developed SQL queries for player retention dashboards.
- Built Unity levels in C# and ran playtests with design and QA.
- Used game design documents to coordinate changes to progression and game economy.
- Tested controller behavior and reported defects to developers.
- Balanced new mechanics by reviewing player feedback across three test sessions.
Associate Designer | Sample Games | 2021 - 2023
- Prototyped encounter pacing in Unity to compare gameplay variations.
- Worked with artists to resolve visibility issues in two environments.
- Coordinated accessibility reviews with QA before release.
Projects
Puzzle Lab | 2025
- Used level design and playtesting to refine the tutorial in a mobile puzzle game.
Education
BA in Design | Example University | 2021
Languages
English and Portuguese
Skills
Unity, C#, Blender, SQL, Game design, Excel'''})
s.action("filters",{"profile":DEFAULT_FILTERS|dict(roles="Designer",place="")})
with s.connection() as db:
 db.execute("DELETE FROM boards")
 db.execute("INSERT INTO boards(id,name) VALUES('lever:example','Example')")
 db.execute("INSERT INTO reports(at,data) VALUES('2026-01-01',?)",('{"rows":[],"errors":[],"mode":"sync","scanned":3,"sent":0}',))
 s.save_jobs(db,[analyze(listing("lever:example",company,title,"London, UK",body,"https://example.org/"+str(i),"Remoto")) for i,(company,title,body) in enumerate([("Sample Games","Game Designer","Unity, C#, Playtesting, Game design, Game economy, Unreal Engine. Recruiting team: jobs@example.org"),("Example Games","Level Designer","Level design, Unity, Gameplay, Playtests"),("Arcade Studio","Systems Designer","Unity, Game economy, SQL, GDD, Game design")])])
""",
            td,
        ],
        check=True,
    )
    proc = subprocess.Popen(
        [str(py), "app.py", "--test", td], stdout=subprocess.PIPE, text=True
    )
    try:
        url = proc.stdout.readline().strip()
        b = p.chromium.launch(channel="msedge", headless=True)
        page = b.new_page(viewport={"width": 1400, "height": 915})
        errors = []
        page.on("pageerror", lambda ex: errors.append(str(ex)))
        page.set_default_timeout(4500)
        page.goto(url)

        def click(css):
            page.locator(css).first.click()

        def action(a):
            click('[data-action="' + a + '"]')

        def nav(v):
            if v in ("auto", "reports", "privacy", "sources"):
                action("extra")
            click('#nav [data-id="' + v + '"]')

        def snap(name):
            page.wait_for_timeout(220)
            page.screenshot(path=str(work / (name + ".png")))

        page.locator(".card").first.wait_for()
        snap("jobhack")
        action("player")
        click("dialog [data-id=practice]")
        for k in range(3):
            page.wait_for_selector(".answer")
            page.evaluate(
                """()=>{const x=session.qs[session.n].q[1];[...document.querySelectorAll('.answer')].find(el=>el.innerText===x).click()}"""
            )
            click("#nextQ")
        page.wait_for_selector("text=Challenge complete")
        action("close")
        action("player")
        page.wait_for_selector("#character")
        assert "45 / 100 XP" in page.locator("dialog").inner_text()
        action("close")
        action("player")
        page.wait_for_selector("#character")
        page.fill("[name=nickname]", "Pixel")
        click(".faces label:nth-child(2)")
        click("#character button")
        page.wait_for_selector("dialog", state="hidden")
        action("settings")
        page.select_option("select[name=theme]", "light")
        click("form#settings button.primary")
        page.wait_for_selector("html[data-theme=light]")
        snap("light")
        action("settings")
        page.select_option("select[name=theme]", "dark")
        click("form#settings button.primary")
        page.wait_for_selector("html[data-theme=dark]")
        page.once("dialog", lambda d: d.accept("Game Design"))
        action("saveSearch")
        page.wait_for_timeout(250)
        action("savedSearches")
        page.wait_for_selector('[data-action="useSearch"]')
        action("useSearch")
        page.wait_for_selector("dialog", state="hidden")
        action("today")
        page.wait_for_timeout(210)
        action("today")
        page.wait_for_timeout(210)
        action("filters")
        print(page.locator("dialog").inner_text()[:90])
        action("close")
        action("detail")
        action("evidence")
        page.wait_for_selector("text=Compare the evidence")
        click("dialog [data-action=detail]")
        action("adapt")
        page.wait_for_selector("#draft")
        click("dialog [data-action=audit]")
        page.wait_for_selector("#audit-draft .panel")
        print("audit", page.locator("#audit-draft").inner_text()[:100])
        with page.expect_download() as dl:
            action("pdf")
        dl.value.save_as(str(work / "demo.pdf"))
        action("close")
        nav("reports")
        action("report")
        page.wait_for_selector("dialog table")
        action("close")
        nav("cv")
        page.select_option("[data-style=font]", "serif")
        page.wait_for_selector("text=PDF style saved")
        snap("cv")
        action("fitCV")
        action("area")
        page.wait_for_selector("#draft")
        field = page.locator("#draft")
        field.fill(
            field.input_value().replace("three test sessions", "three playtests")
        )
        page.once("dialog", lambda d: d.dismiss())
        action("close")
        assert field.is_visible(), "Canceled discard should preserve the draft"
        assert (
            page.evaluate(
                "async () => {await saveStyle;return state.settings.style.font}"
            )
            == "serif"
        )
        with page.expect_download():
            action("txt")
        action("close")
        assert page.locator("dialog").is_hidden()
        nav("sources")
        action("catalog")
        page.select_option("#pack", "games")
        click("#visible")
        print("catalog", page.locator("#applyBoards").inner_text())
        action("close")
        nav("outreach")
        page.wait_for_selector("[data-mail]")
        print(page.locator("#prospects").inner_text()[:180])
        for v in ("auto", "reports", "privacy", "market", "track", "explore"):
            nav(v)
        action("language")
        page.wait_for_selector("html[lang=pt-BR]")
        print("lang", page.locator("html").get_attribute("lang"))
        page.reload()
        page.wait_for_selector("html[lang=pt-BR]")
        page.set_viewport_size({"width": 390, "height": 844})
        snap("mobile")
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        action("menu")
        click("#nav [data-id=reports]")
        page.wait_for_selector("[data-action=report]")
        action("menu")
        click("#nav [data-id=explore]")
        page.wait_for_selector(".card")
        action("settings")
        page.uncheck("input[name=game]")
        click("#settings .primary")
        page.wait_for_selector("body.focusMode")
        assert not page.locator("#missions").count()
        assert not errors, errors
        print("Browser checks passed")
    except Exception as exc:
        print(
            "Failed",
            errors,
            page.locator("body").inner_text()[:420],
            page.locator("dialog").text_content()[-230:],
            str(exc)[:220],
        )
        sys.exit(1)
    finally:
        proc.terminate()
        proc.wait(timeout=10)
