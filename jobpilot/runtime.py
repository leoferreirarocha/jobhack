"""Keep lazy imports bound to the same PyInstaller archive for the whole session."""

from contextlib import contextmanager
import os
from pathlib import Path
import sys


def identity(stat):
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns


@contextmanager
def running_bundle(path=None):
    """On Windows the open read handle prevents replacing a running app by rename."""
    if path is None and not getattr(sys, "frozen", False):
        yield lambda: True
        return
    target = Path(path or sys.executable)
    with target.open("rb") as handle:
        original = identity(os.fstat(handle.fileno()))

        def unchanged():
            try:
                return identity(target.stat()) == original
            except OSError:
                return False

        yield unchanged
