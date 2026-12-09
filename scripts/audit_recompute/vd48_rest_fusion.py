#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""VD48 (J47, definitions fixed on 2026-12-08 before this ran; post hoc): the fusion at
rest. Pinned validation snapshot, no stage change, no re-run; per take (T1 = s10, T2 = s14).

The Kalman smoother of the main text (F2, both IMUs) and its causal filter (F2_causal), with the
calibration (mountings, heading offset, lag, settings from the sensors) fitted on the sync
windows and all five movement tasks of the take, evaluated on the rest phase (disjoint from the
training frames; Qualisys is not used). Inputs and parameters as ``ref_fusion``
(``fusion`` block of the stage, seed ``seeds.fusion_calibrate``). The fused incisor in own
frames by the chain of ``ref_kinematics`` (JTS-MM frames of ``ref_tip:landmarks``); the optical
series (F0) must equal the stored ``incisor_s_mm`` on the rest frames (max |Δ| < 1e-6 mm).
Frames as VD47 (rest, evaluated, gate passed, finite); "slow" = the zero-phase 6 Hz low-pass of
the figure. Measures: SD of the anterior coordinate and 3-D RMS about the mean, raw and slow,
for the optics, F2, F2_causal and Qualisys on the same frames.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/vd48_rest_fusion.py [--snapshot v20] [--out DIR]

Output: ``<store>/audit/vd48_rest_fusion_<snapshot>.parquet`` (summary rows),
``vd48_rest_fusion_frames_<snapshot>.parquet`` (per-frame anterior series for the figure) and a
``.json`` with the settings and the reproduction.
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

STUDY = _pins.study_yaml("jtsmm_validation")
PIDS = {"s10": "T1", "s14": "T2"}
SLOW_HZ = 6.0
REPRO_TOL_MM = 1e-4   # F0 of the fusion path re-evaluates float32 poses (resolution ~1e-5 mm at 100 mm)
ESTIMATORS = ("F0", "F2", "F2_causal")


def _config(snapshot: str):
    from biomech import sensitivity as S
    from biomech.config import load_config

    return S.store_config(load_config(str(STUDY)), None, snapshot)


def measures(p: np.ndarray, k: np.ndarray) -> dict[str, float]:
    c = p[k] - p[k].mean(axis=0)
    return {"sd_anterior_mm": float(c[:, 0].std(ddof=0)),
            "rms3d_mm": float(np.sqrt((c ** 2).sum(axis=1).mean()))}


