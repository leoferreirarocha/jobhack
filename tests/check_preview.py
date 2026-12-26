"""Offline benchmark and browser workflow for the parallel preview."""

from pathlib import Path
import os
from tempfile import TemporaryDirectory
import subprocess
import sys
import time
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
setup = r"""
from app import main
import sys
from jobpilot.service import Service
from jobpilot.matching import analyze
from jobpilot.sources import listing
s=Service(sys.argv[-1])
s.action("resume",dict(text="Alex Example\nalex@example.org\nSummary\nI build interactive applications.\nExperience\nAnalyst | Demo | 2021-2022\n- Tested reporting features with Python.\nSkills\nPython",language="en"))
with s.connection() as db:
    db.execute("DELETE FROM boards")
    job=analyze(listing("lever:demo","Sample","Software Tester","Brazil","Required skills: SQL, Python, Docker, Power BI. Experience with dashboards. We are looking for a QA analyst.","https://example.org/jobs/0","Remoto"))
    batch=[]
    for n in range(3001):
        batch.append(job|dict(id=str(n),title=("Data Analyst" if n%2 else "Software Tester"),text=job["text"]+("\nBuild and document reports."*(n%9)),company="Sample "+str(n),url="https://example.org/jobs/"+str(n),pay=n))
    s.save_jobs(db,batch)
main()
"""
with TemporaryDirectory() as temp, sync_playwright() as pw:
    app = subprocess.Popen(
        [os.getenv("JOBHACK_PYTHON", sys.executable), "-c", setup, "--test", temp],
        cwd=root,
        stdout=subprocess.PIPE,
        text=True,
    )
    browser = pw.chromium.launch(channel="chromium", headless=True)
    try:
        p = browser.new_page(viewport=dict(width=1280, height=800))
        p.set_default_timeout(12000)
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        url = app.stdout.readline().strip()
        start = time.perf_counter()
        p.goto(url)
        p.wait_for_selector(".card[data-job]")
        elapsed = round(1000 * (time.perf_counter() - start))
        first = p.evaluate(
            """()=>({total:result.items.length, deferred:result.items.filter(j=>j.deferred).length,heapMB:Math.round(performance.memory.usedJSHeapSize/1048576),bytes:performance.getEntriesByType("resource").filter(r=>r.name.endsWith("/api/search")).map(r=>r.encodedBodySize)})"""
        )
        print("firstCardMs", elapsed, first, flush=True)
        assert first["deferred"] == 2969
        p.locator("#search [name=roles]").fill("Software Tester")
        print(
            "nextFrameMs",
            p.evaluate(
                "()=>new Promise(ok=>{const start=performance.now();requestAnimationFrame(()=>ok(Math.round(performance.now()-start)))})"
            ),
        )
        p.select_option(
            "#sort",
            label="Highest pay"
            if "Highest pay" in p.locator("#sort").inner_text()
            else p.locator("#sort option").last.inner_text(),
        )
        p.locator(".card[data-job='3000']").first.wait_for()
        assert p.locator(".card").first.get_attribute("data-job")=="3000"
        p.locator("[data-action=more]").first.click()
        p.locator(".card[data-job]").nth(31).wait_for(state="attached")
        p.locator("[data-action=more]").first.click()
        p.locator(".card[data-job]").nth(47).wait_for(state="attached")
        p.locator(".card [data-action=detail]").first.click()
        p.wait_for_selector(".briefDock")
        assert "?view=job" in p.url
        p.locator("dialog .briefDock [data-action=adapt]").click()
        p.wait_for_selector("#paper-draft[data-state=ok]")
        assert "?view=edit" in p.url
        draft = p.input_value("#draft")
        assert all(k in draft.split("Skills")[-1] for k in ("Python", "SQL", "Docker", "Power BI"))
        assert p.locator(".draftDesk details:has(#confirmSkills) summary").inner_text().startswith("In the PDF")

        p.locator(".draftDesk details:has(#confirmSkills) summary").click()
        p.locator(".draftDesk [data-skill]").first.check()
        p.click("#confirmSkills")
        p.locator(".draftDesk [data-skill]:checked").wait_for(state="detached")
        assert p.evaluate("state.expertise.length===1")
        assert p.input_value("#draft") == draft
        assert p.evaluate("!JSON.parse(document.querySelector('#draft').dataset.autoSkills).includes(state.expertise[0])")
        p.fill("#draft", p.input_value("#draft") + "\nTest note")
        p.go_back()
        p.wait_for_selector("[data-action=resume-edit]")
        p.click("[data-action=resume-edit]")
        assert p.input_value("#draft").endswith("Test note")
        p.click("[data-pane=compare]")
        p.wait_for_selector("#original .changed")
        p.click("[data-pane=pdf]")
        p.wait_for_selector("#paper-draft[data-state=ok]")
        p.click("dialog [data-action=saveVersion]")
        p.wait_for_selector("#editReceipt:has-text('Saved locally')")
        p.click("[data-pane=split]")
        p.wait_for_selector("#savedNote .deleteDocument")
        p.click("dialog [data-action=close]")
        assert p.input_value("#search [name=roles]") == "Software Tester"
        p.click(".moreTools summary")
        p.click("[data-action=sectors]")
        p.wait_for_selector("dialog .inlineReview summary")
        p.click("dialog [data-action=close]")
        p.click("#subnav [data-id=market]")
        p.locator(".inlineReview > summary").first.click()
        p.wait_for_selector(".inlineReview details summary")
        p.click("#nav [data-id=auto]")
        p.click("#routines > summary")
        p.wait_for_selector("#queueCounts .chips")
        p.click("[data-action=pilot-start]")
        assert p.is_visible("#planChanges")
        assert not p.is_checked("[name=send]")
        for w in [1280, 960, 640, 390, 320]:
            p.set_viewport_size({"width": w, "height": 800})
            p.wait_for_timeout(300)
            assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"), w
        assert not errors, errors
        print(
            "Paging, sorting, profession scope, skill review, draft return, PDF, market and local pilot summary passed."
        )
    finally:
        browser.close()
        app.terminate()
        app.wait(timeout=12)
