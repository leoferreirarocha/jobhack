"""Local, immutable PDF revisions. Sending reservations are stored independently."""

import base64
import hashlib
from io import BytesIO
import json
from threading import Lock

import pypdfium2 as pdfium
from .onepage import export_pdf, document as pdf_document
from .structure import preferences

SCHEMA = """
CREATE TABLE IF NOT EXISTS versions(
  num INTEGER PRIMARY KEY AUTOINCREMENT, job TEXT NOT NULL, company TEXT NOT NULL,
  title TEXT NOT NULL, created TEXT NOT NULL, origin TEXT NOT NULL,
  body TEXT NOT NULL, style TEXT NOT NULL, digest TEXT NOT NULL, pdf BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS distinct_jobs(id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS version_posting(num INTEGER PRIMARY KEY,body TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS versions_job ON versions(job, num DESC);
"""
renderer = Lock()


def preview(text, style, index=0):
    return page_images(text, style, index, 1)[1][0]


def page_images(text, style, start, limit):
    """Render only a window of pages. No documents persist in the web server."""
    if not isinstance(text, str) or len(text) > 65000:
        raise ValueError("Invalid resume length.")
    pdf, count = pdf_document(text, style)
    if type(start) is not int or not 0 <= start < count:
        raise ValueError("Invalid page.")
    images = []
    # Only render the PDF generated above. PDFium is not thread-safe.
    with renderer:
        document = pdfium.PdfDocument(pdf)
        try:
            for index in range(start, min(start + limit, count)):
                page = document[index]
                try:
                    bitmap = page.render(scale=1.85)
                    try:
                        out = BytesIO()
                        bitmap.to_pil().save(out, format="PNG", compress_level=2)
                        images.append(out.getvalue())
                    finally:
                        bitmap.close()
                finally:
                    page.close()
        finally:
            document.close()
    return count, images


def preview_pages(text, style, start=0):
    count, images = page_images(text, style, start, 3)
    return dict(
        count=count, images=[base64.b64encode(img).decode("ascii") for img in images]
    )


def metadata(style, automatic):
    # Keep the source of additions alongside the revision, never in the PDF.
    # The existing JSON column also survives encrypted backup and restore.
    saved = preferences(style)
    if isinstance(automatic, list):
        terms = [x for x in automatic if isinstance(x, str) and 0 < len(x) <= 128]
        if terms:
            saved["autoSkills"] = terms
    return json.dumps(saved, sort_keys=True)


def source_body(body, meta):
    from .skill_tail import evidence_text

    return evidence_text(body, json.loads(meta).get("autoSkills", []))


def original(row):
    from .skill_tail import evidence_text

    return evidence_text(row["body"], row.get("autoSkills", []))


def record(db, job, text, style, pdf, stamp, origin, automatic=None):
    fmt = metadata(style, automatic)
    if origin in ("download", "save"):
        row = db.execute(
            "SELECT num,body,style,origin FROM versions WHERE job=? ORDER BY num DESC LIMIT 1",
            (job["id"],),
        ).fetchone()
        if (
            row
            and row[1] == text
            and row[2] == fmt
            and row[3] in ("save", "download", "crafted")
        ):
            return row[0]
    return db.execute(
        """INSERT INTO versions
        (job,company,title,created,origin,body,style,digest,pdf)
        VALUES(?,?,?,?,?,?,?,?,?)""",
        (
            job["id"],
            job["company"],
            job["title"],
            stamp,
            origin,
            text,
            fmt,
            hashlib.sha256(pdf).hexdigest(),
            pdf,
        ),
    ).lastrowid


def lookup(db, number, pdf=False):
    row = db.execute(
        "SELECT "
        + (
            "pdf,digest"
            if pdf
            else "num,job,company,title,created,origin,body,style,digest"
        )
        + " FROM versions WHERE num=?",
        (int(number),),
    ).fetchone()
    if not row:
        raise ValueError("This version no longer exists.")
    if pdf:
        if not row[0]:
            # Only the text was kept to save space. The same renderer draws the file again.
            return redraw(db, number)
        if hashlib.sha256(row[0]).hexdigest() != row[1]:
            raise ValueError("The saved file failed its integrity check.")
        return row[0]
    style = json.loads(row["style"])
    automatic = style.pop("autoSkills", [])
    return dict(row) | dict(style=style, autoSkills=automatic)


def redraw(db, number):
    row = lookup(db, number)
    return export_pdf(row["body"], row["style"])


def listing(db, data):
    job = data.get("id", "")
    limit = 40
    rows = [
        dict(row)
        for row in db.execute(
            """SELECT num,job,company,title,created,origin,digest
        FROM versions WHERE (?='' OR job=?) AND num<? ORDER BY num DESC LIMIT ?""",
            (job, job, int(data.get("before") or 2**62), limit + 1),
        )
    ]
    return {"items": rows[:limit], "more": len(rows) > limit}


def save(db, job, data, stamp):
    text = data["text"]
    style = preferences(data.get("style"))
    if not isinstance(text, str) or len(text) > 65000:
        raise ValueError("Invalid resume length.")
    pdf = export_pdf(text, style)
    db.execute("BEGIN IMMEDIATE")
    automatic = data.get("autoSkills")
    if automatic is None:
        prior = db.execute(
            "SELECT style FROM versions WHERE job=? AND body=? ORDER BY num DESC LIMIT 1",
            (job["id"], text),
        ).fetchone()
        automatic = json.loads(prior[0]).get("autoSkills", []) if prior else []
    num = record(
        db,
        job,
        text,
        style,
        pdf,
        stamp,
        "download" if data.get("download") else "save",
        automatic,
    )
    return {"num": num}
