"""Bind only the preview companion to this desktop profile, outside portable backups."""

import json
import re
import secrets
from pathlib import Path
from threading import Lock

_lock = Lock()


def link(folder, data):
    path = Path(folder) / "fill-link.json"
    with _lock:
        saved = {}
        try:
            saved = json.loads(path.read_text(encoding="ascii"))
        except (FileNotFoundError, ValueError):
            pass
        if data.get("forget"):
            if saved and secrets.compare_digest(saved["key"], data["forget"]):
                path.unlink(missing_ok=True)
            return {}
        if "extension" not in data:
            return saved
        extension = data["extension"]
        if not isinstance(extension, str) or not re.fullmatch("[a-p]{32}", extension):
            raise ValueError("Invalid extension ID.")
        saved = dict(extension=extension, key=secrets.token_hex(32))
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(saved), encoding="ascii")
        tmp.replace(path)
        return saved
