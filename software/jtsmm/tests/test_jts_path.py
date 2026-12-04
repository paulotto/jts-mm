# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""The vendored JTS wins over a stale ``jts`` installed elsewhere; without it the installed
``jts`` must be jaw-tracking-system 1.2.0 or newer."""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

from jtsmm.tools.jts_path import JTS_ROOT, _version_tuple, ensure_jts_on_path


def _stale_jts(tmp_path: Path, version: str | None = None) -> Path:
    pkg = tmp_path / "site-packages" / "jts"
    pkg.mkdir(parents=True)
    text = "STALE = True\n"
    if version is not None:
        text += f"__version__ = {version!r}\n"
    (pkg / "__init__.py").write_text(text)
    return pkg.parent


def _jts_modules() -> dict:
    return {m: mod for m, mod in sys.modules.items() if m == "jts" or m.startswith("jts.")}


@pytest.fixture(autouse=True)
def _restore_jts():
    """Each test may import a stand-in ``jts``: afterwards the modules are as before, so later
    test files import the real package."""
    before = _jts_modules()
    yield
    for name in _jts_modules():
        sys.modules.pop(name, None)
    sys.modules.update(before)


def _forget_jts(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [m for m in sys.modules if m == "jts" or m.startswith("jts.")]:
        monkeypatch.delitem(sys.modules, name)


@pytest.mark.skipif(not (JTS_ROOT / "jts" / "__init__.py").is_file(), reason="no vendored JTS")
def test_vendored_copy_shadows_stale_install(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _forget_jts(monkeypatch)
    monkeypatch.setattr(sys, "path", [str(_stale_jts(tmp_path)), *sys.path])

    assert ensure_jts_on_path() == JTS_ROOT
    import jts

    assert not hasattr(jts, "STALE")
    assert Path(jts.__file__).resolve().parent == (JTS_ROOT / "jts").resolve()
    import jts.aruco_camera  # noqa: F401  (missing from old installs)


def test_already_imported_stale_copy_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    vendored = tmp_path / "jaw_tracking"
    (vendored / "jts").mkdir(parents=True)
    (vendored / "jts" / "__init__.py").write_text("")
    stale = types.ModuleType("jts")
    stale.__file__ = str(_stale_jts(tmp_path) / "jts" / "__init__.py")
    _forget_jts(monkeypatch)
    monkeypatch.setitem(sys.modules, "jts", stale)

    with pytest.raises(ImportError, match="different jts is already imported"):
        ensure_jts_on_path(vendored)


@pytest.mark.parametrize("version", ["1.2.0", "1.3.1", "2.0.0rc1"])
def test_without_vendored_tree_uses_installed_jts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str
):
    _forget_jts(monkeypatch)
    site = _stale_jts(tmp_path, version)
    monkeypatch.setattr(sys, "path", [str(site), *sys.path])

    assert ensure_jts_on_path(tmp_path / "missing") == site.resolve()


@pytest.mark.parametrize("version", ["1.1.1", "0.9"])
def test_without_vendored_tree_rejects_old_jts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str
):
    _forget_jts(monkeypatch)
    monkeypatch.setattr(sys, "path", [str(_stale_jts(tmp_path, version)), *sys.path])

    with pytest.raises(ImportError, match=r'pip install "jaw-tracking-system>=1\.2\.0"'):
        ensure_jts_on_path(tmp_path / "missing")


def test_without_vendored_tree_or_install_names_the_package(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    _forget_jts(monkeypatch)
    monkeypatch.setitem(sys.modules, "jts", None)  # import jts raises ImportError

    with pytest.raises(ImportError, match=r'pip install "jaw-tracking-system>=1\.2\.0"'):
        ensure_jts_on_path(tmp_path / "missing")


def test_version_tuple():
    assert _version_tuple("1.2.0") == (1, 2, 0)
    assert _version_tuple("1.2.0rc1") == (1, 2, 0)
    assert _version_tuple("1.10") > _version_tuple("1.2.0")
    assert _version_tuple("1.1.1") < (1, 2, 0)
