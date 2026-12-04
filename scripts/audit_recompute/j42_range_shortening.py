#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J42, post hoc diagnostic (defined in commit a6e8cd9a before computing): why the
fused poses shorten the ranges of motion (VD42). Two explanations with predictions:

* (N) noise inflation: a range (largest value of a cycle minus its start value) grows with the
  noise of the system that measures it; fusion removes the JTS-MM jitter. Prediction: after the
  same zero-phase low-pass on all three series (Butterworth, 2nd order, 6 Hz = the dataset's pose
  low-pass, and 3 Hz) the optical and fused biases against Qualisys converge.
* (A) attenuation: the smoother damps real motion. Prediction: after the common low-pass the
  fused ranges stay shorter.

Read from the stored aligned per-frame arrays (``ref_kinematics`` optics and Qualisys,
``ref_fusion`` ``fused_F2__*_aligned``) over the stored cycle windows (``cycles_aligned``),
features as in ref_agreement. Also: the high-frequency noise of each series (raw minus its 6-Hz
low-pass, RMS over the axes) and, at 3 Hz, the gain of the displacement from the cycle start
(least squares through the origin on the task axis) and the rotation excursion. Descriptive, no
test. Output: ``data/analysis/logs/j42/range_shortening_<snapshot>_{cycles,noise,gain}.csv``
(not in ``audit/``: the frozen audit manifest of the snapshot lists that folder).

    software/jtsmm/.venv/bin/python scripts/audit_recompute/j42_range_shortening.py --snapshot v18
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

import recompute_used as RU  # noqa: E402

# cycle task / side -> (axis, sign) of the task signal (validation plan §5)
SIGNAL = {("open_close", ""): (2, -1.0), ("chewing", ""): (2, -1.0),
          ("protrusion_retrusion", ""): (0, 1.0), ("left_right", "left"): (1, 1.0),
          ("left_right", "right"): (1, -1.0)}


def lowpass(x: np.ndarray, fs: float, fc: float) -> np.ndarray:
    """Zero-phase 2nd-order Butterworth per column; gaps bridged linearly for the filter only."""
    x = np.asarray(x, float)
    out = np.full_like(x, np.nan)
    b, a = butter(2, fc / (fs / 2))
    for j in range(x.shape[1]):
        y = x[:, j]
        ok = np.isfinite(y)
        if ok.sum() < 20:
            continue
        i = np.arange(len(y))
        out[:, j] = np.where(ok, filtfilt(b, a, np.interp(i, i[ok], y[ok])), np.nan)
    return out


