"""Optional official APIs. They need a credential issued by the employer, so most
candidates never configure one and the browser handles everything.

Only providers whose API also returns the questions of the posting are used here.
Lever does not list custom questions and the Gupy request body is not public enough
to be relied on: both stay in the browser."""

import base64
import json
import urllib.error
import urllib.request
from uuid import uuid4

from ..matching import fold
from . import browser, store
from .answers import Answer, Pending, Skip

PROVIDERS = ("greenhouse", "ashby", "workable")


class Unusable(Exception):
    """Refused before anything was accepted. The browser takes over."""


def key(service, db, platform, org):
    if platform not in PROVIDERS or not org:
        return ""
    sealed = service.get(db, "applyApis", {}).get(platform + ":" + org.lower())
    return store.unseal(sealed) if sealed else ""


def configure(service, db, platform, org, value):
    if platform not in PROVIDERS or not org.strip() or len(value) > 500:
        raise ValueError("Check the API settings.")
    rows = service.get(db, "applyApis", {})
    name = platform + ":" + org.strip().lower()
    if value.strip():
        rows[name] = store.seal(value.strip())
    else:
        rows.pop(name, None)
    service.put(db, "applyApis", rows)
    return sorted(rows)


def request(method, url, headers, body=None):
    """(status, headers, bytes). Raises OSError when there is no answer."""
    call = urllib.request.Request(url, data=body, method=method, headers=headers | {"User-Agent": "JobHack"})
    try:
        with urllib.request.urlopen(call, timeout=40) as reply:
            return reply.status, dict(reply.headers), reply.read(2_000_000)
    except urllib.error.HTTPError as err:
        return err.code, dict(err.headers), err.read(20_000)


def basic(secret):
    return {"Authorization": "Basic " + base64.b64encode((secret + ":").encode()).decode()}


