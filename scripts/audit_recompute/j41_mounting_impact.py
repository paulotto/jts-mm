# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J41.4: impact of the hand-eye IMU mounting on the camera-free outcomes (diagnostic,
post hoc; definitions fixed in J41 before this ran).

Per participant of the paper store (pin r17a, reporting population) the stage's own
``run_camerafree`` is run three times; only the mounting rotation differs:

* ``a_d28``: as configured (D28: the 20 Oct hand-eye session for every take). Reproduction gate:
  its ``cf_rotation`` / ``cf_translation`` rows must equal the stored ones (rtol 1e-9), else the
  script stops.
* ``b_repeat``: the chordal mean of the ten 29 Sep calibrations
  (``calibration_repeatability/recordings_imu``) for every take.
* ``c_dated``: the latest calibration before each take (VD14 rule): the repeat mean for takes
  before 20 Oct, D28 for s14 (20 Oct, after the D28 session).

Lever arms (E5 / E6) are fixed to the D28 session's in (b) and (c) (``handeye_levers``), so only
the rotation changes. E1 (in-take calibration) does not use the mounting: a control.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/j41_mounting_impact.py [-j 4]

Output: ``<paper store>/audit/j41_mounting_impact_<snap>.parquet`` (participant x variant x
estimator, scored rows) and ``.json`` (settings, mountings, reproduction, sha256).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import h5py
import numpy as np
import pandas as pd
import yaml

import _pins  # noqa: E402 -- the pinned snapshots (script directory on sys.path)

STUDY = _pins.EXP / "dataset_study" / "study.yaml"
DATA = _pins.ROOT / "data" / "jtsmm_qualisys_delsys_eval"
D28 = DATA / "session_imu_mounting_20250314T110000Z_0000000d" / "session.h5"
REPEATS = sorted((DATA / "calibration_repeatability" / "recordings_imu").glob("*/session.h5"))
AFTER_D28 = ("s14",)            # takes recorded after the D28 session (20 Oct 14:44Z)
COLS = ["pid", "estimator", "n", "rmse_open_deg", "rmse_geo_deg", "rmse_inc_mm"]


def _variant() -> str:
    return str(yaml.safe_load((_pins.EXP / "dataset_study" / "paper_dataset.yaml").read_text())
               ["variant"])


def _config(snapshot: str):
    from biomech import sensitivity as S
    from biomech.config import load_config

    return S.store_config(load_config(str(STUDY)), _variant(), snapshot)


def mean_rotation(Rs: list[np.ndarray]) -> np.ndarray:
    """Chordal L2 mean of rotation matrices (SVD projection of their sum)."""
    U, _, Vt = np.linalg.svd(np.sum(Rs, axis=0))
    return U @ np.diag([1.0, 1.0, np.linalg.det(U @ Vt)]) @ Vt


def stored_mounting(path: Path) -> dict[str, np.ndarray]:
    with h5py.File(path, "r") as f:
        return {s: np.asarray(f[f"calibration/imu_{s}/mounting_transform"], float)[:3, :3]
                for s in ("mta", "cra")}


def scored(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """The scored rows of ``cf_rotation`` and ``cf_translation`` (one row per estimator)."""
    parts = []
    for name in ("cf_rotation", "cf_translation"):
        t = tables.get(name)
        if t is not None and not t.empty:
            parts.append(t[t["task"] == "scored"].reindex(columns=COLS))
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=COLS)


