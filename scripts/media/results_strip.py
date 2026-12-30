#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""One wide strip of results for the top README, drawn from the data of the paper figures.

    software/jtsmm/.venv/bin/python scripts/media/results_strip.py

Three panels, drawn again for the README with larger text (not crops of the paper PDFs):

1. frame-interval timing of the systems study (T1 and T2, ``val_timebase`` panel a),
2. agreement with the Qualisys reference (incisor and rotation ECDF with the frames aligned,
   ``val_kin_error_ecdf--form-column_rest`` panels a and b; the own-frame curves are left out),
3. the incisor envelope of the dataset study in the sagittal plane with the P95 box
   (``jnl_requirements`` panel a).

The data are the ``source_data.csv`` files that ``biomech export --paper ...`` writes next to
each figure. The export folders come from the paper sets (``paper_systems.yaml``,
``paper_dataset.yaml``, their default target), so a new pin and a new export need no edit
here. The script warns when an export was made from another snapshot than the one its paper
set pins. Every number in a panel title is computed from the plotted data.

Writes ``docs/media/results.png`` (light theme, white background) and
``docs/media/results_dark.png`` (dark theme, transparent background) with the colours of the
papers (``biomech.viz.style``: T1 vermilion, T2 sky blue, envelope blue, outside the P95 box
vermilion; the dark steps of the same palette in the dark theme).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import KB, MEDIA, check_no_metadata, report, save_clean_png, study_dir  # noqa: E402

# figure folder in the export -> what is used from it
TIMEBASE = "val_timebase--pid-T1"          # panel 0: frame-interval deviation, T1 and T2
ECDF = "val_kin_error_ecdf--form-column_rest"   # panels 0 / 1: incisor / rotation
ENVELOPE = "jnl_requirements"              # panel 0: sagittal envelope
WINDOW_US = 5                              # share of intervals within +- this deviation
SIZE_IN, DPI = (11.0, 4.3), 200           # shown at about 880 px on GitHub (2200 px file)
PNG_LIMIT = 700 * KB
THEMES = ("light", "dark")


def export_dir(study: str, paper: str) -> Path:
    """The export folder of a paper set's default target, with a warning when its snapshot is
    not the pinned one."""
    from biomech import papers

    pset = papers.load(study_dir(study) / paper)
    out = pset.target().out_dir
    man = out / "manifest.json"
    if not man.exists():
        raise SystemExit(f"{out} has no export: run `biomech export --paper {paper}` first")
    prov = json.loads(man.read_text(encoding="utf-8")).get("provenance", {})
    snap = prov.get("snapshot")
    if pset.snapshot and snap != pset.snapshot:
        print(f"warning: {out.name} was exported from {snap}, {paper} pins {pset.snapshot}: "
              "export again for the pinned values")
    print(f"{paper}: {out} (snapshot {snap}, code {prov.get('code_hash')})")
    return out


def series(folder: Path, fig: str) -> pd.DataFrame:
    path = folder / "figures" / fig / "source_data.csv"
    if not path.exists():
        raise SystemExit(f"{path} is missing: export the paper set again")
    return pd.read_csv(path, comment="#")


