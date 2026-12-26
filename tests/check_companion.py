"""Disposable end-to-end browser checks for URL import, locale bases and pilot controls."""

from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import os

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
setup = r"""
import sys,time
from jobpilot import public_web, service
from jobpilot.matching import analyze
from jobpilot.sources import listing
from datetime import date,timedelta
from app import main
def response(url):
 time.sleep(1.5)
 return url,'<html><body><h1>Data Engineer</h1><div class="company-name">Paper Studio</div><main>Join our team. We are looking for an engineer with experience in SQL, Python and Java. Our team works remotely and builds tools with Azure.</main></body></html>'
public_web.read=response
s=service.Service(sys.argv[-1])
s.action("language",dict(lang="pt"))
s.action("resume",dict(text="Alex Costa\nalex@example.org\nResumo profissional\nAtuação em sistemas para equipes de dados e auditoria.\nHabilidades\nPython",language="pt"))
with s.connection() as db:
 db.execute("DELETE FROM boards")
 db.execute("INSERT INTO boards(id,name,error) VALUES(?,?,?)",("web:https://jobs.example.org/very-long-query-string?category=all&department=sales","A long example company for responsive layout","Sem conexão ou resposta incompatível"))
 db.execute("INSERT INTO reports(at,data) VALUES('2026-01-01',?)",('{"rows":[],"errors":[],"mode":"sync","scanned":3,"sent":0}',))
 jobs=[analyze(listing("lever:demo",name,"Data Engineer","Brazil","Responsibilities include SQL and Python. We are looking for team members with experience building apps in Java.","https://example.org/"+str(i),"Remoto")) for i,name in enumerate(["Example Data","River Labs","Telescope","Orbit Labs"])]
 s.save_jobs(db,jobs)
 for i in range(2):
  db.execute("INSERT OR IGNORE INTO milestones VALUES(?,?,20)",(str(date.today()-timedelta(days=i)),"practice"))
s.action("track",dict(id=jobs[0]["id"],status="Entrevista"))
main()
"""
with TemporaryDirectory() as temp, sync_playwright() as pw:
    work = Path(os.environ.get("JOBHACK_SHOTS", temp))
    work.mkdir(exist_ok=True, parents=True)
    app = subprocess.Popen(
        [os.getenv("JOBHACK_PYTHON", sys.executable), "-c", setup, "--test", temp],
        cwd=root,
        stdout=subprocess.PIPE,
        text=True,
    )
    browser = pw.chromium.launch(channel="chromium", headless=True)
    try:
        p = browser.new_page(viewport={"width": 1360, "height": 840})
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.set_default_timeout(7000)
        p.goto(app.stdout.readline().strip())
        p.wait_for_selector("#search")

        def action(key):
            p.locator(f'[data-action="{key}"]:visible').first.click()

        def nav(key):
            place = p.evaluate("v => places().findIndex(x => x[1].some(y => y[0] === v))", key)
            p.click(f"#nav button:nth-child({place + 1})")
            if p.evaluate("view") != key:
                p.click('#subnav [data-id="' + key + '"]')

        for w in [1360, 1230, 1080, 970, 390]:
            p.set_viewport_size({"width": w, "height": 840})
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"), w
            if w > 965:
                assert p.evaluate(
                    """()=>document.querySelector('.mast').getBoundingClientRect().right+2>=document.querySelector('.mast .tools').getBoundingClientRect().right"""
                ), w
        p.set_viewport_size({"width": 1360, "height": 840})
        assert p.is_visible(".recs")
        nav("track")
        action("atlas-open")
        p.wait_for_selector(".planet")
        p.locator("dialog").screenshot(path=str(work / "atlas.png"))
        p.fill("#atlasFilter", "Telescope")
        p.wait_for_selector(".atlasJobs h3:has-text('Telescope')")
        action("close")
        nav("sources")
        for w in (1300, 390):
            p.set_viewport_size({"width": w, "height": 840})
            btn = p.locator(".sourceRemove").first
            assert btn.evaluate("""el=>{const r=el.getBoundingClientRect(), s=el.closest('.sourceRow').getBoundingClientRect();
             return el.innerText.includes('Remover')&&el.scrollWidth<=el.clientWidth+1&&r.right<=s.right+1&&r.bottom<=s.bottom+1&&r.left>=0&&r.right<=innerWidth}""")
            p.locator(".sourceRow").first.screenshot(path=str(work / f"row{w}.png"))
        p.set_viewport_size({"width": 1360, "height": 840})
        action("manual")
        p.fill("#manual [name=url]", "https://jobs.example.org/one")
        p.click("#manual .primary")
        p.wait_for_selector(".importTask.wait")
        nav("cv")
        p.fill("#cvText", "unsaved text")
        p.wait_for_selector(".importTask.done")
        assert p.input_value("#cvText") == "unsaved text"
        p.evaluate("document.querySelector('#cvText').value=state.resume")
        p.reload()
        p.wait_for_selector(".importTask.done:has-text('Data Engineer')")
        assert p.locator(".importTask").count() == 1
        nav("cv")
        print("Completed import survived a tab reload.")
        action("inbox-open")
        p.wait_for_selector(".localeHint.different")
        assert p.locator(".localeHint").first.inner_text().lower().find("inglês") >= 0
        action("close")
        action("locale-new")
        p.select_option("#baseLocale select[name=language]", "en")
        p.fill(
            "#baseLocale textarea",
            "Alex Costa\nalex@example.org\nSummary\nData engineer with experience building internal platforms.\nSkills\nSQL, Python",
        )
        p.click("#baseLocale button.primary")
        p.wait_for_selector(".localeLine:has-text('Inglês')")
        nav("track")
        p.locator("[data-job]").filter(has_text="Paper Studio").first.click()
        p.wait_for_selector("#briefCV")
        assert p.input_value("#briefCV") != "0"
        action("adapt")
        p.wait_for_selector("#draft")
        assert "Data engineer with experience" in p.input_value("#draft")
        with p.expect_download() as sent:
            action("pdf")
        assert (
            sent.value.suggested_filename == "Alex Costa - Data Engineer - Resume.pdf"
        )
        action("close")
        nav("auto")
        p.click("#routines > summary")
        action("pilot-start")
        assert p.input_value("#cadence") == "daily"
        assert not p.is_checked("#plan input[name=send]")
        assert p.input_value("#plan input[name=goal]") == "50"
        action("settings")
        p.click('button[data-id="lite"]')
        p.wait_for_selector(
            "body.quiet[data-performance=lite]:not(.focusMode)", state="attached"
        )
        p.click('button[data-id="full"]')
        p.wait_for_selector("body:not(.quiet):not(.focusMode)", state="attached")
        action("close")
        p.evaluate("seasonPanel()")
        p.select_option("#goalBook select", "practice")
        p.fill("#goalBook [name=practice]", "2")
        p.click("#goalBook button.primary")
        from datetime import date

        if date.today().day >= 2:
            p.wait_for_selector('[data-action="medal"]')
            action("medal")
            p.wait_for_selector('body[data-specialty="practice"]', state="attached")
        assert not errors, errors
        print(
            "Desktop and mobile source layout, map, interviews, background import, language routing, PDF filename, pilot, presets and season passed."
        )
    finally:
        browser.close()
        app.terminate()
        app.wait(timeout=10)
