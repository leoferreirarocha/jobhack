"""SQLite schema of the application engine and the protection of private values."""

import json
import os
from datetime import datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS apply_fact(
  key TEXT PRIMARY KEY, value TEXT NOT NULL, state TEXT NOT NULL,
  origin TEXT NOT NULL, sealed INTEGER NOT NULL DEFAULT 0, at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS apply_bank(
  id INTEGER PRIMARY KEY AUTOINCREMENT, question TEXT NOT NULL, normal TEXT NOT NULL,
  lang TEXT NOT NULL, category TEXT NOT NULL, intent TEXT NOT NULL, kind TEXT NOT NULL,
  answer TEXT NOT NULL, sealed INTEGER NOT NULL DEFAULT 0, origin TEXT NOT NULL,
  rule TEXT NOT NULL, confidence REAL NOT NULL, scope TEXT NOT NULL,
  at TEXT NOT NULL, expires TEXT NOT NULL DEFAULT '', approved INTEGER NOT NULL DEFAULT 0,
  uses INTEGER NOT NULL DEFAULT 0, corrections TEXT NOT NULL DEFAULT '[]'
);
CREATE UNIQUE INDEX IF NOT EXISTS apply_bank_key ON apply_bank(normal, kind, scope);
CREATE INDEX IF NOT EXISTS apply_bank_intent ON apply_bank(approved, intent);
CREATE TABLE IF NOT EXISTS apply_review(
  id INTEGER PRIMARY KEY AUTOINCREMENT, normal TEXT NOT NULL, kind TEXT NOT NULL,
  question TEXT NOT NULL, options TEXT NOT NULL, lang TEXT NOT NULL,
  category TEXT NOT NULL, intent TEXT NOT NULL, reason TEXT NOT NULL,
  draft TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'open',
  at TEXT NOT NULL, UNIQUE(normal, kind)
);
CREATE TABLE IF NOT EXISTS apply_waiting(
  review INTEGER NOT NULL, task INTEGER NOT NULL, PRIMARY KEY(review, task)
);
CREATE TABLE IF NOT EXISTS apply_campaign(
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, status TEXT NOT NULL,
  options TEXT NOT NULL, created TEXT NOT NULL, started TEXT NOT NULL DEFAULT '',
  finished TEXT NOT NULL DEFAULT '', reason TEXT NOT NULL DEFAULT '',
  worked REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS apply_task(
  id INTEGER PRIMARY KEY AUTOINCREMENT, campaign INTEGER NOT NULL, job TEXT NOT NULL,
  identity TEXT NOT NULL, link TEXT NOT NULL, company TEXT NOT NULL, title TEXT NOT NULL,
  location TEXT NOT NULL, url TEXT NOT NULL, platform TEXT NOT NULL, channel TEXT NOT NULL,
  domain TEXT NOT NULL, family TEXT NOT NULL DEFAULT '', state TEXT NOT NULL,
  step INTEGER NOT NULL DEFAULT 0, steps INTEGER NOT NULL DEFAULT 6,
  attempts INTEGER NOT NULL DEFAULT 0, version INTEGER NOT NULL DEFAULT 0,
  document TEXT NOT NULL DEFAULT '', digest TEXT NOT NULL DEFAULT '',
  checkpoint TEXT NOT NULL DEFAULT '{}', reason TEXT NOT NULL DEFAULT '',
  next_at REAL NOT NULL DEFAULT 0, owner TEXT NOT NULL DEFAULT '',
  touched REAL NOT NULL DEFAULT 0, submitted_at TEXT NOT NULL DEFAULT '',
  finished TEXT NOT NULL DEFAULT '', seconds REAL NOT NULL DEFAULT 0,
  timing TEXT NOT NULL DEFAULT '{}', evidence TEXT NOT NULL DEFAULT '{}',
  UNIQUE(campaign, job)
);
CREATE INDEX IF NOT EXISTS apply_task_state ON apply_task(campaign, state, next_at);
CREATE INDEX IF NOT EXISTS apply_task_identity ON apply_task(identity);
CREATE INDEX IF NOT EXISTS apply_task_link ON apply_task(link);
CREATE TABLE IF NOT EXISTS apply_event(
  id INTEGER PRIMARY KEY AUTOINCREMENT, campaign INTEGER NOT NULL, task INTEGER NOT NULL,
  at TEXT NOT NULL, state TEXT NOT NULL, note TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS apply_event_task ON apply_event(task, id);
CREATE TABLE IF NOT EXISTS apply_answer(
  id INTEGER PRIMARY KEY AUTOINCREMENT, task INTEGER NOT NULL, field TEXT NOT NULL,
  question TEXT NOT NULL, answer TEXT NOT NULL, sealed INTEGER NOT NULL DEFAULT 0,
  category TEXT NOT NULL, intent TEXT NOT NULL, nature TEXT NOT NULL,
  source TEXT NOT NULL, rule TEXT NOT NULL, confidence REAL NOT NULL,
  facts TEXT NOT NULL DEFAULT '[]', at TEXT NOT NULL, UNIQUE(task, field)
);
CREATE TABLE IF NOT EXISTS apply_domain(
  domain TEXT PRIMARY KEY, last REAL NOT NULL DEFAULT 0, blocked REAL NOT NULL DEFAULT 0,
  failures INTEGER NOT NULL DEFAULT 0, opened INTEGER NOT NULL DEFAULT 0,
  reason TEXT NOT NULL DEFAULT ''
);
"""

# Listed once: used by the reset and by the tests that check it is complete.
TABLES = (
    "apply_fact",
    "apply_bank",
    "apply_review",
    "apply_waiting",
    "apply_campaign",
    "apply_task",
    "apply_event",
    "apply_answer",
    "apply_domain",
)


def now():
    return datetime.now().isoformat(timespec="seconds")


def dump(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def seal(value):
    """Encrypt with the Windows account. JobHack ships for Windows only; elsewhere
    (development and CI) the value is stored readable and is marked as such."""
    from .. import delivery

    text = dump(value)
    try:
        return "dpapi:" + delivery.protect(text)
    except (ImportError, AttributeError):
        if os.name == "nt":
            raise
        return "open:" + text


def unseal(text):
    from .. import delivery

    kind, _, body = text.partition(":")
    if kind == "dpapi":
        return json.loads(delivery.protect(body, True))
    if kind == "open" and os.name != "nt":
        return json.loads(body)
    raise ValueError("Protected value unavailable on this account.")
