#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Hero animation of the top README: jaw motion, IMU and sEMG of one take on one clock.

    software/jtsmm/.venv/bin/python scripts/media/hero.py [--external DIR] [--allow-stale]

Reads one take of one dataset participant (default P8, chewing, the take of the JNER
supplementary video) from the pinned paper store of the dataset study (``paper_dataset.yaml``:
variant and snapshot) through ``biomech.anim.source.load_clip``, read-only. Every trace is a
stored array on the master clock: the mandible landmarks and the optical opening angle
(``kinematics``), the IMU opening angle (``imu``) and the sEMG envelopes (``emg``, % of the
largest value recorded). Nothing is filtered or shifted here.

``--theme dark`` writes ``docs/media/hero_dark.gif`` instead, the same animation in the dark
colours of the papers' palette on GitHub's dark page colour (no MP4).

Writes ``docs/media/hero.gif`` (800 px wide, 15 fps, ffmpeg palette pass) and ``hero.mp4``
(1600 px, 30 fps, H.264) into ``docs/media/``; with ``--external`` (or ``$JTSMM_MEDIA_DIR``)
the MP4 goes there instead when it is larger than 10 MB. Only the pseudonym is drawn.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import (FAINT, GRID, INK, INK2, MB, MEDIA, MUTED, OKABE, external_dir,  # noqa: E402
                    need, report, study_dir)

# -- what is shown (all positions and choices at the top) -----------------------------------
PSEUDONYM = 8                 # paper pseudonym (P8); the internal id is looked up, never shown
PHASE = "chewing"
T0_S, DUR_S = 0.5, 10.0       # window from the start of the phase (s), played in real time
TRAIL_S = 1.0                 # incisor trail in the 3-D view (s)
MUSCLES = (("masseter_r", "Masseter R", OKABE["blue"]),          # entity colours of the papers
           ("temporalis_r", "Temporalis R", OKABE["green"]),
           ("digastric_r", "Digastric R", OKABE["vermillion"]))
ANGLE = (("optical", "Optical", INK), ("imu", "IMU", OKABE["sky"]))
VIEW = dict(elev=18, azim=-58, zoom=1.0,      # 3-D camera of the incisor panel
            box=(0.0, 0.01, 0.45, 0.81))          # its axes in figure fractions
GIF = dict(width=800, height=450, fps=15)
MP4 = dict(width=1600, height=900, fps=30, crf=20)
FUTURE_ALPHA = 0.22            # the part of a trace that has not played yet
MP4_EXTERNAL_ABOVE = 10 * MB
GIF_LIMIT = 8 * MB
BG, PANE = "white", (0.97, 0.975, 0.98, 1.0)     # figure and 3-D pane (light theme)


def set_theme(theme: str) -> None:
    """Switch the colours to the light or the dark theme (biomech.viz.style THEMES and
    PALETTE_DARK); the dark GIF has GitHub's dark page colour as background."""
    global INK, INK2, MUTED, GRID, FAINT, MUSCLES, ANGLE, BG, PANE
    if theme == "light":
        return
    from biomech.viz.style import hexcolor
    from media_common import GITHUB_DARK

    INK, INK2, MUTED = hexcolor("ink", "dark"), hexcolor("ink2", "dark"), hexcolor("muted", "dark")
    GRID, FAINT = hexcolor("grid", "dark"), hexcolor("faint", "dark")
    MUSCLES = tuple((k, lab, hexcolor(n, "dark")) for (k, lab, _), n in
                    zip(MUSCLES, ("blue", "green", "vermillion")))
    ANGLE = (("optical", "Optical", INK), ("imu", "IMU", hexcolor("sky", "dark")))
    BG, PANE = GITHUB_DARK, (0.086, 0.106, 0.133, 1.0)        # #161b22


