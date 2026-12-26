"""Public Gupy career pages. Fetch only the index until a reader requests details."""

import json
import re
from urllib.request import Request, urlopen
from datetime import datetime, timezone, timedelta
from .version import VERSION

GROUPS = {
    "teaching": {
        "positivo": "Grupo Positivo",
        "pucpr": "PUCPR",
        "grupomarista": "Grupo Marista",
        "gruposeb": "Grupo SEB",
        "cogna": "Cogna",
        "yduqs": "YDUQS",
        "elite": "Elite",
        "afya": "Afya",
    },
    "health": {
        "unimednacional": "Unimed Nacional",
        "unimedpoa": "Unimed Porto Alegre",
        "unimedcampinas": "Unimed Campinas",
        "hospitalcare": "Hospital Care",
        "hapvidandi": "Hapvida",
        "santacasa": "Santa Casa de Porto Alegre",
        "rededor": "Rede D'Or",
        "hospitaloswaldocruz": "Hospital Alemão Oswaldo Cruz",
        "santacasabh": "Santa Casa BH",
        "cimed": "Cimed",
        "eurofarma": "Eurofarma",
    },
    "law": {
        "veirano": "Veirano Advogados",
        "mattosfilho": "Mattos Filho",
        "demarest": "Demarest Advogados",
        "machadomeyer": "Machado Meyer",
        "tozzinifreire": "TozziniFreire",
    },
    "services": {
        "assai": "Assaí Atacadista",
        "grupozaffari": "Grupo Zaffari",
        "grupoboticario": "Grupo Boticário",
        "lojasrenner": "Lojas Renner",
        "petz": "Petz",
        "cea": "C&A",
        "localiza": "Localiza",
        "sicredi": "Sicredi",
        "unicred": "Unicred",
        "vivara": "Vivara",
    },
    "industry": {
        "votorantimcimentos": "Votorantim Cimentos",
        "suzano": "Suzano",
        "ambev": "Ambev",
        "weg": "WEG",
        "unidas": "Unidas",
        "randoncorp": "Randoncorp",
        "simpar": "Simpar",
        "tigre": "Tigre",
        "jsl": "JSL",
        "solinftec": "Solinftec",
        "positivotecnologia": "Positivo Tecnologia",
    },
}
BOARDS = {
    "gupy:" + key: name for group in GROUPS.values() for key, name in group.items()
}
INDEX = {k: ["gupy:" + slug for slug in group] for k, group in GROUPS.items()}
MODE = {"on-site": "Presencial", "hybrid": "Híbrido", "remote": "Remoto"}


def page(slug, post=""):
    if not re.fullmatch("[a-z0-9-]{1,63}", slug) or post and not post.isdecimal():
        raise ValueError("Invalid career page.")
    url = f"https://{slug}.gupy.io/" + ("jobs/" + post if post else "")
    with urlopen(
        Request(url, headers={"User-Agent": "JobHack/" + VERSION}), timeout=12
    ) as response:
        raw = response.read(8_000_001)
    if len(raw) > 8_000_000:
        raise ValueError("Career page too large.")
    match = re.search(rb'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', raw, re.S)
    if not match:
        raise ValueError("Incomplete career page.")
    data = json.loads(match[1])["props"]["pageProps"]
    if data["subdomain"] != slug:
        raise ValueError("Career page changed.")
    return data


def board(slug, name):
    from .sources import listing

    entries = page(slug)["jobs"]
    if not isinstance(entries, list):
        raise ValueError("No career index.")
    for j in entries:
        key = str(j["id"])
        if not key.isdecimal():
            raise ValueError("Invalid posting identifier.")
        site = j.get("workplace") or {}
        address = site.get("address") or {}
        place = ", ".join(
            dict.fromkeys(
                s
                for s in [
                    address.get(k)
                    for k in ("city", "stateShortName", "state", "country")
                ]
                if s
            )
        )
        dept = j.get("department") or ""
        yield listing(
            "gupy:" + slug,
            name,
            j["title"],
            place,
            dept,
            f"https://{slug}.gupy.io/jobs/{key}",
            MODE.get(site.get("workplaceType"), ""),
            key=key,
        ) | dict(portal=True, post=key, partialIndex=True)


def enrich(job):
    from .matching import analyze
    from .sources import clean

    key = job["post"]
    row = page(job["source"].split(":")[1], key)["job"]
    if row["status"] != "published" or str(row["id"]) != key:
        raise ValueError("Check the original posting. It may be closed.")
    text = "\n".join(
        clean(row.get(k))
        for k in (
            "description",
            "responsibilities",
            "prerequisites",
            "relevantExperiences",
        )
        if row.get(k)
    ).strip()
    if not text:
        raise ValueError("No description found.")
    return analyze(
        job
        | dict(
            text=text[:50000],
            title=row["name"][:260],
            partialIndex=False,
            fetched=datetime.now(timezone.utc).isoformat(),
            date=(row.get("publishedAt") or "")[:10],
            mode=MODE.get(row.get("workplaceType"), job["mode"]),
        )
    )


def hydrate(service, ident):
    """Never let a stale detail request revive a removed listing."""
    with service.connection() as db:
        row = db.execute(
            "SELECT body FROM jobs WHERE id=? AND active=1", (ident,)
        ).fetchone()
    if not row:
        raise ValueError("Refresh jobs first.")
    job = json.loads(row[0])
    if not job.get("partialIndex"):
        return {}
    updated = enrich(job)
    with service.connection() as db:
        db.execute(
            "UPDATE jobs SET body=? WHERE id=? AND active=1 AND body=?",
            (json.dumps(updated, ensure_ascii=False), ident, row[0]),
        )
    return {}


def reuse(db, source, rows):
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=12)).isoformat()
    existing = {
        r[0]: json.loads(r[1])
        for r in db.execute(
            "SELECT id,body FROM jobs WHERE active=1 AND source=? AND json_extract(body,'$.fetched')>?",
            (source, cutoff),
        )
    }
    return [
        existing.get(j["id"], j)
        if j["id"] in existing
        and existing[j["id"]]["title"] == j["title"]
        and existing[j["id"]]["location"] == j["location"]
        and existing[j["id"]]["mode"] == j["mode"]
        else j
        for j in rows
    ]
