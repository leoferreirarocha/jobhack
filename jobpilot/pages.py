"""Bounded per-instance snapshots. Only hydrate the cards currently in view."""

import secrets
from threading import Lock

KEYS = (
    "id",
    "title",
    "company",
    "location",
    "mode",
    "score",
    "date",
    "firstSeen",
    "pay",
    "stale",
    "status",
    "delivery",
    "source",
    "partialIndex",
    "gameMatch",
    "contacts",
    "credentialMention",
)


class Pages:
    def __init__(self):
        self.lock = Lock()
        self.snapshots = {}

    def begin(self, result, size):
        rows = result["items"]
        size = max(1, min(96, int(size)))
        sample = {
            k: dict(required=0, preferred=0, other=0, examples=[])
            for k, _ in result.get("market", [])[:20]
        }
        for row in rows:
            if row.get("stale") or row.get("teaser"):
                continue
            weights = dict(row.get("weights", []))
            for term in set(
                row.get("tags", []) + row.get("common", []) + row.get("gaps", [])
            ).intersection(sample):
                record = sample[term]
                w = weights.get(term, 0)
                record[
                    "required" if w == 4 else "preferred" if w == 1 else "other"
                ] += 1
                if len(record["examples"]) < 10:
                    record["examples"].append(row["id"])
        page = dict(result, items=rows[:size], total=len(rows), sample=sample)
        if len(rows) <= size:
            return page
        key = secrets.token_hex(12)
        with self.lock:
            self.snapshots[key] = {j["id"]: j for j in rows}
            while len(self.snapshots) > 3:
                self.snapshots.pop(next(iter(self.snapshots)))
        page.update(
            cursor=key,
            columns=KEYS,
            index=[[j.get(k) for k in KEYS] for j in rows[size:]],
        )
        return page

    def read(self, data):
        ids = data.get("ids")
        if not isinstance(ids, list) or len(ids) > 96:
            raise ValueError("Invalid page size.")
        with self.lock:
            rows = self.snapshots.get(data.get("cursor"))
        if rows is None:
            return dict(expired=True, items=[])
        return dict(items=[rows[k] for k in ids if k in rows])

    def clear(self):
        with self.lock:
            self.snapshots.clear()
