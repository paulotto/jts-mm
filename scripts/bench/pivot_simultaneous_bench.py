#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""VD46: the pivot calibration of the pointer recorded by both systems at once (J46,
definition fixed on 2026-12-08 before this ran; post hoc against values reported earlier).

Recording of the pointer calibration: the JTS-MM calibration session and Qualisys
``ct_calib0002``. Inputs (paths in ``experiments/jtsmm_validation/reference.yaml``,
``ct_pivot``):

* JTS-MM: the per-pose residuals stored with its fit (``ct_tip_calibration.json``; the session
  file keeps no poses). Their RMS must reproduce the stored ``rms_mm``.
* Qualisys: the hold poses of the CT body (``ct_calib0002_ct_tip/poses.json``, still phases
  detected with the stored automatic thresholds), refitted here with the pivot fit of VD27
  (``biomech.validation.calrepeat.pivot_fit``). The refit is compared with the stored fit.

Per system: number of poses, RMS, median and largest residual; for Qualisys also the Spearman
correlation of the per-pose residual with the tilt from the mean orientation (as VD27). Row
``tracking_part``: sqrt(RMS_JTS-MM^2 - RMS_Q^2) if positive, the part of the JTS-MM residual
above what the pivoting itself leaves with Qualisys. Not a paired comparison (the poses are not
the same instants).

    software/jtsmm/.venv/bin/python scripts/bench/pivot_simultaneous_bench.py [--data <folder>]

Output: ``hardware/bench/tables/pivot_simultaneous.csv`` and ``.json`` (inputs with sha256,
checks, git commit).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import spearmanr

from biomech.validation.calrepeat import _mean_rotation, pivot_fit

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "experiments" / "jtsmm_validation" / "reference.yaml"
OUT = ROOT / "hardware" / "bench" / "tables" / "pivot_simultaneous.csv"
DEFAULT_DATA = ROOT / "data" / "jtsmm_qualisys_delsys_eval"
TOL_MM = 1e-6


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA)
    a = ap.parse_args()
    ref = yaml.safe_load(REF.read_text())["ct_pivot"]
    j_path = a.data / ref["jtsmm"]
    q_fit_path = a.data / ref["qualisys"]
    q_pose_path = q_fit_path.parent / "poses.json"

    j = json.loads(j_path.read_text())
    e = np.asarray(j["per_pose_err_mm"], float)
    j_rms = float(np.sqrt(np.mean(e ** 2)))
    checks = {"jtsmm_rms_reproduced": abs(j_rms - j["rms_mm"]) < TOL_MM,
              "jtsmm_n_poses": len(e) == int(j["n_poses"])}

    q = json.loads(q_pose_path.read_text())
    T = np.asarray(q["poses_world_body"], float).reshape(-1, 4, 4)
    f = pivot_fit(T)
    q_stored = json.loads(q_fit_path.read_text())
    checks["qualisys_refit_vs_stored_rms_mm"] = abs(f["rms_mm"] - q_stored["rms_mm"])
    checks["qualisys_refit_vs_stored_tip_mm"] = float(np.linalg.norm(
        f["tip"] - np.asarray(q_stored["tip_body_mm"], float)))
    Rm = _mean_rotation(T[:, :3, :3])
    tilt = np.array([np.degrees(np.arccos(np.clip((np.trace(Rm.T @ Ri) - 1) / 2, -1, 1)))
                     for Ri in T[:, :3, :3]])
    rho, p = spearmanr(tilt, f["resid"])

    rows = [
        {"system": "jtsmm", "n_poses": len(e), "rms_mm": j_rms, "median_mm": float(np.median(e)),
         "max_mm": float(e.max()), "tilt_spearman": np.nan, "tilt_p": np.nan,
         "tilt_max_deg": np.nan, "stored_rms_mm": float(j["rms_mm"])},
        {"system": "qualisys", "n_poses": len(T), "rms_mm": f["rms_mm"],
         "median_mm": float(np.median(f["resid"])), "max_mm": float(f["resid"].max()),
         "tilt_spearman": float(rho), "tilt_p": float(p), "tilt_max_deg": float(tilt.max()),
         "stored_rms_mm": float(q_stored["rms_mm"])},
    ]
    d2 = j_rms ** 2 - f["rms_mm"] ** 2
    rows.append({"system": "tracking_part", "n_poses": np.nan,
                 "rms_mm": float(np.sqrt(d2)) if d2 > 0 else np.nan, "median_mm": np.nan,
                 "max_mm": np.nan, "tilt_spearman": np.nan, "tilt_p": np.nan,
                 "tilt_max_deg": np.nan, "stored_rms_mm": np.nan})
    df = pd.DataFrame(rows)
    df["share_of_jtsmm_ms"] = [1.0, f["rms_mm"] ** 2 / j_rms ** 2, max(d2, 0) / j_rms ** 2]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    try:
        commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True,
                                text=True, check=True).stdout.strip()
    except Exception:  # noqa: BLE001
        commit = None
    meta = {"definition": "J46 VD46 (2026-12-08), post hoc against values reported earlier",
            "inputs": {str(pth.relative_to(a.data)): sha(pth)
                       for pth in (j_path, q_fit_path, q_pose_path)},
            "checks": checks, "git": commit, "csv_sha256": sha(OUT)}
    OUT.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")
    print(df.to_string(index=False))
    print(json.dumps(checks))
    if not (checks["jtsmm_rms_reproduced"] and checks["jtsmm_n_poses"]):
        raise SystemExit("JTS-MM residuals do not reproduce the stored fit")


if __name__ == "__main__":
    main()
