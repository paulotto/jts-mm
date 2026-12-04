# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Small SVG writer for the editable 2-D build figures (``hat_connectors.py``, ``wiring.py``).

Every figure is one SVG with named Inkscape layers (``inkscape:groupmode="layer"``), text as
text and the colours below; :func:`publish` writes the SVG to ``docs/media/assembly/`` and exports
the light PNG (white background) and the ``*_dark.png`` for GitHub's dark theme (the same SVG
with the background layer transparent and the colours swapped by :data:`DARK`; that SVG is made
for the export only, never stored). The scripts overwrite their SVGs: hand edits are lost on
the next run, so change the parameters at the top of the script instead.

Colour key (one meaning per hue within a figure, the rule of the paper figures; Okabe-Ito of
``biomech.viz.style``; blue and orange as in ``architecture.svg``):
sEMG green, IMU orange, camera trigger blue, shield and analog ground (``AGND``) purple,
caution vermillion. Wires, the Pi and the MCU are ink.
"""

from __future__ import annotations

import html
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import KB, MEDIA, check_no_metadata, need, report, run, save_clean_png  # noqa: E402

BUILD = MEDIA / "assembly"
FONT = "'Times New Roman',Times,'Liberation Serif',serif"   # as docs/media/architecture.svg
PNG_LIMIT = 300 * KB

# light colours (biomech.viz.style PALETTE and THEMES["light"])
INK, INK2, MUTED, CONTEXT, FAINT = "#1F2328", "#57606A", "#8C959F", "#B8BEC6", "#D8DCE0"
WHITE, BOARD = "#FFFFFF", "#F6F8FA"
HALO = "#FEFEFE"     # page colour behind crossings and cable breaks (dark: GitHub's page)
SEMG, IMU, TRIG, SHIELD, CAUTION = "#009E73", "#E69F00", "#0072B2", "#CC79A7", "#D55E00"

# dark counterparts (biomech.viz.style PALETTE_DARK and THEMES["dark"])
DARK = {
    INK: "#E6EDF3", INK2: "#A8B3BD", MUTED: "#7D8590", CONTEXT: "#5C6670", FAINT: "#3A424B",
    WHITE: "#161B22", BOARD: "#161B22", HALO: "#0D1117",
    SEMG: "#00A27A", IMU: "#C28400", TRIG: "#1F80C4", SHIELD: "#B46399", CAUTION: "#DA6A12",
}


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def style(**kw) -> str:
    """CSS style attribute from keyword arguments (``stroke_width`` -> ``stroke-width``)."""
    return ";".join(f"{k.replace('_', '-')}:{v}" for k, v in kw.items())


def text(x: float, y: float, s: str | list, size: float = 20, colour: str = INK,
         weight: str = "normal", anchor: str = "start", italic: bool = False,
         ident: str | None = None) -> str:
    """One line of text. ``s`` is a string or a list of (string, weight) runs (tspans)."""
    st = style(font_family=FONT, font_size=f"{size:g}px", font_weight=weight,
               font_style="italic" if italic else "normal", fill=colour, text_anchor=anchor)
    if isinstance(s, str):
        body = esc(s)
    else:
        body = "".join(f'<tspan style="font-weight:{w}">{esc(t)}</tspan>' for t, w in s)
    idattr = f' id="{ident}"' if ident else ""
    return (f'<text{idattr} xml:space="preserve" x="{x:.1f}" y="{y:.1f}" style="{st}">'
            f'{body}</text>')


def line(pts, colour: str = INK, width: float = 2, dash: str | None = None,
         cap: str = "round") -> str:
    d = " ".join(f"{'M' if i == 0 else 'L'}{x:.1f},{y:.1f}" for i, (x, y) in enumerate(pts))
    st = style(fill="none", stroke=colour, stroke_width=f"{width:g}", stroke_linecap=cap,
               stroke_linejoin="round")
    if dash:
        st += f";stroke-dasharray:{dash}"
    return f'<path d="{d}" style="{st}"/>'


def path(d: str, colour: str = INK, width: float = 2, fill: str = "none",
         dash: str | None = None) -> str:
    st = style(fill=fill, stroke=colour, stroke_width=f"{width:g}", stroke_linecap="round",
               stroke_linejoin="round")
    if dash:
        st += f";stroke-dasharray:{dash}"
    return f'<path d="{d}" style="{st}"/>'


def rect(x, y, w, h, stroke: str = INK, fill: str = "none", width: float = 2, r: float = 0,
         fill_opacity: float | None = None, dash: str | None = None) -> str:
    st = style(fill=fill, stroke=stroke, stroke_width=f"{width:g}")
    if fill_opacity is not None:
        st += f";fill-opacity:{fill_opacity:g}"
    if dash:
        st += f";stroke-dasharray:{dash}"
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r:g}" '
            f'style="{st}"/>')


def circle(cx, cy, r, stroke: str = INK, fill: str = "none", width: float = 2) -> str:
    return (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:g}" '
            f'style="{style(fill=fill, stroke=stroke, stroke_width=f"{width:g}")}"/>')


def group(ident: str, items: list[str]) -> str:
    return f'<g id="{ident}">' + "".join(items) + "</g>"


class Figure:
    """Named Inkscape layers over a ``background`` layer."""

    def __init__(self, width: float, height: float, title: str, layers: tuple = ()):
        """``layers``: names in drawing order (bottom first) after ``background``; a layer not
        named here is added on top when first used."""
        self.w, self.h, self.title = width, height, title
        self.layers: dict[str, list[str]] = {"background": [
            f'<rect x="0" y="0" width="{width:g}" height="{height:g}" style="fill:{WHITE}"/>']}
        for name in layers:
            self.layers[name] = []

    def add(self, layer: str, *items: str) -> None:
        self.layers.setdefault(layer, []).extend(items)

    def svg(self) -> str:
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
               'xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
               f'width="{self.w:g}" height="{self.h:g}" viewBox="0 0 {self.w:g} {self.h:g}" '
               'version="1.1">',
               f"<title>{esc(self.title)}</title>"]
        for name, items in self.layers.items():
            out.append(f'<g inkscape:groupmode="layer" id="layer-{name}" '
                       f'inkscape:label="{name}">')
            out.extend(items)
            out.append("</g>")
        out += ["</svg>", ""]
        return "\n".join(out)


def dark(svg: str) -> str:
    """The figure for a dark page: background layer transparent, colours swapped."""
    svg, n = re.subn(r'(inkscape:label="background">\s*<rect [^>]*?style=")fill:#FFFFFF',
                     r"\1fill:none", svg, count=1, flags=re.I)
    if n != 1:
        raise SystemExit("background rect not found in the SVG")
    table = {k.upper(): v for k, v in DARK.items()}
    return re.sub(r"(fill|stroke):(#[0-9a-fA-F]{6})",
                  lambda m: f"{m.group(1)}:{table.get(m.group(2).upper(), m.group(2))}", svg)


def publish(fig: Figure, stem: str, width_px: int = 1600, limit: int = PNG_LIMIT) -> None:
    """Write ``docs/media/assembly/<stem>.svg`` and export ``<stem>.png`` and ``<stem>_dark.png``."""
    from PIL import Image

    svg = fig.svg()
    BUILD.mkdir(parents=True, exist_ok=True)
    svg_path = BUILD / f"{stem}.svg"
    svg_path.write_text(svg, encoding="utf-8")
    report(svg_path)
    png, png_dark = BUILD / f"{stem}.png", BUILD / f"{stem}_dark.png"
    inkscape = need("inkscape")
    with tempfile.TemporaryDirectory() as tmp:
        raw = Path(tmp) / f"{stem}.png"
        run([inkscape, str(svg_path), "--export-type=png", f"--export-filename={raw}",
             f"--export-width={width_px}", "--export-background=#ffffff",
             "--export-background-opacity=1"], capture_output=True)
        with Image.open(raw) as im:     # octree keeps the hues exact (median cut shifts them)
            save_clean_png(im.convert("RGB").quantize(colors=256, method=Image.Quantize.FASTOCTREE,
                                                      dither=Image.Dither.NONE), png)
        dsvg = Path(tmp) / f"{stem}_dark.svg"
        dsvg.write_text(dark(svg), encoding="utf-8")
        raw = Path(tmp) / f"{stem}_dark.png"
        run([inkscape, str(dsvg), "--export-type=png", f"--export-filename={raw}",
             f"--export-width={width_px}", "--export-background-opacity=0"],
            capture_output=True)
        with Image.open(raw) as im:
            save_clean_png(im.convert("RGBA"), png_dark, colours=256)
    for p in (png, png_dark):
        check_no_metadata(p)
        report(p, limit)
