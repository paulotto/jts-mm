# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Shared paths, colours and checks of the README media scripts (``scripts/media/``).

Every script writes into ``docs/media/``, where all media live, videos included. ``hero.py``
and ``timebase.py`` keep a fallback for a video that outgrows its size limit: an external
folder given by ``--external`` or the environment variable ``JTSMM_MEDIA_DIR``.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEDIA = ROOT / "docs" / "media"
EXTERNAL_ENV = "JTSMM_MEDIA_DIR"

# Okabe-Ito and the neutrals of the papers' colour key (software/biomech/biomech/viz/style.py).
OKABE = {"blue": "#0072B2", "orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73",
         "vermillion": "#D55E00", "purple": "#CC79A7", "yellow": "#F0E442"}
INK, INK2, MUTED, GRID, FAINT = "#1F2328", "#57606A", "#8C959F", "#E6E8EB", "#D8DCE0"
JTSMM_BLUE = OKABE["blue"]

# Colours of the architecture diagram (docs/media/architecture.svg) and their dark-theme
# counterparts: the dark steps of the papers' palette (biomech.viz.style PALETTE_DARK, THEMES)
# for ink and hues, dark tints for the box fills. GitHub's dark page is #0d1117.
GITHUB_DARK = "#0d1117"
DIAGRAM_DARK = {
    "#1d2126": "#e6edf3",   # ink
    "#6b7280": "#a8b3bd",   # secondary text, dotted leaders
    "#0072B2": "#3e9bd2",   # trigger, cameras (blue; one step lighter than 1F80C4 for text)
    "#E69F00": "#d4a017",   # IMU, arrays (orange)
    "#ffffff": "#161b22",   # white boxes
    "#f2f4f7": "#1c2129",   # group panels
    "#e7f0f7": "#12304a",   # camera boxes, frame chips
    "#fdf3dd": "#33290f",   # array boxes
    "#cfd4db": "#3a424b",   # box outlines
}

# Size limits of the brief (bytes).
KB, MB = 1024, 1024 * 1024


def study_dir(name: str) -> Path:
    """The folder of a study under ``experiments/`` (the dataset study was renamed from
    ``icorr2027`` to ``dataset_study``; either name is accepted)."""
    for cand in ({"dataset": ("dataset_study", "icorr2027")}.get(name, (name,))):
        p = ROOT / "experiments" / cand
        if p.is_dir():
            return p
    raise SystemExit(f"no study folder for {name!r} under experiments/")


def external_dir(arg: str | None) -> Path | None:
    """The external media folder (``--external`` or ``$JTSMM_MEDIA_DIR``), created if needed;
    ``None`` when neither is given."""
    val = arg or os.environ.get(EXTERNAL_ENV)
    if not val:
        return None
    p = Path(val).expanduser().resolve()
    p.mkdir(parents=True, exist_ok=True)
    return p


def need(tool: str) -> str:
    """Path of an external program, or a clear error naming it."""
    path = shutil.which(tool)
    if path is None:
        raise SystemExit(f"{tool} is needed but not on PATH")
    return path


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=True, **kw)


def probe(path: Path) -> dict:
    """Width, height and duration of a video or GIF (ffprobe)."""
    out = subprocess.run([need("ffprobe"), "-v", "error", "-select_streams", "v:0",
                          "-show_entries", "stream=width,height:format=duration",
                          "-of", "default=nw=1", str(path)],
                         check=True, capture_output=True, text=True).stdout
    d = dict(line.split("=", 1) for line in out.split() if "=" in line)
    return {"width": int(d["width"]), "height": int(d["height"]),
            "duration_s": float(d.get("duration", "nan"))}


def report(path: Path, limit: int | None = None) -> None:
    """Print size and dimensions of an output; fail when it exceeds ``limit`` bytes."""
    size = path.stat().st_size
    dims = ""
    if path.suffix.lower() in (".png", ".jpg", ".jpeg"):
        from PIL import Image
        with Image.open(path) as im:
            dims = f"{im.size[0]} x {im.size[1]} px"
    elif path.suffix.lower() == ".webp":
        from PIL import Image
        with Image.open(path) as im:
            n, ms = getattr(im, "n_frames", 1), 0
            for k in range(n):
                im.seek(k)
                im.load()
                ms += im.info.get("duration", 0)
            dims = f"{im.size[0]} x {im.size[1]} px, {n} frames, {ms / 1000:.1f} s"
    elif path.suffix.lower() in (".gif", ".mp4"):
        p = probe(path)
        dims = f"{p['width']} x {p['height']} px, {p['duration_s']:.1f} s"
    print(f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}: "
          f"{size / KB:.0f} kB {dims}")
    if limit is not None and size > limit:
        raise SystemExit(f"{path.name} is {size / KB:.0f} kB, above the limit of "
                         f"{limit / KB:.0f} kB")


