#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""The 3D-printed parts in use, one tile per part, for the README.

    hardware/mechanical/.venv/bin/python scripts/media/parts.py

Runs in the tools environment of ``hardware/mechanical`` (``make venv`` there: pyvista,
trimesh, Pillow) and needs Inkscape for the PNG. The versions come from ``usage`` in
``hardware/mechanical/parts.yaml`` (dataset study and systems study); every used variant is
rendered from its STL with the renderer of ``hardware/mechanical/tools/render.py`` (same
camera per part, one colour for all parts here), cropped to the part and placed in
``docs/media/parts.svg`` (named layers ``background``, ``renders``, ``labels``; renders
embedded, text as text). ``docs/media/parts.png`` is the Inkscape export of that SVG, and
``docs/media/parts_dark.png`` the export of the same SVG for GitHub's dark theme (transparent
background, light text, ``DARK`` below; that SVG is made for the export only).
Sizes and printed masses are those of ``hardware/mechanical/renders/index.json``. No scan
data and no anatomical meshes are used.
"""

from __future__ import annotations

import base64
import html
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MECH = ROOT / "hardware" / "mechanical"
sys.path.insert(0, str(MECH / "tools"))
sys.path.insert(0, str(HERE))

from media_common import KB, MEDIA, check_no_metadata, need, report, save_clean_png  # noqa: E402

# -- layout (px of the 1600-px canvas) ------------------------------------------------------
W = 1600
MARGIN, GAP = 36, 20
COLS = 5
TILE_W, IMG_H = (W - 2 * MARGIN - (COLS - 1) * GAP) // COLS, 230
ROW_HEAD, LABEL_H, ROW_GAP = 46, 88, 24
FONT = "'DejaVu Sans',Verdana,Arial,sans-serif"
INK, INK2, RULE = "#1F2328", "#57606A", "#D8DCE0"
# dark theme: ink and rule of biomech.viz.style THEMES["dark"]
DARK = {INK: "#E6EDF3", INK2: "#A8B3BD", RULE: "#3A424B"}
COLOUR = "#8fb3d9"                 # the "printed" colour of the mechanical renders
EMBED_SCALE = 1.5                  # embedded render resolution relative to the tile
PNG_LIMIT = 600 * KB

PART = {"teeth_attachment": "Teeth attachment", "mouth_marker": "Jaw array",
        "head_marker": "Head array", "calibration_tool": "Pointer",
        "ct_calibrater": "Pivot cup", "trueness_ladder": "Trueness ladder",
        "trueness_array": "Trueness array"}
# A tile is a part id, or (part id, participant, title suffix, note): the variant that this
# participant wore (``usage.overrides``, else the study's), with the suffix after the part
# name and the note after the variant label.
ROWS = [
    ("Dataset study", "icorr2027",
     ("teeth_attachment", "mouth_marker", "head_marker", "calibration_tool", "ct_calibrater")),
    ("Systems study (reflective markers added for the Qualisys reference)", "jtsmm_validation",
     ("teeth_attachment", "mouth_marker",
      ("head_marker", "s10", " (T1)", "markers stuck on"),
      ("head_marker", None, " (T2)", ""),
      "calibration_tool")),
    ("Calibration and trueness parts (systems study)", "jtsmm_validation",
     ("ct_calibrater", "trueness_ladder", "trueness_array")),
]
NOTE = "Masses are print estimates (about 10 % infill), without IMU, cable and tags."


def variant_label(title: str) -> str:
    """The variant title without CAD or print dates."""
    t = re.sub(r"\s*\((?:print|CAD state)[^)]*\)", "", title)
    return re.sub(r"\s*\d{4}-\d{2}-\d{2}", "", t).strip()


def render_png(man, part_id: str, vid: str, tmp: Path) -> Path:
    import numpy as np
    import trimesh
    from render import DEFAULT_VIEW, render

    part = man.parts[part_id]
    stl = part.variants[vid].stl
    views = (man.doc.get("render") or {}).get("views") or {}
    view = {**DEFAULT_VIEW, **(views.get(part_id) or {})}
    b = trimesh.load(stl, force="mesh").bounds
    half = float(np.linalg.norm(b[1] - b[0])) / 2 * 1.02
    out = tmp / f"{part_id}__{vid}.png"
    render(stl, out, COLOUR, view, b.mean(axis=0), half)
    return out


def embed(png: Path, box_w: int, box_h: int) -> tuple[str, int, int]:
    """Crop to the part, scale to fit the box, return (data URI, width, height) in box px."""
    from PIL import Image

    with Image.open(png) as im:
        im = im.convert("RGBA")
        im = im.crop(im.getchannel("A").getbbox())
        s = min(box_w / im.width, box_h / im.height)
        w, h = round(im.width * s), round(im.height * s)
        im = im.resize((round(w * EMBED_SCALE), round(h * EMBED_SCALE)),
                       Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im.quantize(colors=128, method=Image.Quantize.FASTOCTREE).save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii"), w, h


def text(x, y, s, size, colour=INK, weight="normal", anchor="start") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" style="font-family:{FONT};font-size:{size}px;'
            f'font-weight:{weight};fill:{colour};text-anchor:{anchor}">{html.escape(s)}</text>')


def main() -> None:
    from common import INDEX, manifest      # hardware/mechanical/tools/common.py
    from PIL import Image

    man = manifest()
    usage = man.doc.get("usage") or {}
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    body, labels = [], []
    y = MARGIN
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        cache: dict[tuple[str, str], Path] = {}
        for head, study, parts in ROWS:
            labels.append(text(MARGIN, y + 26, head, 24, weight="bold"))
            body.append(f'<rect x="{MARGIN}" y="{y + 38}" width="{W - 2 * MARGIN}" height="1.5" '
                        f'style="fill:{RULE}"/>')
            y += ROW_HEAD
            for k, tile in enumerate(parts):
                pid, who, suffix, extra = (tile, None, "", "") if isinstance(tile, str) else tile
                over = ((usage.get("overrides") or {}).get(study) or {}).get(who) or {}
                vid = over.get(pid, usage[study][pid])
                key = (pid, vid)
                if key not in cache:
                    cache[key] = render_png(man, pid, vid, tmp)
                uri, w, h = embed(cache[key], TILE_W - 20, IMG_H - 10)
                x0 = MARGIN + k * (TILE_W + GAP)
                body.append(f'<image x="{x0 + (TILE_W - w) / 2:.1f}" y="{y + (IMG_H - h) / 2:.1f}" '
                            f'width="{w}" height="{h}" xlink:href="{uri}"/>')
                g = index[f"{pid}/{vid}"]
                size = " \u00d7 ".join(f"{v:.0f}" for v in g["size_mm"])
                sub = variant_label(man.parts[pid].variants[vid].title)
                sub = f"{sub}, {extra}" if extra else sub
                mass = g.get("mass_printed_g")
                labels.append(text(x0 + TILE_W / 2, y + IMG_H + 24, PART[pid] + suffix, 21,
                                   weight="bold", anchor="middle"))
                labels.append(text(x0 + TILE_W / 2, y + IMG_H + 49, sub, 16, INK2,
                                   anchor="middle"))
                info = f"{size} mm" + (f", \u2248{mass:.0f} g" if mass else "")
                labels.append(text(x0 + TILE_W / 2, y + IMG_H + 71, info, 16, INK2,
                                   anchor="middle"))
            y += IMG_H + LABEL_H + ROW_GAP
    labels.append(text(MARGIN, y + 4, NOTE, 16, INK2))
    H = y + 24
    svg = "\n".join([
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" version="1.1">',
        '<g inkscape:groupmode="layer" id="background" inkscape:label="background">'
        f'<rect x="0" y="0" width="{W}" height="{H}" style="fill:#ffffff"/></g>',
        '<g inkscape:groupmode="layer" id="renders" inkscape:label="renders">',
        *body, "</g>",
        '<g inkscape:groupmode="layer" id="labels" inkscape:label="labels">',
        *labels, "</g>", "</svg>", ""])
    svg_path = MEDIA / "parts.svg"
    svg_path.parent.mkdir(parents=True, exist_ok=True)
    svg_path.write_text(svg, encoding="utf-8")
    report(svg_path)
    png = MEDIA / "parts.png"
    png_dark = MEDIA / "parts_dark.png"
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / "parts.png"
        subprocess.run([need("inkscape"), str(svg_path), "--export-type=png",
                        f"--export-filename={raw}", f"--export-width={W}",
                        "--export-background=#ffffff", "--export-background-opacity=1"],
                       check=True, capture_output=True)
        with Image.open(raw) as im:
            save_clean_png(im.convert("RGB"), png, colours=256)
        dark = svg.replace('<rect x="0" y="0" width="{}" height="{}" style="fill:#ffffff"/>'
                           .format(W, H), "", 1)
        for light, dk in DARK.items():
            dark = dark.replace(f"fill:{light}", f"fill:{dk}")
        dsvg = Path(tmp) / "parts_dark.svg"
        dsvg.write_text(dark, encoding="utf-8")
        raw = Path(tmp) / "parts_dark.png"
        subprocess.run([need("inkscape"), str(dsvg), "--export-type=png",
                        f"--export-filename={raw}", f"--export-width={W}",
                        "--export-background-opacity=0"], check=True, capture_output=True)
        with Image.open(raw) as im:
            save_clean_png(im.convert("RGBA"), png_dark, colours=256)
    for p in (png, png_dark):
        check_no_metadata(p)
        report(p, PNG_LIMIT)


if __name__ == "__main__":
    main()
