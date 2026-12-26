"""The exact PDF of an application: chosen by the saved plan, checked and recorded."""

import hashlib
import re
from functools import lru_cache
from io import BytesIO

from pypdf import PdfReader

from .. import archive, languages, optimizer, skill_tail
from ..matching import find, fold, terms
from ..onepage import compact, export_pdf, lines_of
from . import store

BASE = "apply:base"


class Unavailable(ValueError):
    """The document cannot be attached without the candidate."""


@lru_cache(64)
def read_pages(pdf):
    """(pages, compact text). The same resume is attached to many applications."""
    reader = PdfReader(BytesIO(pdf))
    return len(reader.pages), compact("".join(p.extract_text() for p in reader.pages))


def verify(pdf, text, name, job, *, skills=()):
    """Integrity, reading order, pages and identity of the final file."""
    if not pdf.startswith(b"%PDF"):
        raise Unavailable("document-invalid")
    try:
        pages, extracted = read_pages(pdf)
    except Exception:
        raise Unavailable("document-invalid") from None
    # The whole approved text, in order, and nothing else.
    if extracted != compact("".join(lines_of(text))):
        raise Unavailable("document-text")
    if not 1 <= pages <= 6:
        raise Unavailable("document-pages")
    words = [w for w in fold(name).split() if len(w) > 1]
    head = fold(" ".join(lines_of(text)[:3]))
    if words and not (words[0] in head and words[-1] in head):
        raise Unavailable("document-name")
    return dict(pages=pages, digest=hashlib.sha256(pdf).hexdigest(), size=len(pdf))


def base_version(db, text, style, stamp):
    """One stored copy of the unchanged resume, shared by every job that uses it."""
    fmt = archive.metadata(style, None)
    row = db.execute(
        "SELECT num FROM versions WHERE job=? AND body=? AND style=? ORDER BY num DESC LIMIT 1",
        (BASE, text, fmt),
    ).fetchone()
    if row:
        return row[0], archive.lookup(db, row[0], True)
    pdf = export_pdf(text, style)
    job = dict(id=BASE, company="", title="Base")
    return archive.record(db, job, text, style, pdf, stamp, "save"), pdf


def prepare(service, db, job, task, opts, name):
    """Reuse the version of the checkpoint, else create it under the saved plan."""
    if task["version"]:
        try:
            row = archive.lookup(db, task["version"])
            pdf = archive.lookup(db, task["version"], True)
            if hashlib.sha256(pdf).hexdigest() == task["digest"]:
                info = verify(pdf, row["body"], name, job)
                return packet(task["version"], row["body"], pdf, info, name, job)
        except Unavailable:
            raise
        except ValueError:
            pass  # Deleted by the candidate: prepare a new one.
    resume = service.get(db, "resume", "")
    plan = service.get(db, "plan", {}) or {}
    approved = service.get(db, "approvedKit", {}) if plan.get("smart") else {}
    profile = service.get(db, "subscription", {}) or service.get(db, "profile", {})
    extra = terms(profile.get("extra", ""))
    if not resume.strip():
        raise Unavailable("document-missing")
    mode = opts["document"]
    if mode == "plan" and not (approved or plan.get("tailored") or plan.get("reorder") or plan.get("skillsOnly")):
        raise Unavailable("document-plan")
    tailored = mode != "base" and (approved or plan.get("tailored") or plan.get("reorder") or plan.get("skillsOnly"))
    if not tailored:
        style = plan.get("style")
        text = resume
        code = languages.posting(job)
        number = languages.bases(service, db).get(code) if code else 0
        if number:
            # A resume the candidate designated for the language of the posting.
            text = archive.original(archive.lookup(db, number))
            pdf = archive.lookup(db, number, True)
            if archive.lookup(db, number)["body"] == text:
                info = verify(pdf, text, name, job)
                return packet(number, text, pdf, info, name, job)
        number, pdf = base_version(db, text, style, store.now())
        info = verify(pdf, text, name, job)
        return packet(number, text, pdf, info, name, job)
    if approved:
        draft, final, reason = optimizer.prepare(job, plan, approved, extra)
        if reason:
            raise Unavailable("document-skills" if "skills" in reason else "document-score")
        source = approved
    else:
        found = find([job], {"extra": ", ".join(extra)}, resume)["items"]
        final = job | (found[0] if found else dict(common=[], score=None))
        draft = service.attachment(resume, final, plan, extra)
        source = {"text": resume}
    if draft.get("pendingSkills") or skill_tail.pending(draft, source, extra, plan):
        # Skills taken from the posting were not approved: never attach them.
        raise Unavailable("document-skills")
    text = draft["text"]
    style = languages.approved(job, plan, approved or {})[0].get("style") if approved else plan.get("style")
    pdf = export_pdf(text, style)
    info = verify(pdf, text, name, job)
    number = archive.record(db, job, text, style, pdf, store.now(), "crafted", draft.get("autoSkills"))
    return packet(number, text, pdf, info, name, job, final.get("score"))