def load(allow_stale: bool):
    """The clip of the pinned paper store (pseudonym only), cut to the window."""
    if allow_stale:
        os.environ["BIOMECH_ALLOW_STALE_SNAPSHOT"] = "1"
    from biomech import papers
    from biomech.anim.source import load_clip
    from biomech.config import load_config
    from biomech.io.context import DataContext

    sdir = study_dir("dataset")
    pset = papers.load(sdir / "paper_dataset.yaml")
    cfg = pset.store_config(load_config(str(sdir / "study.yaml")))
    ctx = DataContext(cfg)
    inv = {v: k for k, v in ctx.pseudonyms().items()}
    clip = load_clip(ctx, inv[PSEUDONYM], PHASE, T0_S, T0_S + DUR_S)
    t0 = clip.segments[0][1]
    k, e, i = clip.kin, clip.emg, clip.imu
    if k is None or e is None or i is None:
        raise SystemExit("the take lacks kinematics, sEMG or IMU data")

    def rel(t):
        return (np.asarray(t, float) - t0) * 1e-6

    names = list(e["names"])
    data = {
        "kin_t": rel(k["t_us"]),
        "lm": {n: np.asarray(k[n], float) for n in ("incisor", "left", "right", "tmj_left",
                                                     "tmj_right")},
        "maxilla": clip.maxilla or {},
        "angle": {"optical": (rel(k["t_us"]), np.asarray(k["theta_deg"], float)),
                  "imu": (rel(i["t_us"]), np.asarray(i["theta_quat"], float))},
        "emg": {m: (rel(e["t_us"]), np.asarray(e["pct"], float)[:, names.index(m)])
                for m, _, _ in MUSCLES},
        "meta": {"snapshot": clip.meta.get("snapshot"), "variant": clip.meta.get("variant")},
    }
    ctx.close()
    return data


def at(t: np.ndarray, y: np.ndarray, tc: float) -> np.ndarray:
    """Value of a sampled series at time ``tc`` (linear; works for (N,) and (N, 3))."""
    if y.ndim == 1:
        return np.interp(tc, t, y)
    return np.array([np.interp(tc, t, y[:, j]) for j in range(y.shape[1])])


