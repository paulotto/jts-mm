#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Renders of the HAT (KiCad 3-D viewer) for the README, and its turntable animation.

    software/jtsmm/.venv/bin/python scripts/media/hat.py [--only views|turntable] [--jobs N]

Needs ``kicad-cli`` (KiCad 9 or newer, ``pcb render``). Reads
``hardware/jtsmm_hat/jtsmm_hat.kicad_pcb`` with the 3-D models of its footprints and writes

* ``docs/media/hat_top.png``, ``hat_bottom.png``: orthographic views of both sides,
  transparent background, cropped to the board;
* ``docs/media/hat_3d.png``: a perspective view of the top side;
* on request (``--only turntable``, not part of the default run since 2026-12-03, when the
  READMEs switched to the still views): ``docs/media/hardware.webp`` and ``hardware_bottom.webp``,
  turntables of the top and the bottom side of the board (``TURN`` below), animated WebP with a
  transparent background.

The bottom side is rendered with the basic quality setting: the high setting draws the
shadows of the top-side parts through the board as grey ghosts around it.

KiCad's library model of the QFN-60 package (``QFN_MODEL``) prints "RP2354A" and a logo on the
chip, but the board carries an RP2350A. The renders therefore read a temporary copy of the board
(next to it, so ``${KIPRJMOD}`` paths resolve; removed afterwards) whose MCU model is a copy of
the library model with the marking in the body colour. The design files are not changed.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import (MB, MEDIA, ROOT, check_no_metadata, need,  # noqa: E402
                    report, save_clean_png)

PCB = ROOT / "hardware" / "jtsmm_hat" / "jtsmm_hat.kicad_pcb"
QFN_MODEL = "${KICAD10_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/QFN-60-1EP_7x7mm_P0.4mm_EP3.4x3.4mm.step"
QFN_MARKING_RGB = "0.8235294117647058432, 0.8235294117647058432, 0.8235294117647058432"
QFN_BODY_RGB = "0.2235294117647058654, 0.2235294117647058654, 0.2235294117647058654"
BOARD = PCB          # the board the renders read (main() points it at the render copy)


def render_copy(tmp: Path) -> Path:
    """A copy of the board next to it whose MCU model has no part marking (see the module
    docstring). The caller removes it."""
    import os

    lib = Path(QFN_MODEL.replace("${KICAD10_3DMODEL_DIR}", os.environ.get(
        "KICAD10_3DMODEL_DIR", "/usr/share/kicad/3dmodels")))
    step = lib.read_text(encoding="latin-1")
    if step.count(QFN_MARKING_RGB) != 1:
        raise SystemExit(f"{lib.name}: marking colour not found once, check QFN_MARKING_RGB")
    unmarked = tmp / "qfn60_unmarked.step"
    unmarked.write_text(step.replace(QFN_MARKING_RGB, QFN_BODY_RGB), encoding="latin-1")
    board = PCB.read_text(encoding="utf-8")
    if board.count(QFN_MODEL) != 1:
        raise SystemExit(f"{PCB.name}: the MCU model {QFN_MODEL} is not used exactly once")
    out = PCB.with_name(".media_render.kicad_pcb")
    out.write_text(board.replace(QFN_MODEL, str(unmarked)), encoding="utf-8")
    return out
VIEWS = {   # output -> render options, final width (px)
    "hat_top.png": (["--side", "top", "--quality", "high"], 1400),
    "hat_bottom.png": (["--side", "bottom", "--quality", "basic"], 1400),
    "hat_3d.png": (["--side", "top", "--quality", "high", "--perspective",
                    "--rotate", "-55,0,30", "--zoom", "0.9"], 1400),
}
RENDER_SIZE = (2400, 1650)
PAD_PX = 24
ALPHA_CUT = 200            # alpha (0-255) from which a render pixel belongs to the board
VIEW_LIMIT = 1 * MB
# 120 steps of 3 degrees at 12 frames/s: one turn in 10 s (60 steps, 5 s, was too fast)
# 240 steps of 1.5 degrees at 8 frames/s: one turn in 30 s (slow enough to read the parts)
TURN = dict(tilt=-55, steps=240, size=(1280, 900), zoom=0.85, webp_width=720, fps=8,
            webp_quality=65)
ANIM_LIMIT = 8 * MB


