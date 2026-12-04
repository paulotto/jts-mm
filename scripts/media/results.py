#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Three result plots for the README, rasterized from the exported paper figures.

    software/jtsmm/.venv/bin/python scripts/media/results.py

Reads the figure PDFs of the paper exports (``biomech export --paper ...``; the exports of
the pinned snapshots live in ``data/analysis/<study>/paper_*/``) and writes PNGs with a white
background into ``docs/media/`` (``FIGURES`` below: source, resolution, optional crop). The
figures are not changed: a crop keeps whole panels only (``rows`` / ``cols``: the first panel
rows / columns, cut at the first blank band of ``BLANK_PT`` after them). The snapshot
each export was made from is printed.
Needs ``pdftoppm`` (poppler).
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import KB, MEDIA, ROOT, check_no_metadata, need, report, save_clean_png  # noqa: E402

STORE = ROOT / "data" / "analysis"
# output -> (export folder, figure, dpi, crop); crop ("rows", n) keeps the first n panel rows,
# ("cols", n) the first n panel columns
FIGURES = {
    "results_timebase.png": ("jtsmm_validation/paper_systems", "val_timebase--pid-T1", 300,
                             ("cols", 1)),
    "results_agreement.png": ("jtsmm_validation/paper_systems", "val_kin_error_ecdf", 180, None),
    "results_dataset.png": ("icorr2027/paper_dataset/journal", "jnl_requirements", 180,
                            ("rows", 1)),
}
LIMIT = 600 * KB
# A blank band of at least BLANK_PT (pt of the figure) separates two panel rows or columns;
# the gap between tick labels and an axis label is smaller (9 pt in jnl_requirements).
BLANK_PT = 10.5
PAD_PX = 16


def crop_rows(img: np.ndarray, n: int, blank_px: int) -> np.ndarray:
    """Keep the first ``n`` panel rows: cut at the n-th blank horizontal band (all white over
    ``blank_px`` rows) that follows ink."""
    ink = (img < 245).any(axis=(1, 2)) if img.ndim == 3 else (img < 245).any(axis=1)
    rows = np.flatnonzero(ink)
    top = max(rows[0] - PAD_PX, 0)
    found, run_len, seen = 0, 0, False
    for y in range(rows[0], img.shape[0]):
        if ink[y]:
            seen, run_len = True, 0
            continue
        run_len += 1
        if seen and run_len == blank_px:
            found += 1
            if found == n:
                return img[top:y - blank_px + PAD_PX]
            seen = False
    raise SystemExit("no blank band found to crop at")


def close_gaps(img: np.ndarray, min_gap_px: int, keep_px: int) -> np.ndarray:
    """Shorten every blank vertical band wider than ``min_gap_px`` to ``keep_px`` (panels
    keep their content and order; only empty space between them goes)."""
    ink = (img.min(axis=2) < 245).any(axis=0)
    keep = np.ones(img.shape[1], bool)
    x = 0
    while x < len(ink):
        if ink[x]:
            x += 1
            continue
        end = x
        while end < len(ink) and not ink[end]:
            end += 1
        if end - x > min_gap_px and x > 0 and end < len(ink):
            keep[x + keep_px // 2:end - keep_px // 2] = False
        x = end
    return img[:, keep]


def trim(img: np.ndarray) -> np.ndarray:
    """Cut blank margins (keeps ``PAD_PX``)."""
    ink = img.min(axis=2) < 245
    ys, xs = np.flatnonzero(ink.any(axis=1)), np.flatnonzero(ink.any(axis=0))
    return img[max(ys[0] - PAD_PX, 0):ys[-1] + PAD_PX, max(xs[0] - PAD_PX, 0):xs[-1] + PAD_PX]


def provenance(folder: Path) -> str:
    m = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    p = m.get("provenance", {})
    return f"snapshot {p.get('snapshot')}, code {p.get('code_hash')}"


def main() -> None:
    from PIL import Image

    pdftoppm = need("pdftoppm")
    MEDIA.mkdir(parents=True, exist_ok=True)
    for out, (folder, fig, dpi, crop) in FIGURES.items():
        exp = STORE / folder
        pdf = exp / "figures" / fig / f"{fig}.pdf"
        if not pdf.exists():
            raise SystemExit(f"{pdf} is missing: run the paper export first")
        with tempfile.TemporaryDirectory() as tmp:
            stem = Path(tmp) / "fig"
            subprocess.run([pdftoppm, "-r", str(dpi), "-png", "-singlefile", str(pdf),
                            str(stem)], check=True)
            with Image.open(f"{stem}.png") as im:
                bg = Image.new("RGB", im.size, "white")
                bg.paste(im.convert("RGBA"), mask=im.convert("RGBA").getchannel("A"))
        arr = np.asarray(bg)
        blank = round(BLANK_PT * dpi / 72)
        if crop is not None and crop[0] == "rows":
            arr = trim(crop_rows(arr, crop[1], blank))
            # the cropped panel row keeps the column layout of the full figure: close the
            # empty space between its panels
            arr = close_gaps(arr, min_gap_px=round(36 * dpi / 72), keep_px=round(18 * dpi / 72))
        elif crop is not None and crop[0] == "cols":
            arr = trim(crop_rows(arr.transpose(1, 0, 2), crop[1], blank).transpose(1, 0, 2))
        img = Image.fromarray(arr)
        save_clean_png(img, MEDIA / out, colours=256)
        check_no_metadata(MEDIA / out)
        print(f"{out}: {fig} ({folder}, {provenance(exp)})")
        report(MEDIA / out, LIMIT)


if __name__ == "__main__":
    main()