def features(inc: np.ndarray, rot: np.ndarray, i0: int, i1: int, ax: int, sign: float
             ) -> dict[str, float]:
    sl = slice(i0, i1 + 1)
    p, r = inc[sl], rot[sl]
    sig = sign * p[:, ax]
    return {"amp_mm": float(np.nanmax(sig) - sig[0]),
            "excursion_mm": float(np.nanmax(np.linalg.norm(p - p[0], axis=1))),
            "rot_excursion_deg": float(np.nanmax(np.linalg.norm(r - r[0], axis=1)))}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--snapshot", default="v18")
    a = ap.parse_args()
    ctx = RU.make_ctx("jtsmm_validation", a.snapshot, None)
    cyc = ctx.table("ref_agreement", "cycles_aligned")
    rows, noise, gain = [], [], []
    for pid in sorted(cyc.pid.unique()):
        k, f = ctx.arrays("ref_kinematics", pid), ctx.arrays("ref_fusion", pid)
        t = np.asarray(k["t_master_s"], float)
        assert np.array_equal(t, np.asarray(f["t_master_s"], float))
        fs = 1.0 / float(np.median(np.diff(t)))
        raw = {"optical": (k["incisor_s_aligned_mm"], k["rot_s_aligned_deg"]),
               "fused": (f["fused_F2__incisor_s_aligned_mm"], f["fused_F2__rot_s_aligned_deg"]),
               "qualisys": (k["incisor_q_mm"], k["rot_q_aligned_deg"])}
        ver = {"raw": {n: (np.asarray(p, float), np.asarray(r, float)) for n, (p, r) in raw.items()}}
        for fc in (6.0, 3.0):
            ver[f"lp{fc:g}"] = {n: (lowpass(p, fs, fc), lowpass(r, fs, fc))
                                for n, (p, r) in ver["raw"].items()}
        c = cyc[cyc.pid == pid]
        for task, g in c.groupby("task"):
            m = np.zeros(len(t), bool)
            for r in g.itertuples():
                m[int(r.start):int(r.end) + 1] = True
            for n in raw:
                hf = ver["raw"][n][0] - ver["lp6"][n][0]
                noise.append({"pid": pid, "task": task, "series": n, "fs_hz": fs,
                              "hf_rms_mm": float(np.sqrt(np.nanmean(np.nansum(hf[m] ** 2, axis=1) / 3)))})
            disp = {n: [] for n in raw}
            rdisp = {n: [] for n in raw}
            for r in g.itertuples():
                side = r.side if isinstance(r.side, str) else ""
                ax, sign = SIGNAL[(r.task, side)]
                i0, i1 = int(r.start), int(r.end)
                for v, d in ver.items():
                    fe = {n: features(*d[n], i0, i1, ax, sign) for n in raw}
                    for feat in fe["optical"]:
                        rows.append({"pid": pid, "task": task, "cycle_start": i0, "version": v,
                                     "feature": feat, **{n: fe[n][feat] for n in raw}})
                for n in raw:
                    p, rr = ver["lp3"][n]
                    disp[n].append(sign * (p[i0:i1 + 1, ax] - p[i0, ax]))
                    rdisp[n].append(np.linalg.norm(rr[i0:i1 + 1] - rr[i0], axis=1))
            D = {n: np.concatenate(v) for n, v in disp.items()}
            Rd = {n: np.concatenate(v) for n, v in rdisp.items()}
            ok = np.all([np.isfinite(D[n]) & np.isfinite(Rd[n]) for n in raw], axis=0)

            def slope(y: np.ndarray, x: np.ndarray) -> float:
                return float(np.sum(x[ok] * y[ok]) / np.sum(x[ok] ** 2))
            gain.append({"pid": pid, "task": task, "n_frames": int(ok.sum()),
                         "gain_optical_vs_qualisys": slope(D["optical"], D["qualisys"]),
                         "gain_fused_vs_qualisys": slope(D["fused"], D["qualisys"]),
                         "gain_fused_vs_optical": slope(D["fused"], D["optical"]),
                         **{f"rot_disp_mean_{n}_deg": float(Rd[n][ok].mean()) for n in raw}})
    d = pd.DataFrame(rows)
    d["optical_bias"] = d["optical"] - d["qualisys"]
    d["fused_bias"] = d["fused"] - d["qualisys"]
    d["fused_minus_optical"] = d["fused"] - d["optical"]
    out = REPO / "data/analysis/logs/j42"
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / f"range_shortening_{a.snapshot}_cycles.csv", index=False)
    pd.DataFrame(noise).to_csv(out / f"range_shortening_{a.snapshot}_noise.csv", index=False)
    pd.DataFrame(gain).to_csv(out / f"range_shortening_{a.snapshot}_gain.csv", index=False)
    pd.set_option("display.width", 250, "display.max_rows", 300)
    s = (d.groupby(["pid", "task", "feature", "version"])
         [["optical_bias", "fused_bias", "fused_minus_optical", "qualisys"]].mean().round(2))
    print(s.to_string())
    print(pd.DataFrame(noise).pivot_table(index=["pid", "task"], columns="series",
                                          values="hf_rms_mm").round(3).to_string())
    print(pd.DataFrame(gain).round(3).to_string())
    print(f"wrote {out}/range_shortening_{a.snapshot}_*.csv")


if __name__ == "__main__":
    main()
