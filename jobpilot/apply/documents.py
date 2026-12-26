"""The exact PDF of an application: the original resume or one tailored to the page, checked and recorded."""

import hashlib
import re
from functools import lru_cache
from io import BytesIO

from pypdf import PdfReader

from .. import archive, knowledge, languages, optimizer, skill_tail
from ..documents import draft as reorder
from ..matching import find, fold, skills, terms
from ..onepage import compact, export_pdf, lines_of
from . import options, store, tenure
from .questions import yes_no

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
    ready = approved and plan.get("optimizer")
    # Campaigns created before the two choices follow the plan they were given.
    if mode == "plan" and not ready:
        raise Unavailable("document-plan")
    if mode == "base" or mode == "auto" and not ready:
        number, text, pdf = original(service, db, job, resume, plan.get("style"))
        return packet(number, text, pdf, verify(pdf, text, name, job), name, job)
    if ready:
        try:
            draft, final, reason = optimizer.prepare(job, plan, approved, extra)
        except ValueError:
            reason = "document"
        if not reason and not skill_tail.pending(draft, approved, extra, plan):
            style = languages.approved(job, plan, approved)[0].get("style")
            return crafted(db, job, draft, style, name, final.get("score"))
        if mode != "adapted":
            raise Unavailable("document-skills" if "skills" in reason or not reason else "document-score")
    draft = confirmed(service, db, job, resume, extra, plan.get("allowPostingSkills") is True)
    return crafted(db, job, draft, plan.get("style"), name)


def original(service, db, job, resume, style):
    """The saved resume, or the one designated for the language of the posting."""
    code = languages.posting(job)
    number = languages.bases(service, db).get(code) if code else 0
    if number:
        row = archive.lookup(db, number)
        text = archive.original(row)
        if row["body"] == text:
            return number, text, archive.lookup(db, number, True)
        resume = text
    number, pdf = base_version(db, resume, style, store.now())
    return number, resume, pdf


def confirmed(service, db, job, resume, extra, posting=False):
    """Relevant achievements first and the requested skills the candidate declared.
    Skills that exist only in the posting stay out unless this was authorized."""
    code = languages.posting(job)
    number = languages.bases(service, db).get(code) if code else 0
    text = archive.original(archive.lookup(db, number)) if number else resume
    expertise = knowledge.profile(service, db)
    found = find([job], {"extra": ", ".join(extra)}, text)["items"]
    ordered = reorder(text, job["title"], found[0]["common"] if found else [], reorder_only=True)
    language = service.get(db, "language", "en")
    draft = skill_tail.finalize(dict(text=ordered, autoSkills=[]), job, expertise, extra, language, original=text)
    if not posting:
        draft["text"] = skill_tail.evidence_text(draft["text"], draft["autoSkills"])
        draft["autoSkills"] = []
    # Whatever is still unknown came from neither the resume nor an authorization.
    if skill_tail.pending(draft, dict(text=text, expertise=expertise), extra, dict(allowPostingSkills=posting)):
        raise Unavailable("document-skills")
    return draft


def crafted(db, job, draft, style, name, score=None):
    text = draft["text"]
    pdf = export_pdf(text, style)
    info = verify(pdf, text, name, job)
    number = archive.record(db, job, text, style, pdf, store.now(), "crafted", draft.get("autoSkills"))
    return packet(number, text, pdf, info, name, job, score)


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




@lru_cache(32)
def outline(text):
    """What the attached file states, read again from its own words."""
    from .profile import extract, interval

    found = extract(text, "document")
    work = [i for r in found.get("experiences", ()) if (i := interval(r))]
    every = work + [i for k in ("projects", "education") for r in found.get(k, ()) if (i := interval(r))]
    return dict(
        work=tenure.union(work) / 12 if work else None,
        first=(max(b for _, b in every) - min(a for a, _ in every)) / 12 if every else None,
        level=found.get("educationLevel", ""), education=found.get("education", []),
        experiences=found.get("experiences", []), skills=skills(fold(text)),
        languages={r["name"]: r["level"] for r in found.get("languages", ()) if r["level"]},
    )


def rank(kind, text, value=""):
    """Position of an answer on a scale, or None when its wording is not on it."""
    order = options.ORDER[kind]
    if value in order:
        return order.index(value)
    return next((i for i, k in enumerate(order) if options.match(k, text)), None)


