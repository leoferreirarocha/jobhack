"""Link import and companion actions, separate from email delivery and schedules."""

from . import (
    archive,
    fit,
    importer,
    knowledge,
    languages,
    optimizer,
    progress,
    searchlab,
    signals,
    workkit,
)
from .matching import analyze, terms
from .documents import MAX_TEXT, export_pdf
from .sources import listing

ACTIONS = {
    "importLink",
    "inspectListing",
    "extensionDraft",
    "connectURL",
    "setBaseLanguage",
    "fileName",
}


def keep_import(service, db, job, track=True):
    # A normalized public URL can already be tracked under a different provider.
    link = signals.url_key(job["url"])
    if track:
        progress.award(db, "save")
        existing = db.execute(
            "SELECT id,json_extract(body,'$.url') FROM jobs WHERE (active>0 OR id IN (SELECT id FROM track)) AND json_extract(body,'$.url') LIKE ?",
            (job["url"].split("?", 1)[0].rstrip("/") + "%",),
        )
        for row in existing:
            if link and signals.url_key(row[1]) == link and row[0] != job["id"]:
                db.execute(
                    "INSERT OR IGNORE INTO track VALUES(?,'Salva','','')", (row[0],)
                )
                return dict(
                    id=row[0],
                    title=job["title"],
                    company=job["company"],
                    duplicate=signals.duplicate(job, signals.history(db)),
                )
    if job["source"] == "manual":
        service.save_jobs(db, [job])
    if track:
        db.execute("INSERT OR IGNORE INTO track VALUES(?,'Salva','','')", (job["id"],))
    return dict(
        id=job["id"],
        title=job["title"],
        company=job["company"],
        duplicate=signals.duplicate(job, signals.history(db)),
    )


def from_page(data, now):
    j = analyze(
        listing(
            "manual",
            data.get("company") or "—",
            data["title"],
            data.get("location", ""),
            data["text"],
            data["url"],
            data.get("mode", ""),
            now(),
        )
    )
    j["publicLinks"] = data.get("publicLinks", [])[:30]
    if not j["text"]:
        raise ValueError("unreadable")
    return j


def inspect(service, db, job):
    code = languages.posting(job)
    active = service.get(db, "equipped", 0)
    selected = active or languages.bases(service, db).get(code, 0)
    extra = knowledge.extra_terms(
        terms(service.get(db, "profile", {}).get("extra", "")),
        knowledge.profile(service, db),
    )
    docs = optimizer.library(service, db, {selected})
    if selected not in docs:
        selected = 0 if 0 in docs else None
    body = docs.get(selected, "")
    market = fit.priorities(job, extra)
    score = (
        searchlab.score(
            searchlab.vector(body, workkit.equipped(service, db), extra), market
        )
        if body
        else None
    )
    doc_lang = next(
        (k for k, v in languages.bases(service, db).items() if v == selected),
        languages.document(body),
    )
    return dict(
        score=score,
        sourceNum=selected,
        postingLang=code,
        docLang=doc_lang,
        contacts=signals.contacts(job),
        duplicate=signals.duplicate(job, signals.history(db)),
    )


def action(service, cmd, data, now):
    if cmd == "importLink":
        job = analyze(importer.fetch(data["url"])[0])
        with service.connection() as db:
            return keep_import(service, db, job)
    if cmd == "inspectListing":
        job = from_page(data, now)
        with service.connection() as db:
            return inspect(service, db, job)
    if cmd == "extensionDraft":
        job = from_page(data, now)
        with service.connection() as db:
            result = inspect(service, db, job)
            if result["sourceNum"] is None:
                raise ValueError("Add a resume first.")
            saved = keep_import(service, db, job, track=False)
        return service.action(
            "draft",
            {"id": saved["id"], "skillsOnly": True, "sourceNum": result["sourceNum"]},
        )
    if cmd == "connectURL":
        provider, slug = importer.board(data["url"].strip())
        return service.action(
            "board",
            dict(
                provider=provider,
                slug=slug,
                name=data.get("name", "")
                or (slug.split("/")[2] if provider == "web" else slug),
            ),
        )
    if cmd == "setBaseLanguage":
        with service.connection() as db:
            num = data.get("num")
            code = data["language"]
            if data.get("text", "").strip():
                body = data["text"].strip()
                if len(body) > MAX_TEXT or code not in languages.TOKENS:
                    raise ValueError("Check resume and language.")
                style = progress.options(service.get(db, "settings", {}))["style"]
                job = dict(
                    id="role:base-" + code, company="", title="Base · " + code.upper()
                )
                num = archive.record(
                    db, job, body, style, export_pdf(body, style), now(), "save"
                )
            return languages.designate(service, db, code, num)
    if cmd == "fileName":
        with service.connection() as db:
            if data.get("num"):
                row = archive.lookup(db, data["num"])
                body, title = row["body"], row["title"]
            else:
                body, title = data["text"], data.get("title", "")
            n = int(data.get("num") or 0)
            code = (
                next(
                    (k for k, v in languages.bases(service, db).items() if v == n), None
                )
                if n
                else None
            )
            return dict(
                name=languages.filename(
                    body,
                    title,
                    code
                    or languages.document(body)
                    or service.get(db, "language", "en"),
                )
            )
