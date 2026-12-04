# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Block length of the fusion CIs (Sensors §V-C, S6), a sensitivity added on 2026-12-04.

The paired fused-minus-optical differences of ``ref_fusion:paired`` get a 95 % CI from a
bootstrap over 1-s blocks of frames (``biomech.validation.evaluate._block_ci``). This script
checks whether 1 s is long enough, on the per-frame errors of the pinned systems store
(``snapshots/<pin>/cache/ref_fusion/<pid>/arrays.npz``), for the eight printed CIs (F2 and
F2_head, ``inc_al`` and ``rot_al``, s10 = T1 and s14 = T2):

1. the stored 1-s CI is reproduced exactly (declared seed ``seeds.fusion_paired_ci``), else
   the script stops;
2. the correlation length of each difference series: the autocorrelation within contiguous
   runs of frames (no interval above 1.5 times the median), the first lag below 0.1 and the
   integrated autocorrelation time up to that lag;
3. the CI with blocks of 2, 5, 10 and 20 s (same function and seed) and the block counts.

Writes ``data/analysis/logs/c_boot/fusion_block_length_<pin>.csv`` (a post hoc check; the
``audit/`` folder of the store holds only files frozen with the snapshot, J33 B3).

    software/jtsmm/.venv/bin/python scripts/audit_recompute/fusion_block_length.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd

import _pins  # noqa: E402 -- scripts/audit_recompute on sys.path when run
from biomech.config import key_seed
from biomech.validation.evaluate import _block_ci

STUDY_SEED = 42
SEED = key_seed(STUDY_SEED, "fusion_paired_ci", None)
STORE = _pins.ROOT / "data" / "analysis" / "jtsmm_validation" / "snapshots"
LOGS = _pins.ROOT / "data" / "analysis" / "logs" / "c_boot"
ARRAY = {"inc_al": "err_incisor_aligned_{}_mm", "rot_al": "err_rot_aligned_{}_deg"}
LABEL = {"s10": "T1", "s14": "T2"}
BLOCKS_S = (1, 2, 5, 10, 20)
ACF_LEVEL = 0.1


def correlation_length(d: np.ndarray, t: np.ndarray) -> tuple[float, float, int, float]:
    """(first lag below ACF_LEVEL in s, integrated autocorrelation time in s, number of runs,
    longest run in s) of the finite samples of ``d``, within contiguous runs of frames."""
    ok = np.isfinite(d)
    d, t = d[ok], t[ok]
    dt = float(np.median(np.diff(t)))
    runs = np.split(d - d.mean(), np.flatnonzero(np.diff(t) > 1.5 * dt) + 1)
    n_lag = max(len(r) for r in runs)
    num, den = np.zeros(n_lag), np.zeros(n_lag)
    for r in runs:
        for lag in range(len(r)):
            num[lag] += float(np.dot(r[:len(r) - lag], r[lag:]))
            den[lag] += len(r) - lag
    acf = (num / np.maximum(den, 1)) / (num[0] / den[0])
    below = np.flatnonzero(acf < ACF_LEVEL)
    first = int(below[0]) if len(below) else n_lag
    return first * dt, (1.0 + 2.0 * acf[1:first].sum()) * dt, len(runs), n_lag * dt


def main() -> None:
    pin = _pins.systems()
    rows = []
    for pid in ("s10", "s14"):
        base = STORE / pin / "cache" / "ref_fusion" / pid
        z = np.load(base / "arrays.npz")
        t = z["t_master_s"]
        paired = pd.read_parquet(base / "paired.parquet")
        for est in ("F2", "F2_head"):
            for oc, key in ARRAY.items():
                d = z[key.format(est)] - z[key.format("F0")]
                st = paired[(paired.estimator == est) & (paired.outcome == oc)].iloc[0]
                lo, hi = _block_ci(d, t, seed=SEED)
                if not (np.isclose(lo, st.ci_lo) and np.isclose(hi, st.ci_hi)):
                    raise SystemExit(f"{pid} {est} {oc}: stored 1-s CI not reproduced")
                lag01, tau, n_runs, longest = correlation_length(d, t)
                tt = t[np.isfinite(d)]
                row = {"pid": pid, "participant": LABEL[pid], "estimator": est, "outcome": oc,
                       "mean_diff": float(np.nanmean(d)), "acf_below_0p1_s": lag01,
                       "tau_int_s": tau, "n_runs": n_runs, "longest_run_s": longest}
                for b in BLOCKS_S:
                    b_lo, b_hi = _block_ci(d, t, block_s=float(b), seed=SEED)
                    row[f"ci_lo_{b}s"], row[f"ci_hi_{b}s"] = b_lo, b_hi
                    row[f"n_blocks_{b}s"] = len(np.unique(np.floor((tt - tt[0]) / b)))
                    row[f"width_ratio_{b}s"] = (b_hi - b_lo) / (hi - lo)
                rows.append(row)
    df = pd.DataFrame(rows)
    df.insert(0, "snapshot", pin)
    LOGS.mkdir(parents=True, exist_ok=True)
    out = LOGS / f"fusion_block_length_{pin}.csv"
    df.to_csv(out, index=False, float_format="%.4f")
    excl = all((df[f"ci_hi_{b}s"] < 0).all() or (df[f"ci_lo_{b}s"] > 0).all() for b in BLOCKS_S)
    print(df.round(3).to_string())
    print(f"every CI clear of zero at every block length: {excl}; "
          f"largest width ratio up to 10 s: {df[[f'width_ratio_{b}s' for b in (2, 5, 10)]].max().max():.2f}")
    print(f"wrote {out.relative_to(_pins.ROOT)}")


if __name__ == "__main__":
    main()
