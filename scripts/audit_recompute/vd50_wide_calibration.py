#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""VD50 (J49, defined on 2026-12-08 before this ran): the head-IMU calibration for
large head turns. Pinned validation snapshot, no stage change, no re-run; per take (T1 = s10,
T2 = s14).

F2_precal: the estimator of ``ref_fusion`` with the IMU mounting fixed from the separate
hand-eye calibration (loaded as the stage does), evaluated at rest; its fold values are the
stored rows. F2W ("wide calibration"): F2 with the calibration fitted on every frame outside the
evaluated interval (sync windows, the other tasks, the frames between tasks; rest included for
the folds), never on the evaluated interval, never on Qualisys; F2W_causal its causal filter.
(a) folds as VD49 (a) (F0 and F2 reproduced to a relative 1e-6), (b) rest as VD49 (b), with the
gated share per array. Reported: the head-array rotation SD along its principal axes in the
training frames of each calibration, and the largest angle between the calibrated head IMU and
the head optics over the T2 head turn (4030 to 4060 s) and over each rest phase.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/vd50_wide_calibration.py [--snapshot v20] [--out DIR]

Output: ``<store>/audit/vd50_wide_calibration_<snapshot>.parquet`` (fold rows),
``..._rest_<snapshot>.parquet``, ``..._frames_<snapshot>.parquet`` and a ``.json`` with the
settings, the reproduction, the diagnostics and the reading of the plan.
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
from vd49_tagline_fusion import MEASURES, PIDS, REPRO_RTOL, REPRO_TOL_MM, SLOW_HZ, _config

TURN_S = (4030.0, 4060.0)                 # the T2 head turn before the rest phase (VD49)
VARIANTS = ("F2_precal", "F2W", "F2W_causal")


def rot_spread(R: np.ndarray, k: np.ndarray) -> list[float]:
    """SD (deg) of the rotation vectors about the chordal mean along their principal axes."""
    from jtsmm.imu.fusion import log_so3

    k = k & np.isfinite(R).all(axis=(1, 2))
    U, _, Vt = np.linalg.svd(R[k].sum(axis=0))
    Rm = U @ np.diag([1.0, 1.0, np.sign(np.linalg.det(U @ Vt))]) @ Vt
    rv = np.degrees(log_so3(np.einsum("nij,kj->nik", R[k], Rm)))
    return (np.linalg.svd(rv - rv.mean(0), compute_uv=False) / np.sqrt(len(rv))).round(3).tolist()


def imu_vs_opt_max(b: Any, t: np.ndarray, k: np.ndarray) -> float:
    from jtsmm.imu.fusion import log_so3

    k = k & np.isfinite(b.R_opt).all(axis=(1, 2))
    if not k.any():
        return float("nan")
    Rp = b.calibration.predict(t[k], b.imu.rot(t[k], b.calibration.lag_s))
    a = np.degrees(np.linalg.norm(log_so3(np.einsum("nij,nkj->nik", b.R_opt[k], Rp)), axis=1))
    return float(np.nanmax(a))


