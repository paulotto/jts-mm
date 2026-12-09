#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""VD45 (J46, defined on 2026-12-08; post hoc, the investigation had seen the values):
the head tilt from the head IMU against the JTS-MM head array and the Qualisys head body.
Pinned validation snapshot, no stage change; per comparison take (T1 = s10, T2 = s14).

Phases: each take has one rest task, so "rest phase" is read as the protocol phases of the take
(pointing, sync windows, rest and the movement tasks, ``Systems.phases``), as in the
investigation of 2026-12-08 (clarified in J46 on 2026-12-09, before this ran).

Gravity direction in the frame of the JTS-MM head array, per camera frame:
  (a) head IMU:      X^T R_imu(t + lag)^T e_z  (hand-eye mounting X, lag of the calibration)
  (b) JTS-MM optics: R_S(t)^T g,  g = Z e_z    (world alignment Z of the fusion calibration,
                                                 trained on the sync windows and the movement
                                                 tasks, sensors only, as the rest fusion)
  (c) Qualisys:      Y R_Q(t)^T X_r g          (``ref_sync`` registration, R_Q = X_r R_S Y)
Per phase the mean direction; the tilt change of phase i is the rotation vector from the first
phase to phase i. Reported: the RMS over phases of |(a) - (b)| and |(a) - (c)| and the largest
value of each, plus the tilt changes themselves. Sensitivity added on 2026-12-09 after the first
run (the first phase of T2 holds 19 frames): the same with the rest phase as the reference. Frames: all three finite, Qualisys gate off.
Reading as in the plan: the T2 offset is assigned to the Qualisys head body if RMS(a - c) >
RMS(a - b) in T2 and the two agree in T1, read as |RMS(a - c) - RMS(a - b)| in T1 below that
difference in T2.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/vd45_head_tilt.py [--snapshot v21] [--out DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

import _pins  # noqa: E402 -- the pinned snapshots (script directory on sys.path)
from vd49_tagline_fusion import PIDS, _config

EZ = np.array([0.0, 0.0, 1.0])


def _rot(row: pd.Series) -> np.ndarray:
    from scipy.spatial.transform import Rotation

    return Rotation.from_rotvec(np.radians([row["rx_deg"], row["ry_deg"], row["rz_deg"]])
                                ).as_matrix()


def _change(v1: np.ndarray, vi: np.ndarray) -> np.ndarray:
    """Rotation vector (deg) turning unit vector v1 into vi."""
    c = np.cross(v1, vi)
    s = np.linalg.norm(c)
    return np.zeros(3) if s == 0 else np.degrees(np.arctan2(s, v1 @ vi)) * c / s


def take(cfg: Any, dc: Any, pid: str) -> tuple[list[dict], dict]:
    from biomech.pipeline import ParticipantContext, UnitCache
    from biomech.validation import fusion as VF
    from biomech.validation import kinematics as VK
    from biomech.validation import selection as SEL
    from biomech.validation.fusion import DEFAULTS as FD
    from biomech.validation.fusion import load_mounting
    from biomech.validation.stages import _systems, imu_mounting_files

    part = dc.cohort.get(pid)
    ctx = ParticipantContext(config=cfg, cohort=dc.cohort, params=cfg.params("ref_fusion"),
                             store=dc.store, participant=part, cache=UnitCache(dc.cohort, part))
    sy, p, *_ = _systems(ctx)
    fp = dict(ctx.params.get("fusion", {}))
    fp.pop("imu_mounting", None)
    fp["seed"] = cfg.seed_of("fusion_calibrate")
    mounting = {n: load_mounting(f, FD["imu_slots"][n])
                for n, f in imu_mounting_files(ctx, p).items()}
    fp["imu_mounting"] = {n: R for n, R in mounting.items() if R is not None}
    if "HP" not in fp["imu_mounting"]:
        raise SystemExit(f"{pid}: no hand-eye mounting of the head IMU")
    mov = [h for h in sy.held if h.name in SEL.MOVEMENT_TASKS]
    rest = [h for h in sy.held if h.name in SEL.STATIC_TASKS]
    train = list(sy.windows) + mov
    c = VF.prepare(ctx.session("motion"), fp,
                   lambda t_: VK.mask_of(t_, train) & ~VK.mask_of(t_, rest),
                   lambda t_: VK.mask_of(t_, rest))
    b = c.bodies["HP"]
    cal = b.calibration
    g = cal.Z @ EZ
    reg = ctx.upstream("ref_sync", "registration").set_index("transform")
    Xr, Y = _rot(reg.loc["X"]), _rot(reg.loc["Y_HP"])
    qa = ctx.upstream_arrays("ref_quality")
    gate = qa.get("gate_at_s")
    gate = np.zeros(len(sy.tS), bool) if gate is None else np.asarray(gate, bool)

    t = sy.tS
    R_S = sy.S["HP"][:, :3, :3]
    R_Q = sy.q_at_s("HP")[:, :3, :3]
    v = {"a": np.einsum("ji,njk,k->ni", cal.X, np.transpose(b.imu.rot(t, cal.lag_s), (0, 2, 1)),
                        EZ),
         "b": np.einsum("nji,j->ni", R_S, g),
         "c": np.einsum("ij,nkj,kl,l->ni", Y, R_Q, Xr, g)}
    ok = ~gate & np.all([np.isfinite(x).all(axis=1) for x in v.values()], axis=0)
    phases = sorted(sy.phases, key=lambda ph: ph.t_start_us)
    mean: dict[str, list] = {k: [] for k in v}
    names, n_fr = [], []
    for ph in phases:
        k = ok & (t >= ph.t_start_us * 1e-6) & (t <= ph.t_end_us * 1e-6)
        if k.sum() < 10:
            continue
        names.append(ph.name)
        n_fr.append(int(k.sum()))
        for s, x in v.items():
            m = x[k].mean(axis=0)
            mean[s].append(m / np.linalg.norm(m))
    rows: list[dict] = []
    i_rest = names.index("rest")
    for i, nm in enumerate(names):
        d = {s: _change(mean[s][0], mean[s][i]) for s in v}
        e = {s: _change(mean[s][i_rest], mean[s][i]) for s in v}   # sensitivity: rest reference
        rows.append({"pid": pid, "take": PIDS[pid], "phase": nm, "n_frames": n_fr[i],
                     **{f"tilt_change_{s}_deg": float(np.linalg.norm(d[s])) for s in v},
                     "a_minus_b_deg": float(np.linalg.norm(d["a"] - d["b"])),
                     "a_minus_c_deg": float(np.linalg.norm(d["a"] - d["c"])),
                     "a_minus_b_rest_ref_deg": float(np.linalg.norm(e["a"] - e["b"])),
                     "a_minus_c_rest_ref_deg": float(np.linalg.norm(e["a"] - e["c"]))})
    df = pd.DataFrame(rows)
    later = df.iloc[1:]
    not_rest = df[df["phase"] != "rest"]
    summ = {m: {"rms_deg": float(np.sqrt((later[m] ** 2).mean())),
                "largest_deg": float(later[m].max())} for m in ("a_minus_b_deg", "a_minus_c_deg")}
    summ.update({m: {"rms_deg": float(np.sqrt((not_rest[m] ** 2).mean())),
                     "largest_deg": float(not_rest[m].max())}
                 for m in ("a_minus_b_rest_ref_deg", "a_minus_c_rest_ref_deg")})
    summ.update({"n_phases": len(df), "lag_ms": cal.lag_s * 1e3,
                 "gravity_jts_world": g.round(5).tolist(),
                 "tilt_drift_deg_min": float(np.degrees(np.linalg.norm(
                     cal.drift_rad_s - (cal.drift_rad_s @ g) * g)) * 60.0)})
    return rows, summ


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--snapshot", default=_pins.systems())
    ap.add_argument("--out", type=Path, default=None,
                    help="output folder (default: <store>/audit, read by the export)")
    a = ap.parse_args()
    from biomech.io.context import DataContext

    t0 = time.perf_counter()
    cfg = _config(a.snapshot)
    dc = DataContext(cfg)
    rows, summ = [], {}
    try:
        for pid in PIDS:
            r_, s_ = take(cfg, dc, pid)
            rows += r_
            summ[PIDS[pid]] = s_
    finally:
        dc.close()
    df = pd.DataFrame(rows)
    gap = {tk: s["a_minus_c_deg"]["rms_deg"] - s["a_minus_b_deg"]["rms_deg"]
           for tk, s in summ.items()}
    reading = {"t2_qualisys_further": bool(gap["T2"] > 0),
               "t1_agree": bool(abs(gap["T1"]) < gap["T2"]),
               "gap_rms_deg": gap}
    reading["offset_on_qualisys_head_body"] = (reading["t2_qualisys_further"]
                                               and reading["t1_agree"])
    out_dir = a.out or cfg.out_dir / "audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    f = out_dir / f"vd45_head_tilt_{a.snapshot}.parquet"
    df.to_parquet(f, index=False)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=_pins.ROOT).stdout.strip()
    meta = {"plan": "experiments/jtsmm_validation/change_log.md VD45 (J46, post hoc)", "snapshot": a.snapshot,
            "git_sha": sha, "pids": PIDS, "summary": summ, "reading": reading,
            "runtime_s": round(time.perf_counter() - t0, 1),
            "sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()}}
    f.with_suffix(".json").write_text(json.dumps(meta, indent=1, default=float))
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(df.round(3).to_string(index=False))
    print(json.dumps({"summary": summ, "reading": reading}, indent=1, default=float))


if __name__ == "__main__":
    main()
