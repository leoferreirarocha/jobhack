"""Compensation answers: rules, conversion and the average offered for similar jobs."""

import json
import re
from statistics import median

from ..matching import fold
from . import families
from .questions import country_key

MONTHS = 12
CURRENCY = (
    ("USD", r"\busd\b|us\$|\bu\.?s\.? dollars?\b|dolar\w*|\bdollars?\b"),
    ("EUR", r"\beur\b|€|\beuros?\b"),
    ("GBP", r"\bgbp\b|£|\bpounds?\b"),
    ("CAD", r"\bcad\b"),
    ("BRL", r"\bbrl\b|r\$|\breais\b|\breal\b"),
)


def currency_of(text, default=""):
    text = fold(text.replace("€", " eur ").replace("£", " gbp "))
    return next((k for k, rule in CURRENCY if re.search(rule, text)), default)


def period_of(text):
    text = fold(text)
    if re.search(r"\b(?:annual\w*|yearly|per year|a year|anual|por ano|year)\b", text):
        return "year"
    if re.search(r"\b(?:hourly|per hour|hour|por hora|valor hora|hora)\b", text):
        return "hour"
    if re.search(r"\b(?:month\w*|mensal|por mes|mes)\b", text):
        return "month"
    return ""


def convert(value, source, target, hours=160, salaries=12):
    monthly = {"month": value, "year": value / salaries, "hour": value * hours}[source]
    return {"month": monthly, "year": monthly * salaries, "hour": monthly / hours}[target]


def exchange(value, source, target, rates):
    """Rates are typed by the candidate, in BRL. None when one is missing."""
    if source == target:
        return value
    table = dict(rates) | {"BRL": 1.0}
    if source not in table or target not in table:
        return None
    return value * table[source] / table[target]


def market(db, job, keys, level=""):
    """Median of what other employers state for the same family. BRL per month."""
    if not keys:
        return None
    values, same = [], []
    for (body,) in db.execute(
        "SELECT body FROM jobs WHERE json_extract(body,'$.pay') IS NOT NULL AND id!=? LIMIT 20000",
        (job.get("id", ""),),
    ):
        row = json.loads(body)
        if not row.get("pay") or families.classify(row["title"], "")[:1] != tuple(keys[:1]):
            continue
        values.append(float(row["pay"]))
        if level and row.get("level") == level:
            same.append(float(row["pay"]))
    pool = same if len(same) >= 3 else values
    if len(pool) < 3:
        return None
    return dict(value=round(median(pool), -1), samples=len(pool), level=pool is same)


def applicable(config, job, keys):
    """Most specific rule for family, seniority, country, contract and work model."""
    place = country_key(job.get("location", ""))
    best, size = None, 0
    for rule in config["rules"]:
        tests = dict(
            family=not rule["family"] or rule["family"] in keys,
            level=not rule["level"] or fold(rule["level"]) == fold(job.get("level", "")),
            country=not rule["country"]
            or country_key(rule["country"]) == place and bool(place)
            or fold(rule["country"]) in ("international", "internacional") and bool(place) and place != "brazil",
            contract=not rule["contract"] or rule["contract"] == str(job.get("kind", "")).upper(),
            mode=not rule["mode"] or fold(rule["mode"]) == fold(job.get("mode", "")),
        )
        weight = sum(bool(rule[k]) for k in tests)
        if all(tests.values()) and weight > size:
            best, size = rule, weight
    return best


def answer(db, config, job, keys, question):
    """dict(value, low, high, currency, period, rule, facts) or a reason string."""
    override = applicable(config, job, keys)
    row = override or config
    note = "salary-rule" if override else "salary-profile"
    facts = []
    currency, period = row["currency"], row["period"]
    amounts = {k: row[k] for k in ("min", "ideal", "max") if row.get(k)}
    if (override or config).get("strategy") == "market":
        found = market(db, job, keys, job.get("level", ""))
        if job.get("pay") and not job.get("review"):
            found = dict(value=float(job["pay"]), samples=1, level=True)
        if found:
            floor = None
            if amounts.get("min"):
                base = convert(amounts["min"], period, "month", config["hours"], config["salaries"])
                floor = exchange(base, currency, "BRL", config["rates"])
            value = max(found["value"], floor or 0)
            amounts, currency, period = {"ideal": value}, "BRL", "month"
            note = "salary-market"
            facts.append(dict(kind="market", name=f"{found['samples']} postings", origin="jobs"))
    if not amounts:
        return "salary-missing"
    target = currency_of(question.text) or currency
    unit = period_of(question.text) or ("year" if target in ("USD", "GBP", "EUR", "CAD") and target != currency else period)
    out = {}
    for key, value in amounts.items():
        value = exchange(value, currency, target, config["rates"])
        if value is None:
            return "salary-currency"
        value = convert(value, period, unit, config["hours"], config["salaries"])
        out[key] = round(value, 2) if unit == "hour" else round(value, -2) if value > 5000 else round(value)
    value = out.get("ideal") or out.get("min") or out.get("max")
    return dict(value=value, low=out.get("min") or value, high=out.get("max") or value, currency=target, period=unit, rule=note, facts=facts)


def money(value, currency, pt):
    text = f"{value:,.2f}" if value % 1 else f"{value:,.0f}"
    if pt:
        text = text.replace(",", "_").replace(".", ",").replace("_", ".")
    return {"BRL": "R$ ", "USD": "US$ ", "EUR": "€ ", "GBP": "£ "}.get(currency, currency + " ") + text


def phrase(found, pt, negotiable):
    unit = {"month": ("per month", "por mês"), "year": ("per year", "por ano"), "hour": ("per hour", "por hora")}[found["period"]][pt]
    if found["low"] < found["high"]:
        a, b = money(found["low"], found["currency"], pt), money(found["high"], found["currency"], pt)
        text = f"De {a} a {b} {unit}" if pt else f"{a} to {b} {unit}"
    else:
        text = f"{money(found['value'], found['currency'], pt)} {unit}"
    return text + ((", negociável." if pt else ", negotiable.") if negotiable else ".")