def take(cfg: Any, dc: Any, pid: str) -> tuple[list[dict], list[dict], pd.DataFrame, dict]:
    from biomech.kinematics import se3
    from biomech.pipeline import ParticipantContext, UnitCache
    from biomech.validation import anatomy as AN
    from biomech.validation import fusion as VF
    from biomech.validation import kinematics as VK
    from biomech.validation import registration as REG
    from biomech.validation import selection as SEL
    from biomech.validation.evaluate import holds_from_table
    from biomech.validation.fusion import DEFAULTS as FD
    from biomech.validation.fusion import load_mounting
    from biomech.validation.stages import _systems, imu_mounting_files
    from biomech.viz.derived_systems import _range_lowpass

    part = dc.cohort.get(pid)
    ctx = ParticipantContext(config=cfg, cohort=dc.cohort, params=cfg.params("ref_fusion"),
                             store=dc.store, participant=part, cache=UnitCache(dc.cohort, part))
    sy, p, *_ = _systems(ctx)
    lm = ctx.upstream("ref_tip", "landmarks")
    fs_ = AN.anatomical_frames(holds_from_table(lm, "jtsmm", "-"))
    fq = AN.anatomical_frames(holds_from_table(lm, "qualisys", "primary"))
    qa = ctx.upstream_arrays("ref_quality")
    gate = qa.get("gate_at_s")
    gate = np.zeros(len(sy.tS), bool) if gate is None else np.asarray(gate, bool)
    stored = ctx.upstream("ref_fusion", "segments")
    stored = stored[stored["query"] == "frames"].set_index(["segment", "estimator"])
    new = (stored.index.get_level_values(1) == "F2_intake").any()   # J49: F2 is hand-eye
    STORED_F2, STORED_PRECAL = ("F2_intake", "F2") if new else ("F2", "F2_precal")
    fp = dict(ctx.params.get("fusion", {}))
    fp.pop("imu_mounting", None)
    fp["seed"] = cfg.seed_of("fusion_calibrate")
    mounting = {n: load_mounting(f, FD["imu_slots"][n])
                for n, f in imu_mounting_files(ctx, p).items()}
    mounting = {n: R for n, R in mounting.items() if R is not None}
    if set(mounting) != {"HP", "MP"}:
        raise SystemExit(f"{pid}: hand-eye mounting for {sorted(mounting)} only")
    align_seed = int(cfg.seed_of("fusion_align_init_xy"))
    session = ctx.session("motion")
    t = sy.tS

    M_Q = AN.jaw_in_head(sy.q_at_s("HP"), sy.q_at_s("MP"), fq)
    M_opt = AN.jaw_in_head(sy.S["HP"], sy.S["MP"], fs_)
    ok_al = se3.valid(M_opt) & se3.valid(M_Q) & ~gate
    mov = [h for h in sy.held if h.name in SEL.MOVEMENT_TASKS]
    rest = [h for h in sy.held if h.name in SEL.STATIC_TASKS]
    if len(mov) != 5 or not rest:
        raise SystemExit(f"{pid}: {len(mov)} movement tasks, {len(rest)} rest intervals")
    R_hp = sy.S["HP"][:, :3, :3]

    def rms(x: np.ndarray) -> float:
        return float(np.sqrt(np.nanmean(x ** 2))) if np.isfinite(x).any() else np.nan

    fold_rows: list[dict] = []
    checks: dict[str, Any] = {"repro_max_rel": 0.0, "train_rot_sd_deg": {}, "imu_vs_opt_deg": {}}
    for h in mov:
        others = [m for m in mov if m is not h]
        train = list(sy.windows) + others
        ctx_f = VF.prepare(session, fp, lambda t_: VK.mask_of(t_, train) & ~VK.mask_of(t_, [h]),
                           lambda t_: VK.mask_of(t_, [h]))
        ctx_w = VF.prepare(session, fp, lambda t_: ~VK.mask_of(t_, [h]),
                           lambda t_: VK.mask_of(t_, [h]))
        checks["train_rot_sd_deg"][f"{h.name}:F2"] = rot_spread(R_hp, ctx_f.train_mask)
        checks["train_rot_sd_deg"][f"{h.name}:F2W"] = rot_spread(R_hp, ctx_w.train_mask)
        k = VK.mask_of(t, [h]) & ~gate
        ktr = VK.mask_of(t, others) & ok_al
        A0, B0 = REG.init_xy(M_Q[ktr], M_opt[ktr], seed=align_seed)
        rg = REG.register_paired({"jaw": (M_Q[ktr], M_opt[ktr])}, A0, {"jaw": B0})
        X, Y = rg.X, rg.Y["jaw"]
        out = VF.fuse(ctx_f, estimators=("F0", "F2"))
        ow = VF.fuse(ctx_w, estimators=("F2", "F2_causal"))
        poses = {"F0": (out["HP"]["T"]["F0"], out["MP"]["T"]["F0"]),
                 "F2": (out["HP"]["T"]["F2"], out["MP"]["T"]["F2"]),
                 "F2W": (ow["HP"]["T"]["F2"], ow["MP"]["T"]["F2"]),
                 "F2W_causal": (ow["HP"]["T"]["F2_causal"], ow["MP"]["T"]["F2_causal"])}
        for est, (Th, Tm) in poses.items():
            M_S = AN.jaw_in_head(Th, Tm, fs_)
            Ma = np.einsum("ij,njk,kl->nil", X, M_S, Y)
            v = {"incisor_rms_mm": rms(np.linalg.norm(M_S[:, :3, 3] - M_Q[:, :3, 3], axis=1)[k]),
                 "rot_rms_deg": rms(AN.rotation_error_deg(M_S, M_Q)[k]),
                 "incisor_aligned_rms_mm": rms(np.linalg.norm(Ma[:, :3, 3] - M_Q[:, :3, 3],
                                                              axis=1)[k]),
                 "rot_aligned_rms_deg": rms(AN.rotation_error_deg(Ma, M_Q)[k])}
            if est in ("F0", "F2"):          # in-take F2: the stage's F2_intake since J49
                st = stored.loc[(h.name, {"F0": "F0", "F2": STORED_F2}[est])]
                for m in MEASURES:
                    rel = abs(v[m] - float(st[m])) / abs(float(st[m]))
                    checks["repro_max_rel"] = max(checks["repro_max_rel"], rel)
                    if not rel < REPRO_RTOL:
                        raise SystemExit(f"{pid} {h.name} {est} {m}: {v[m]!r} vs stored "
                                         f"{float(st[m])!r} (rel {rel:.3g})")
            for m, val in v.items():
                fold_rows.append({"pid": pid, "take": PIDS[pid], "segment": h.name,
                                  "estimator": est, "measure": m, "value": val})
        st = stored.loc[(h.name, STORED_PRECAL)]
        for m in MEASURES:
            fold_rows.append({"pid": pid, "take": PIDS[pid], "segment": h.name,
                              "estimator": "F2_precal", "measure": m, "value": float(st[m])})

    # -- (b) rest, as VD48 / VD49 -------------------------------------------------------------
    arr = ctx.upstream_arrays("ref_kinematics")
    train = list(sy.windows) + mov
    tr_fn = (lambda t_: VK.mask_of(t_, train) & ~VK.mask_of(t_, rest))
    ev_fn = (lambda t_: VK.mask_of(t_, rest))
    cr = {"F2": VF.prepare(session, fp, tr_fn, ev_fn),
          "F2_precal": VF.prepare(session, {**fp, "imu_mounting": mounting}, tr_fn, ev_fn),
          "F2W": VF.prepare(session, fp, lambda t_: ~VK.mask_of(t_, rest), ev_fn)}
    outs = {n_: VF.fuse(c, estimators=("F0", "F2", "F2_causal")) for n_, c in cr.items()}
    tf = cr["F2"].t_frames_s
    r_f = VK.mask_of(tf, rest)
    turn = (tf >= TURN_S[0]) & (tf <= TURN_S[1])
    for n_, c in cr.items():
        checks["train_rot_sd_deg"][f"rest:{n_}"] = rot_spread(R_hp, c.train_mask)
        checks["imu_vs_opt_deg"][f"rest:{n_}"] = imu_vs_opt_max(c.bodies["HP"], tf, r_f)
        if pid == "s14":
            checks["imu_vs_opt_deg"][f"turn:{n_}"] = imu_vs_opt_max(c.bodies["HP"], tf, turn)
    pose = {"optics": ("F2", "F0"), "kalman_smoother": ("F2", "F2"),
            "precal_smoother": ("F2_precal", "F2"), "wide_smoother": ("F2W", "F2"),
            "wide_causal": ("F2W", "F2_causal")}
    series = {n_: AN.jaw_in_head(outs[c]["HP"]["T"][e], outs[c]["MP"]["T"][e], fs_)[:, :3, 3]
              for n_, (c, e) in pose.items()}
    ph = np.asarray(arr["phase"]).astype(str)
    js, qs = np.asarray(arr["incisor_s_mm"], float), np.asarray(arr["incisor_q_mm"], float)
    ok = (np.asarray(arr["evaluated"], bool) & ~np.asarray(arr["gate"], bool)
          & np.isfinite(js - qs).all(axis=1) & np.isfinite(np.asarray(arr["err_rot_deg"], float)))
    r = ph == "rest"
    k = r & ok
    repro = float(np.abs(series["optics"][k] - js[k]).max())
    if not repro < REPRO_TOL_MM:
        raise SystemExit(f"{pid}: optical incisor not reproduced at rest ({repro:.3g} mm)")
    series["qualisys"] = qs
    k = k & np.all([np.isfinite(v).all(axis=1) for v in series.values()], axis=0)
    ts = np.asarray(arr["t_s"], float)
    idx = np.flatnonzero(r)
    kr = k[r]
    fsr = 1.0 / float(np.median(np.diff(ts[r])))
    rest_rows: list[dict] = []
    frames = pd.DataFrame({"pid": pid, "take": PIDS[pid], "t_s": ts[r] - ts[r][0], "keep": kr})
    for name, pp in series.items():
        x = np.where(kr[:, None], pp[idx] - pp[k].mean(axis=0), np.nan)
        lp = _range_lowpass(x, fsr, SLOW_HZ)
        frames[f"{name}_x_mm"] = x[:, 0]
        frames[f"{name}_slow_x_mm"] = lp[:, 0]
        for kind, v in (("raw", x), ("slow", lp)):
            c_ = v[kr] - v[kr].mean(axis=0)
            for m, val in (("sd_anterior_mm", float(c_[:, 0].std(ddof=0))),
                           ("rms3d_mm", float(np.sqrt((c_ ** 2).sum(axis=1).mean())))):
                rest_rows.append({"pid": pid, "take": PIDS[pid], "series": name, "kind": kind,
                                  "measure": m, "value": val})
    for body in ("HP", "MP"):
        for name, c in (("kalman_smoother", "F2"), ("precal_smoother", "F2_precal"),
                        ("wide_smoother", "F2W")):
            g = np.asarray(outs[c][body]["diagnostics"]["F2"]["gated"], bool)
            rest_rows.append({"pid": pid, "take": PIDS[pid], "series": name, "kind": body,
                              "measure": "gated_share_rest", "value": float(g[r_f].mean())})
    checks.update({"rest_optics_max_abs_diff_mm": repro, "n_rest_frames": int(r.sum()),
                   "n_kept": int(k.sum())})
    return fold_rows, rest_rows, frames, checks


