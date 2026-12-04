#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""The time base of the architecture diagram as an animation, for the top README.

    software/jtsmm/.venv/bin/python scripts/media/timebase.py [--external DIR] [--still PNG]

The lower half of ``docs/media/architecture.svg`` set in motion: a cursor runs along master
time, the trigger line is pulled low at each falling edge (the exposure), each camera frame
gets its number n and its frame time (edge + half the exposure), sEMG samples tick at a fixed
rate and IMU reports arrive at irregular times. Every event drops a stamp onto the one master
time axis, the stamp the RP2350 stores with it.

Schematic and not to scale, as in the diagram. Taken from the recorder configuration
(``software/jtsmm/etc/jtsmm.yaml``) and printed in the footer: the trigger rate
(``mcu.trigger.rate_hz``), the exposure (``mcu.trigger.pulse.width_us``, the trigger pulse
sets the exposure) and the sEMG rate (``mcu.emg.sample_rate_sps``). Drawn to that scale is
only the exposure as a share of the trigger period. The sEMG ticks (``EMG_PER_PERIOD`` per
trigger period instead of rate / trigger rate) and the IMU report times (``IMU_*``, a fixed
random jitter about a mean interval) are schematic ratios, like the diagram's.

Same colours and labels as the diagram (serif text, trigger and cameras blue, IMU orange,
sEMG ink). Writes ``docs/media/timebase.webp`` (light theme) and ``timebase_dark.webp``
(dark theme), both animated WebP with a transparent background, and ``timebase.mp4`` (light
theme on white, H.264) into ``docs/media/``, or into the external folder (``--external`` or
``$JTSMM_MEDIA_DIR``) when it is larger than ``MP4_EXTERNAL_ABOVE``.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import (DIAGRAM_DARK, MB, MEDIA, ROOT, external_dir, need,  # noqa: E402
                          report, save_webp)

CONFIG = ROOT / "software" / "jtsmm" / "etc" / "jtsmm.yaml"
# -- schematic choices (time unit: one trigger period) ---------------------------------------
PERIODS = 3                    # trigger periods shown
T_START, T_END = -0.15, 3.05   # visible window
EDGE0 = 0.0                    # first falling edge
EMG_PER_PERIOD = 16            # schematic: sEMG ticks per trigger period (diagram: 16-17)
EMG_PHASE = 0.03
IMU_MEAN, IMU_JITTER, IMU_SEED = 0.205, 0.055, 7   # schematic IMU report times (periods)
# -- animation --------------------------------------------------------------------------------
FPS = 20
RUN_S, HOLD_S, FADE_S = 6.0, 1.2, 0.4    # cursor run, hold of the full picture, fade-out
SIZE_IN, DPI = (8.0, 3.2), 200           # 1600 x 640 px; shown at about 880 px on GitHub
MP4_EXTERNAL_ABOVE = 2 * MB
WEBP_LIMIT = 2 * MB

LIGHT = {"ink": "#1d2126", "ink2": "#6b7280", "blue": "#0072B2", "orange": "#E69F00",
         "chip": "#e7f0f7", "bg": "#ffffff"}
DARK = {k: DIAGRAM_DARK.get(v, v) for k, v in LIGHT.items()}
DARK["chip"], DARK["bg"] = DIAGRAM_DARK["#e7f0f7"], "#0d1117"


def config() -> dict:
    import yaml

    d = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    trig = d["mcu"]["trigger"]
    return {"trigger_hz": float(trig["rate_hz"]),
            "exposure_us": float(trig["pulse"]["width_us"]),
            "emg_sps": float(d["mcu"]["emg"]["sample_rate_sps"])}


