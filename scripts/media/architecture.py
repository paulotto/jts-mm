#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Architecture and time base of JTS-MM for the README (from Fig. 2 of the systems paper).

    software/jtsmm/.venv/bin/python scripts/media/architecture.py [--source DIR]

Two steps:

1. ``--source DIR`` (the paper's figure folder holding ``fig_architecture.svg`` and the photo
   it links, ``photo_rig.png``): copies the SVG to ``docs/media/architecture.svg`` with the
   photo embedded (JPEG, no metadata), a white margin and a generic serif fallback for the
   font, so the file is self-contained and renders on GitHub. The named Inkscape layers
   (background, photo, blocks, wires, latches, timing, labels) and the text stay as they are.
   Without ``--source`` the committed ``docs/media/architecture.svg`` is the source.
2. Renders ``docs/media/architecture.png`` (1600 px wide, white background) with Inkscape,
   and ``docs/media/architecture_dark.png`` for GitHub's dark theme: the same SVG with the
   diagram colours swapped for their dark counterparts (``media_common.DIAGRAM_DARK``) and a
   transparent background. The dark SVG is generated for the render only, never stored.

Edit ``docs/media/architecture.svg`` in Inkscape, then run step 2 again; step 1 overwrites
hand edits.
"""

from __future__ import annotations

import argparse
import base64
import io
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import (DIAGRAM_DARK, KB, MEDIA, check_no_metadata, cutout_alpha, need,  # noqa: E402
                          report, run, save_clean_png)

SVG = MEDIA / "architecture.svg"
PNG = MEDIA / "architecture.png"
PNG_DARK = MEDIA / "architecture_dark.png"
WIDTH_PX = 1600
MARGIN_PT = 10.0
PHOTO_MAX_PX = 900            # longest side of the embedded photo
FONT_FALLBACK = "'Times New Roman',Times,'Liberation Serif',serif"
PNG_LIMIT = 600 * KB


def embed_photo(svg: str, folder: Path) -> str:
    """Replace every linked raster image by a data URI without metadata: JPEG, or PNG with a
    transparent background for a cut-out photo (white background touching its border, as the
    paper's photo since 2026-12-03), so it sits on the dark theme without a white box."""
    import numpy as np
    from PIL import Image

    def repl(m: re.Match) -> str:
        src = folder / m.group(1)
        with Image.open(src) as im:
            im = im.convert("RGB")
            cut = cutout_alpha(im, white_min=250, shrink_px=1)
            if (np.asarray(cut.getchannel("A")) < 128).mean() > 0.10:
                im = cut
            im.thumbnail((PHOTO_MAX_PX, PHOTO_MAX_PX), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            if im.mode == "RGBA":
                im.save(buf, "PNG", optimize=True)               # no text chunks, no icc
                kind = "png"
            else:
                im.save(buf, "JPEG", quality=88, optimize=True)  # no exif, no icc
                kind = "jpeg"
        data = base64.b64encode(buf.getvalue()).decode("ascii")
        return f'xlink:href="data:image/{kind};base64,{data}"'

    out, n = re.subn(r'xlink:href="([^"#:]+\.(?:png|jpe?g))"', repl, svg)
    if n == 0:
        print("no linked image found in the SVG")
    return out


def pad(svg: str, margin: float) -> str:
    """Grow the canvas by ``margin`` on every side (background rect included)."""
    m = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', svg)
    if not m:
        raise SystemExit("the SVG has no viewBox")
    x, y, w, h = map(float, m.groups())
    nw, nh = w + 2 * margin, h + 2 * margin
    svg = svg.replace(m.group(0), f'viewBox="{x - margin:g} {y - margin:g} {nw:g} {nh:g}"', 1)
    svg = re.sub(r'(<svg[^>]*?)width="[\d.]+pt" height="[\d.]+pt"',
                 rf'\1width="{nw:g}pt" height="{nh:g}pt"', svg, count=1)
    bg = re.search(r'(inkscape:label="background"[^<]*<rect )x="[-\d.]+" y="[-\d.]+" '
                   r'width="[\d.]+" height="[\d.]+"', svg)
    if bg:
        svg = svg.replace(bg.group(0), f'{bg.group(1)}x="{x - margin:g}" y="{y - margin:g}" '
                                       f'width="{nw:g}" height="{nh:g}"', 1)
    return svg


def import_svg(folder: Path) -> None:
    src = folder / "fig_architecture.svg"
    svg = src.read_text(encoding="utf-8")
    svg = embed_photo(svg, folder)
    svg = svg.replace("font-family:'Times New Roman'", f"font-family:{FONT_FALLBACK}")
    svg = pad(svg, MARGIN_PT)
    SVG.parent.mkdir(parents=True, exist_ok=True)
    SVG.write_text(svg, encoding="utf-8")
    report(SVG)


def dark(svg: str) -> str:
    """The diagram for a dark page: background layer transparent, colours swapped."""
    svg, n = re.subn(r'(inkscape:label="background"><rect [^>]*?style=")fill:#ffffff',
                     r"\1fill:none", svg, count=1)
    if n != 1:
        raise SystemExit("background rect not found in the SVG")
    table = {k.lower(): v for k, v in DIAGRAM_DARK.items()}
    return re.sub(r"(fill|stroke):(#[0-9a-fA-F]{6})",
                  lambda m: f"{m.group(1)}:{table.get(m.group(2).lower(), m.group(2))}", svg)


def render() -> None:
    from PIL import Image

    inkscape = need("inkscape")
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "architecture.png"
        run([inkscape, str(SVG), "--export-type=png", f"--export-filename={raw}",
             f"--export-width={WIDTH_PX}", "--export-background=#ffffff",
             "--export-background-opacity=1"], capture_output=True)
        with Image.open(raw) as im:
            save_clean_png(im.convert("RGB"), PNG, colours=256)
        dsvg = Path(tmp) / "architecture_dark.svg"
        dsvg.write_text(dark(SVG.read_text(encoding="utf-8")), encoding="utf-8")
        raw = Path(tmp) / "architecture_dark.png"
        run([inkscape, str(dsvg), "--export-type=png", f"--export-filename={raw}",
             f"--export-width={WIDTH_PX}", "--export-background-opacity=0"],
            capture_output=True)
        with Image.open(raw) as im:
            save_clean_png(im.convert("RGBA"), PNG_DARK, colours=256)
    for p in (PNG, PNG_DARK):
        check_no_metadata(p)
        report(p, PNG_LIMIT)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", type=Path, help="figure folder of the paper (fig_architecture.svg"
                    " and photo_rig.png); omit to render the committed SVG")
    a = ap.parse_args()
    if a.source:
        import_svg(a.source)
    elif not SVG.exists():
        raise SystemExit(f"{SVG} does not exist yet: give --source once")
    render()


if __name__ == "__main__":
    main()
