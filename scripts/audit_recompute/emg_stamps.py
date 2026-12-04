# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""VD40 (J39.6): scatter of the sEMG time stamps of the comparison takes.

The firmware stamps an sEMG sample when its sensor-core loop sees the data-ready line of the
ADS1299 fall (polled, no interrupt), so a sample is stamped late when the loop is busy. Per
take, from the session file's ``/emg/t_master_us``: the intervals between consecutive samples,
the interval of a missed data-ready event excluded (it exceeds 1.5 x the median and, with the
next interval, spans at least 2.5 periods; a late stamp is followed by a short interval, so the
pair spans two); the median interval,
the SD of the intervals, the 99.9th percentile and the maximum of |interval - median|, and the
share of intervals off by more than 100 us (requirement R4).

    python scripts/audit_recompute/emg_stamps.py [--snapshot v19]

Writes ``<store>/audit/emg_stamps_<snapshot>.parquet`` of the validation store, read by the
systems paper as ``derived:emg_stamps``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import h5py
import numpy as np
import pandas as pd

import _pins  # noqa: E402  (scripts/audit_recompute on sys.path when run)

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments" / "jtsmm_validation"
GAP_FACTOR = 1.5          # a missed data-ready event: interval above 1.5 x the median ...
PAIR_FACTOR = 2.5         # ... that spans >= 2.5 periods with the next one (not a late stamp)
R4_US = 100.0             # requirement R4: timing uncertainty of the stamps


def stamp_row(t_us: np.ndarray) -> dict:
    """The VD40 columns of one take's sEMG stamps."""
    dt = np.diff(np.asarray(t_us, np.int64)).astype(float)
    med = float(np.median(dt))
    pair = dt + np.r_[dt[1:], med]
    gap = (dt > GAP_FACTOR * med) & (pair >= PAIR_FACTOR * med)
    ok = dt[(dt > 0) & ~gap]
    dev = np.abs(ok - med)
    return {"n_samples": int(len(t_us)), "n_intervals": int(ok.size),
            "n_gaps": int(gap.sum()), "n_nonpositive": int(np.sum(dt <= 0)),
            "median_interval_us": med, "interval_sd_us": float(ok.std()),
            "dev_p999_us": float(np.percentile(dev, 99.9)), "dev_max_us": float(dev.max()),
            "above_r4_pct": 100.0 * float(np.mean(dev > R4_US))}


def main() -> None:
    from biomech.config import load_config
    from biomech.io.context import DataContext
    from biomech.papers import load

    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", default=None, help="default: the paper set's pin")
    ap.add_argument("--out", type=Path, default=None,
                    help="output folder (default: <store>/audit, read by the export and recompute)")
    a = ap.parse_args()
    a.snapshot = a.snapshot or _pins.systems()
    ps = load(EXP / "paper_systems.yaml")
    cfg = ps.store_config(load_config(str(EXP / "study.yaml")), snapshot=a.snapshot)
    ctx = DataContext(cfg)
    rows = []
    for pid in ctx.pids():
        d = ctx.session_path(pid)
        f = d / "session.h5" if d is not None else None
        if f is None or not f.is_file():
            print(f"{pid}: no session file")
            continue
        with h5py.File(f, "r") as h:
            if "emg" not in h or "t_master_us" not in h["emg"]:
                print(f"{pid}: no sEMG stamps")
                continue
            rows.append({"pid": pid, **stamp_row(h["emg/t_master_us"][:])})
    out_dir = a.out or Path(ctx.config.out_dir) / "audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"emg_stamps_{a.snapshot}.parquet"
    df = pd.DataFrame(rows)
    df.to_parquet(out, index=False)
    print(df.to_string(index=False))
    print("written:", out)


if __name__ == "__main__":
    main()
