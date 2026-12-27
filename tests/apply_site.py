"""Fictitious portals served inside the test browser. Nothing leaves this computer:
every request of the context is answered here or refused."""

import json
import re
from pathlib import Path
from urllib.parse import urlsplit

PAGES = Path(__file__).parent / "apply_fixtures"
UUID = "0f0e0d0c-1111-4222-8333-444455556666"
LINKS = {
    "greenhouse": "https://boards.greenhouse.io/acme/jobs/4001234",
    "lever": f"https://jobs.lever.co/acme/{UUID}",
    "ashby": f"https://jobs.ashbyhq.com/acme/{UUID}",
    "workable": "https://apply.workable.com/acme/j/ABCD123456/",
    "gupy": "https://acme.gupy.io/jobs/778899",
    "generic": "https://careers.example.org/jobs/unity-developer",
    "embed": "https://studio.example.org/careers?gh_jid=4005678",
    "steps": "https://steps.example.org/apply",
    "person": "https://hr.example.org/apply",
}
FILES = {
    r"^boards\.greenhouse\.io/acme/jobs/4001234$": "greenhouse.html",
    r"^boards\.greenhouse\.io/embed/job_app": "greenhouse.html",
    r"^jobs\.lever\.co/acme/[^/]+/apply$": "lever.html",
    r"^jobs\.lever\.co/acme/[^/]+/thanks$": "lever_thanks.html",
    r"^jobs\.ashbyhq\.com/acme/": "ashby.html",
    r"^apply\.workable\.com/acme/j/": "workable.html",
    r"^acme\.gupy\.io/jobs/": "gupy.html",
    r"^acme\.gupy\.io/candidates/application": "gupy_steps.html",
    r"^login\.gupy\.io": "gupy_login.html",
    r"^careers\.example\.org/jobs/": "generic.html",
    r"^careers\.example\.org/form": "generic_form.html",
    r"^studio\.example\.org/careers": "embed.html",
    r"^steps\.example\.org/apply": "steps.html",
    r"^hr\.example\.org/apply": "person.html",
}


class Site:
    def __init__(self):
        self.posts = []
        self.visits = []
        self.answers = {}  # (method, pattern): (status, headers, body) or callable
        self.flags = {}
        self.blocked = []

    def __call__(self, context):
        context.route("**/*", self.handle)

    def on(self, method, pattern, status=200, body="", headers=None, times=None):
        self.answers[(method, pattern)] = [status, headers or {}, body, times]

    def handle(self, route):
        request = route.request
        parts = urlsplit(request.url)
        target = parts.netloc + parts.path
        for (method, pattern), row in self.answers.items():
            if method == request.method and re.search(pattern, target) and row[3] != 0:
                if row[3]:
                    row[3] -= 1
                if row[0] == "abort":
                    if method != "GET":
                        self.posts.append((target, request.post_data_buffer or b""))
                    return route.abort(row[2] or "failed")
                if method != "GET":
                    self.posts.append((target, request.post_data_buffer or b""))
                return route.fulfill(status=row[0], headers={"content-type": "text/html"} | row[1], body=row[2])
        if request.method != "GET":
            self.posts.append((target, request.post_data_buffer or b""))
            if target.startswith("login.gupy.io"):
                return route.fulfill(status=200, body="{}")
            return route.fulfill(status=200, headers={"content-type": "application/json"}, body=json.dumps(dict(ok=True)))
        for pattern, name in FILES.items():
            if re.search(pattern, target):
                self.visits.append(request.url)
                body = (PAGES / name).read_text("utf8").replace("/*FLAGS*/", "window.FLAGS=" + json.dumps(self.flags) + ";")
                return route.fulfill(status=200, headers={"content-type": "text/html; charset=utf-8"}, body=body)
        if request.resource_type == "document":
            self.visits.append(request.url)
        self.blocked.append(request.url)
        return route.abort()

    def sent(self, pattern=""):
        return [p for p in self.posts if re.search(pattern, p[0])]
