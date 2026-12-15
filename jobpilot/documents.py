"""Local, bounded import and reversible, evidence-based CV drafts."""

import re
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring
from pypdf import PdfReader

from .matching import fold, skills
from .onepage import export_pdf as export_pdf

MAX_FILE = 6 * 1024 * 1024
MAX_TEXT = 60000


def extract(name, data):
    if len(data) > MAX_FILE:
        raise ValueError("O currículo deve ter até 6 MB.")
    ext = Path(name).suffix.lower()
    if ext == ".pdf":
        doc = PdfReader(BytesIO(data))
        if doc.is_encrypted or len(doc.pages) > 20:
            raise ValueError("Use um PDF sem senha com até 20 páginas.")
        text = "\n".join(page.extract_text() or "" for page in doc.pages)
    elif ext == ".docx":
        with ZipFile(BytesIO(data)) as archive:
            item = archive.getinfo("word/document.xml")
            if item.file_size > 8_000_000:
                raise ValueError("O conteúdo do documento é muito grande.")
            root = fromstring(archive.read(item))
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        text = "\n".join(
            "".join(node.text or "" for node in p.iter(ns + "t"))
            for p in root.iter(ns + "p")
        )
    elif ext == ".txt":
        text = data.decode("utf-8-sig")
    else:
        raise ValueError("Use PDF, DOCX ou TXT.")
    text = text.replace("\x00", "").strip()
    if not text or len(text) > MAX_TEXT:
        raise ValueError(
            "Texto ausente ou longo demais. Cole o texto do currículo (até 60 mil caracteres). PDFs digitalizados exigem OCR."
        )
    return text


def draft(resume, target, keywords, *, reorder_only=False):
    """Only highlight source terms. Preserve chronology, dates and original wording."""
    if not resume.strip():
        raise ValueError("Adicione o currículo antes de criar uma versão.")
    lines = resume.strip().splitlines()
    confirmed = skills(fold(resume), keywords)
    relevant = [term for term in keywords if term in confirmed][:9]
    # Sort consecutive one-line bullet lists only, never move an item to another role.
    start = 0

    def bullet(value):
        return bool(re.match(r"^\s*(?:[•●▪]|[-*–]\s)", value))

    while start < len(lines):
        if not bullet(lines[start]):
            start += 1
            continue
        end = start + 1
        while end < len(lines) and bullet(lines[end]):
            end += 1
        if end == len(lines) or not lines[end].strip():
            lines[start:end] = sorted(
                lines[start:end],
                key=lambda line: len(skills(fold(line), relevant) & set(relevant)),
                reverse=True,
            )
        start = end
    if reorder_only:
        return "\n".join(lines)
    cut = 1
    for line in lines[1:6]:
        if line.strip() and not re.search(
            r"@|https?://|linkedin|github|\+?\d[\d ()-]{7}|\.com\b", line, re.IGNORECASE
        ):
            break
        cut += 1
    block = ["Objetivo profissional", target[:200]]
    if cut < len(lines) and fold(lines[cut]).rstrip(":") in {
        "objetivo",
        "objetivo profissional",
    }:
        lines[cut] = ""
        if cut + 1 < len(lines) and lines[cut + 1].strip():
            lines[cut + 1] = ""
    if relevant:
        block.extend(["", "Destaques do currículo", " • ".join(relevant)])
    return "\n\n".join(
        x
        for x in (
            "\n".join(lines[:cut]).strip(),
            "\n".join(block),
            "\n".join(lines[cut:]).strip(),
        )
        if x
    )
