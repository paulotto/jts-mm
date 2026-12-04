#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Photos of the build guide: crop, blur, scale and clean the originals, or write placeholders.

    software/jtsmm/.venv/bin/python scripts/media/build_photos.py process --source DIR [DIR ...]
    software/jtsmm/.venv/bin/python scripts/media/build_photos.py placeholders [--force]
    software/jtsmm/.venv/bin/python scripts/media/build_photos.py list

The shots, their sources, crops and blur ellipses are in ``build_photos.yaml`` next to this
script; that file is the editable source of every photo. ``process`` reads each shot whose
original (``source``, or ``<id>.jpg/.jpeg/.png`` for a shot still to be taken) is in one of the
folders, turns it upright (EXIF), converts it to sRGB (embedded ICC profile, e.g. Display P3 of
a phone), crops it, blurs the ellipses, scales it to its width and writes
``docs/media/assembly/<id>.webp`` without EXIF, GPS, XMP or ICC data (checked after writing). The
originals are never changed. ``placeholders`` writes a grey card with the shot's title for every
shot whose photo does not exist yet (``--force``: for every shot), under the same name, so the
docs do not change when the photo arrives.
"""

from __future__ import annotations

import argparse
import io
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import KB, MEDIA, check_no_metadata, report  # noqa: E402

HERE = Path(__file__).resolve().parent
SPEC = HERE / "build_photos.yaml"
OUT = MEDIA / "assembly"
LIMIT = 400 * KB
# placeholder card
CARD_RATIO = 0.62            # height / width
CARD_BG, CARD_FG, CARD_LINE = (236, 238, 241), (70, 76, 86), (180, 186, 196)


def load() -> tuple[dict, list[dict]]:
    import yaml
    spec = yaml.safe_load(SPEC.read_text(encoding="utf-8"))
    return spec.get("defaults", {}), spec["shots"]


def find_source(shot: dict, folders: list[Path]) -> Path | None:
    names = [shot["source"]] if shot.get("source") else [shot["id"] + e for e in (".jpg", ".jpeg", ".png", ".JPG", ".PNG")]
    for d in folders:
        for n in names:
            if (d / n).is_file():
                return d / n
    return None


def blur_ellipse(im, cx: int, cy: int, rx: int, ry: int):
    from PIL import Image, ImageDraw, ImageFilter
    pad = max(rx, ry) // 3
    box = (max(cx - rx - pad, 0), max(cy - ry - pad, 0), min(cx + rx + pad, im.width), min(cy + ry + pad, im.height))
    part = im.crop(box).filter(ImageFilter.GaussianBlur(max(rx, ry) / 5))
    mask = Image.new("L", part.size, 0)
    ImageDraw.Draw(mask).ellipse((cx - rx - box[0], cy - ry - box[1], cx + rx - box[0], cy + ry - box[1]), fill=255)
    im.paste(part, box[:2], mask.filter(ImageFilter.GaussianBlur(pad / 2 or 1)))
    return im


def save(im, path: Path, quality: int) -> None:
    from PIL import Image
    clean = Image.frombytes(im.mode, im.size, im.tobytes())     # pixels only: no info, no exif
    path.parent.mkdir(parents=True, exist_ok=True)
    clean.save(path, "WEBP", quality=quality, method=6)
    check_no_metadata(path)
    report(path, LIMIT)


def process(shot: dict, src: Path, d: dict) -> None:
    from PIL import Image, ImageCms, ImageOps
    with Image.open(src) as raw:
        icc = raw.info.get("icc_profile")
        im = ImageOps.exif_transpose(raw).convert("RGB")
    if icc:
        im = ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(icc)),
                                       ImageCms.createProfile("sRGB"), outputMode="RGB")
    if shot.get("crop"):
        im = im.crop(tuple(shot["crop"]))
    for e in shot.get("blur") or []:
        im = blur_ellipse(im, *e)
    w = int(shot.get("width", d.get("width", 900)))
    im = im.resize((w, round(im.height * w / im.width)), Image.Resampling.LANCZOS)
    save(im, OUT / f"{shot['id']}.webp", int(d.get("quality", 82)))


def placeholder(shot: dict, d: dict) -> None:
    from PIL import Image, ImageDraw, ImageFont
    w = int(shot.get("width", d.get("width", 900)))
    h = round(w * CARD_RATIO)
    im = Image.new("RGB", (w, h), CARD_BG)
    dr = ImageDraw.Draw(im)
    dr.rectangle((6, 6, w - 7, h - 7), outline=CARD_LINE, width=3)
    try:
        big = ImageFont.truetype("DejaVuSans-Bold.ttf", w // 26)
        small = ImageFont.truetype("DejaVuSans.ttf", w // 38)
    except OSError:
        big = small = ImageFont.load_default()
    dr.text((w / 2, h * 0.30), "Photo to come", font=big, fill=CARD_FG, anchor="mm")
    lines = textwrap.wrap(shot["title"], width=56)
    y = h * 0.45
    for ln in lines:
        dr.text((w / 2, y), ln, font=small, fill=CARD_FG, anchor="mm")
        y += small.size * 1.35
    save(im, OUT / f"{shot['id']}.webp", 80)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("process", help="make the photos from the originals")
    p.add_argument("--source", type=Path, nargs="+", required=True, help="folders with the originals")
    p.add_argument("--only", nargs="*", help="shot ids")
    p = sp.add_parser("placeholders", help="grey cards for the photos still missing")
    p.add_argument("--force", action="store_true", help="for every shot, also those with a photo")
    sp.add_parser("list", help="the shots and their state")
    a = ap.parse_args()
    d, shots = load()
    if a.cmd == "list":
        for s in shots:
            exists = (OUT / f"{s['id']}.webp").exists()
            state = ("placeholder" if exists else "missing") if not s.get("source") else ("photo" if exists else "missing")
            print(f"{s['id']:<24} {state:<8} source={s.get('source') or '(to be taken)'}")
            if not s.get("source"):
                print(f"{'':<24} shoot: {s.get('shoot', '')}")
        return
    if a.cmd == "placeholders":
        for s in shots:
            if a.force or not (OUT / f"{s['id']}.webp").exists():
                placeholder(s, d)
        return
    done = 0
    for s in shots:
        if a.only and s["id"] not in a.only:
            continue
        src = find_source(s, a.source)
        if src is None:
            print(f"{s['id']}: no original found, skipped")
            continue
        process(s, src, d)
        done += 1
    print(f"{done} photo(s) written to {OUT}")


if __name__ == "__main__":
    main()
