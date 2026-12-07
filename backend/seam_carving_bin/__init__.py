"""Locate the seam_carving binary compiled when this package was installed."""
from pathlib import Path

_HERE = Path(__file__).resolve().parent


def binary_path():
    """Return the path of the bundled binary, or None if it is missing."""
    for name in ("seam_carving", "seam_carving.exe"):
        candidate = _HERE / name
        if candidate.is_file():
            return str(candidate)
    return None
