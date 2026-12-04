#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Read-only: the F2 filter settings of every leave-one-task-out fold, re-derived with the
analysis code (``biomech.validation.fusion.prepare`` → ``jtsmm.imu.fusion.calibrate`` and
``settings_from_sensors``) on the inputs of a validation snapshot. The stage ``ref_fusion``
stores the calibration (lag, residual, drift, τ, NIS) but not the derived noise settings;
this script prints and writes them (an14 §9.1 table, 2026-11-26). Nothing in the store is
changed; the fold lags are checked against the stored ``ref_fusion:calibration``.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/j42_fusion_settings.py --snapshot v18
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

import recompute_used as RU  # noqa: E402


def main() -> None:
    from biomech.cohort import load_cohort
    from biomech.pipeline import ParticipantContext
    from biomech.results.store import ResultStore
    from biomech.validation import fusion as VF
    from biomech.validation import kinematics as VK
    from biomech.validation import selection as SEL
    from biomech.validation.stages import _systems

    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--snapshot", default="v18")
    a = ap.parse_args()
    dctx = RU.make_ctx("jtsmm_validation", a.snapshot, None)
    cfg = dctx.config
    cohort = load_cohort(cfg.cohort_path, cfg.data_dir)
    stored = dctx.table("ref_fusion", "calibration")
    deg = np.degrees
    rows = []
    for pid in sorted(stored["pid"].unique()):
        ctx = ParticipantContext(config=cfg, cohort=cohort, params=cfg.params("ref_fusion"),
                                 store=ResultStore(cfg.out_dir), participant=cohort.get(pid))
        sy, *_ = _systems(ctx)
        fp = dict(ctx.params.get("fusion", {}))
        fp["seed"] = cfg.seed_of("fusion_calibrate")
        mov = [h for h in sy.held if h.name in SEL.MOVEMENT_TASKS]
        for h in mov:
            train = list(sy.windows) + [m for m in mov if m is not h]
            fc = VF.prepare(ctx.session("motion"), fp,
                            lambda t: VK.mask_of(t, train) & ~VK.mask_of(t, [h]),
                            lambda t: VK.mask_of(t, [h]))
            for name, b in fc.bodies.items():
                s, c, d = b.settings, b.calibration, b.settings.derivation
                sd = np.sqrt(np.diag(s.sigma_opt))
                corr = s.sigma_opt / np.outer(sd, sd)
                st = stored[(stored.pid == pid) & (stored.fold == h.name) & (stored.body == name)
                            & stored["variant"].isna()]
                rows.append({
                    "pid": pid, "fold": h.name, "body": name,
                    "sigma_opt_max_deg": float(deg(sd.max())),
                    "sigma_opt_min_deg": float(deg(sd.min())),
                    "sigma_rest_max_deg": float(max(d["sigma_opt_rest_deg_axis"])),
                    "corr_max": float(np.max(np.abs(corr - np.eye(3)))),
                    "q_theta_deg_sqrt_s": float(deg(np.sqrt(s.q_theta))),
                    "q_rest_deg_sqrt_s": float(deg(np.sqrt(d["q_rest"]))),
                    "c_max_deg_s": float(max(d["struct_c_deg_s"])),
                    "drift_deg_min": float(d["drift_deg_min"]),
                    "bias0_sd_deg_min": float(deg(s.bias0_sd) * 60.0),
                    "q_b_deg_min_sqrt_s": float(deg(np.sqrt(s.q_bias)) * 60.0),
                    "lag_ms": float(c.lag_s * 1e3),
                    "lag_ms_stored": float(st["lag_ms"].iloc[0]) if len(st) else np.nan,
                    "span_s": float(d["span_s"]), "tau_s": float(s.tau_s)})
    df = pd.DataFrame(rows)
    out = REPO / "data/analysis/logs/j42"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / f"fusion_settings_{a.snapshot}.csv", index=False)
    pd.set_option("display.width", 250)
    print(df.round(3).to_string())
    dev = np.nanmax(np.abs(df["lag_ms"] - df["lag_ms_stored"]))
    print(f"max |lag - stored lag| = {dev:.3g} ms; wrote {out}/fusion_settings_{a.snapshot}.csv")


if __name__ == "__main__":
    main()
