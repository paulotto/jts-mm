# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Where the 3-D scenes find their inputs (no bpy, runs in Blender and in the venv).

The head and the skull are the Blender Studio "Human Base Meshes" bundle v1.4.1 (CC0). The
bundle is about 50 MB and is not part of the repository. It is looked up in

1. ``$JTSMM_HEAD_ASSETS`` (a folder that contains the bundle anywhere below it, or the
   ``.blend`` file itself),
2. ``build/assets/`` of the repository (where :func:`fetch_head_assets` puts it).

:func:`fetch_head_assets` downloads the zip from ``BUNDLE_URL`` and checks the extracted
``.blend`` against ``BUNDLE_SHA256``. It never runs on its own and does nothing when a copy is
found.

Every part mesh is checked before use (:func:`check_mesh`): it must lie in
``hardware/mechanical`` and must not be an ArtiSynth mesh.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MECH = ROOT / "hardware" / "mechanical"
BUILD = ROOT / "build" / "media"
ASSET_ENV = "JTSMM_HEAD_ASSETS"
BUNDLE_NAME = "human_base_meshes_bundle.blend"
BUNDLE_VERSION = "1.4.1"
# Blender Studio asset bundle (CC0). The checksum is that of the extracted .blend.
BUNDLE_URL = ("https://download.blender.org/demo/asset-bundles/human-base-meshes/"
              "human-base-meshes-bundle-v1.4.1.zip")
BUNDLE_SHA256 = "3c121505651140ceb4d69fd1d8923f7788ffadd81672f5be14845a5f2c75c137"
HEAD_OBJECTS = ("GEO-head_sculpting_realistic", "GEO-head_sculpting_realistic.sclera.L",
                "GEO-head_sculpting_realistic.sclera.R", "GEO-head_sculpting_realistic.iris.L",
                "GEO-head_sculpting_realistic.iris.R")
SKULL_OBJECT = "Skull - Realistic"


def _candidates() -> list[Path]:
    out = []
    env = os.environ.get(ASSET_ENV)
    if env:
        out.append(Path(env).expanduser())
    out.append(ROOT / "build" / "assets")
    return out


def head_bundle(required: bool = True) -> Path | None:
    """Path of the base-mesh bundle (.blend), or None (``required=False``)."""
    for c in _candidates():
        if c.is_file() and c.name == BUNDLE_NAME:
            return c
        if c.is_dir():
            hits = sorted(c.rglob(BUNDLE_NAME))
            if hits:
                return hits[0]
    if required:
        raise SystemExit(f"{BUNDLE_NAME} not found: set ${ASSET_ENV} to the folder that holds the "
                         "Human Base Meshes bundle, or run "
                         "`python scripts/media/scene3d/host.py fetch-assets`")
    return None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch_head_assets(dest: Path | None = None) -> Path:
    """Download and extract the bundle into ``build/assets/`` unless a copy is found."""
    have = head_bundle(required=False)
    if have is not None:
        print(f"bundle present: {have}")
        return have
    dest = dest or ROOT / "build" / "assets"
    dest.mkdir(parents=True, exist_ok=True)
    zpath = dest / Path(BUNDLE_URL).name
    print(f"downloading {BUNDLE_URL}")
    with urllib.request.urlopen(BUNDLE_URL) as r, open(zpath, "wb") as f:
        shutil.copyfileobj(r, f)
    with zipfile.ZipFile(zpath) as z:
        for m in z.namelist():
            target = (dest / m).resolve()
            if not target.is_relative_to(dest.resolve()):
                raise SystemExit(f"unsafe path in the zip: {m}")
        z.extractall(dest)
    zpath.unlink()
    blend = head_bundle()
    got = sha256(blend)
    if got != BUNDLE_SHA256:
        raise SystemExit(f"{blend}: sha256 {got} differs from the pinned {BUNDLE_SHA256}")
    return blend


def check_mesh(path: str | Path) -> Path:
    """A part mesh may come only from hardware/mechanical and never be an ArtiSynth mesh."""
    p = Path(path).resolve()
    if not p.is_relative_to(MECH.resolve()) or "artisynth" in str(p).lower():
        raise SystemExit(f"{p}: not a mesh of hardware/mechanical")
    with open(p, "rb") as f:
        head = f.read(80).decode("latin-1").lower()
    if "artisynth" in head:
        raise SystemExit(f"{p}: STL header names ArtiSynth")
    return p