def render(out: Path, opts: list[str], size: tuple[int, int]) -> None:
    cmd = [need("kicad-cli"), "pcb", "render", "-o", str(out), "-w", str(size[0]), "-h",
           str(size[1]), "--background", "transparent", *opts, str(BOARD)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode or not out.exists():
        raise SystemExit(f"kicad-cli failed for {out.name}:\n{res.stdout[-2000:]}"
                         f"{res.stderr[-2000:]}")


def views(tmp: Path) -> None:
    from PIL import Image

    for name, (opts, width) in VIEWS.items():
        raw = tmp / name
        render(raw, opts, RENDER_SIZE)
        with Image.open(raw) as im:
            im = im.convert("RGBA")
            # drop the soft drop shadow (alpha below ALPHA_CUT): it turns into a grey box on a
            # light page and vanishes on a dark one; the board itself is opaque
            im.putalpha(im.getchannel("A").point(lambda a: 255 if a >= ALPHA_CUT else 0))
            l, t, r, b = im.getchannel("A").getbbox()
            im = im.crop((max(l - PAD_PX, 0), max(t - PAD_PX, 0), min(r + PAD_PX, im.width),
                          min(b + PAD_PX, im.height)))
            h = round(im.height * width / im.width)
            im = im.resize((width, h), Image.Resampling.LANCZOS)
            save_clean_png(im, MEDIA / name)
        check_no_metadata(MEDIA / name)
        report(MEDIA / name, VIEW_LIMIT)


TURN_SIDES = {   # side -> (output, render quality; basic below, as for hat_bottom.png)
    "top": ("hardware.webp", "high"),
    "bottom": ("hardware_bottom.webp", "basic"),
}


def turntable(tmp: Path, jobs: int, cache: Path | None, side: str = "top") -> None:
    from PIL import Image

    n = TURN["steps"]
    name, quality = TURN_SIDES[side]
    fdir = cache or tmp
    fdir.mkdir(parents=True, exist_ok=True)
    tag = "" if side == "top" else f"{side}_"         # top keeps the frame names of earlier runs
    frames = [fdir / f"turn_{tag}{TURN['tilt']}_{n}_unmarked_{k:03d}.png" for k in range(n)]

    def one(k: int) -> None:
        if frames[k].exists():          # a kept frame of an earlier run (--cache)
            return
        z = 360.0 * k / n
        render(frames[k], ["--side", side, "--quality", quality, "--perspective",
                           "--zoom", str(TURN["zoom"]), "--rotate",
                           f"{TURN['tilt']},0,{z:g}"], TURN["size"])

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        for k, _ in enumerate(pool.map(one, range(n))):
            if k % 12 == 0:
                print(f"turntable frame {k + 1}/{n}", flush=True)
    # one crop for all frames (the union of the board's extents), so the board stays put
    box = None
    for f in frames:
        with Image.open(f) as im:
            bb = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
        box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]),
                                      max(box[2], bb[2]), max(box[3], bb[3]))
    l, t, r, b = box
    l, t, r, b = l - PAD_PX, t - PAD_PX, r + PAD_PX, b + PAD_PX
    w, h = (r - l) // 2 * 2, (b - t) // 2 * 2
    # animated WebP with alpha: the soft drop shadow (alpha below ALPHA_CUT) is dropped as in
    # the still views, so no grey box shows on a dark page
    hw = round(h * TURN["webp_width"] / w)
    anim = []
    for f in frames:
        with Image.open(f) as im:
            im = im.convert("RGBA").crop((l, t, l + w, t + h))
            im.putalpha(im.getchannel("A").point(lambda a: a if a >= ALPHA_CUT else 0))
            anim.append(im.resize((TURN["webp_width"], hw), Image.Resampling.LANCZOS))
    webp = MEDIA / name
    anim[0].save(webp, save_all=True, append_images=anim[1:], duration=round(1000 / TURN["fps"]),
                 loop=0, quality=TURN["webp_quality"], method=6, lossless=False)
    report(webp, ANIM_LIMIT)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", choices=("views", "turntable"))
    ap.add_argument("--jobs", type=int, default=3, help="parallel kicad-cli renders")
    ap.add_argument("--cache", type=Path, help="keep the turntable frames here and reuse them")
    ap.add_argument("--side", choices=("top", "bottom", "both"), default="both",
                    help="turntable side(s) (default both)")
    a = ap.parse_args()
    MEDIA.mkdir(parents=True, exist_ok=True)
    global BOARD
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        BOARD = render_copy(tmp)
        try:
            if a.only in (None, "views"):
                views(tmp)
            if a.only == "turntable":
                for side in (("top", "bottom") if a.side == "both" else (a.side,)):
                    turntable(tmp, a.jobs, a.cache, side)
        finally:
            BOARD.unlink(missing_ok=True)
            BOARD.with_suffix(".kicad_prl").unlink(missing_ok=True)   # written by kicad-cli


if __name__ == "__main__":
    main()