def events(cfg: dict) -> dict:
    """Times (in trigger periods) of every event in the window."""
    period_us = 1e6 / cfg["trigger_hz"]
    expo = cfg["exposure_us"] / period_us                  # exposure, share of a period
    edges = EDGE0 + np.arange(PERIODS)
    emg = np.arange(EMG_PHASE, T_END, 1.0 / EMG_PER_PERIOD)
    emg = emg[emg >= T_START + 0.02]
    rng = np.random.default_rng(IMU_SEED)
    imu, t = [], 0.06
    while t < T_END - 0.02:
        imu.append(t)
        t += IMU_MEAN + rng.uniform(-IMU_JITTER, IMU_JITTER)
    return {"edges": edges, "expo": expo, "frames": edges + expo / 2, "emg": emg,
            "imu": np.array(imu)}


def build(ev: dict, cfg: dict, col: dict):
    """Figure and ``update(tc, alpha)``: everything up to master time ``tc`` drawn."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({"font.family": "serif",
                         "font.serif": ["Times New Roman", "Liberation Serif", "DejaVu Serif"],
                         "mathtext.fontset": "stix", "font.size": 11})
    fig = plt.figure(figsize=SIZE_IN, dpi=DPI)
    fig.patch.set_alpha(0.0)
    ax = fig.add_axes((0.17, 0.17, 0.80, 0.66))
    ax.set_xlim(T_START, T_END)
    ax.set_ylim(0.35, 5.75)
    ax.axis("off")
    ax.patch.set_alpha(0.0)
    ink, ink2, blue, orange = col["ink"], col["ink2"], col["blue"], col["orange"]

    # lanes (y) and their labels, as in the diagram
    Y_TRIG, Y_CAM, Y_EMG, Y_IMU, Y_AX = 5.0, 3.85, 2.8, 1.85, 0.75
    HI, LO = Y_TRIG + 0.28, Y_TRIG - 0.28
    lab = dict(transform=fig.transFigure, ha="left", va="center")
    def ylab(y):                          # data y -> figure y
        return fig.transFigure.inverted().transform(ax.transData.transform((0, y)))[1]
    fig.text(0.025, ylab(Y_TRIG), "trigger line", color=blue, fontsize=12.5, **lab)
    fig.text(0.025, ylab(Y_CAM) + 0.02, "camera frames", color=blue, fontsize=12.5, **lab)
    fig.text(0.025, ylab(Y_CAM) - 0.045, "assigned by k(n)", color=ink2, fontsize=10,
             style="italic", **lab)
    fig.text(0.025, ylab(Y_EMG), "sEMG samples", color=ink, fontsize=12.5, **lab)
    fig.text(0.025, ylab(Y_IMU), "IMU reports", color=orange, fontsize=12.5, **lab)
    fig.text(0.025, 0.935, "Time base", color=ink, fontsize=14, weight="bold", **lab)
    fig.text(0.145, 0.935, "(schematic, not to scale)", color=ink2, fontsize=11.5, **lab)
    fig.text(0.975, 0.935, r"every event is stamped with $t_\mathrm{master}$ by the "
             "RP2350", color=ink2, fontsize=11, transform=fig.transFigure, ha="right",
             va="center")
    period_ms = 1e3 / cfg["trigger_hz"]
    fig.text(0.17, 0.045,
             f"Configured: trigger {cfg['trigger_hz']:g} Hz, exposure "
             f"{cfg['exposure_us'] / 1e3:g} ms, sEMG {cfg['emg_sps']:g} samples/s. "
             f"sEMG and IMU ticks drawn at schematic rates.", color=ink2, fontsize=9.5,
             transform=fig.transFigure, ha="left", va="center")

    # master time axis
    ax.annotate("", xy=(T_END, Y_AX), xytext=(T_START, Y_AX),
                arrowprops=dict(arrowstyle="-|>", color=ink, lw=1.0, mutation_scale=10))
    ax.text(T_END, Y_AX - 0.32, r"master time $t_\mathrm{master}$", color=ink, ha="right",
            va="top", fontsize=11.5, style="italic")
    for e in ev["edges"]:
        ax.plot([e, e], [Y_AX - 0.1, Y_AX + 0.1], color=ink, lw=1.0)
    ax.text(ev["edges"][0] + 0.5, Y_AX - 0.32, f"trigger period ({period_ms:g} ms)",
            color=ink2, ha="center", va="top", fontsize=10.5)

    # trigger trace: x, y of the full square wave (high, falling edge, low for the exposure)
    xs, ys = [T_START], [HI]
    for e in ev["edges"]:
        xs += [e, e, e + ev["expo"], e + ev["expo"]]
        ys += [HI, LO, LO, HI]
    xs.append(T_END - 0.05)
    ys.append(HI)
    xs, ys = np.array(xs), np.array(ys)
    ax.plot(xs, ys, color=blue, lw=1.4, alpha=0.13, solid_joinstyle="miter")
    (trace,) = ax.plot([], [], color=blue, lw=1.8, solid_joinstyle="miter")

    art = []          # (time, artists, kind) revealed when the cursor passes
    for k, (e, f) in enumerate(zip(ev["edges"], ev["frames"])):
        a = [ax.plot([e], [LO], "o", color=blue, ms=5.5, zorder=5)[0]]
        if k == 0:
            a.append(ax.text(e + ev["expo"] / 2, Y_TRIG + 0.42, "exposure", color=ink2,
                             ha="center", va="bottom", fontsize=10.5))
            a.append(ax.text(e + ev["expo"] / 2 + 0.04, LO - 0.12,
                             "falling edge starts the exposure", color=ink2, ha="left",
                             va="top", fontsize=10.5))
        art.append((e, a, "edge"))
        b = [ax.plot([f, f], [LO - 0.05, Y_CAM + 0.22], color=ink2, lw=0.9, ls=(0, (2, 2)))[0],
             ax.text(f, Y_CAM, f"n = {k}", color=blue, ha="center", va="center", fontsize=11,
                     bbox=dict(boxstyle="round,pad=0.25,rounding_size=0.25", fc=col["chip"],
                               ec="none"))]
        if k == 0:
            b.append(ax.text(f - 0.1, Y_CAM - 0.5, "frame time = edge + ½ exposure",
                             color=ink2, ha="left", va="center", fontsize=10.5))
        art.append((f, b, "frame"))
    for t in ev["emg"]:
        art.append((t, [ax.plot([t, t], [Y_EMG + 0.25, Y_EMG - 0.05], color=ink, lw=0.8)[0],
                        ax.plot([t], [Y_EMG - 0.05], "o", color=ink, ms=2.3)[0]], "emg"))
    for t in ev["imu"]:
        art.append((t, [ax.plot([t, t], [Y_IMU + 0.3, Y_IMU - 0.08], color=orange, lw=1.4)[0],
                        ax.plot([t], [Y_IMU - 0.08], "o", color=orange, ms=5)[0]], "imu"))
    # stamps on the master axis, one per event, in the colour of its source
    stamp_col = {"edge": blue, "frame": None, "emg": ink, "imu": orange}
    stamp_len = {"edge": 0.26, "emg": 0.13, "imu": 0.2}
    stamps = []
    for t, _, kind in art:
        if stamp_col[kind] is None:
            continue
        (s,) = ax.plot([t, t], [Y_AX, Y_AX + stamp_len[kind]], color=stamp_col[kind],
                       lw=1.6 if kind != "emg" else 0.8, zorder=4)
        stamps.append((t, s))
    # the drop of the newest stamp: a short-lived line from the event down to the axis
    lane = {"edge": LO, "emg": Y_EMG - 0.05, "imu": Y_IMU - 0.08}
    drops = [(t, ax.plot([t, t], [Y_AX, lane[kind]], color=stamp_col[kind], lw=0.9,
                         ls=(0, (1, 1.5)), zorder=3)[0])
             for t, _, kind in art if kind in lane]
    (cursor,) = ax.plot([], [], color=ink, lw=1.0, zorder=6)
    every = [trace, cursor] + [x for _, a, _ in art for x in a] + [s for _, s in stamps] + \
        [d for _, d in drops]

    def update(tc: float, alpha: float = 1.0) -> None:
        m = xs <= tc
        if m.any():
            i = int(np.flatnonzero(m)[-1])
            px, py = list(xs[:i + 1]), list(ys[:i + 1])
            if i + 1 < len(xs) and tc > xs[i]:
                px.append(tc)
                py.append(ys[i] if xs[i + 1] != xs[i] else ys[i])
            trace.set_data(px, py)
        for t, a, _ in art:
            for x in a:
                x.set_visible(t <= tc)
        for t, s in stamps:
            s.set_visible(t <= tc)
        for t, d in drops:
            d.set_visible(0 <= tc - t < 0.07 and tc < T_END - 0.06)
        cursor.set_data([tc, tc], [Y_AX, HI + 0.3])
        cursor.set_visible(T_START < tc < T_END - 0.06)
        for x in every:
            x.set_alpha(alpha)

    return fig, update


def frames(theme: str, ev: dict, cfg: dict):
    """RGBA frames of one loop (PIL images)."""
    from PIL import Image
    import matplotlib.pyplot as plt

    fig, update = build(ev, cfg, LIGHT if theme == "light" else DARK)
    n_run, n_hold, n_fade = (round(s * FPS) for s in (RUN_S, HOLD_S, FADE_S))
    out = []
    for j in range(n_run + n_hold + n_fade):
        if j < n_run:
            tc, a = T_START + (T_END - T_START) * j / (n_run - 1), 1.0
        elif j < n_run + n_hold:
            tc, a = T_END, 1.0
        else:
            tc, a = T_END, 1.0 - (j - n_run - n_hold + 1) / n_fade
        update(tc, a)
        fig.canvas.draw()
        out.append(Image.fromarray(np.asarray(fig.canvas.buffer_rgba()).copy(), "RGBA"))
    plt.close(fig)
    return out


def mp4(imgs, out: Path, bg: str) -> None:
    from PIL import Image

    ffmpeg = need("ffmpeg")
    w, h = imgs[0].size
    p = subprocess.Popen([ffmpeg, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt",
                          "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-c:v",
                          "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p",
                          "-tune", "animation", "-movflags", "+faststart", "-map_metadata",
                          "-1", str(out)], stdin=subprocess.PIPE)
    for im in imgs:
        b = Image.new("RGBA", im.size, bg)
        b.alpha_composite(im)
        p.stdin.write(b.convert("RGB").tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--external", help="external media folder for an MP4 above "
                    f"{MP4_EXTERNAL_ABOVE // MB} MB (default: $JTSMM_MEDIA_DIR)")
    ap.add_argument("--still", type=Path, help="also save the full picture (light) as PNG")
    a = ap.parse_args()
    cfg = config()
    ev = events(cfg)
    print(f"config: trigger {cfg['trigger_hz']:g} Hz, exposure {cfg['exposure_us']:g} us, "
          f"sEMG {cfg['emg_sps']:g} samples/s")
    MEDIA.mkdir(parents=True, exist_ok=True)
    light = None
    for theme in ("light", "dark"):
        imgs = frames(theme, ev, cfg)
        out = MEDIA / ("timebase.webp" if theme == "light" else "timebase_dark.webp")
        save_webp(imgs, out, FPS, lossless=True, quality=100)
        report(out, WEBP_LIMIT)
        if theme == "light":
            light = imgs
            if a.still:
                light[round(RUN_S * FPS) + 2].save(a.still)
    with tempfile.TemporaryDirectory() as tmp:
        m = Path(tmp) / "timebase.mp4"
        mp4(light, m, LIGHT["bg"])
        ext = external_dir(a.external)
        targets = [MEDIA / "timebase.mp4"] if m.stat().st_size <= MP4_EXTERNAL_ABOVE else []
        if ext is not None:
            targets.append(ext / "timebase.mp4")
        if not targets:
            raise SystemExit("timebase.mp4 is too large for docs/media: give --external")
        for t in targets:
            t.write_bytes(m.read_bytes())
            report(t)


if __name__ == "__main__":
    main()
