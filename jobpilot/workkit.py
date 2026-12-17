"""User-confirmed evidence. Equipment belongs to a career, never to a public profile."""

from uuid import uuid4
from . import archive, career
from .onepage import heading, positive
from .structure import body_language
from .matching import fold

KINDS = {
    "project": ("Selected projects", "Projetos selecionados"),
    "certificate": ("Certifications", "Certificações"),
    "language": ("Languages", "Idiomas"),
}


def records(service, db):
    key = service.get(db, "activeClass", "")
    return service.get(db, "kit:" + key, [])


def check_item(name, detail):
    if (
        not all(isinstance(x, str) and len(x.splitlines()) == 1 for x in (name, detail))
        or not (1 < len(name) <= 78 and 1 < len(detail) <= 340)
        or any(heading(x) or x.startswith(("- ", "•")) for x in (name, detail))
    ):
        raise ValueError("Enter an item name and a short, factual description.")


def change(service, db, data):
    db.execute("BEGIN IMMEDIATE")
    hero = service.get(db, "activeClass", "")
    if hero != data.get("hero"):
        raise ValueError("Reload the current career.")
    items = records(service, db)
    item = next((i for i in items if i["id"] == data.get("id")), None)
    op = data["op"]
    if op in ("add", "edit"):
        if op == "edit" and (not item or item["kind"] != data["kind"]):
            raise ValueError("Unknown equipment.")
        if (
            (op == "add" and len(items) >= 80)
            or data["kind"] not in KINDS
            or data.get("confirm") is not True
        ):
            raise ValueError("Confirm your evidence first. Limit of 80 items.")
        name = " ".join(str(data.get("name", "")).split())
        detail = " ".join(str(data.get("detail", "")).split())
        check_item(name, detail)
        if any(
            (op == "add" or i is not item)
            and fold(i["name"]) == fold(name)
            and i["kind"] == data["kind"]
            for i in items
        ):
            raise ValueError("This item already exists.")
        if op == "edit":
            item.update(name=name, detail=detail)
        else:
            items.append(
                dict(
                    id=uuid4().hex,
                    kind=data["kind"],
                    name=name,
                    detail=detail,
                    on=False,
                )
            )
    elif op == "remove" and item:
        items.remove(item)
    elif op == "toggle" and item:
        if not item["on"] and sum(i["on"] for i in items) >= 8:
            raise ValueError("Equip up to eight items.")
        item["on"] = not item["on"]
    else:
        raise ValueError("Unknown equipment.")
    service.put(db, "kit:" + hero, items)
    return items


def source(service, db):
    version = service.get(db, "equipped", 0)
    if not version:
        return service.get(db, "resume", ""), 0
    row = archive.lookup(db, version)
    # Remove the generated headline before re-targeting the document.
    from .structure import clean_title, without_focus

    lines = without_focus(archive.original(row)).splitlines()
    if len(lines) > 1 and fold(lines[1]) == fold(clean_title(row["title"])):
        del lines[1]
    return "\n".join(lines), version


def equipped(service, db):
    return [item for item in records(service, db) if item["on"]]


def append(text, items, lang="en", targets=None, extra=(), *, contextual=False):
    if not text.strip():
        return text, []
    pt = body_language(text.splitlines(), lang)
    added = []
    for item in items:
        name, desc = item["name"], item["detail"]
        if fold(name) in fold(text) and (fold(desc) in fold(text) or "origin" in item):
            continue
        if targets is not None and not set(
            positive(name + " " + desc, extra, contextual=contextual)
        ).intersection(targets):
            continue
        line = name + ("\n- " if item["kind"] == "project" else " · ") + desc
        text += "\n" + KINDS[item["kind"]][int(pt)] + "\n" + line
        added.append(name)
    return text, added


def material(service, db):
    text, version = source(service, db)
    return dict(
        text=text,
        version=version,
        items=equipped(service, db),
        hero=service.get(db, "activeClass", ""),
    )


def item_terms(items, extra):
    return {
        k
        for item in items
        for k in positive(item["name"] + " " + item["detail"], extra)
    }


def search_terms(source, body, extra):
    return set(positive(career.facts(body), extra)) | item_terms(source, extra)
