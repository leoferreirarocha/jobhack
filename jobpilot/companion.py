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
        old = db.execute("SELECT body FROM jobs WHERE id=?", (job["id"],)).fetchone()
        if old:
            import json, hashlib

            prev = json.loads(old[0])
            changed = any(
                prev.get(k) != job.get(k) for k in ("title", "company", "text")
            )
            if changed and not track:
                job = job | dict(
                    id=hashlib.sha256(
                        (
                            job["id"] + job["title"] + job["company"] + job["text"]
                        ).encode()
                    ).hexdigest()[:24]
                )
            elif changed and (
                len(job["text"]) < len(prev["text"]) * 0.6
                or job["company"] != prev["company"]
                or job["title"] != prev["title"]
            ):
                raise ValueError("changed-listing")
        service.save_jobs(
            db, [job], visibility=1 if track else (1 if old and not changed else 0)
        )
    if track:
        db.execute("INSERT OR IGNORE INTO track VALUES(?,'Salva','','')", (job["id"],))
    return dict(
        id=job["id"],
        title=job["title"],
        company=job["company"],
        duplicate=signals.duplicate(job, signals.history(db)),
    )


def captured(job, now, method, employer=""):
    """An advertiser, platform and end employer are separate claims."""
    from urllib.parse import urlsplit

    domain = urlsplit(job.get("url") or "").hostname or ""
    job.update(
        platform=domain,
        advertiser=job["company"],
        employer=str(employer or "")[:130],
        capturedAt=now(),
        importMethod=method,
    )
    if domain == "linkedin.com" or domain.endswith(".linkedin.com"):
        job["portal"] = True
    return job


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
    j["importMethod"] = data.get("method", "page")
    captured(j, now, j["importMethod"])
    j["publicLinks"] = data.get("publicLinks", [])[:30]
    if not j["text"]:
        raise ValueError("unreadable")
    return j


def inspect(service, db, job):
    import hashlib
    import json

    code = languages.posting(job)
    active = service.get(db, "equipped", 0)
    bases = languages.bases(service, db)
    profile = service.get(db, "profile", {})
    mode = profile.get("affinityMode", "equipped")
    extra = knowledge.extra_terms(
        terms(profile.get("extra", "")), knowledge.profile(service, db)
    )
    all_docs = mode in ("best", "bestLanguage")
    docs = optimizer.library(
        service,
        db,
        None if all_docs else {active, *bases.values()},
        compatible=all_docs,
    )
    market = fit.priorities(job, extra)
    kit = workkit.equipped(service, db) if mode != "base" else []
    sources = {n: searchlab.vector(text, kit, extra) for n, text in docs.items()}
    if mode != "base":
        sources.update(searchlab.posting_vectors(db, docs, kit, extra, job["id"]).get(job["id"], {}))
    current = active if active in docs else next(iter(docs), 0)
    selected = (
        searchlab.choose(mode, current, bases, code, docs, sources, market)
        if docs
        else None
    )
    if selected not in docs:
        selected = None
    body = docs.get(selected, "")
    score = searchlab.score(sources[selected], market) if body else None
    doc_lang = next(
        (k for k, v in languages.bases(service, db).items() if v == selected),
        languages.document(body),
    )
    return dict(
        score=score,
        policy=mode,
        terms=len(market),
        matched=sum(
            bool(searchlab.points(sources.get(selected, {}), key)) for key, _ in market
        ),
        sourceNum=selected,
        revision=hashlib.sha256(
            json.dumps(
                [
                    body,
                    knowledge.profile(service, db),
                    service.get(db, "settings", {}),
                    extra,
                ],
                sort_keys=True,
                default=str,
            ).encode()
        ).hexdigest(),
        postingLang=code,
        docLang=doc_lang,
        contacts=signals.contacts(job),
        duplicate=signals.duplicate(job, signals.history(db)),
    )


def action(service, cmd, data, now):
    if cmd == "importLink":
        job = analyze(importer.fetch(data["url"])[0])
        if job["company"] in ("", "—"):
            raise ValueError("missing-company")
        captured(job, now, job.get("importMethod", "page"), job.get("employer", ""))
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
            if data.get("closed") or data.get("truncated") or not data.get("company"):
                raise ValueError("Review the listing first.")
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
            if data.get("sameOwner") is True and num:
                main = service.get(db, "resume", "")
                if not main:
                    raise ValueError("Add a resume first.")
                archive.lookup(db, num)
                linked = service.get(db, "linkedOwner", {})
                linked[str(num)] = optimizer.identity_digest(main)
                service.put(db, "linkedOwner", linked)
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
            display = service.get(db, "displayName", "")
            if display and (
                not n or optimizer.same_person(service.get(db, "resume", ""), body)
            ):
                body = display + "\n" + body
            return dict(
                name=languages.filename(
                    body,
                    title,
                    code
                    or languages.document(body)
                    or service.get(db, "language", "en"),
                )
            )