def load() -> dict:
    sysx = export_dir("jtsmm_validation", "paper_systems.yaml")
    dset = export_dir("dataset", "paper_dataset.yaml")
    out: dict = {"timing": {}, "ecdf": {0: {}, 1: {}}, "env": {}}

    d = series(sysx, TIMEBASE)
    for _, g in d[(d.panel == 0) & (d.kind == "line")].groupby("series"):
        out["timing"][str(g.label.iloc[0])] = (g.x.to_numpy(float), g.y.to_numpy(float))

    d = series(sysx, ECDF)
    for (p, _), g in d.groupby(["panel", "series"]):
        lab = str(g.label.iloc[0])
        if g.kind.iloc[0] == "line" and lab.endswith("frames aligned"):
            out["ecdf"][p][lab.split(",")[0]] = (g.x.to_numpy(float), g.y.to_numpy(float))
        elif g.kind.iloc[0] == "vline":
            out["ecdf"][p]["bound"] = float(g.x.iloc[0])

    d = series(dset, ENVELOPE)
    d = d[d.panel == 0]
    env = out["env"]
    env["paths"] = [(g.x.to_numpy(float), g.y.to_numpy(float))
                    for _, g in d[d.role == "faint"].groupby("series")]
    env["fill"] = [(g.x.to_numpy(float), g.y.to_numpy(float))
                   for _, g in d[d.role == "summary:fill"].groupby("series")]
    env["outline"] = [(g.x.to_numpy(float), g.y.to_numpy(float))
                      for _, g in d[(d.role == "summary") & (d.kind == "line")].groupby("series")]
    env["out"] = [(g.x.to_numpy(float), g.y.to_numpy(float))
                  for _, g in d[d.role == "summary:out"].groupby("series")]
    box = d[d.role == "threshold"]
    env["box"] = (box.x.to_numpy(float), box.y.to_numpy(float))
    org = d[(d.role == "accent") & (d.kind == "scatter")]
    env["origin"] = (float(org.x.iloc[0]), float(org.y.iloc[0]))
    return out


def ecdf_median(x: np.ndarray, y: np.ndarray) -> float:
    return float(np.interp(50.0, y, x))


