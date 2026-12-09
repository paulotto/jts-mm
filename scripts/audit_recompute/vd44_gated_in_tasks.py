#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""VD44 (J46, defined on 2026-12-08 before this ran): the share of camera frames inside
the held-out task whose orientation update the innovation gate of the fusion (F2) rejected.
Pinned validation snapshot, no stage change; per comparison take (T1 = s10, T2 = s14), fold
(held-out movement task) and array (head HP, jaw MP), recomputed with the settings of
``ref_fusion`` (hand-eye IMU mountings since J49, seed ``fusion_calibrate``).

Denominator: the camera frames inside the held-out task with an optical orientation. Next to it
the whole-take share (all frames with an optical orientation), whose count must reproduce
``n_gated`` of the stored ``ref_fusion:diagnostics`` exactly. No threshold.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/vd44_gated_in_tasks.py [--snapshot v21] [--out DIR]

Output: ``<store>/audit/vd44_gated_in_tasks_<snapshot>.parquet`` and a ``.json`` with the
settings, the reproduction and the range per take and array.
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

BODIES = ("HP", "MP")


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
    mounting = {n: R for n, R in mounting.items() if R is not None}
    if set(mounting) != set(BODIES):
        raise SystemExit(f"{pid}: hand-eye mounting for {sorted(mounting)} only")
    fp["imu_mounting"] = mounting                      # as run_ref_fusion (fp_main, J49)
    stored = ctx.upstream("ref_fusion", "diagnostics")
    stored = stored[stored["body"].isin(BODIES)].set_index(["fold", "body"])["n_gated"]
    session = ctx.session("motion")
    mov = [h for h in sy.held if h.name in SEL.MOVEMENT_TASKS]
    if len(mov) != 5:
        raise SystemExit(f"{pid}: {len(mov)} movement tasks")
    rows: list[dict] = []
    checks: dict[str, Any] = {"n_gated_max_abs_diff": 0}
    for h in mov:
        train = list(sy.windows) + [m for m in mov if m is not h]
        c = VF.prepare(session, fp, lambda t_: VK.mask_of(t_, train) & ~VK.mask_of(t_, [h]),
                       lambda t_: VK.mask_of(t_, [h]))
        out = VF.fuse(c, estimators=("F2",))
        tf = c.t_frames_s
        in_task = VK.mask_of(tf, [h])
        for body in BODIES:
            g = np.asarray(out[body]["diagnostics"]["F2"]["gated"], bool)
            has = np.isfinite(c.bodies[body].R_opt).all(axis=(1, 2))
            d = abs(int(g.sum()) - int(stored.loc[(h.name, body)]))
            checks["n_gated_max_abs_diff"] = max(checks["n_gated_max_abs_diff"], d)
            if d:
                raise SystemExit(f"{pid} {h.name} {body}: n_gated {int(g.sum())} vs stored "
                                 f"{int(stored.loc[(h.name, body)])}")
            k = in_task & has
            rows.append({"pid": pid, "take": PIDS[pid], "fold": h.name, "body": body,
                         "n_task_frames": int(k.sum()), "n_task_gated": int((g & k).sum()),
                         "share_task": float((g & k).sum() / k.sum()) if k.any() else np.nan,
                         "n_take_frames": int(has.sum()), "n_take_gated": int((g & has).sum()),
                         "share_take": float((g & has).sum() / has.sum())})
    return rows, checks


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
    rows, checks = [], {}
    try:
        for pid in PIDS:
            r_, c_ = take(cfg, dc, pid)
            rows += r_
            checks[pid] = c_
    finally:
        dc.close()
    df = pd.DataFrame(rows)
    rng = {f"{tk}:{b}": {m: [float(g[m].min()), float(g[m].max())]
                         for m in ("share_task", "share_take")}
           for (tk, b), g in df.groupby(["take", "body"])}
    out_dir = a.out or cfg.out_dir / "audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    f = out_dir / f"vd44_gated_in_tasks_{a.snapshot}.parquet"
    df.to_parquet(f, index=False)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=_pins.ROOT).stdout.strip()
    meta = {"plan": "experiments/jtsmm_validation/change_log.md VD44 (J46)", "snapshot": a.snapshot, "git_sha": sha,
            "pids": PIDS, "settings": {"seed": int(cfg.seed_of("fusion_calibrate")),
                                       "mounting": "hand-eye (as ref_fusion since J49)"},
            "checks": checks, "range": rng, "runtime_s": round(time.perf_counter() - t0, 1),
            "sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest()}}
    f.with_suffix(".json").write_text(json.dumps(meta, indent=1, default=float))
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(df.round(4).to_string(index=False))
    print(json.dumps({"range": rng, "checks": checks}, indent=1, default=float))


if __name__ == "__main__":
    main()
