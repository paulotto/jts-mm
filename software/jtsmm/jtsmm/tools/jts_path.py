# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Import JTS, the jaw tracking package (``jaw-tracking-system`` on PyPI).

JTS-MM depends on the released package ``jaw-tracking-system>=1.2.0``
(https://github.com/paulotto/jaw_tracking_system). A working tree that still
holds a vendored copy at ``software/jaw_tracking`` uses that copy first, so a
stale ``jts`` installed elsewhere (e.g. a plain copy in a conda
``site-packages``) cannot shadow it. Without the vendored copy the installed
``jts`` must be at least :data:`MIN_VERSION`: older versions lack
``jts.aruco_camera`` and use exclusive frame-interval ends.
"""

from __future__ import annotations

import sys
from pathlib import Path

JTS_ROOT = Path(__file__).resolve().parents[3] / "jaw_tracking"
MIN_VERSION = (1, 2, 0)
PIP_HINT = 'pip install "jaw-tracking-system>=1.2.0"'
JTS_URL = "https://github.com/paulotto/jaw_tracking_system"


def _version_tuple(text: str) -> tuple[int, ...]:
    """Leading numeric release parts of a version string (``"1.2.0rc1"`` gives ``(1, 2, 0)``)."""
    out = []
    for part in str(text).split("."):
        digits = ""
        for ch in part:
            if not ch.isdigit():
                break
            digits += ch
        if not digits:
            break
        out.append(int(digits))
        if len(digits) != len(part):
            break
    return tuple(out)


def _installed_version(mod) -> str | None:
    """Version of the imported ``jts``: ``jts.__version__``, else the distribution metadata."""
    v = getattr(mod, "__version__", None)
    if v:
        return str(v)
    try:
        from importlib.metadata import PackageNotFoundError, version

        return version("jaw-tracking-system")
    except (ImportError, PackageNotFoundError):
        return None


def _loaded_from(root: Path) -> bool:
    mod = sys.modules.get("jts")
    f = getattr(mod, "__file__", None)
    return f is not None and Path(f).resolve().parent.parent == root.resolve()


def ensure_jts_on_path(root: Path = JTS_ROOT) -> Path:
    """Make ``import jts`` work and return the folder that holds the ``jts`` package.

    The vendored copy at ``root`` wins while it exists. Otherwise the installed
    ``jts`` is used and must be version 1.2.0 or newer.
    """
    if not (root / "jts" / "__init__.py").is_file():
        try:
            import jts
        except ImportError as exc:
            raise ImportError(
                f"the JTS package is required ({JTS_URL}). Install it with: {PIP_HINT}"
            ) from exc
        found = _installed_version(jts)
        if found is None or _version_tuple(found) < MIN_VERSION:
            where = getattr(jts, "__file__", "?")
            raise ImportError(
                f"JTS {found or '(unknown version)'} at {where} is too old; jtsmm needs "
                f"jaw-tracking-system >= 1.2.0. Upgrade with: {PIP_HINT}"
            )
        return Path(jts.__file__).resolve().parent.parent

    if "jts" in sys.modules:
        if _loaded_from(root):
            return root
        other = getattr(sys.modules["jts"], "__file__", "?")
        raise ImportError(
            f"a different jts is already imported ({other}); the vendored copy at "
            f"{root} is required. Remove the stale copy, then: "
            "pip install -e software/jaw_tracking"
        )

    entry = str(root)
    if entry in sys.path:
        sys.path.remove(entry)
    sys.path.insert(0, entry)
    import jts  # noqa: F401

    return root