def draw(data: dict, theme: str, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from biomech.viz.style import hexcolor

    def c(name: str) -> str:
        return hexcolor(name, theme)

    ink, ink2, muted, grid = c("ink"), c("ink2"), c("muted"), c("grid")
    pid = {"T1": c("vermillion"), "T2": c("sky")}
    blue, out_col = c("blue"), c("vermillion")
    faint = c("context") if theme == "light" else c("faint")
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10.5, "axes.edgecolor": muted,
        "axes.labelcolor": ink2, "xtick.color": ink2, "ytick.color": ink2,
        "axes.linewidth": 0.8, "xtick.major.width": 0.8, "ytick.major.width": 0.8,
        "xtick.labelsize": 9.5, "ytick.labelsize": 9.5, "axes.labelsize": 10.5,
        "legend.fontsize": 9.5, "text.color": ink})
    fig = plt.figure(figsize=SIZE_IN, dpi=DPI)
    fig.patch.set_alpha(0.0 if theme == "dark" else 1.0)
    if theme == "light":
        fig.patch.set_facecolor("white")
    # columns (figure fractions): timing | incisor ECDF | rotation ECDF | sagittal envelope
    bottom, height = 0.135, 0.605
    ax_t = fig.add_axes((0.06, bottom, 0.20, height))
    ax_i = fig.add_axes((0.36, bottom, 0.16, height))
    ax_r = fig.add_axes((0.545, bottom, 0.16, height), sharey=ax_i)
    ax_e = fig.add_axes((0.815, bottom, 0.165, height))
    for ax in (ax_t, ax_i, ax_r, ax_e):
        ax.set_facecolor("none")
        ax.grid(True, color=grid, lw=0.6)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(length=3)

    def head(x: float, title: str, sub: str) -> None:
        fig.text(x, 0.965, title, fontsize=12.5, weight="bold", color=ink, va="top")
        fig.text(x, 0.885, sub, fontsize=10, color=ink2, va="top", linespacing=1.35)

    # 1. frame timing ----------------------------------------------------------------------
    share = {}
    for lab, (x, y) in sorted(data["timing"].items()):
        pct = 100.0 * y / y.sum()
        ax_t.plot(x, pct, color=pid[lab], lw=1.8, label=lab, marker="o", ms=2.6)
        share[lab] = 100.0 * y[np.abs(x) <= WINDOW_US].sum() / y.sum()
    ax_t.set_xlabel("Interval − median (µs)")
    ax_t.set_ylabel("Frame intervals (%)")
    ax_t.set_ylim(0, None)
    ax_t.legend(frameon=False, loc="upper right", handlelength=1.4)
    labs = sorted(share)
    head(0.012, "Camera frames on a 1 µs clock",
         " and ".join(f"{share[k]:.0f} % ({k})" for k in labs)
         + f" of the frame\nintervals within ±{WINDOW_US} µs of their median")

    # 2. agreement --------------------------------------------------------------------------
    med = {}
    for p, ax, unit in ((0, ax_i, "mm"), (1, ax_r, "°")):
        e = data["ecdf"][p]
        for lab in sorted(k for k in e if k != "bound"):
            x, y = e[lab]
            ax.plot(x, y, color=pid[lab], lw=1.9, label=lab)
            med[(p, lab)] = ecdf_median(x, y)
        b = e["bound"]
        ax.axvline(b, color=ink2, lw=1.1, ls=(0, (4, 2.5)))
        ax.text(b, 104, f" bound {b:g} {unit}".replace(" °", "°"), color=ink2,
                fontsize=9, va="bottom", ha="left")
        ax.set_xlim(0, None)
        ax.set_xlabel(("Incisor difference (mm)", "Rotation difference (°)")[p])
    ax_i.set_ylim(0, 114)
    ax_i.set_yticks([0, 25, 50, 75, 100])
    ax_i.set_ylabel("Frames (cumulative %)")
    ax_r.tick_params(labelleft=False)
    ax_r.legend(frameon=False, loc="lower right", handlelength=1.4)
    labs = sorted({k[1] for k in med})
    head(0.31, "Millimetre agreement with Qualisys",
         "median difference with the frames of both systems\naligned: "
         + ", ".join(f"{lab} {med[(0, lab)]:.1f} mm and {med[(1, lab)]:.1f}°"
                     for lab in labs))

    # 3. envelope ---------------------------------------------------------------------------
    env = data["env"]
    for x, y in env["paths"]:
        ax_e.plot(x, y, color=faint, lw=0.7, zorder=1)
    for x, y in env["fill"]:
        ax_e.fill(x, y, color=blue, alpha=0.14 if theme == "light" else 0.22, lw=0, zorder=2)
    for x, y in env["out"]:
        ax_e.fill(x, y, color=out_col, alpha=0.65, lw=0, zorder=3)
    for x, y in env["outline"]:
        ax_e.plot(x, y, color=blue, lw=1.6, zorder=4)
    bx, by = env["box"]
    ax_e.plot(bx, by, color=ink2, lw=1.3, ls=(0, (4, 2.5)), zorder=5)
    ox, oy = env["origin"]
    ax_e.plot([ox], [oy], marker="x", ms=7, mew=1.6, color=ink, zorder=6, ls="none")
    ax_e.text(bx.max() - 0.5, by.min() + 1.2, "P95 box", ha="right", va="bottom", fontsize=9,
              color=ink2, zorder=6)
    ax_e.set_aspect("equal", adjustable="datalim")
    ax_e.set_xlabel("Anterior (mm)")
    ax_e.set_ylabel("Superior (mm)")
    w, h = np.ptp(bx), np.ptp(by)
    head(0.745, f"Incisor envelope, {len(env['paths'])} adults",
         f"sagittal plane, P95 box {w:.0f} × {h:.0f} mm,\n"
         "vermilion outside the box, × rest")

    raw = path.with_suffix(".raw.png")
    fig.savefig(raw, dpi=DPI, transparent=(theme == "dark"),
                facecolor="none" if theme == "dark" else "white")
    plt.close(fig)
    from PIL import Image
    with Image.open(raw) as im:
        img = im.convert("RGBA") if theme == "dark" else im.convert("RGB")
    raw.unlink()
    save_clean_png(img, path, colours=256)
    check_no_metadata(path)
    report(path, PNG_LIMIT)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--theme", choices=(*THEMES, "both"), default="both")
    a = ap.parse_args()
    data = load()
    MEDIA.mkdir(parents=True, exist_ok=True)
    for theme in (THEMES if a.theme == "both" else (a.theme,)):
        draw(data, theme, MEDIA / ("results.png" if theme == "light" else "results_dark.png"))


if __name__ == "__main__":
    main()
