"""End-to-end test in a temporary Chromium profile with one synthetic job form."""

from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
import json, os, subprocess, sys

folder = Path(__file__).resolve().parents[1] / "extension"
assert "host_permissions" not in json.loads((folder / "manifest.json").read_text())
assert set(json.loads((folder / "manifest.json").read_text())["permissions"]) == {
    "activeTab",
    "scripting",
    "sidePanel",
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
        manifest = pop.evaluate("chrome.runtime.getManifest()")
        for mapping in (manifest["icons"], manifest["action"]["default_icon"]):
            for size, path in mapping.items():
                assert pop.evaluate(
                    """async src => {
                    const image = new Image();
                    image.src = chrome.runtime.getURL(src);
                    await image.decode();
                    return [image.naturalWidth, image.naturalHeight];
                }""",
                    path,
                ) == [int(size), int(size)]
        assert pop.locator("header img").evaluate("el=>el.naturalWidth===64")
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
        page.evaluate("""() => document.querySelector('form').insertAdjacentHTML('beforeend',
        '<label>How many years of experience with SQL?<input type="number" id="years"></label><label>What is your salary expectation?<input id="private"></label>')""")
        page.bring_to_front()
        pop.evaluate("document.querySelector('#scan').click()")
        pop.wait_for_selector(".question")
        assert pop.locator(".question").count() == 1
        pop.fill(".question input:not([type=checkbox])", "2")
        pop.click(".question button")
        assert not page.input_value("#years")
        pop.reload()
        page.bring_to_front()
        pop.evaluate("document.querySelector('#scan').click()")
        pop.wait_for_selector(".question")
        assert pop.input_value(".question input:not([type=checkbox])") == "2"
        assert not pop.locator(".question input[type=checkbox]").is_checked()
        pop.check(".question input[type=checkbox]")
        page.bring_to_front()
        pop.evaluate("document.querySelector('#fill').click()")
        pop.wait_for_selector("#notice:has-text('1 / 1')")
        assert page.input_value("#years") == "2" and not page.input_value("#private")
        print("Remembered answer reviewed, applied and isolated from sensitive fields.")
        page.evaluate("""() => {
          history.replaceState({}, "", "/job?currentJobId=9001&ref=ignored");
          document.querySelector("form").insertAdjacentHTML("beforeend",
          '<label>Qual sua pretensão salarial?<input id="amount"></label><label>What is your availability?<input id="variable"></label>');
        }""")
        def scan_availability():
            pop.reload()
            page.bring_to_front()
            pop.evaluate("document.querySelector('#scan').click()")
            pop.wait_for_selector(".question:has-text('availability')")
            assert pop.locator(".question").count() == 1
            return pop.input_value(".question input:not([type=checkbox])")

        assert scan_availability() == ""
        pop.fill(".question input:not([type=checkbox])", "weekdays")
        pop.click(".question button")
        assert scan_availability() == "weekdays"
        assert "ignored" not in pop.evaluate("localStorage.remembered")
        page.evaluate("history.replaceState({}, '', '/job?currentJobId=9002')")
        assert scan_availability() == ""
        page.evaluate("history.replaceState({}, '', '/job?currentJobId=9001')")
        pop.evaluate("""() => {
          const saved = JSON.parse(localStorage.remembered);
          for (const x of Object.values(saved)) if (x.variable) x.expires = Date.now() - 1;
          localStorage.remembered = JSON.stringify(saved);
        }""")
        assert scan_availability() == ""
        assert not page.input_value("#variable") and not page.input_value("#amount")
        print("Variable answers isolated by job ID, expired and never auto-filled.")
        # Use the real local server with a disposable database and a separate tab.
        root = folder.parent
        py = os.environ.get("JOBHACK_PYTHON", sys.executable)
        db = str(Path(temp) / "test-app")
        subprocess.run(
            [
                py,
                "-c",
                r"""
import sys
from jobpilot.service import Service
s=Service(sys.argv[1])
s.action("resume",{"text":"Robin Demo Example\n+1 555 111 2222 | robin@example.org\nProfessional summary\nSample designer working with game studios.\nSkills\nUnity, C#"})
with s.connection() as db:
 db.execute("DELETE FROM boards")
""",
                db,
            ],
            cwd=root,
            check=True,
        )
        app = subprocess.Popen(
            [py, "app.py", "--test", db], cwd=root, stdout=subprocess.PIPE, text=True
        )
        try:
            desk = ctx.new_page()
            desk.goto(app.stdout.readline().strip())
            desk.wait_for_selector("html[data-jobhack-desk]", timeout=12000)

            def grant(active):
                active.bring_to_front()
                tabs = browser.send("Target.getTargets", {"filter": [{"type": "tab"}]})[
                    "targetInfos"
                ]
                browser.send(
                    "Extensions.triggerAction",
                    dict(
                        id=eid,
                        targetId=next(
                            t["targetId"] for t in tabs if t["url"] == active.url
                        ),
                    ),
                )
                active.wait_for_timeout(350)
                active.bring_to_front()

            grant(desk)
            # Keep a popup document available for checks after a tab switches.
            panel = ctx.new_page()
            panel.goto("chrome-extension://" + eid + "/popup.html")
            panel.set_default_timeout(5000)
            assert panel.evaluate("typeof chrome.sidePanel.open==='function'")
            assert (
                panel.evaluate("chrome.runtime.getManifest().side_panel.default_path")
                == "popup.html?side"
            )
            assert panel.evaluate(
                "chrome.commands.getAll().then(cs=>cs.some(c=>c.name==='open-jobhack-panel'))"
            )
            side = ctx.new_page()
            side.set_viewport_size({"width": 310, "height": 880})
            side.goto("chrome-extension://" + eid + "/popup.html?side")
            side.wait_for_selector("body.side")
            assert not side.is_visible("#side")
            assert side.evaluate("document.documentElement.scrollWidth<=innerWidth")

            def press(button):
                panel.evaluate("id=>document.getElementById(id).click()", button)

            desk.bring_to_front()
            press("pair")
            panel.wait_for_selector("#shortcuts")
            link = panel.evaluate("JSON.parse(localStorage.desk)")
            assert set(link) == {"origin", "instance", "id"} and link[
                "origin"
            ] == desk.evaluate("location.origin")
            panel.wait_for_selector("#pilot:has-text('Sending off')")
            press("assistant")
            desk.wait_for_selector("#transferFields", timeout=4500)
            press("card")
            panel.wait_for_selector("#notice:has-text('Card read')")
            assert panel.input_value("#value-first") == "Robin"
            assert panel.input_value("#value-last") == "Demo Example"
            assert panel.input_value("#value-phone") == "+1 555 111 2222"
            assert "Sample designer" in panel.input_value("#value-pitch")
            assert (
                panel.evaluate("JSON.parse(localStorage.answers).full")
                == "Sample Example"
            )
            press("pilot")
            panel.wait_for_selector("#notice:has-text('Finish editing')")
            desk.click('dialog [data-action="close"]')
            press("pilot")
            desk.wait_for_selector("#automation", timeout=5000)
            desk.click("#routines > summary")
            desk.fill("#plan [name=threshold]", "73")
            press("pilot")
            desk.wait_for_timeout(400)
            assert desk.input_value("#plan [name=threshold]") == "73"
            page.evaluate("""() => {
                history.pushState({},'', '/offer/3?token=sample#private');
                document.title="UX Designer";
                const p=document.createElement("p");
                p.textContent="Design a dashboard <b>example</b>";
                document.body.append(p);
                getSelection().selectAllChildren(p);
            }""")
            grant(page)
            press("clip")
            desk.wait_for_selector("#manual", timeout=5000)
            assert desk.input_value("#manual [name=title]") == "UX Designer"
            assert (
                desk.input_value("#manual [name=text]")
                == "Design a dashboard <b>example</b>"
            )
            assert (
                desk.input_value("#manual [name=url]")
                == "https://application.example.org/offer/3"
            )
            assert desk.input_value("#manual [name=company]") == ""
            assert desk.input_value("#plan [name=threshold]") == "73"
            assert not page.evaluate("!!window.submitted")
            desk.click('dialog [data-action="close"]')
            page.evaluate("""() => {
              const script=document.createElement('script');
              script.type='application/ld+json';
              script.textContent=JSON.stringify({'@graph':[{'@type':'Organization'},{'@type':'JobPosting', title:'Designer',
              hiringOrganization:{name:'Sample Games'},description:'<h2>Overview</h2><p>Plan &amp; improve levels for the game.</p><script>ignored</script>',
              jobLocationType:'TELECOMMUTE',applicantLocationRequirements:{name:'Brazil'},
              baseSalary:{currency:'BRL',value:{minValue:3500,maxValue:6000,unitText:'MONTH'}},skills:['Unity','C#','.NET','Azure','API','JavaScript','React']}]});
              document.head.append(script);
              history.pushState({},'', '/jobs?currentJobId=4321&token=private#ignore');
              getSelection().removeAllRanges()
            }""")
            if os.getenv("JOBHACK_SHOTS"):
                destination = Path(os.environ["JOBHACK_SHOTS"])
                destination.mkdir(exist_ok=True, parents=True)
                panel.reload()
                panel.wait_for_selector("#pilot:has-text('Sending off')")
                panel.locator("body").screenshot(path=str(destination / "fill.png"))
            page.bring_to_front()
            page.evaluate(
                """() => document.body.insertAdjacentHTML('beforeend','<div>Hiring manager <a href="https://www.linkedin.com/in/example-contact">Recruiter</a></div>')"""
            )
            side.evaluate("document.getElementById('match').click()")
            side.wait_for_selector("#insights strong", timeout=6000)
            assert side.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert page.locator("jobhack-affinity").count() == 1
            page.evaluate("history.pushState({},'', '/jobs?currentJobId=4322')")
            side.wait_for_selector("#insights strong", state="detached", timeout=6500)
            page.wait_for_selector("jobhack-affinity", state="detached", timeout=6500)
            assert not side.is_visible("#tailor")
            page.evaluate("""() => {
              const node=document.querySelector('script[type="application/ld+json"]');
              window.fixture=node.textContent;
              node.textContent=JSON.stringify({"@type":"JobPosting",title:"Second role",hiringOrganization:{name:"Second employer"},description:"A different description for a developer who uses Python and SQL."});
            }""")
            side.evaluate("document.getElementById('match').click()")
            side.wait_for_selector("#insights b:has-text('Second role')", timeout=6500)
            assert "Sample Games" not in side.inner_text("#insights")
            page.evaluate("""() => {
              document.querySelector('script[type="application/ld+json"]').textContent=window.fixture;
              history.pushState({},'', '/jobs?currentJobId=4321&token=private#ignore')
            }""")
            print("Second job in the same tab dropped the prior badge, score and file.")
            side.close()
            page.bring_to_front()
            press("match")
            panel.wait_for_selector("#insights strong")
            assert page.locator("jobhack-affinity").count() == 1
            assert panel.locator("#insights a").count() == 1
            with desk.expect_download(timeout=10000) as received:
                press("tailor")
            pdf = received.value
            assert pdf.suggested_filename == "Robin Example - Designer - Resume.pdf", (
                pdf.suggested_filename
            )
            assert pdf.path().read_bytes().startswith(b"%PDF")
            subprocess.run(
                [py, "-c", "from jobpilot.documents import extract;import sys,pathlib;"
                 "t=extract('test.pdf',pathlib.Path(sys.argv[1]).read_bytes());"
                 "assert all(k in t.split('Skills')[-1] for k in ['.NET','Azure','API','JavaScript','React']),t[-170:]",
                 str(pdf.path())], cwd=root,check=True)

            panel.wait_for_selector("#tailor:has-text('Download again')")
            before = desk.evaluate("cards.length")
            with desk.expect_download(timeout=10000) as repeated:
                press("tailor")
            assert pdf.path().read_bytes() == repeated.value.path().read_bytes()
            assert desk.evaluate("cards.length") == before
            assert not page.evaluate("!!window.submitted")
            assert not desk.evaluate("tracked.items.length")
            assert desk.input_value("#plan [name=threshold]") == "73"
            print(
                "Listing badge, public hiring profile, tailored download and filename verified."
            )
            press("capture")
            desk.wait_for_selector(".importNote", timeout=4500)
            assert desk.input_value("#manual [name=title]") == "Designer"
            assert desk.input_value("#manual [name=company]") == "Sample Games"
            assert desk.input_value("#manual [name=location]") == "Brazil"
            assert desk.input_value("#manual [name=mode]") == "Remoto"
            assert (
                desk.input_value("#manual [name=url]")
                == "https://application.example.org/jobs?currentJobId=4321"
            )
            desc = desk.input_value("#manual [name=text]")
            assert (
                all(
                    s in desc
                    for s in ("Plan & improve", "Unity, C#", "3500", "6000", "MONTH")
                )
                and "ignored" not in desc
            )
            assert not desk.evaluate("tracked.items.length")
            desk.click('dialog [data-action="close"]')
            page.evaluate("""() => {
               document.querySelector('script[type="application/ld+json"]').textContent=JSON.stringify([{ "@type":"JobPosting","title":"QA" },{"@type":"JobPosting","title":"Engineer"}])
            }""")
            page.bring_to_front()
            press("capture")
            panel.wait_for_selector("#notice:has-text('Several jobs')")
            assert not desk.is_visible("dialog")
            page.evaluate("""() => {
               document.querySelector('script[type="application/ld+json"]').textContent='malformed';
               document.body.innerHTML='<main><h1>Developer</h1><div class="company-name">Sample Labs</div><div class="job-location">Porto</div><div class="job-description"><p>Build and test apps in the cloud.</p><form>ignore private form</form></div></main>';
            }""")
            page.bring_to_front()
            press("capture")
            desk.wait_for_selector("#manual", timeout=4500)
            assert desk.input_value("#manual [name=company]") == "Sample Labs"
            assert (
                desk.input_value("#manual [name=text]")
                == "Build and test apps in the cloud."
            )
            assert desk.input_value("#manual [name=title]") == "Developer"
            prompts = []

            def replace_fixture(dialog):
                prompts.append(dialog.message)
                dialog.accept()

            desk.once("dialog", replace_fixture)
            desk.click("#manual button.primary")
            desk.wait_for_selector(".briefDock", timeout=6500)
            assert len(prompts) == 1 and "Replace" in prompts[0]
            assert desk.evaluate(
                'tracked.items.length===1 && activeJob.company==="Sample Labs"'
            )
            desk.click("dialog [data-action=adapt]")
            desk.wait_for_selector("#paper-draft[data-state=ok]", timeout=7500)
            print(
                "Full import, ambiguity, HTML fallback, saved job and live draft passed."
            )
            desk.reload()
            desk.wait_for_selector("html[data-jobhack-desk]")
            panel.wait_for_function("previous => !!localStorage.desk && JSON.parse(localStorage.desk).instance !== previous", arg=link["instance"], timeout=8000)
            page.bring_to_front()
            press("startDesk")
            desk.wait_for_function("() => document.visibilityState === 'visible'",timeout=3500)
            panel.wait_for_selector("#pilot:has-text('Sending off')")
            assert panel.evaluate("JSON.parse(localStorage.desk).id") == link["id"]
            previous_url = desk.url
            desk.close()
            panel.wait_for_function("() => !localStorage.desk", timeout=4000)
            panel.wait_for_selector("#signal:has-text('Disconnected')")
            print("Pairing survived reload, Open focused the app, closing cleared the connection.")
            app.terminate()
            app.wait(timeout=10)
            app = subprocess.Popen(
                [os.getenv("JOBHACK_PYTHON", sys.executable), "app.py", "--test", db],
                cwd=folder.parent,stdout=subprocess.PIPE,text=True,
            )
            desk = ctx.new_page()
            desk.goto(app.stdout.readline().strip())
            assert previous_url != desk.url
            desk.wait_for_selector("html[data-jobhack-desk]")
            panel.wait_for_selector("#pilot:has-text('Sending off')",timeout=7500)
            assert panel.evaluate("JSON.parse(localStorage.desk).origin")==desk.evaluate("location.origin")
            assert panel.evaluate("JSON.parse(localStorage.desk).id") != link["id"]
            page.bring_to_front()
            press("match")
            panel.wait_for_selector("#insights strong",timeout=7000)
            press("pair")
            panel.wait_for_function("() => !localStorage.fillKey && !localStorage.desk")
            desk.reload()
            desk.wait_for_selector("html[data-jobhack-desk]")
            assert not panel.evaluate("localStorage.desk")
            print("New desktop port and tab reconnected without host permissions. Disconnect persisted.")
        finally:
            app.terminate()
            app.wait(timeout=10)
    finally:
        ctx.close()
