#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Photo of the recorder rig for the README (no people), without metadata.

    software/jtsmm/.venv/bin/python scripts/media/rig_photo.py --source PHOTO

``PHOTO`` is the original rig photo (``jtsmm_rig_3d_parts.png`` of the systems paper's image
folder: two cameras, the HAT on the Raspberry Pi, the head and jaw arrays with their IMUs and
the pointer, on a lab table; no person), or its cut-out ``jtsmm_rig_3d_parts_cut.png``
(background white, used whole). The script crops the original (``CROP``, original pixels),
converts it from its embedded colour profile to sRGB (a cut-out takes the profile of its
original), scales it to ``WIDTH`` px and writes ``docs/media/rig.webp`` without EXIF, GPS, XMP or
ICC data (checked after writing). The white background of a cut-out becomes transparent, so the
photo sits on light and dark pages alike. The original is never changed.
"""

from __future__ import annotations

import argparse
import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import KB, MEDIA, check_no_metadata, cutout_alpha, report  # noqa: E402

OUT = MEDIA / "rig.webp"
CROP = (420, 380, 5712, 4130)        # left, top, right, bottom in original pixels
WIDTH = 1600
QUALITY = 84
LIMIT = 600 * KB


def main() -> None:
    from PIL import Image, ImageCms

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--source", type=Path, required=True,
                    help="original rig photo or its cut-out (*_cut.*)")
    a = ap.parse_args()

    with Image.open(a.source) as im:
        icc = im.info.get("icc_profile")
        if not icc and a.source.stem.endswith("_cut"):
            # a cut-out keeps the pixels of the original but not its colour profile (Display P3
            # for the rig photos): take the profile of the original next to it
            for orig in sorted(a.source.parent.glob(a.source.stem[:-4] + ".*")):
                with Image.open(orig) as o:
                    icc = o.info.get("icc_profile")
                if icc:
                    print(f"colour profile from {orig.name}")
                    break
        im = im.convert("RGB")
        cut = a.source.stem.endswith("_cut")        # a cut-out is already framed
        # the transparency of a cut-out from its raw pixels, while the white is exact
        alpha = cutout_alpha(im).getchannel("A") if cut else None
        if icc:
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            im = ImageCms.profileToProfile(im, src, ImageCms.createProfile("sRGB"),
                                           outputMode="RGB")
        if cut:
            im.putalpha(alpha)
        else:
            im = im.crop(CROP)
        h = round(im.height * WIDTH / im.width)
        im = im.resize((WIDTH, h), Image.Resampling.LANCZOS)
        clean = Image.frombytes(im.mode, im.size, im.tobytes())   # pixels only: no info, no exif
    OUT.parent.mkdir(parents=True, exist_ok=True)
    clean.save(OUT, "WEBP", quality=QUALITY, method=6)
    check_no_metadata(OUT)
    report(OUT, LIMIT)


if __name__ == "__main__":
    main()