def multipart(fields, files):
    edge = "jobhack" + uuid4().hex
    out = []
    for name, value in fields:
        out.append(f'--{edge}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    for name, doc in files:
        clean = doc["name"].replace('"', "")
        out.append(f'--{edge}\r\nContent-Disposition: form-data; name="{name}"; filename="{clean}"\r\nContent-Type: application/pdf\r\n\r\n'.encode() + doc["pdf"] + b"\r\n")
    out.append(f"--{edge}--\r\n".encode())
    return b"".join(out), {"Content-Type": "multipart/form-data; boundary=" + edge}


def field(name, label, kind, required, choices=()):
    return dict(name=name, id=name, label=label, type=kind, required=bool(required), options=[str(c[0]) for c in choices], values=[c[1] for c in choices], limits={}, description="", accept="", value="")


# ------------------------------------------------------------------ providers


def greenhouse_read(org, ident, secret, call):
    data = get(call, f"https://boards-api.greenhouse.io/v1/boards/{org}/jobs/{ident}?questions=true", {})
    kinds = dict(input_text="text", textarea="textarea", input_file="file", multi_value_single_select="select", multi_value_multi_select="multiselect")
    out = []
    for q in data.get("questions") or []:
        rows = [f for f in q.get("fields") or [] if f.get("type") in kinds]
        # Resume and letter offer a file and a text version of the same answer.
        first = next((f for f in rows if f["type"] == "input_file"), rows[0] if rows else None)
        if first is None:
            if q.get("required"):
                raise Unusable("question")
            continue
        out.append(field(first["name"], q["label"], kinds[first["type"]], q.get("required"), [(v["label"], v["value"]) for v in first.get("values") or []]))
    if data.get("compliance") or data.get("demographic_questions") or data.get("data_compliance"):
        # Extra blocks with their own rules are shown correctly only on the page.
        raise Unusable("compliance")
    return out


def greenhouse_send(org, ident, secret, rows, files, call):
    body, headers = multipart([(f["name"], v) for f, a in rows for v in plain(f, a)], [(f["name"], d) for f, d in files])
    return call("POST", f"https://boards-api.greenhouse.io/v1/boards/{org}/jobs/{ident}", headers | basic(secret), body)


def ashby_read(org, ident, secret, call):
    data = get(call, "https://api.ashbyhq.com/jobPosting.info", basic(secret), dict(jobPostingId=ident))
    kinds = dict(String="text", Email="email", LongText="textarea", File="file", Phone="tel", Number="number", Date="date", Boolean="select", ValueSelect="select", MultiValueSelect="multiselect")
    out = []
    form = (data.get("results") or {}).get("applicationFormDefinition") or {}
    for section in form.get("sections") or []:
        for row in section.get("fields") or []:
            f = row.get("field") or {}
            if f.get("type") not in kinds:
                if row.get("isRequired"):
                    raise Unusable("question")
                continue
            choices = [("Yes", True), ("No", False)] if f["type"] == "Boolean" else [(v["label"], v["value"]) for v in f.get("selectableValues") or []]
            out.append(field(f["path"], f.get("title") or "", kinds[f["type"]], row.get("isRequired"), choices))
    return out


def ashby_send(org, ident, secret, rows, files, call):
    sent = []
    for f, a in rows:
        values = plain(f, a, raw=True)
        sent.append(dict(path=f["name"], value=values if f["type"] == "multiselect" else float(values[0]) if f["type"] == "number" else values[0]))
    parts = []
    for i, (f, _) in enumerate(files):
        sent.append(dict(path=f["name"], value=f"file_{i}"))
    parts = [(f"file_{i}", d) for i, (_, d) in enumerate(files)]
    body, headers = multipart([("jobPostingId", ident), ("applicationForm", json.dumps(dict(fieldSubmissions=sent)))], parts)
    status, head, raw = call("POST", "https://api.ashbyhq.com/applicationForm.submit", headers | basic(secret), body)
    if status == 200 and not parse(raw).get("success"):
        return 422, head, raw
    return status, head, raw


def workable_read(org, ident, secret, call):
    head = {"Authorization": "Bearer " + secret}
    data = get(call, f"https://{org}.workable.com/spi/v3/jobs/{ident}/questions", head)
    out = [field(k, t, y, r) for k, t, y, r in (("firstname", "First name", "text", True), ("lastname", "Last name", "text", True), ("email", "Email", "email", True), ("phone", "Phone", "tel", False), ("resume", "Resume", "file", True))]
    kinds = dict(short_text="text", free_text="textarea", boolean="select", dropdown="select", multiple_choice="multiselect", numeric="number", date="date")
    for q in data.get("questions") or []:
        if q.get("type") not in kinds:
            if q.get("required"):
                raise Unusable("question")
            continue
        choices = [("Yes", True), ("No", False)] if q["type"] == "boolean" else [(c["body"], c["id"]) for c in q.get("choices") or []]
        out.append(field("q:" + str(q["id"]), q["body"], kinds[q["type"]], q.get("required"), choices))
    return out


def workable_send(org, ident, secret, rows, files, call):
    person, answers = {}, []
    for f, a in rows:
        values = plain(f, a, raw=True)
        if not f["name"].startswith("q:"):
            person[f["name"]] = values[0]
        elif f["values"] and isinstance(f["values"][0], bool):
            answers.append(dict(question_key=f["name"][2:], checked=values[0]))
        elif f["values"]:
            answers.append(dict(question_key=f["name"][2:], choices=values))
        else:
            answers.append(dict(question_key=f["name"][2:], body=values[0]))
    for f, d in files:
        person[f["name"]] = dict(name=d["name"], data=base64.b64encode(d["pdf"]).decode())
    person["answers"] = answers
    body = json.dumps(dict(sourced=False, candidate=person)).encode()
    return call("POST", f"https://{org}.workable.com/spi/v3/jobs/{ident}/candidates", {"Authorization": "Bearer " + secret, "Content-Type": "application/json"}, body)


READ = dict(greenhouse=greenhouse_read, ashby=ashby_read, workable=workable_read)
SEND = dict(greenhouse=greenhouse_send, ashby=ashby_send, workable=workable_send)


def parse(raw):
    try:
        data = json.loads(raw or b"{}")
        return data if isinstance(data, dict) else {}
    except ValueError:
        return {}


def get(call, url, headers, body=None):
    if body is not None:
        headers = headers | {"Content-Type": "application/json"}
        body = json.dumps(body).encode()
    try:
        status, head, raw = call("POST" if body else "GET", url, headers, body)
    except OSError:
        raise browser.Temporary("unavailable") from None
    if status == 404:
        raise browser.Closed("closed")
    limit(status, head)
    if status != 200:
        raise Unusable(str(status))
    return parse(raw)


def limit(status, head):
    if status == 429:
        from .queue import retry_after

        raise browser.Limited("rate-limit", after=retry_after({k.lower(): v for k, v in head.items()}.get("retry-after")))


def plain(f, answer, raw=False):
    if f["values"]:
        out = [f["values"][i] for i in answer.indexes]
    else:
        out = [answer.value]
    return out if raw else [str(v) for v in out]


def submit(task, ident, secret, responder, hooks, call=request):
    """Same answers, same document and same evidence as the browser."""
    platform, org, number = task["platform"], ident["org"], ident["id"]
    hooks.state("reading")
    fields = READ[platform](org, number, secret, call)
    hooks.state("answering")
    questions = responder.read(fields)
    rows, files, waiting, kept, log = [], [], [], [], []
    for f, q in zip(fields, questions):
        if f["type"] == "file":
            doc = hooks.file(q.intent, q)
            if doc:
                files.append((f, doc))
                log.append(dict(kind=q.intent, name=doc["name"], digest=doc["digest"], size=doc["size"], version=doc["version"], proof="api"))
                hooks.save(f["name"], q, Answer(doc["name"], doc["name"], "document", "A", q.intent, 1.0, nature="document"))
            elif f["required"]:
                waiting.append(Pending("document-missing", q))
            continue
        found = responder.answer(q, f["required"])
        if isinstance(found, Pending):
            waiting.append(found)
        elif not isinstance(found, Skip):
            rows.append((f, found))
            kept.append((q, found, f["name"]))
            hooks.save(f["name"], q, found)
    if waiting:
        for row in waiting:
            hooks.ask(row)
        raise browser.Review(waiting[0].reason, count=len(waiting))
    from .answers import contradictions

    if contradictions([(q, a) for q, a, _ in kept]):
        raise browser.Review("contradiction")
    hooks.state("validating")
    hooks.before(kept, log)
    hooks.sending()
    try:
        status, head, raw = SEND[platform](org, number, secret, rows, files, call)
    except OSError:
        raise browser.Uncertain("unconfirmed") from None
    if status in (200, 201, 202):
        data = parse(raw)
        found = data.get("id") or (data.get("candidate") or {}).get("id") or ""
        return dict(kind="api", message=browser.redact(str(data.get("status") or data.get("success") or "HTTP " + str(status))), url=task["url"], reference=str(found)[:60], at=store.now(), files=log)
    if status >= 500:
        raise browser.Uncertain("unconfirmed")
    hooks.unsent()
    limit(status, head)
    if status in (401, 403, 404):
        raise Unusable(str(status))
    raise browser.Review("page-error", message=browser.redact(fold(raw.decode("utf-8", "replace"))[:200]))
