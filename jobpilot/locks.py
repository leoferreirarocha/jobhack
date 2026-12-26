"""One exclusive file lock. Windows in production, POSIX for development and tests."""

import os


def acquire(handle):
    """Lock one byte of an open file without waiting. Raise OSError when it is taken."""
    handle.seek(0)
    if os.name == "nt":
        import msvcrt

        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl

        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
