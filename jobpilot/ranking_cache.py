"""Bounded per-session cache. Store derived requirements, never documents or scores."""

from collections import OrderedDict
from hashlib import blake2b
from threading import Lock

from . import fit


class Requirements:
    def __init__(self, capacity=4096):
        self.capacity = capacity
        self.lock = Lock()
        self.entries = OrderedDict()

    def clear(self):
        with self.lock:
            self.entries.clear()

    def priorities(self, job, extra):
        # Only inputs consumed by requirements.priorities affect this key.
        signature = (job["title"], tuple(job.get("tags", ())), tuple(extra))
        digest = blake2b(job["text"].encode(), digest_size=16)
        digest.update(repr(signature).encode())
        key = digest.digest()
        with self.lock:
            if key in self.entries:
                self.entries.move_to_end(key)
                return list(self.entries[key])
        market = fit.priorities(job, extra)
        with self.lock:
            self.entries[key] = tuple(market)
            if len(self.entries) > self.capacity:
                self.entries.popitem(last=False)
        return market