def take(cfg: Any, dc: Any, pid: str) -> tuple[list[dict], pd.DataFrame, dict]:
    from biomech.pipeline import ParticipantContext, UnitCache
    from biomech.validation import anatomy as AN
    from biomech.validation import fusion as VF
    from biomech.validation import kinematics as VK
    from biomech.validation import selection as SEL
    from biomech.validation.evaluate import holds_from_table
    from biomech.validation.stages import _systems
    from biomech.viz.derived_systems import _range_lowpass

    part = dc.cohort.get(pid)
    ctx = ParticipantContext(config=cfg, cohort=dc.cohort, params=cfg.params("ref_fusion"),
                             store=dc.store, participant=part, cache=UnitCache(dc.cohort, part))
    arr = ctx.upstream_arrays("ref_kinematics")
    sy, *_ = _systems(ctx)
    fs_ = AN.anatomical_frames(holds_from_table(ctx.upstream("ref_tip", "landmarks"), "jtsmm", "-"))
    fp = dict(ctx.params.get("fusion", {}))
    fp.pop("imu_mounting", None)
    fp["seed"] = cfg.seed_of("fusion_calibrate")          # as the stage (J33 B7 F6)

    mov = [h for h in sy.held if h.name in SEL.MOVEMENT_TASKS]
    rest = [h for h in sy.held if h.name in SEL.STATIC_TASKS]
    if len(mov) != 5 or not rest:
        raise SystemExit(f"{pid}: {len(mov)} movement tasks, {len(rest)} rest intervals")
    train = list(sy.windows) + mov
    fctx = VF.prepare(ctx.session("motion"), fp,
                      lambda t: VK.mask_of(t, train) & ~VK.mask_of(t, rest),
                      lambda t: VK.mask_of(t, rest))
    out = VF.fuse(fctx, estimators=ESTIMATORS)
    if not np.allclose(fctx.t_frames_s, sy.tS, rtol=0, atol=1e-9):
        raise SystemExit(f"{pid}: fusion frame times differ from the stage's")

    ph = np.asarray(arr["phase"]).astype(str)
    js, qs = np.asarray(arr["incisor_s_mm"], float), np.asarray(arr["incisor_q_mm"], float)
    ok = (np.asarray(arr["evaluated"], bool) & ~np.asarray(arr["gate"], bool)
          & np.isfinite(js - qs).all(axis=1) & np.isfinite(np.asarray(arr["err_rot_deg"], float)))
    r = ph == "rest"
    k = r & ok
    series = {e: AN.jaw_in_head(out["HP"]["T"][e], out["MP"]["T"][e], fs_)[:, :3, 3]
              for e in ESTIMATORS}
    repro = float(np.abs(series["F0"][k] - js[k]).max())
    if not repro < REPRO_TOL_MM:
        raise SystemExit(f"{pid}: optical incisor not reproduced (max |d| {repro:.3g} mm)")
    series = {"optics": series["F0"], "kalman_smoother": series["F2"],
              "kalman_causal": series["F2_causal"], "qualisys": qs}
    k = k & np.all([np.isfinite(v).all(axis=1) for v in series.values()], axis=0)
    t = np.asarray(arr["t_s"], float)
    fs = 1.0 / float(np.median(np.diff(t[r])))
    idx = np.flatnonzero(r)
    kr = k[r]
    rows: list[dict] = []
    frames = pd.DataFrame({"pid": pid, "take": PIDS[pid], "t_s": t[r] - t[r][0], "keep": kr})
    for name, p in series.items():
        x = np.where(kr[:, None], p[idx] - p[k].mean(axis=0), np.nan)
        lp = _range_lowpass(x, fs, SLOW_HZ)
        frames[f"{name}_x_mm"] = x[:, 0]
        frames[f"{name}_slow_x_mm"] = lp[:, 0]
        for kind, v in (("raw", x), ("slow", lp)):
            for m, val in measures(v, kr).items():
                rows.append({"pid": pid, "take": PIDS[pid], "series": name, "kind": kind,
                             "measure": m, "value": val})
    checks = {"optics_max_abs_diff_mm": repro, "n_rest_frames": int(r.sum()),
              "n_kept": int(k.sum()), "n_train_frames": int(fctx.train_mask.sum())
              if hasattr(fctx, "train_mask") else None, "fs_hz": fs}
    return rows, frames, checks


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
    rows, frames, checks = [], [], {}
    try:
        for pid in PIDS:
            r, f, c = take(cfg, dc, pid)
            rows += r
            frames.append(f)
            checks[pid] = c
    finally:
        dc.close()
    out = pd.DataFrame(rows)
    fr = pd.concat(frames, ignore_index=True)
    out_dir = a.out or cfg.out_dir / "audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    f = out_dir / f"vd48_rest_fusion_{a.snapshot}.parquet"
    ff = out_dir / f"vd48_rest_fusion_frames_{a.snapshot}.parquet"
    out.to_parquet(f, index=False)
    fr.to_parquet(ff, index=False)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=_pins.ROOT).stdout.strip()
    meta = {"plan": "experiments/jtsmm_validation/change_log.md VD48 (J47)", "snapshot": a.snapshot, "git_sha": sha,
            "pids": PIDS, "settings": {"slow_hz": SLOW_HZ, "estimators": list(ESTIMATORS),
                                       "seed": int(cfg.seed_of("fusion_calibrate"))},
            "reproduction": checks, "runtime_s": round(time.perf_counter() - t0, 1),
            "sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest(),
                       ff.name: hashlib.sha256(ff.read_bytes()).hexdigest()}}
    f.with_suffix(".json").write_text(json.dumps(meta, indent=1, default=float))
    pv = out.pivot_table(index=["take", "series"], columns=["kind", "measure"], values="value")
    with pd.option_context("display.width", 200):
        print(pv.round(3))
    print(json.dumps(checks, indent=1, default=float))


if __name__ == "__main__":
    main()
