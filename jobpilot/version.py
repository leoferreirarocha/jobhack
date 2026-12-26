"""The one version of the app, its extension and its installer."""

VERSION = "0.23.0"


def parts(text):
    """(0, 23, 0) for "v0.23.0". None when it is not a plain release number."""
    pieces = str(text).strip().removeprefix("v").split(".")
    if len(pieces) != 3 or not all(p.isascii() and p.isdigit() and len(p) < 6 for p in pieces):
        return None
    return tuple(map(int, pieces))
