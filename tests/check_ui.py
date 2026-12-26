"""Optional Windows smoke test with a disposable profile and fictional listings."""

from pathlib import Path
import os
import subprocess
import sys
import tempfile
from playwright.sync_api import sync_playwright

os.chdir(Path(__file__).resolve().parents[1])
with tempfile.TemporaryDirectory() as td, sync_playwright() as p:
    work = Path(os.environ.get("JOBHACK_SHOTS", td)).resolve()
    work.mkdir(exist_ok=True, parents=True)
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
 from jobpilot.service import now
 s.put(db,"gameUpdate",{"at":now(),"total":42,"errors":[]})
 s.save_jobs(db,[analyze(listing("lever:example","Orbit Studio","Gameplay Programmer","Brazil","Build co-op encounters in Godot using GDScript.","https://example.org/demo-a","Remoto")),analyze(listing("lever:example","Star Studio","Unity Developer","Worldwide","Unity, C#, multiplayer","https://example.org/demo-b","Remoto"))],visibility=2)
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
        assert url.startswith("http://localhost:")
        b = p.chromium.launch(channel="msedge", headless=True)
        page = b.new_page(viewport={"width": 1400, "height": 915})
        errors = []
        page.on("pageerror", lambda ex: errors.append(str(ex)))
        page.set_default_timeout(7500)
        page.add_init_script("""
        window.testFX={oscillators:0,shake:0,entry:0};
        const animate=Element.prototype.animate;
        Element.prototype.animate=function(frames,...args){
            if(this.matches(".arena")&&frames.some(f=>f.translate))window.testFX.shake++;
            if(this.matches(".card"))window.testFX.entry++;
            return animate.call(this,frames,...args);
        };
        const start=OscillatorNode.prototype.start;
        OscillatorNode.prototype.start=function(...args){
            window.testFX.oscillators++;
            return start.apply(this,args);
        }
        """)
        page.goto(url)

        def click(css):
            page.locator(css).first.click()

        def action(a):
            if (
                a
                in {
                    "opt-filter",
                    "lab-kit",
                    "assistant",
                    "saveSearch",
                    "savedSearches",
                    "today",
                }
                and not page.locator("dialog").is_visible()
            ):
                if not page.locator(".moreTools[open]").count():
                    click(".moreTools summary")
            if a == "original":
                click(
                    '[data-pane="compare"]'
                    if not page.locator("#original").is_visible()
                    else '[data-pane="split"]'
                )
                return
            if (
                page.locator('.careerCenter [data-action="' + a + '"]').count()
                and not page.locator(".careerCenter[open]").count()
                and not page.is_visible("dialog")
            ):
                click(".careerCenter > summary")
            if a == "opt-recipe":
                click("dialog .foldout summary")
            scope = (
                "dialog[open] "
                if page.locator(
                    'dialog[open] [data-action="' + a + '"]:visible'
                ).count()
                else ""
            )
            click(scope + '[data-action="' + a + '"]:visible')

        def nav(v):
            if v in ("reports", "privacy", "sources"):
                action("extra")
            click('#nav [data-id="' + v + '"]')

        def snap(name):
            page.wait_for_timeout(460)
            page.screenshot(path=str(work / (name + ".png")))

        page.locator(".card").first.wait_for()
        page.wait_for_timeout(620)
        snap("jobhack")
        page.locator('[data-action="map-open"]').first.hover()
        page.wait_for_selector("#jobGuide:has-text('six regions')")
        page.keyboard.press("Escape")
        assert not page.locator("#jobGuide").count()
        page.locator("[data-action=city]").first.focus()
        page.wait_for_selector("#jobGuide:has-text('3D city')")
        page.keyboard.press("Escape")
        assert not page.locator(
            ".signalConfig,.frequency,[data-action=opt-open]"
        ).count()
        nav("cv")
        assert page.locator("[data-action=opt-open]").count() == 1
        action("opt-open")
        page.select_option("#optStrategy", "max")
        page.fill("#optGoal", "94")
        snap("optimizer")
        action("opt-save")
        page.wait_for_selector("dialog", state="hidden")
        assert page.evaluate("state.optimization.goal===94")
        nav("explore")
        action("opt-filter")
        page.select_option("#affinityBox select", "best")
        page.fill("#affinityBox [name=minMatch]", "99")
        action("opt-apply")
        page.wait_for_selector('.contextFilters:has-text("99%")')
        assert not page.locator(".card").count()
        action("opt-filter")
        page.select_option("#affinityBox select", "equipped")
        page.fill("#affinityBox [name=minMatch]", "0")
        action("opt-apply")
        page.wait_for_selector(".card")

        assert page.locator("[data-action=gameJobs]").count() == 0
        action("path-picker")
        page.wait_for_selector(".pathGrid")
        snap("careers")
        click('dialog [data-action="path-switch"][data-id="games"]')
        page.wait_for_selector("[data-action=gameJobs]")
        assert page.evaluate("testFX.entry>0")
        page.locator(".card").first.hover()
        assert page.locator(".card").first.evaluate(
            "el=>el.style.getPropertyValue('--x').length>0"
        )
        assert page.evaluate(
            "state.settings.motion && state.settings.sound && state.settings.shake && state.settings.game"
        )
        page.mouse.move(360, 210)
        page.evaluate("window.scrollTo(0,160)")
        page.wait_for_timeout(200)
        assert page.evaluate(
            'parseFloat(document.querySelector(".scene").style.getPropertyValue("--rise"))>0 && scrollY>0'
        )
        page.evaluate("window.scrollTo(0,0)")
        action("city")
        page.wait_for_selector("canvas[data-graphics]")
        print(
            "Graphics:",
            page.locator("canvas").get_attribute("data-graphics"),
            flush=True,
        )
        snap("city")
        if page.locator("canvas").get_attribute("data-graphics") == "webgl":
            page.mouse.move(340, 405)
            page.mouse.down()
            page.mouse.move(450, 350, steps=10)
            page.mouse.up()
            page.wait_for_selector("canvas[data-moved=true]")
        if page.locator("canvas").get_attribute("data-graphics") == "webgl":
            page.locator('[data-pin="1"]').focus()
            page.keyboard.press("Enter")
            page.wait_for_selector('.zoneTitle:has-text("02")')
        click('[data-stop="2"]')
        page.wait_for_selector('.zoneTitle:has-text("03")')
        snap("district")
        assert page.evaluate('context?.state==="running"')
        action("close")
        assert page.locator("dialog").is_hidden()
        assert page.evaluate("testFX.oscillators>0")
        print("City, audio and scroll checks passed", flush=True)
        action("player")
        click("dialog [data-id=practice]")
        for k in range(3):
            page.wait_for_selector(".answer")
            if not k:
                snap("arena")
            page.evaluate(
                """()=>{const x=session.qs[session.n].q[1];[...document.querySelectorAll('.answer')].find(el=>el.innerText===x).click()}"""
            )
            page.wait_for_selector(".arena.success")
            if k == 0:
                page.wait_for_timeout(390)
                assert page.evaluate("testFX.shake>0")
            assert page.locator(".scoreHud>b").inner_text().endswith("COMBO")
            click("#nextQ")
        page.wait_for_selector("text=Challenge complete")
        page.wait_for_selector(".medal")
        snap("win")
        action("close")
        action("player")
        page.wait_for_selector("#character")
        assert "50 / 100 XP" in page.locator("dialog").inner_text()
        action("close")
        action("player")
        page.wait_for_selector("#character")
        click("dialog [data-action=inventory]")
        click("dialog [data-id=crown]")
        page.wait_for_selector('.gearTile[data-id="crown"][aria-pressed="true"]')
        snap("inventory")
        click("dialog [data-action=player]")
        click("dialog [data-action=practice]")
        page.wait_for_selector(".answer")
        page.evaluate(
            """()=>{const wrong=session.qs[0].q[2];[...document.querySelectorAll('.answer')].find(el=>el.innerText===wrong).click()}"""
        )
        page.wait_for_selector(".arena.setback")
        assert page.evaluate("session.combo===0")
        action("close")
        action("inventory")
        page.wait_for_selector(".gearGrid")
        click("dialog [data-action=player]")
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
        action("opt-filter")
        page.select_option("#affinityBox select", "best")
        action("opt-apply")
        page.wait_for_selector('.contextFilters:has-text("Best · any language")')
        click('.card [data-action=detail]:text-is("Game Designer")')
        page.wait_for_selector(".briefDock")
        snap("reader")
        assert page.locator(".jobPager").count() == 1
        current = page.evaluate("activeJob.id")
        page.locator("#briefCV").focus()
        page.keyboard.press("ArrowRight")
        assert page.evaluate("activeJob.id") == current
        page.locator(".briefTabs button").first.focus()
        page.keyboard.press("ArrowRight")
        page.wait_for_function("id=>activeJob.id!==id", arg=current)
        page.keyboard.press("ArrowLeft")
        page.wait_for_function("id=>activeJob.id===id", arg=current)
        assert page.locator("dialog").is_visible()
        assert page.locator(".postingCopy mark").count() >= 4
        assert page.locator(".briefDock [data-action=adapt]").is_visible()
        assert page.locator(".briefDock [data-action=fullRewrite]").is_visible()
        page.evaluate("dialog.scrollTop=125")
        page.wait_for_function(
            "()=>parseFloat(document.querySelector('.brief').style.getPropertyValue('--skyY'))>0"
        )
        assert page.evaluate(
            "getComputedStyle(document.querySelector('.briefDock')).position==='sticky'"
        )
        click('dialog [data-action=brief-jump][data-id="2"]')
        page.wait_for_selector('.briefTabs [data-id="2"][aria-current=step]')
        action("brief-compare")
        page.wait_for_selector("#compareSheet .ranked")
        action("evidence")
        page.wait_for_selector("text=Compare the evidence")
        assert page.locator("dialog .deleteDocument").count() >= 1
        assert page.locator(".card .deleteDocument").count() >= 1
        assert page.locator("#loadout .deleteDocument").count() == 1
        click("dialog [data-action=detail]")
        action("fullRewrite")
        page.wait_for_selector("#draft")
        page.wait_for_selector("#paper-draft[data-state=ok] img")
        click("#paper-draft [data-action=zoomPaper]")
        page.wait_for_selector("#paper-draft.zoomed")
        click("#paper-draft [data-action=zoomPaper]")
        page.wait_for_selector("#fitResult .dial")
        assert page.locator("#fitResult .signalParts strong").count() == 4
        page.wait_for_selector(".trials")
        assert page.locator("dialog .heading .deleteDocument[data-id='1']").count() >= 1
        assert page.locator("#fitResult .deleteDocument[data-id='0']").count() >= 1
        click(".strategyCard summary")
        page.wait_for_selector(".strategyCard dl")
        snap("changes")
        click(".strategyCard summary")
        snap("live")
        field = page.locator("#draft")
        cv = field.input_value()
        action("original")
        page.wait_for_selector("#original .changed")
        assert (
            page.locator("#original ins").count()
            and page.locator("#original del").count()
        )
        assert not page.locator("#original .same:visible").count()
        page.uncheck("#original [type=checkbox]")
        assert page.locator("#original .same:visible").count()
        page.check("#original [type=checkbox]")
        page.wait_for_function(
            "document.querySelector('.diffCount').getBoundingClientRect().top >= document.querySelector('.deskTools').getBoundingClientRect().bottom"
        )
        snap("diff")
        field.fill(cv + "\n<em>extra line</em>")
        page.wait_for_selector('#original ins:has-text("extra line")')
        assert not page.locator("#original .splitRows em").count()
        action("original")
        field.fill("\n".join([cv] * 6))
        page.wait_for_selector("#paper-draft[data-state=ok] .pageTip:visible")
        pages = page.locator("#paper-draft .pdfPage")
        assert pages.count() > 3
        pages.last.scroll_into_view_if_needed()
        pages.last.locator("img").wait_for()
        assert pages.last.locator("img").evaluate("el=>el.naturalWidth > 900")
        snap("overflow")
        assert page.locator("#paper-draft .pageTip").is_visible()
        field.fill(cv.replace("Alex Example", "Alice Example") + "\nUnreal Engine")
        page.wait_for_selector("#paper-draft[data-state=ok][data-pages='1']")
        assert page.locator("#paper-draft .pageTip").is_hidden()
        click("dialog [data-action=saveVersion]")
        page.wait_for_selector("#savedNote .deleteDocument")
        page.wait_for_selector('.strategyCard:has-text("edited text")')
        click("dialog [data-action=audit]")
        page.wait_for_selector("#audit-draft .panel")
        print("audit", page.locator("#audit-draft").inner_text()[:100])
        with page.expect_download() as dl:
            action("pdf")
        dl.value.save_as(str(work / "demo.pdf"))
        click("dialog [data-action=versions]")
        page.wait_for_selector(".versionRow")
        assert page.locator(".versionRow").count() == 2
        assert page.locator(".versionRow .deleteDocument").count() == 2
        with page.expect_download() as archived:
            click("dialog [data-action=originalFile]")
        assert archived.value.path().read_bytes() == (work / "demo.pdf").read_bytes()
        click("dialog [data-action=restore]")
        assert page.locator("#draft").input_value().startswith("Alice Example")
        assert page.locator("dialog .deleteDocument[data-id='2']").count() >= 1
        print("Live PDF, overflow, original file and edit copy passed", flush=True)
        action("close")
        # The optimized draft now wins. The later edit changed the applicant's name.
        page.wait_for_selector(
            '.card:has([data-action=detail]:text-is("Game Designer")) :text-is("Best · #1")'
        )
        action("library")
        page.wait_for_selector(".documentCard.featured")
        assert page.locator(".documentCard").count() == 3
        snap("collection")
        action("close")
        click(
            '.card:has([data-action=detail]:text-is("Game Designer")) [data-action=compare]'
        )
        page.wait_for_selector(".ranked")
        assert "+17 pp" in page.locator("dialog").inner_text()
        assert page.locator(".ranked .deleteDocument").count() == 3
        snap("comparison")
        click("dialog [data-action=switchJob]")
        page.wait_for_selector("dialog .bossBtn")
        assert page.evaluate("equipped>0 && state.resume.startsWith('Alex Example')")
        click("dialog [data-action=boss]")
        page.wait_for_selector(".tierList")
        snap("levels")
        click("dialog [data-id='4']")
        page.wait_for_selector(".arena")
        assert page.locator(".answer").count() == 5
        assert page.evaluate("""()=>["Data Analyst","QA","Game Designer","Developer","Help desk","Designer"].every(title=>
            [1,2,3,4].every(tier=>interview(tier,{title,company:"Sample"}).every(q=>
                q.length===tier+3 && new Set(q.slice(1,-1)).size===tier+1)))""")
        assert "Sample Games" in page.locator("dialog").inner_text()
        snap("boss")
        for k in range(3):
            page.evaluate(
                """()=>{const x=session.qs[session.n].q[1];[...document.querySelectorAll('.answer')].find(el=>el.innerText===x).click()}"""
            )
            click("#nextQ")
        page.wait_for_selector(".medal")
        action("close")
        page.select_option("#docChoice", "0")
        page.wait_for_selector("#loadout")
        page.wait_for_timeout(430)
        assert page.evaluate("equipped===0")
        action("tree")
        click('dialog [data-id="games"]')
        page.wait_for_selector(".course")
        snap("tree")
        click('dialog [data-id="games:0"]')
        page.wait_for_selector("[data-node]")
        page.evaluate(
            """()=>[...document.querySelectorAll('[data-node]')].find(el=>el.innerText===branchData().games[2][0][2]).click()"""
        )
        page.wait_for_selector("#nodeResult .primary")
        click("#nodeResult .primary")
        page.wait_for_selector(".skillNode.lit")
        assert page.locator('dialog [data-id="games:1"]').is_enabled()
        action("close")
        action("week")
        page.wait_for_selector(".weekly")
        page.locator(".weekly textarea").nth(0).fill(
            "Build a small exercise for the top skill"
        )
        page.locator(".weekly textarea").nth(1).fill(
            "Verify the expected output in three test cases"
        )
        click("[data-plan]")
        page.wait_for_selector(".weekly .badge:has-text('✓')")
        snap("week")
        click("dialog [data-action=notes]")
        page.wait_for_selector("dialog h2:has-text('Practice notebook')")
        assert "small exercise" in page.locator("dialog").inner_text()
        action("close")
        action("city")
        page.wait_for_selector("canvas[data-stage]")
        assert int(page.locator("canvas").get_attribute("data-stage")) >= 2
        snap("city2")
        action("close")
        action("assistant")
        page.wait_for_selector("#transferFields")
        assert (
            page.locator("#transferFields input[name=full]").input_value()
            == "Alex Example"
        )
        action("close")
        print(
            "Deck, skill tree, city growth, interview boss and weekly checks passed",
            flush=True,
        )
        nav("reports")
        action("report")
        page.wait_for_selector("dialog table")
        action("close")
        nav("cv")
        page.select_option("[data-style=font]", "serif")
        page.wait_for_selector("text=PDF style saved")
        snap("cv")
        page.wait_for_selector("#paper-cvText[data-state=ok]")
        base_field = page.locator("#cvText")
        original = base_field.input_value()
        for n, count in [(48, 2), (86, 3)]:
            long = (
                "Alex Example\nExperience\nSample Studio | 2024\n"
                + "\n".join(
                    f"- Developed dashboards in SQL for team {i}." for i in range(n)
                )
                + "\nSkills\n.NET | API | React"
            )
            base_field.fill(long)
            page.wait_for_selector(
                f"#paper-cvText[data-state=ok][data-pages='{count}'] .pageTip:visible"
            )
            assert page.locator("#paper-cvText img").count() == count
            with page.expect_download() as multi:
                action("previewCV")
            multi.value.save_as(str(work / f"demo-{count}.pdf"))
        base_field.fill(original)
        page.wait_for_selector("#paper-cvText[data-state=ok][data-pages='1']")
        action("fitCV")
        action("area")
        page.wait_for_selector("#draft")
        field = page.locator("#draft")
        field.fill(field.input_value() + "\nSample note for discard check")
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
        nav("auto")
        click("#routines > summary")
        assert page.locator("#plan [name=skillsOnly]").is_checked()
        page.check("#plan [name=optimizer]")
        assert page.locator("#plan [name=strategy]").input_value() == "skills"
        assert page.input_value("#plan [name=minimumBase]") == "30"
        assert page.input_value("#plan [name=goal]") == "50"
        assert "30%" in page.locator("#pilotRule").inner_text()
        page.fill("#plan [name=minimumBase]", "40")
        page.fill("#plan [name=goal]", "39")
        assert page.locator("#pilotRule.invalid").count() == 1
        page.fill("#plan [name=goal]", "88")
        assert "88%" in page.locator("#pilotRule:not(.invalid)").inner_text()
        click("#plan [data-action=opt-select][data-id=all]")
        page.locator(".optimizerPlan").scroll_into_view_if_needed()
        assert (
            page.locator("#approvedSources .deleteDocument").count()
            == page.locator("#approvedSources input").count()
            > 0
        )
        snap("pilot")
        page.locator("#plan").evaluate("el=>el.requestSubmit()")
        page.wait_for_selector('#plan [name=goal][value="88"]')
        assert page.evaluate("state.plan.optimizer && state.plan.threshold===88")
        assert page.evaluate("state.plan.approvedIds.length>0 && !state.plan.send")
        action("queue")
        page.wait_for_selector("#queue")
        assert not page.locator("[data-action=dispatch]").count()
        assert page.locator("#queue .deleteDocument").count() > 0
        snap("queue")
        action("lab-batch")
        page.locator("[name=batchEntry]").first.check()
        action("lab-craft")
        page.wait_for_selector("#batchDone [data-action=originalFile]")
        page.wait_for_selector("#batchDone .deleteDocument")
        action("close")
        for v in ("reports", "privacy", "market", "track", "explore"):
            nav(v)
        action("gameJobs")
        page.wait_for_selector(".gameStrip")
        click(".gamePicks button:has-text('Godot')")
        page.wait_for_selector(".gamePicks .primary:has-text('Godot')")
        assert page.locator(".card").count() == 1
        assert "Gameplay Programmer" in page.locator(".card").inner_text()
        action("gameDirect")
        page.wait_for_selector("[data-action=gameDirect][aria-pressed=true]")
        assert page.locator(".card").count() == 1
        action("gameList")
        page.wait_for_selector("dialog .badge:has-text('67 Bits')")
        action("close")
        click(".gamePicks button:has-text('Programming')")
        page.wait_for_selector(".gamePicks .primary:has-text('Programming')")
        click(".gameScope button:has-text('Brazil +')")
        page.wait_for_selector(".gameScope .chosen:has-text('Brazil +')")
        snap("games")
        assert page.locator(".card").count() == 2
        action("backSearch")
        page.wait_for_selector(".gameStrip", state="detached")
        action("language")
        page.wait_for_selector("html[lang=pt-BR]")
        print("lang", page.locator("html").get_attribute("lang"))
        page.reload()
        page.wait_for_selector("html[lang=pt-BR]")
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(460)
        snap("mobile")
        click(".card [data-action=detail]")
        page.wait_for_selector(".briefTabs")
        assert page.evaluate("dialog.scrollWidth<=dialog.clientWidth+1")
        snap("readerMobile")
        page.emulate_media(reduced_motion="reduce")
        page.evaluate("""() => {
          const description="Sobre a vaga. Requisitos: " + ("Unity, design & QA <img src=x>\\n".repeat(72));
          document.querySelector(".postingCopy").innerHTML=briefDescription({...activeJob,text:description});
        }""")
        assert not page.locator(".postingCopy img").count()
        page.wait_for_selector(".postingCopy h4")
        click('.briefTabs [data-id="1"]')
        page.wait_for_selector('.briefTabs [aria-current=step][data-id="1"]')
        page.wait_for_selector(".mobileTailor button")
        assert page.evaluate(
            "document.querySelector('.brief').style.getPropertyValue('--skyY')==='0px'"
        )
        assert page.evaluate("dialog.scrollWidth<=dialog.clientWidth+1")
        snap("longMobile")
        click(".mobileTailor button")
        page.wait_for_selector("#draft")
        page.wait_for_selector("#paper-draft[data-state=ok]")
        assert page.evaluate("dialog.scrollWidth<=dialog.clientWidth+1")
        snap("editorMobile")
        action("brief-back")
        page.wait_for_selector(".briefDock")
        action("close")
        page.emulate_media(reduced_motion="no-preference")
        action("gameJobs")
        page.wait_for_selector(".gameStrip")
        click("button[data-id='Desenvolvedor Godot']")
        page.wait_for_selector(".gamePicks .primary:has-text('Godot')")
        assert page.locator(".card").count() == 1
        page.locator(".gameStrip").scroll_into_view_if_needed()
        snap("mobileGames")
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        action("backSearch")
        page.wait_for_selector(".gameStrip", state="detached")
        assert page.evaluate("state.settings.gear") == "crown"
        action("city")
        page.wait_for_selector(".chapters")
        snap("mcity")
        assert page.evaluate("dialog.scrollWidth<=dialog.clientWidth+1")
        action("close")
        page.emulate_media(reduced_motion="reduce")
        assert page.evaluate("!motionOK()")
        page.emulate_media(reduced_motion="no-preference")
        assert page.evaluate("document.documentElement.scrollWidth") <= 390
        action("menu")
        click("#nav [data-id=reports]")
        page.wait_for_selector("[data-action=report]")
        action("menu")
        click("#nav [data-id=explore]")
        page.wait_for_selector(".card")
        action("settings")
        page.uncheck("input[name=game]")
        page.uncheck("input[name=sound]")
        page.uncheck("input[name=motion]")
        click("#settings .primary")
        page.wait_for_selector("body.focusMode")
        assert not page.locator("#missions").count()
        assert page.evaluate("!motionOK()&&!state.settings.sound")
        assert not errors, errors
        # The missions stay available on systems without WebGL.
        page.evaluate("""()=>{HTMLCanvasElement.prototype.getContext=()=>null}""")
        action("settings")
        page.check("input[name=game]")
        click("#settings .primary")
        page.wait_for_selector("body:not(.focusMode)")
        action("city")
        page.wait_for_selector("canvas[data-graphics=poster]")
        click('[data-stop="1"]')
        page.wait_for_selector('.zoneTitle:has-text("02")')
        action("close")
        assert not errors, errors
        # Switching careers never carries game shortcuts into teaching.
        page.set_viewport_size({"width": 1400, "height": 915})
        action("path-picker")
        click('dialog [data-id="education"]')
        page.wait_for_selector('.careerKey:has-text("Educação")')
        assert page.locator("[data-action=gameJobs]").count() == 0
        assert page.evaluate(
            "state.roster.profiles.games.xp>0 && state.roster.profiles.education.xp===0 && state.profile.roles.includes('teacher')"
        )
        action("tree")
        page.wait_for_selector(".lesson")
        snap("education")
        click('dialog [data-id="0:0"]')
        page.wait_for_selector("[data-answer]")
        page.evaluate(
            "() => [...document.querySelectorAll('[data-answer]')].find(x=>x.innerText===activePack().units[0].answer).click()"
        )
        page.wait_for_selector("#pathAnswer .primary")
        click("#pathAnswer .primary")
        click('dialog [data-id="0:1"]')
        page.evaluate(
            "() => [...document.querySelectorAll('[data-answer]')].find(x=>x.innerText===activePack().units[0].why).click()"
        )
        page.wait_for_selector("#pathAnswer .primary")
        click("#pathAnswer .primary")
        click('dialog [data-id="0:2"]')
        page.fill(
            "#fieldNote",
            "Use a new task and compare results with an earlier independent attempt.",
        )
        action("path-note")
        page.wait_for_selector(".lesson.lit")
        assert page.evaluate("completedNodes()===3")
        action("close")
        action("practice")
        page.wait_for_selector(".answer")
        topic = page.evaluate("session.qs[0].topic")
        previous = page.evaluate("session.qs[0].q[0]")
        page.evaluate(
            "() => [...document.querySelectorAll('.answer')].find(el=>el.innerText===session.qs[0].q[2]).click()"
        )
        page.wait_for_selector("#nextQ")
        action("close")
        action("practice")
        page.wait_for_selector(".answer")
        assert page.evaluate("session.qs[0].topic") == topic
        assert page.evaluate("session.qs[0].q[0]") != previous
        action("close")
        action("tool-hub")
        action("tool-project")
        action("tool-edit")
        page.fill("#toolForm [name=name]", "Reading circle")
        page.fill("#toolForm [name=tags]", "Teaching, Literacy")
        action("tool-save")
        page.wait_for_selector(".record:has-text('Reading circle')")
        assert page.evaluate(
            "rankProjects({title:'Teaching',text:'Literacy'},toolCards('project'))[0].matched.length===2"
        )
        action("close")
        action("path-picker")
        action("path-create")
        page.fill("[name=occupation]", "Museum educator")
        page.locator("[data-unit]").first.select_option("education:0")
        page.locator("[data-unit]").last.select_option("art:2")
        click('dialog [data-id="custom"]')
        page.wait_for_selector('.careerKey:has-text("Museum educator")')
        action("tree")
        page.wait_for_selector(".lesson")
        assert page.evaluate(
            "completedNodes()===0 && activePack().units[2].title==='Produção'"
        )
        page.set_viewport_size({"width": 390, "height": 850})
        snap("mix-mobile")
        assert page.locator("dialog").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        action("close")
        action("path-picker")
        click('dialog [data-id="games"]')
        page.wait_for_selector("[data-action=gameJobs]")
        assert page.evaluate(
            "state.settings.nickname==='Pixel' && state.progress.paths.node_games_0"
        )
        assert not errors, errors
        print(
            "Career switches, branching, adaptive practice and project ranking passed"
        )
        page.set_viewport_size({"width": 1400, "height": 915})
        action("tool-studios")
        assert page.locator(".record").count() >= 12
        action("close")
        action("tool-alerts")
        action("tool-read")
        page.wait_for_timeout(300)
        action("close")
        action("tool-hub")
        action("tool-world")
        page.wait_for_selector("dialog .info")
        action("close")
        action("tool-hub")
        action("tool-person")
        action("tool-edit")
        page.fill("#toolForm [name=name]", "Sample recruiter")
        page.fill("#toolForm [name=due]", "2026-01-01")
        action("tool-save")
        page.wait_for_selector(".record:has-text('Sample recruiter')")
        action("close")
        action("pulse-inbox")
        page.wait_for_selector(".inboxPane:has-text('Sample recruiter')")
        snap("inbox")
        click(".inboxPane [data-action=quest-log]")
        page.fill("#logNote", "Sample first contact")
        action("quest-record")
        page.wait_for_selector(".logRow:has-text('Sample first contact')")
        action("close")
        action("tool-hub")
        action("tool-gig")
        action("tool-edit")
        page.fill("#toolForm [name=name]", "Sample illustration")
        page.fill("#toolForm [name=company]", "Example")
        page.fill("#toolForm [name=url]", "https://example.org/gig")
        page.fill("#toolForm [name=text]", "Design a poster")
        action("tool-save")
        page.wait_for_selector(".record:has-text('Sample illustration')")
        click(".medalBook summary")
        with page.expect_download() as download:
            action("tool-export")
        import json

        shared = json.loads(download.value.path().read_bytes())
        assert len(shared) == 1 and "id" not in shared[0] and "hero" not in shared[0]
        action("close")
        action("tool-hub")
        action("tool-quiz")
        click(".medalBook summary")
        rows = [
            dict(
                kind="quiz",
                name=f"What comes after {i}?",
                answer=str(i + 1),
                variant=f"{i} plus one?",
                b=str(i + 2),
                c=str(i + 3),
                text="Add one",
            )
            for i in range(3)
        ]
        page.set_input_files(
            "#packFile",
            {
                "name": "quiz.json",
                "mimeType": "application/json",
                "buffer": json.dumps(rows).encode(),
            },
        )
        action("tool-import")
        page.wait_for_selector("[data-action=tool-drill]")
        action("tool-drill")
        page.wait_for_selector(".arena")
        assert page.evaluate("session.drill==='quiz' && session.qs.length===3")
        action("close")
        action("tool-hub")
        action("tool-drills")
        click('dialog [data-id="logic"]')
        page.wait_for_selector(".arena")
        assert page.evaluate("session.drill==='logic'")
        action("close")
        assert not errors, errors
        print("Local packs, studio links, contacts, alerts and duel checks passed")
        action("map-open")
        page.wait_for_selector(".traveler")
        click('dialog [data-action=map-zone][data-id="studio"]')
        page.wait_for_timeout(650)
        assert page.evaluate("""() => {
          const pins = Array.from(document.querySelectorAll(".regionLandmarks > g[transform]"));
          return pins.length === 6 && new Set(pins.map(p => Math.round(p.getBoundingClientRect().left))).size === 6;
        }""")
        snap("map")
        click('dialog [data-action="map-zone"][data-id="campus"]')
        assert page.evaluate(
            "document.querySelector('#station').textContent.includes(activePack('education').name)"
        )
        page.set_viewport_size({"width": 390, "height": 850})
        snap("mobile-map")
        assert page.locator("dialog").evaluate("el=>el.scrollWidth<=el.clientWidth+1")
        action("close")
        page.set_viewport_size({"width": 1400, "height": 915})
        action("lab-kit")
        click('dialog [data-action="lab-add"][data-id="certificate"]')
        page.fill("[name=itemName]", "Blender design")
        page.fill("#itemDetail", "Example certification board, 2025")
        page.check("[name=itemConfirm]")
        action("lab-create")
        page.wait_for_selector(".gearRecord")
        action("lab-toggle")
        page.wait_for_selector(".gearRecord.active")
        action("lab-edit")
        page.fill("#itemDetail", "Example certification board, 2026")
        page.check("[name=itemConfirm]")
        action("lab-create")
        page.wait_for_selector(".gearRecord.active:has-text('2026')")
        snap("gear-room")
        action("close")
        action("quest-story")
        page.wait_for_selector(".chapterSky")
        snap("story")
        action("quest-claim")
        page.wait_for_selector(".chapterSky .won")
        action("close")
        action("detail")
        action("opt-recipe")
        page.wait_for_selector("#recipeDoc")
        page.select_option("#recipeDoc", index=1)
        assert (
            page.locator("#recipeRemove button").get_attribute("data-id")
            == page.locator("#recipeDoc").input_value()
        )
        page.select_option("#recipeDoc", value="0")
        assert page.locator("#recipeRemove button").get_attribute("data-id") == "0"
        page.fill("[name=craftGoal]", "99")
        action("opt-create")
        page.wait_for_selector(".trials")
        assert page.evaluate("state.kit[0].on && !state.plan.send")
        action("close")
        action("detail")
        action("contact")
        page.wait_for_selector("#workSample")
        assert page.locator("#msg").input_value()
        page.select_option("#messageLang", "pt")
        assert page.input_value("#msg").startswith("Olá!")
        page.select_option("#messageLang", "en")
        assert page.input_value("#msg").startswith("Hello!")
        page.select_option("#purpose", index=1)
        if page.locator("#workSample option").count() > 1:
            page.select_option("#workSample", index=1)
            assert "Original excerpt" in page.inner_text("#checkQuote")
            assert (
                page.locator("#workSample option").nth(1).inner_text()
                in page.locator("#msg").input_value()
            )
        snap("network")
        action("close")
        action("player")
        action("vault-open")
        page.fill("[name=savePass]", "synthetic passphrase 14")
        page.fill("[name=confirmPass]", "synthetic passphrase 14")
        with page.expect_download() as package:
            action("vault-save")
        raw = package.value.path().read_bytes()
        assert raw.startswith(b"JOBHACK") and b"Example certification" not in raw
        page.fill("[name=savePass]", "synthetic passphrase 14")
        page.set_input_files("#saveFile", str(package.value.path()))
        action("vault-check")
        page.wait_for_selector("[data-action=vault-apply]")
        snap("vault")
        action("vault-apply")
        page.wait_for_selector('dialog .info:has-text("before-restore-")')
        assert page.evaluate("state.kit[0].on && !state.plan.send")
        action("close")
        print(
            "Interactive map, equipment, outreach and vault roundtrip passed",
            flush=True,
        )
        page.set_viewport_size({"width": 1400, "height": 915})
        nav("cv")
        action("facts")
        page.fill("#skillLedger", "Blender, Technical art, Unit testing")
        action("saveFacts")
        page.wait_for_selector('.profileFacts:has-text("3")')
        action("library")
        page.wait_for_selector("#documentFilter")
        page.fill("#documentFilter", "no matching version 98765")
        assert page.locator("#docShelf .documentCard:visible").count() == 1
        page.fill("#documentFilter", "")
        selector = "#docShelf .removeCV"
        num = page.locator(selector).first.get_attribute("data-id")
        before = page.locator(selector).count()
        page.once("dialog", lambda d: d.dismiss())
        page.locator(selector).first.click()
        assert page.locator(selector).count() == before
        page.once("dialog", lambda d: d.accept())
        page.locator(selector).first.click()
        page.wait_for_selector(selector + '[data-id="' + num + '"]', state="detached")
        page.wait_for_selector("#documentFilter")
        assert page.locator(selector).count() == before - 1
        assert page.locator("#docShelf .featured").count() == 1
        click("dialog [data-action=versions]")
        page.wait_for_selector(".versionRow")
        removed = page.locator(".versionRow .deleteDocument").first.get_attribute(
            "data-id"
        )
        page.once("dialog", lambda d: d.accept())
        click(".versionRow .deleteDocument")
        page.wait_for_selector(
            '.versionRow [data-id="' + removed + '"].deleteDocument', state="detached"
        )
        assert page.evaluate("n=>!cards.some(x=>x.num===Number(n))", removed)
        action("close")
        nav("explore")
        click(".card [data-action=detail]")
        action("adapt")
        page.wait_for_selector("#draft")
        page.wait_for_selector("#fitResult .skillsTail")
        page.wait_for_selector("#paper-draft[data-state=ok] img")
        latest = page.locator("#draft").input_value()
        assert "Skills" in latest and latest.rfind("Skills") > latest.rfind(
            "Experience"
        )
        snap("skillsTail")
        action("brief-back")
        page.wait_for_selector(".briefDock")
        action("adapt")
        page.wait_for_selector("#draft")
        created = page.locator("dialog .heading .deleteDocument").first.get_attribute(
            "data-id"
        )
        assert int(created) > 0
        page.once("dialog", lambda d: d.accept())
        click("dialog .heading .deleteDocument")
        page.wait_for_selector("dialog", state="hidden")
        page.wait_for_selector(
            '#docChoice option[value="' + created + '"]', state="detached"
        )
        page.reload()
        page.wait_for_selector("#docChoice")
        assert not page.locator('#docChoice option[value="' + created + '"]').count()
        assert not page.locator('#docChoice option[value="' + removed + '"]').count()
        page.select_option("#docChoice", value="0")
        page.wait_for_selector('#loadout .deleteDocument[data-id="0"]')
        page.once("dialog", lambda d: d.dismiss())
        click("#loadout .deleteDocument")
        assert page.evaluate("!!state.resume")
        page.once("dialog", lambda d: d.accept())
        click("#loadout .deleteDocument")
        page.wait_for_selector(
            '#loadout .deleteDocument[data-id="0"]', state="detached"
        )
        page.reload()
        page.wait_for_selector("#docChoice")
        assert page.evaluate("!state.resume && !state.plan.send")
        action("player")
        action("pulse-season")
        page.wait_for_selector("#goalBook")
        page.fill("#goalBook [name=draft]", "7")
        click("#goalBook button.primary")
        page.wait_for_selector('#goalBook [name=draft][value="7"]')
        assert page.evaluate("state.progress.level>=2")
        click('[data-action="pulse-look"][data-id="tide"]')
        page.wait_for_selector(
            "body[data-world=tide] .cityChoices [aria-pressed=true][data-id=tide]"
        )
        snap("seasons")
        action("close")
        page.wait_for_timeout(1250)
        snap("tide")
        page.reload()
        page.wait_for_selector("body[data-world=tide] .card")
        assert page.evaluate("state.season.goals.draft===7")
        click(".card [data-action=detail]")
        action("follow")
        page.select_option("#follow [name=status]", "Entrevista")
        page.fill("#applicationFields [name=profession]", "Design")
        page.fill("#follow [name=follow]", "2026-01-01")
        click("#follow .primary")
        page.wait_for_selector("dialog", state="hidden")
        nav("track")
        action("pulse-history")
        page.wait_for_selector(".outcomeGroup")
        page.select_option("#historyGroup", "company")
        assert page.locator(".outcomeGroup summary").count()
        page.select_option("#historyGroup", "role")
        click(".outcomeGroup:has-text('Design') summary")
        snap("history")
        page.select_option("#historyPeriod", "30")
        assert page.locator(".metrics b").first.inner_text() != "0"
        action("close")
        action("pulse-inbox")
        page.wait_for_selector(".inboxPane [data-action=detail]")
        action("close")
        print("Reader, live comparison, season, city theme, inbox and outcomes passed")
        print("Localhost, profile and individual deletion checks passed")
        assert not errors, errors
        print("Browser checks passed")
    except Exception as exc:
        snap("failed")
        print(
            "Failed",
            errors,
            page.locator("body").inner_text()[:420],
            page.locator("dialog").text_content()[-230:],
            type(exc).__name__,
            str(exc)[:380],
            __import__("traceback").format_exc()[-700:],
        )
        sys.exit(1)
    finally:
        proc.terminate()
        proc.wait(timeout=10)