def participant(args: tuple[str, str, dict[str, dict[str, Any]]]) -> dict[str, Any]:
    snapshot, pid, variants = args
    from biomech.imu.stage_camerafree import run_camerafree
    from biomech.io.context import DataContext
    from biomech.pipeline import ParticipantContext, UnitCache

    cfg = _config(snapshot)
    dc = DataContext(cfg)
    part = dc.cohort.get(pid)
    out: dict[str, Any] = {"pid": pid, "rows": []}
    try:
        stored = scored({n: dc.table("camerafree", n, [pid])
                         for n in ("cf_rotation", "cf_translation")})
        base = dict(cfg.params("camerafree"))
        for name, over in variants.items():
            t0 = time.perf_counter()
            ctx = ParticipantContext(config=cfg, cohort=dc.cohort, params={**base, **over},
                                     store=dc.store, participant=part,
                                     cache=UnitCache(dc.cohort, part))
            res = scored(run_camerafree(ctx).tables)
            out["rows"].append(res.assign(variant=name, seconds=time.perf_counter() - t0))
            if name == "a_d28":
                a = res.set_index("estimator")[COLS[2:]].sort_index()
                b = stored.set_index("estimator")[COLS[2:]].sort_index()
                out["repro"] = bool(a.shape == b.shape and np.allclose(
                    a.to_numpy(float), b.to_numpy(float), rtol=1e-9, atol=1e-12, equal_nan=True))
    finally:
        dc.close()
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--snapshot", default=_pins.dataset_paper())
    ap.add_argument("-j", "--jobs", type=int, default=4)
    ap.add_argument("--pids", nargs="*", help="only these participants (timing test)")
    ap.add_argument("--out", type=Path, default=None,
                    help="output folder (default: <store>/audit, read by the export and recompute)")
    a = ap.parse_args()
    from biomech.imu.stage_camerafree import handeye_levers
    from biomech.io.context import DataContext

    rep = {s: mean_rotation([stored_mounting(p)[s] for p in REPEATS]) for s in ("mta", "cra")}
    levers = {s: np.asarray(v, float).tolist() for s, v in handeye_levers(D28).items()}
    tmp = Path(tempfile.mkdtemp(prefix="j41_"))
    stable = tmp / "repeat_mean_mounting.json"
    stable.write_text(json.dumps({"slots": {f"imu_{s}": {"accepted": True, "R_mount": rep[s].tolist()}
                                            for s in ("mta", "cra")}}))
    fixed = {"lever": "fixed", "lever_mm": levers, "lever_source": "D28 hand-eye session"}
    cfg = _config(a.snapshot)
    dc = DataContext(cfg)
    try:
        pids = [q for q in dc.pids() if not a.pids or q in a.pids]
    finally:
        dc.close()
    variants = {
        "a_d28": {},
        "b_repeat": {"mounting": str(stable), **fixed},
        "c_dated": {"mounting": str(stable), **fixed,
                    "mounting_by_pid": {q: str(D28) for q in AFTER_D28}},
    }
    with ProcessPoolExecutor(max_workers=a.jobs, max_tasks_per_child=1) as ex:
        res = list(ex.map(participant, [(a.snapshot, q, variants) for q in pids]))
    repro = {r["pid"]: r.get("repro", False) for r in res}
    if not all(repro.values()):
        raise SystemExit(f"reproduction failed: {repro}")
    out = pd.concat([x for r in res for x in r["rows"]], ignore_index=True)
    out_dir = a.out or Path(cfg.out_dir) / "audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=_pins.ROOT).stdout.strip()
    tag = a.snapshot + ("_partial" if a.pids else "")
    f = out_dir / f"j41_mounting_impact_{tag}.parquet"
    out.assign(snapshot=a.snapshot, git_sha=sha).to_parquet(f)
    d28 = stored_mounting(D28)
    ang = lambda A, B: float(np.degrees(np.arccos(np.clip((np.trace(A.T @ B) - 1) / 2, -1, 1))))  # noqa: E731
    meta = {"snapshot": a.snapshot, "git_sha": sha, "variant": _variant(),
            "d28_session": D28.parent.name, "repeats": [p.parent.name for p in REPEATS],
            "after_d28": list(AFTER_D28), "levers_mm": levers,
            "d28_vs_repeat_deg": {s: ang(d28[s], rep[s]) for s in ("mta", "cra")},
            "reproduction": repro, "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
    f.with_suffix(".json").write_text(json.dumps(meta, indent=1))
    w = out.pivot_table(index=["pid", "estimator"], columns="variant",
                        values=["rmse_open_deg", "rmse_geo_deg", "rmse_inc_mm"])
    pd.set_option("display.width", 220)
    print(w.groupby(level="estimator").median().round(3).to_string())
    print(f"wrote {f}")


if __name__ == "__main__":
    main()
