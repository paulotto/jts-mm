# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""VD37 (J39): the IMU time stamps of the comparison takes.

Per take and IMU stream (jaw = MTA, head = CRA; orientation and acceleration): the number of
intervals, the share that steps backwards and the most negative interval, from the session
files; VD38 / D39 (2026-11-20): the delivered rate, (reports - 1) / (last - first stamp), and
the rate from the median interval, 1 / median interval. Per take, the effect on the jaw orientation: the stream sorted and de-duplicated as the
analysis does (``jtsmm.imu.batch.sanitize_stream``) against the same stream with every sample
removed that takes part in a backward step (both samples of each backward interval), both
interpolated by quaternion SLERP onto a 200-Hz grid over the take; the 99.9th percentile and
the maximum of the angle between the two orientations.

    python scripts/audit_recompute/imu_stamps.py [--snapshot r21a]
    python scripts/audit_recompute/imu_stamps.py --study dataset      # D38 of icorr2027

Writes ``<store>/audit/imu_stamps_<snapshot>.parquet`` (one row per take and stream; the
effect columns on the jaw-orientation rows): the validation store (``derived:imu_stamps`` of
the systems paper) or, with ``--study dataset``, the dataset paper store (reporting
population, pinned snapshot; ``derived:imu_stamps`` of the dataset paper).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

import _pins  # noqa: E402  (scripts/audit_recompute on sys.path when run)

ROOT = Path(__file__).resolve().parents[2]
STUDIES = {"validation": (ROOT / "experiments" / "jtsmm_validation", "paper_systems.yaml",
                          _pins.systems),
           "dataset": (ROOT / "experiments" / "dataset_study", "paper_dataset.yaml",
                       _pins.dataset_paper)}
GRID_HZ = 200.0


def slerp_grid(t_us: np.ndarray, q: np.ndarray, grid_us: np.ndarray) -> np.ndarray:
    """Quaternions (w, x, y, z) at the grid times by SLERP between the bracketing samples."""
    q = q / np.linalg.norm(q, axis=1, keepdims=True)
    i = np.clip(np.searchsorted(t_us, grid_us, side="right") - 1, 0, len(t_us) - 2)
    t0, t1 = t_us[i].astype(float), t_us[i + 1].astype(float)
    u = np.clip((grid_us - t0) / np.where(t1 > t0, t1 - t0, 1.0), 0.0, 1.0)[:, None]
    a, b = q[i], q[i + 1].copy()
    dot = np.sum(a * b, axis=1)
    b[dot < 0] *= -1.0
    dot = np.abs(dot).clip(-1.0, 1.0)
    th = np.arccos(dot)[:, None]
    s = np.sin(th)
    small = s[:, 0] < 1e-8
    w0 = np.where(small[:, None], 1.0 - u, np.sin((1.0 - u) * th) / np.where(s > 0, s, 1.0))
    w1 = np.where(small[:, None], u, np.sin(u * th) / np.where(s > 0, s, 1.0))
    out = w0 * a + w1 * b
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def angle_deg(qa: np.ndarray, qb: np.ndarray) -> np.ndarray:
    d = np.abs(np.sum(qa * qb, axis=1)).clip(0.0, 1.0)
    return np.degrees(2.0 * np.arccos(d))


def main() -> None:
    from jtsmm.imu.batch import sanitize_stream

    from biomech.config import load_config
    from biomech.io.context import DataContext
    from biomech.papers import load

    ap = argparse.ArgumentParser()
    ap.add_argument("--study", choices=sorted(STUDIES), default="validation")
    ap.add_argument("--snapshot", default=None, help="default: the paper set's pin")
    ap.add_argument("--out", type=Path, default=None,
                    help="output folder (default: <store>/audit, read by the export and recompute)")
    a = ap.parse_args()
    exp, paper, pin = STUDIES[a.study]
    a.snapshot = a.snapshot or pin()
    ps = load(exp / paper)
    cfg = ps.store_config(load_config(str(exp / "study.yaml")), snapshot=a.snapshot)
    ctx = DataContext(cfg)
    rows = []
    for pid in ctx.pids():
        d = ctx.session_path(pid)
        f = d / "session.h5" if d is not None else None
        if f is None or not f.is_file():
            print(f"{pid}: no session file")
            continue
        with h5py.File(f, "r") as h:
            for body, name in (("imu_mta", "jaw"), ("imu_cra", "head")):
                g = h.get(body)
                if g is None:
                    continue
                for kind in ("quat", "accel"):
                    t = g[f"t_master_us_{kind}"][:].astype(np.int64)
                    dt = np.diff(t)
                    row = {"pid": pid, "imu": name, "stream": kind, "n_intervals": int(dt.size),
                           "backward_n": int(np.sum(dt < 0)),
                           "repeated_n": int(np.sum(dt == 0)),
                           "backward_pct": 100.0 * float(np.mean(dt < 0)) if dt.size else np.nan,
                           "min_interval_ms": float(dt.min()) / 1000.0 if dt.size else np.nan,
                           # VD38 / D39: delivered rate (reports / span) next to the rate from
                           # the median interval (what derived:recorder and qc report)
                           "delivered_rate_hz": (float(t.size - 1) / ((t.max() - t.min()) * 1e-6)
                                                 if t.size > 1 and t.max() > t.min() else np.nan),
                           "median_rate_hz": (1e6 / float(np.median(dt))
                                              if dt.size and np.median(dt) > 0 else np.nan)}
                    if name == "jaw" and kind == "quat":
                        q = g["quat"][:].astype(float)
                        ts, qs = sanitize_stream(t, q)
                        bad = np.zeros(t.size, bool)
                        k = np.nonzero(dt < 0)[0]
                        bad[k] = True
                        bad[k + 1] = True
                        tk, qk = sanitize_stream(t[~bad], q[~bad])
                        lo, hi = max(ts[0], tk[0]), min(ts[-1], tk[-1])
                        grid = np.arange(lo, hi, 1e6 / GRID_HZ)
                        ang = angle_deg(slerp_grid(ts, qs, grid), slerp_grid(tk, qk, grid))
                        row.update(effect_grid_n=int(grid.size), removed_n=int(bad.sum()),
                                   ori_diff_p999_deg=float(np.percentile(ang, 99.9)),
                                   ori_diff_max_deg=float(ang.max()))
                    rows.append(row)
    out_dir = a.out or Path(ctx.config.out_dir) / "audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"imu_stamps_{a.snapshot}.parquet"
    df = pd.DataFrame(rows)
    df.to_parquet(out, index=False)
    print(df.to_string(index=False))
    print("written:", out)


if __name__ == "__main__":
    main()