GENERIC = {fold(w) for w in "university universidade college faculdade instituto institute school escola centro bacharelado bacharel bachelor degree curso course studio studios estudio company empresa ltda inc group grupo developer desenvolvedor desenvolvedora analyst analista senior junior pleno the and with para dos das".split()}


def shares(text, names):
    """The answer names one of these, or there is nothing to compare."""
    if any(fold(n) in fold(text) or fold(text) in fold(n) for n in names if n):
        return True
    words = set(re.findall(r"\w{3,}", fold(text))) - GENERIC
    names = [n for n in (set(re.findall(r"\w{3,}", fold(n))) - GENERIC for n in names if n) if n]
    return not words or not names or any(words & n for n in names)


def conflicts(text, rows):
    """Answers that state something the attached resume contradicts. An omission is not
    a contradiction, and rules the candidate authorized are labelled, not blocked."""
    out = []
    emails = {e.lower() for e in re.findall(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", text)}
    numbers = [re.sub(r"\D", "", n) for n in re.findall(r"\+?\d[\d ().-]{7,}\d", "\n".join(lines_of(text)[:12]))]
    seen = outline(text)

    def clash(q, found, stated):
        out.append(dict(intent=q.intent, question=q.text[:300], answer=str(found.text)[:200], resume=str(stated)[:200]))

    for q, found in rows:
        value = str(found.text)
        years = float(found.value) / (12 if q.unit == "months" else 1) if q.kind == "number" and re.fullmatch(r"\d+(?:\.\d+)?", str(found.value)) else None
        if q.intent == "email" and emails and value.lower() not in emails:
            clash(q, found, ", ".join(sorted(emails)))
        elif q.intent == "phone" and numbers and len(re.sub(r"\D", "", value)) >= 8:
            if not any(n[-8:] == re.sub(r"\D", "", value)[-8:] for n in numbers if len(n) >= 8):
                clash(q, found, numbers[0])
        elif found.nature == "assumption" or found.rule in ("fallback-listed", "absent-zero"):
            continue
        elif q.intent == "totalYears" and years is not None and seen["work"] is not None:
            if abs(years - seen["work"]) > 1:
                clash(q, found, f"{seen['work']:.1f}")
        elif q.intent == "skillYears" and years is not None and seen["first"] is not None and years > seen["first"] + 1:
            clash(q, found, f"{seen['first']:.1f}")
        elif q.intent == "skillHas" and q.scope != "professional" and len(q.subjects) == 1 and q.subjects[0] in seen["skills"]:
            if found.value is False or yes_no(value) == "no":
                clash(q, found, q.subjects[0])
        elif q.intent in ("educationLevel", "degree") and seen["level"]:
            stated, claimed = rank("education", "", seen["level"]), rank("education", value, str(found.value))
            if stated is not None and claimed is not None and claimed > stated:
                clash(q, found, next((r["course"] for r in seen["education"] if r["degree"]), seen["level"]))
        elif q.intent == "graduationDate":
            ends = {r["end"][:4] for r in seen["education"] if r.get("end")}
            year = re.search(r"(?:19|20)\d\d", str(found.value) + " " + value)
            if ends and year and year[0] not in ends:
                clash(q, found, ", ".join(sorted(ends)))
        elif q.intent in ("institution", "course"):
            names = [r[q.intent] for r in seen["education"]]
            if not shares(value, names):
                clash(q, found, ", ".join(n for n in names if n))
        elif q.intent in ("currentCompany", "currentRole"):
            names = [r["company" if q.intent == "currentCompany" else "title"] for r in seen["experiences"]]
            if not shares(value, names):
                clash(q, found, ", ".join(n for n in names if n))
        elif q.intent == "languageLevel" and len(q.subjects) == 1 and q.subjects[0] in seen["languages"]:
            stated, claimed = rank("level", "", seen["languages"][q.subjects[0]]), rank("level", value, str(found.value))
            if claimed is not None and claimed > stated:
                clash(q, found, seen["languages"][q.subjects[0]])
    return out


def signature(rows):
    """The candidate accepts exactly these differences, not later ones."""
    return hashlib.sha256(store.dump([[r["intent"], r["question"], r["answer"], r["resume"]] for r in rows]).encode()).hexdigest()
