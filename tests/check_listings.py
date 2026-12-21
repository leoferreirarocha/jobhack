"""Offline reader contract. Each document is local HTML with an intercepted URL."""

from pathlib import Path
from playwright.sync_api import sync_playwright

reader = (Path(__file__).resolve().parents[1] / "extension/posting.js").read_text(
    encoding="utf-8"
)
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chromium", headless=True)
    page = browser.new_page()
    page.route(
        "**/*",
        lambda r: r.fulfill(
            content_type="text/html; charset=utf-8", body="<html></html>"
        ),
    )
    for index in range(20):
        single = index % 2 == 0
        closed = index % 3 == 0
        pt = index % 4 < 2
        desc = (
            "Test software and design automated checks. Python and Java are required. "
            * 3
        )
        number = str(5000000 + index)
        path = (
            "view/developer-" + number if single else "search/?currentJobId=" + number
        )
        page.goto("https://www.linkedin.com/jobs/" + path)
        title = "Quality Analyst " + str(index)
        tag = ["h1", "p", "a", "span", "h2"][index % 5]
        if not single:
            tag = "a"
        heading = "Sobre a vaga" if pt else "About the job"
        status = (
            (
                "Não aceita candidaturas agora"
                if pt
                else "No longer accepting applications"
            )
            if closed
            else "Apply"
        )
        page.set_content(f"""<title>{title + " | Sample | LinkedIn" if single else "Jobs | LinkedIn"}</title>
        <main><aside><h1>Jobs</h1><a href="/jobs/view/987">Other</a></aside>
        <article><div><a href="/company/sample/">Sample</a><{tag} href="/jobs/view/{number}/">{title}</{tag}>
        <p>Brasil · 4 days ago</p><p>Remoto</p><p>{status}</p></div>
        <section><h2>{heading}</h2><p>{desc}</p><h3>Similar jobs</h3><p>Other job</p></section></article></main>""")
        out = page.evaluate("(" + reader + ")()")
        assert out and out.get("title") == title and out["company"] == "Sample", (
            index,
            out,
        )
        assert (
            out["closed"] == closed
            and out["mode"] == "Remoto"
            and out["location"] == "Brasil"
        ), (index, out)
        assert out["text"] == desc.strip() and out["url"].endswith(
            "/" + number + "/"
        ), (index, out)
        page.evaluate(
            "getSelection().selectAllChildren(document.querySelector('section p'))"
        )
        clip = page.evaluate("(" + reader + ")(true)")
        assert (
            clip["title"] == title
            and clip["company"] == "Sample"
            and clip["url"] == out["url"]
        )
    page.goto("https://www.linkedin.com/jobs/view/456789/")
    page.set_content(
        f"""<title>Tester na empresa Sample — Brasil | LinkedIn Jobs</title><main><h1>Tester</h1><div><p>{desc}</p></div><h2>Vagas semelhantes</h2>Other role</main>"""
    )
    public = page.evaluate("(" + reader + ")()")
    assert (
        public["title"] == "Tester"
        and public["company"] == "Sample"
        and public["text"] == desc.strip()
    ), public
    page.set_content(
        """<script type="application/ld+json">{"@type":"JobPosting","title":"Tester","description":"Design software tests&lt;br&gt;&lt;em&gt;with Python and Java&lt;/em&gt;"}</script>"""
    )
    assert (
        page.evaluate("(" + reader + ")()")["text"]
        == "Design software tests\nwith Python and Java"
    )
    page.set_content(
        "<title>Tester | Sample | LinkedIn</title><main><h1>Tester</h1></main>"
    )
    assert page.evaluate("(" + reader + ")()")["error"] == "unreadable"
    page.evaluate(
        "document.querySelector('main').insertAdjacentHTML('beforeend','<section><h2>About the job</h2><p>Required skills: Python, C# and Unity. This role involves maintaining software.</p></section>')"
    )
    assert "Python" in page.evaluate("(" + reader + ")()")["text"]
    page.goto("https://example.org/jobs/role")
    for tag in ["p", "a", "h2"]:
        page.set_content(
            f"<main><h1>Find jobs</h1><{tag}>Data Engineer</{tag}><p>Requirements: SQL and experience building dashboards</p><h2>Similar jobs</h2><p>Other</p></main>"
        )
        data = page.evaluate("(" + reader + ")()")
        assert data["title"] == "Data Engineer" and "Other" not in data["text"]
    browser.close()
    print(
        "20 individual/search layouts, selected snippets, closure, late content, public title, encoded text and 3 fallback headings passed."
    )