def reading(folds: pd.DataFrame, rest: pd.DataFrame) -> dict[str, Any]:
    names = {"F2_precal": "precal_smoother", "F2W": "wide_smoother", "F2W_causal": "wide_causal"}
    out: dict[str, Any] = {}
    for tk in PIDS.values():
        sl = rest[(rest["take"] == tk) & (rest["kind"] == "slow")
                  & (rest["measure"] == "sd_anterior_mm")].set_index("series")["value"]
        lim = float(sl["qualisys"] + 0.5 * (sl["optics"] - sl["qualisys"]))
        med = (folds[folds["take"] == tk].groupby(["estimator", "measure"])["value"].median()
               .unstack())
        o = {"slow_sd_mm": sl.to_dict(), "wander_limit_mm": lim,
             "medians": med.round(4).to_dict(orient="index")}
        for v, s in names.items():
            ratio = (med.loc[v] / med.loc["F2"]).to_dict()
            o[v] = {"removes_wander": bool(sl[s] <= lim), "median_ratio_to_F2": ratio,
                    "no_worse_in_motion": bool(all(x <= 1.05 for x in ratio.values()))}
        out[tk] = o
    return out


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
    folds, rests, frames, checks = [], [], [], {}
    try:
        for pid in PIDS:
            fr_, rr_, f_, c_ = take(cfg, dc, pid)
            folds += fr_
            rests += rr_
            frames.append(f_)
            checks[pid] = c_
    finally:
        dc.close()
    fo, re_ = pd.DataFrame(folds), pd.DataFrame(rests)
    fr = pd.concat(frames, ignore_index=True)
    rd = reading(fo, re_)
    out_dir = a.out or cfg.out_dir / "audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    files = {"folds": out_dir / f"vd50_wide_calibration_{a.snapshot}.parquet",
             "rest": out_dir / f"vd50_wide_calibration_rest_{a.snapshot}.parquet",
             "frames": out_dir / f"vd50_wide_calibration_frames_{a.snapshot}.parquet"}
    fo.to_parquet(files["folds"], index=False)
    re_.to_parquet(files["rest"], index=False)
    fr.to_parquet(files["frames"], index=False)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=_pins.ROOT).stdout.strip()
    meta = {"plan": "experiments/jtsmm_validation/change_log.md VD50 (J49)", "snapshot": a.snapshot, "git_sha": sha,
            "pids": PIDS, "settings": {"slow_hz": SLOW_HZ, "turn_s": TURN_S,
                                       "seed": int(cfg.seed_of("fusion_calibrate")),
                                       "align_seed": int(cfg.seed_of("fusion_align_init_xy"))},
            "checks": checks, "reading": rd, "runtime_s": round(time.perf_counter() - t0, 1),
            "sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files.values()}}
    files["folds"].with_suffix(".json").write_text(json.dumps(meta, indent=1, default=float))
    with pd.option_context("display.width", 200, "display.max_columns", 20):
        print(fo.pivot_table(index=["take", "estimator"], columns="measure", values="value",
                             aggfunc="median").round(3))
        print(re_[re_["kind"] != "raw"].pivot_table(index=["take", "series"],
                                                     columns=["kind", "measure"],
                                                     values="value").round(3))
    print(json.dumps({"reading": rd, "checks": checks}, indent=1, default=float))


if __name__ == "__main__":
    main()