def build(data, width: int, height: int, dpi: int):
    """Figure and an ``update(tc)`` function that moves every artist to time ``tc``."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": MUTED,
        "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
        "axes.linewidth": 0.8, "xtick.major.width": 0.8, "ytick.major.width": 0.8,
        "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": INK,
        "axes.titlelocation": "left", "svg.fonttype": "none"})
    if BG != "white":           # dark theme: axes on the page colour, light text
        plt.rcParams.update({"axes.facecolor": BG, "text.color": INK,
                             "legend.labelcolor": INK2})
    # Laid out in figure fractions at 8 x 4.5 in: the GIF (100 dpi) and the MP4 (200 dpi)
    # are the same picture at two resolutions.
    fig = plt.figure(figsize=(width / dpi, height / dpi), dpi=dpi, facecolor=BG)

    # header
    fig.text(0.022, 0.935, "JTS-MM", fontsize=15, weight="bold", color=INK, va="center")
    fig.text(0.145, 0.935, "jaw motion, IMU and muscle activity on one clock", fontsize=11.5,
             color=INK2, va="center")
    clock = fig.text(0.978, 0.935, "", fontsize=11.5, color=INK, ha="right", va="center",
                     family="DejaVu Sans Mono")
    fig.text(0.978, 0.875, f"P{PSEUDONYM}, {PHASE.replace('_', '-')}, real time", fontsize=8.5,
             color=MUTED, ha="right", va="center")
    bar_bg = fig.add_artist(plt.Rectangle((0.0, 0.84), 1.0, 0.006, color=GRID,
                                          transform=fig.transFigure, lw=0))
    bar = fig.add_artist(plt.Rectangle((0.0, 0.84), 0.0, 0.006, color=INK2,
                                       transform=fig.transFigure, lw=0))
    del bar_bg

    # -- 3-D incisor path (left) -------------------------------------------------------------
    # Lower incisor in the frame of the upper jaw (origin: the upper incisor point).
    from matplotlib.ticker import MultipleLocator

    ax3 = fig.add_axes(VIEW["box"], projection="3d", computed_zorder=False)
    lm, kin_t = data["lm"], data["kin_t"]
    inc = lm["incisor"]
    win = (kin_t >= T0_S) & (kin_t <= T0_S + DUR_S)
    pts = np.vstack([inc[win], np.zeros((1, 3))])
    lo, hi = np.nanmin(pts, 0), np.nanmax(pts, 0)
    mid, half = (lo + hi) / 2, (hi - lo).max() / 2 * VIEW["zoom"]
    ax3.set_xlim(mid[0] - half, mid[0] + half)
    ax3.set_ylim(mid[1] - half, mid[1] + half)
    ax3.set_zlim(mid[2] - half, mid[2] + half)
    ax3.set_box_aspect((1, 1, 1), zoom=0.92)
    ax3.view_init(elev=VIEW["elev"], azim=VIEW["azim"])
    for a in (ax3.xaxis, ax3.yaxis, ax3.zaxis):
        a.set_pane_color(PANE)
        a._axinfo["grid"]["color"] = GRID
        a._axinfo["grid"]["linewidth"] = 0.6
        a.line.set_color(MUTED)
        a.set_major_locator(MultipleLocator(10))
        a.set_tick_params(labelsize=7, pad=-2, colors=INK2)
    ax3.set_xlabel("anterior (mm)", labelpad=-6, color=INK2, fontsize=7.5)
    ax3.set_ylabel("left (mm)", labelpad=-6, color=INK2, fontsize=7.5)
    ax3.set_zlabel("superior (mm)", labelpad=-6, color=INK2, fontsize=7.5)
    ax3.text2D(0.04, 1.0, "Lower incisor in 3-D (optical)", transform=ax3.transAxes,
               fontsize=10, weight="bold", color=INK, va="top")
    ax3.plot(inc[win, 0], inc[win, 1], inc[win, 2], color=FAINT, lw=0.9)
    ax3.plot([0], [0], [0], ls="none", marker="s", ms=5, color=MUTED)
    ax3.text(1.5, 0, 1.5, "upper incisor", color=INK2, fontsize=7.5, ha="left")
    (trail,) = ax3.plot([], [], [], color=INK, lw=1.8, solid_capstyle="round")
    (tip,) = ax3.plot([], [], [], ls="none", marker="o", ms=7, mfc=BG, mec=INK,
                      mew=1.8)
    ax3.text2D(0.04, 0.925, f"path of the last {TRAIL_S:g} s", transform=ax3.transAxes,
               fontsize=7.5, color=INK2, va="top")

    # -- time series (right) ----------------------------------------------------------------
    left, w = 0.475, 0.50
    axa = fig.add_axes((left, 0.54, w, 0.24))
    axe = fig.add_axes((left, 0.19, w, 0.24), sharex=axa)
    for ax in (axa, axe):
        ax.set_xlim(T0_S, T0_S + DUR_S)
        ax.grid(True, color=GRID, lw=0.6)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(length=2.5)
    axa.tick_params(labelbottom=False)
    axe.set_xlabel("time (s)", color=INK2, labelpad=1, loc="right")
    axa.set_title("Opening angle (°)", pad=4)
    axe.set_title("sEMG envelope (% of max)", pad=4)

    series = []                    # (axis, t, y, past line, cursor dot)

    def add(ax, t, y, colour, lw, label, ls="-"):
        sel = (t >= T0_S - 0.2) & (t <= T0_S + DUR_S + 0.2)
        t, y = t[sel], y[sel]
        ax.plot(t, y, color=colour, lw=lw, alpha=FUTURE_ALPHA, ls=ls)
        (past,) = ax.plot([], [], color=colour, lw=lw, ls=ls, label=label)
        (dot,) = ax.plot([], [], ls="none", marker="o", ms=4.5, color=colour, mec=BG,
                         mew=0.8, zorder=5)
        series.append((ax, t, y, past, dot))
        return y

    ys = []
    for key, label, colour in ANGLE:
        t, y = data["angle"][key]
        ys.append(add(axa, t, y, colour, 1.8 if key == "optical" else 1.5, label,
                      "-" if key == "optical" else (0, (4, 1.6))))
    lo_a, hi_a = np.nanmin(np.concatenate(ys)), np.nanmax(np.concatenate(ys))
    axa.set_ylim(np.floor(lo_a) - 1, np.ceil(hi_a) + 2)
    ys = []
    for key, label, colour in MUSCLES:
        t, y = data["emg"][key]
        ys.append(add(axe, t, y, colour, 1.4, label))
    axe.set_ylim(0, np.nanmax(np.concatenate(ys)) * 1.08)
    for ax in (axa,):
        ax.legend(loc="lower right", ncol=3, frameon=False, fontsize=8, handlelength=1.6,
                  columnspacing=1.0, borderaxespad=0.0, borderpad=0.0, handletextpad=0.5,
                  bbox_to_anchor=(1.0, 1.02))
    axe.legend(loc="upper left", ncol=3, frameon=False, fontsize=8, handlelength=1.6,
               columnspacing=1.0, borderaxespad=0.0, handletextpad=0.5,
               bbox_to_anchor=(0.0, -0.30))
    cursors = [ax.axvline(T0_S, color=INK, lw=1.0, zorder=4) for ax in (axa, axe)]

    def update(tc: float) -> None:
        clock.set_text(f"t = {tc:5.2f} s")
        bar.set_width((tc - T0_S) / DUR_S)
        cur = at(kin_t, inc, tc)
        s = (kin_t >= tc - TRAIL_S) & (kin_t <= tc)
        tr = np.vstack([inc[s], cur])
        trail.set_data_3d(tr[:, 0], tr[:, 1], tr[:, 2])
        tip.set_data_3d([cur[0]], [cur[1]], [cur[2]])
        for ax, t, y, past, dot in series:
            m = t <= tc
            yc = np.interp(tc, t, y)
            past.set_data(np.r_[t[m], tc], np.r_[y[m], yc])
            dot.set_data([tc], [yc])
        for cl in cursors:
            cl.set_xdata([tc, tc])

    return fig, update


def frames(data, width: int, height: int, fps: int, dpi: int):
    """RGB frames (bytes) of the whole window."""
    fig, update = build(data, width, height, dpi)
    n = int(round(DUR_S * fps))
    for j in range(n):
        update(T0_S + j / fps)
        fig.canvas.draw()
        buf = np.asarray(fig.canvas.buffer_rgba())[:, :, :3]
        if buf.shape[:2] != (height, width):
            raise SystemExit(f"frame is {buf.shape[1]} x {buf.shape[0]}, expected "
                             f"{width} x {height}")
        yield buf.tobytes(), j, fig
    import matplotlib.pyplot as plt
    plt.close(fig)


def encode(data, out: Path, spec: dict, *, gif: bool, still: Path | None = None) -> None:
    ffmpeg = need("ffmpeg")
    w, h, fps = spec["width"], spec["height"], spec["fps"]
    dpi = 100 * w // 800
    with tempfile.TemporaryDirectory() as tmp:
        raw_out = Path(tmp) / "hero_raw.mp4" if gif else out
        enc = (["-c:v", "libx264", "-preset", "veryslow", "-crf", "12", "-pix_fmt", "yuv444p"]
               if gif else
               ["-c:v", "libx264", "-preset", "slow", "-crf", str(spec["crf"]), "-pix_fmt",
                "yuv420p", "-profile:v", "high", "-movflags", "+faststart", "-tune", "animation"])
        p = subprocess.Popen([ffmpeg, "-loglevel", "error", "-y", "-f", "rawvideo",
                              "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                              *enc, "-map_metadata", "-1", str(raw_out)],
                             stdin=subprocess.PIPE)
        for buf, j, fig in frames(data, w, h, fps, dpi):
            p.stdin.write(buf)
            if still is not None and j == int(0.62 * DUR_S * fps):
                fig.savefig(still, dpi=dpi, facecolor=BG)
        p.stdin.close()
        if p.wait():
            raise SystemExit("ffmpeg failed")
        if gif:
            pal = Path(tmp) / "palette.png"
            vf = f"fps={fps},scale={w}:-1:flags=lanczos"
            subprocess.run([ffmpeg, "-loglevel", "error", "-y", "-i", str(raw_out), "-vf",
                            f"{vf},palettegen=max_colors=128:stats_mode=diff", str(pal)],
                           check=True)
            subprocess.run([ffmpeg, "-loglevel", "error", "-y", "-i", str(raw_out), "-i",
                            str(pal), "-lavfi",
                            f"{vf}[x];[x][1:v]paletteuse=dither=none:diff_mode=rectangle",
                            "-loop", "0", str(out)], check=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--external", help="external media folder for videos above 10 MB "
                    "(default: $JTSMM_MEDIA_DIR)")
    ap.add_argument("--allow-stale", action="store_true",
                    help="read the pinned snapshot although the analysis code changed since "
                    "its freeze (values are read, never recomputed)")
    ap.add_argument("--still", type=Path, help="also save one frame as PNG here (for review)")
    ap.add_argument("--theme", choices=("light", "dark"), default="light",
                    help="dark: only docs/media/hero_dark.gif (GitHub's dark theme), no MP4")
    a = ap.parse_args()
    set_theme(a.theme)

    data = load(a.allow_stale)
    print(f"store: {data['meta']['variant']} / {data['meta']['snapshot']}, P{PSEUDONYM} "
          f"{PHASE} {T0_S:g}-{T0_S + DUR_S:g} s")
    MEDIA.mkdir(parents=True, exist_ok=True)
    gif = MEDIA / ("hero.gif" if a.theme == "light" else "hero_dark.gif")
    encode(data, gif, GIF, gif=True, still=a.still)
    report(gif, GIF_LIMIT)
    if a.theme == "dark":
        return
    ext = external_dir(a.external)
    with tempfile.TemporaryDirectory() as tmp:
        mp4 = Path(tmp) / "hero.mp4"
        encode(data, mp4, MP4, gif=False)
        targets = [] if mp4.stat().st_size > MP4_EXTERNAL_ABOVE else [MEDIA / "hero.mp4"]
        if ext is not None:
            targets.append(ext / "hero.mp4")
        if not targets:
            raise SystemExit(f"hero.mp4 is above {MP4_EXTERNAL_ABOVE // MB} MB: give "
                             "--external (or $JTSMM_MEDIA_DIR) for it")
        for target in targets:
            target.write_bytes(mp4.read_bytes())
            report(target)


if __name__ == "__main__":
    main()