def packet(number, text, pdf, info, name, job, score=None):
    return dict(
        version=number, text=text, pdf=pdf, digest=info["digest"], pages=info["pages"], size=info["size"], score=score,
        name=languages.filename(name or text, job["title"], languages.document(text)),
    )


def accept(field, name, size):
    """Limits declared by the upload field. "" when the file fits."""
    accepted = [a.strip().lower() for a in (field.get("accept") or "").split(",") if a.strip()]
    extension = "." + name.rsplit(".", 1)[-1].lower()
    mime = {".pdf": "application/pdf", ".png": "image/png", ".jpg": "image/jpeg", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document"}.get(extension, "")
    if accepted and not any(a in (extension, mime, "*/*", "*") or a.endswith("/*") and mime.startswith(a[:-1]) for a in accepted):
        return "document-format"
    hint = fold(field.get("description") or "") + " " + fold(field.get("label") or "")
    limit = re.search(r"(\d+(?:[.,]\d+)?) ?(kb|mb)\b", hint)
    if limit and size > float(limit[1].replace(",", ".")) * (1024 if limit[2] == "kb" else 1024 * 1024):
        return "document-size"
    return ""


def files(service, db):
    """Other documents saved for applications: portfolio and certificates."""
    return service.get(db, "applyFiles", [])


def attach(service, db, kind, name, blob):
    if kind not in ("portfolio", "certificate", "photo", "coverLetter"):
        raise ValueError("Choose the type of document.")
    extension = name.rsplit(".", 1)[-1].lower()
    head = {"pdf": b"%PDF", "png": b"\x89PNG", "jpg": b"\xff\xd8\xff", "jpeg": b"\xff\xd8\xff"}.get(extension)
    if not head or not blob.startswith(head) or len(blob) > 6 * 1024 * 1024:
        raise ValueError("Use a PDF, PNG or JPG file up to 6 MB.")
    folder = service.folder / "documents"
    folder.mkdir(exist_ok=True)
    digest = hashlib.sha256(blob).hexdigest()
    (folder / digest).write_bytes(blob)
    rows = [r for r in files(service, db) if r["kind"] != kind]
    clean = re.sub(r"[^\w .()-]", "_", name)[:90]
    rows.append(dict(kind=kind, name=clean, digest=digest, size=len(blob)))
    service.put(db, "applyFiles", rows)
    return rows


def detach(service, db, kind):
    rows = files(service, db)
    keep = [r for r in rows if r["kind"] != kind]
    for row in rows:
        if row["kind"] == kind and row["digest"] not in {r["digest"] for r in keep}:
            (service.folder / "documents" / row["digest"]).unlink(missing_ok=True)
    service.put(db, "applyFiles", keep)
    return keep


def read(service, db, kind):
    row = next((r for r in files(service, db) if r["kind"] == kind), None)
    if not row:
        return None
    path = service.folder / "documents" / row["digest"]
    blob = path.read_bytes() if path.is_file() else b""
    if hashlib.sha256(blob).hexdigest() != row["digest"]:
        raise Unavailable("document-invalid")
    return dict(name=row["name"], pdf=blob, digest=row["digest"], size=len(blob), version=0)




def conflicts(text, answers):
    """Contact details answered in the form that contradict the attached resume."""
    out = []
    emails = {e.lower() for e in re.findall(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)}
    numbers = [re.sub(r"\D", "", n) for n in re.findall(r"\+?\d[\d ().-]{7,}\d", "\n".join(lines_of(text)[:12]))]
    for intent, value in answers:
        if intent == "email" and emails and value.lower() not in emails:
            out.append("email")
        elif intent == "phone" and numbers and len(re.sub(r"\D", "", value)) >= 8:
            if not any(n[-8:] == re.sub(r"\D", "", value)[-8:] for n in numbers if len(n) >= 8):
                out.append("phone")
    return out