def save_clean_png(img, path: Path, *, colours: int | None = None) -> None:
    """Save a PIL image as PNG without metadata (no text chunks, no EXIF, no ICC profile);
    ``colours`` quantizes to a palette (keeps transparency) for small files."""
    from PIL import Image

    img = img.copy()
    img.info = {}
    if colours:
        if img.mode == "RGBA":
            img = img.quantize(colors=colours, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        else:
            img = img.convert("RGB").quantize(colors=colours, method=Image.Quantize.MEDIANCUT)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "PNG", optimize=True)


def cutout_alpha(img, feather_px: float = 1.2, white_min: int = 255, shrink_px: int = 0,
                 pocket_min_px: int = 1000):
    """RGBA of a cut-out photo whose background is white: the white (every channel at least
    ``white_min``; below 255 for a JPEG cut-out, whose edge pixels are not exact) that touches
    the image border becomes transparent (white inside the subject stays), the subject's edge
    is pulled in by ``shrink_px`` pixels (no light fringe on dark pages) and softened over
    about ``feather_px`` pixels, so one image serves light and dark pages. Background seen
    through gaps (enclosed regions of exact white of at least ``pocket_min_px`` pixels; the
    white plastic of the parts is not exact white over such areas) becomes transparent too."""
    import numpy as np
    from PIL import Image, ImageFilter
    from scipy import ndimage as ndi

    rgb = img.convert("RGB")
    px = np.asarray(rgb)
    white = (px >= white_min).all(axis=2)
    lab, _ = ndi.label(white)
    keep = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    exact = (px == 255).all(axis=2)
    elab, n = ndi.label(exact)
    if n:
        sizes = np.bincount(elab.ravel())
        big = np.isin(elab, np.nonzero(sizes >= pocket_min_px)[0][1:])   # [1:]: not label 0
        keep |= set(np.unique(lab[big])) - {0}
    bg = np.isin(lab, sorted(keep))
    if shrink_px:
        bg = ndi.binary_dilation(bg, iterations=shrink_px)
    alpha = Image.fromarray(np.where(bg, 0, 255).astype(np.uint8))
    if feather_px:
        alpha = alpha.filter(ImageFilter.GaussianBlur(feather_px))
    out = rgb.copy()
    out.putalpha(alpha)
    return out


def check_no_metadata(path: Path) -> None:
    """Fail when an image carries EXIF, XMP, text chunks or an ICC profile."""
    from PIL import Image

    with Image.open(path) as im:
        keys = {k for k in im.info if k not in ("dpi", "transparency", "gamma", "duration",
                                                 "loop", "background", "version", "jfif",
                                                 "jfif_version", "jfif_unit", "jfif_density",
                                                 "progressive", "progression", "adobe",
                                                 "adobe_transform")}
        exif = im.getexif()
        if keys or len(exif):
            raise SystemExit(f"{path.name} still carries metadata: {sorted(keys)} "
                             f"{dict(exif) if len(exif) else ''}")


def save_webp(frames, path: Path, fps: float, *, lossless: bool = True, quality: int = 80,
              hold_last_s: float = 0.0) -> None:
    """Write an animated WebP (looping, no metadata) from PIL images. RGBA frames keep their
    transparency, so one file can serve the light and the dark GitHub theme. ``quality`` is
    the compression effort for lossless files and the image quality for lossy ones."""
    frames = [f.copy() for f in frames]
    for f in frames:
        f.info = {}
    dur = [round(1000 / fps)] * len(frames)
    if hold_last_s:
        dur[-1] += round(1000 * hold_last_s)
    path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(path, "WEBP", save_all=True, append_images=frames[1:], duration=dur,
                   loop=0, lossless=lossless, quality=quality, method=6, minimize_size=True,
                   allow_mixed=not lossless, exif=b"", xmp=b"", icc_profile=None)
