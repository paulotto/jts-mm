#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Photo of the worn system with the sEMG electrodes for the README, eyes blurred.

    software/jtsmm/.venv/bin/python scripts/media/worn_photo.py --source PHOTO

``PHOTO`` is the cut-out ``jtsmm_t2_cut.jpg`` of the systems paper's image folder (comparison
participant T2 in a test session with the head and jaw arrays, their IMUs and the JTS-MM sEMG
electrodes; background white), the photo of panel b of Fig. 1 of that paper. As in the paper,
the eye region is blurred (the same ellipse and blur as there), the white background becomes
transparent, the photo is cropped to the panel's box and scaled to ``WIDTH`` px, and
``docs/media/worn.webp`` is written without EXIF, GPS, XMP or ICC data (checked after
writing). The cut-out is pasted back at its offset in the original photo first, so the
positions below are pixels of the original. The source is never changed.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import KB, MEDIA, check_no_metadata, cutout_alpha, report  # noqa: E402

OUT = MEDIA / "worn.webp"
# from the systems paper's figure script (tools/fig_setup.py, panel b), original pixels
ORIGINAL_SIZE = (3472, 4624)
CUT_OFFSET = (0, 1429)                # where jtsmm_t2_cut.jpg sits in the original
BOX = (700, 1450, 2620, 3700)         # the panel's box, a little wider for the README
EYES = (1480, 2080, 235, 200)         # centre x, y and radii of the blurred ellipse
WIDTH = 1200
QUALITY = 86
LIMIT = 500 * KB


def blur_eyes(im, cx: int, cy: int, rx: int, ry: int):
    """The eye region blurred with a soft elliptical edge (as panel b of the paper)."""
    from PIL import Image, ImageDraw, ImageFilter

    pad = 60
    box = (cx - rx - pad, cy - ry - pad, cx + rx + pad, cy + ry + pad)
    big = im.crop((box[0] - 100, box[1] - 100, box[2] + 100, box[3] + 100))
    bl = big.filter(ImageFilter.GaussianBlur(45)).crop((100, 100, 100 + box[2] - box[0],
                                                        100 + box[3] - box[1]))
    mask = Image.new("L", bl.size, 0)
    ImageDraw.Draw(mask).ellipse((pad, pad, pad + 2 * rx, pad + 2 * ry), fill=255)
    im.paste(bl, box[:2], mask.filter(ImageFilter.GaussianBlur(25)))
    return im


def main() -> None:
    from PIL import Image, ImageOps

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", type=Path, required=True, help="jtsmm_t2_cut.jpg")
    a = ap.parse_args()

    with Image.open(a.source) as cut:
        cut = ImageOps.exif_transpose(cut).convert("RGB")
        canvas = Image.new("RGB", ORIGINAL_SIZE, (255, 255, 255))
        canvas.paste(cut, CUT_OFFSET)
    # the transparency from the exact white, before the blur softens anything near the face
    alpha = cutout_alpha(canvas, white_min=250, shrink_px=1).getchannel("A")   # JPEG cut-out
    im = blur_eyes(canvas, *EYES)
    im.putalpha(alpha)
    im = im.crop(BOX)
    h = round(im.height * WIDTH / im.width)
    im = im.resize((WIDTH, h), Image.Resampling.LANCZOS)
    clean = Image.frombytes(im.mode, im.size, im.tobytes())   # pixels only: no info, no exif
    OUT.parent.mkdir(parents=True, exist_ok=True)
    clean.save(OUT, "WEBP", quality=QUALITY, method=6)
    check_no_metadata(OUT)
    report(OUT, LIMIT)


if __name__ == "__main__":
    main()
