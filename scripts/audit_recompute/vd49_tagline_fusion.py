#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""VD49 (J48, estimator and evaluation defined on 2026-12-08 before this ran): the
Kalman smoother with the tag-line noise of the optics (F2L) and its causal filter (F2L_causal).
Pinned validation snapshot, no stage change, no re-run; per take (T1 = s10, T2 = s14).

F2L is F2 of the main text (``jtsmm.imu.fusion.f2_kalman``: same state, propagation, settings
from the sensors, gate, reset, smoother) with one change, made here on a copy of its source:
the measurement covariance of frame k is ``S_opt,k = s_k Σ_opt + σ_L² u_k u_kᵀ`` with
``u_k = R⁻_k e`` (e = the tag line of the array in its body frame from the marker model: centre
of the first tag to that of the second; head array tags 1, 8; jaw array tags 13, 17), used in
the innovation covariance, the gate, the gain and the Joseph update. With σ_L² = 0 the copy
must return F2 exactly (checked). σ_L² per array and fold from the training frames only: the
calibration residual ``r = Log(R_opt R_predᵀ)`` of the fold's calibration, projected on
``R_opt e``, zero-phase 6 Hz low-pass, mean removed per training interval, robust variance
``(1.4826 MAD)²`` over the training frames.

(a) the folds of ``ref_fusion`` (held-out movement tasks, own and aligned frames, the VD3
alignment of the fold); F0 and F2 must equal the stored ``segments`` rows (relative difference
< 1e-6), else the audit stops. (b) rest as VD48 (calibration and σ_L² on the sync windows and
all five movement tasks), with the share of gated frames per array at rest.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/vd49_tagline_fusion.py [--snapshot v20] [--out DIR]

Output: ``<store>/audit/vd49_tagline_fusion_<snapshot>.parquet`` (fold rows),
``vd49_tagline_fusion_rest_<snapshot>.parquet`` (rest rows),
``vd49_tagline_fusion_frames_<snapshot>.parquet`` (rest anterior series for the figure) and a
``.json`` with the settings, σ_L, the reproduction and the reading of the plan.
"""

from __future__ import annotations

import argparse
import hashlib
import inspect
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
TAGS = {"HP": (1, 8), "MP": (13, 17)}
SLOW_HZ = 6.0
REPRO_RTOL = 1e-6
REPRO_TOL_MM = 1e-4          # rest: F0 of the fusion path re-evaluates float32 poses (as VD48)
MEASURES = ("incisor_rms_mm", "rot_rms_deg", "incisor_aligned_rms_mm", "rot_aligned_rms_deg")
# the stored row of the in-take F2: "F2" up to v20, "F2_intake" once the stage fuses with the
# hand-eye mounting (J49); chosen by the estimators the snapshot holds
STORED_F2 = "F2"


def _config(snapshot: str):
    from biomech import sensitivity as S
    from biomech.config import load_config

    return S.store_config(load_config(str(STUDY)), None, snapshot)


def tag_lines() -> dict[str, np.ndarray]:
    from biomech.qc.stereo_cal import marker_model

    model, _ = marker_model()
    out = {}
    for body, (a, b) in TAGS.items():
        v = model[b].mean(axis=0) - model[a].mean(axis=0)
        out[body] = v / np.linalg.norm(v)
    return out


def _f2l():
    """``f2_kalman`` with the tag-line term: its source, four exact substitutions, compiled in
    the namespace of ``jtsmm.imu.fusion``."""
    from jtsmm.imu import fusion as FU

    src = inspect.getsource(FU.f2_kalman)
    subs = [("def f2_kalman(", "def f2l_kalman("),
            ("smooth: bool = True) -> FusionResult:",
             "smooth: bool = True, tagline_e=None, sigma_L2: float = 0.0) -> FusionResult:"),
            ("        S = P[:3, :3] + s_k[k] * So\n",
             "        u = R @ tagline_e\n"
             "        Sm = s_k[k] * So + sigma_L2 * np.outer(u, u)\n"
             "        S = P[:3, :3] + Sm\n"),
            ("K @ (s_k[k] * So) @ K.T", "K @ Sm @ K.T")]
    for a, b in subs:
        if src.count(a) != 1:
            raise SystemExit(f"f2_kalman changed: {a!r} found {src.count(a)} times")
        src = src.replace(a, b)
    ns = dict(vars(FU))
    exec(compile(src, "<f2l_kalman>", "exec"), ns)
    return ns["f2l_kalman"]


def sigma_l2(b: Any, t: np.ndarray, train: list, e: np.ndarray, fs: float) -> float:
    """σ_L² of one array from the training frames (plan J48)."""
    from jtsmm.imu import fusion as FU
    from biomech.validation import kinematics as VK
    from biomech.viz.derived_systems import _range_lowpass

    vals = []
    for iv in train:
        k = VK.mask_of(t, [iv]) & np.isfinite(b.R_opt).all(axis=(1, 2))
        if k.sum() < 20:
            continue
        r, _, _ = FU._residuals(b.calibration, t[k], b.R_opt[k], b.imu)
        x = np.einsum("ni,nij,j->n", r, b.R_opt[k], e)          # r . (R_opt e)
        i0, i1 = np.flatnonzero(k)[[0, -1]]
        full = np.full(i1 - i0 + 1, np.nan)
        full[np.flatnonzero(k) - i0] = x
        lp = _range_lowpass(full[:, None], fs, SLOW_HZ)[:, 0]
        lp = lp[np.isfinite(full)]
        vals.append(lp - np.nanmean(lp))
    v = np.concatenate(vals)
    v = v[np.isfinite(v)]
    return float((1.4826 * np.median(np.abs(v - np.median(v)))) ** 2)


def run_f2l(f2l, ctx_f: Any, out: dict, e: dict, s2: dict) -> dict[str, dict[str, np.ndarray]]:
    """F2L and F2L_causal poses per body (position as every estimator: the optical one)."""
    from biomech.validation import fusion as VF

    t = ctx_f.t_frames_s
    res: dict[str, dict[str, np.ndarray]] = {"F2L": {}, "F2L_causal": {}, "_gated": {},
                                              "_zero": {}}
    for name, b in ctx_f.bodies.items():
        r = f2l(t, b.R_opt, b.imu, b.calibration, b.settings, t, quality=b.quality, smooth=True,
                tagline_e=e[name], sigma_L2=s2[name])
        res["F2L"][name] = VF._pose(r.R_query_smooth, out[name]["p"])
        res["F2L_causal"][name] = VF._pose(r.R_query, out[name]["p"])
        res["_gated"][name] = r.gated
    return res


def _identity_check(f2l, ctx_f: Any, out: dict, e: dict) -> float:
    """F2L with σ_L² = 0 against the stage's F2 (same inputs): max |ΔR|."""
    t = ctx_f.t_frames_s
    d = 0.0
    for name, b in ctx_f.bodies.items():
        r = f2l(t, b.R_opt, b.imu, b.calibration, b.settings, t, quality=b.quality, smooth=True,
                tagline_e=e[name], sigma_L2=0.0)
        a, c = r.R_query_smooth, out[name]["R"]["F2"]
        ok = np.isfinite(a).all(axis=(1, 2)) & np.isfinite(c).all(axis=(1, 2))
        if (np.isfinite(a).all(axis=(1, 2)) != np.isfinite(c).all(axis=(1, 2))).any():
            return float("inf")
        d = max(d, float(np.abs(a[ok] - c[ok]).max()))
    return d


def take(cfg: Any, dc: Any, pid: str, f2l) -> tuple[list[dict], list[dict], pd.DataFrame, dict]:
    from biomech.kinematics import se3
    from biomech.pipeline import ParticipantContext, UnitCache
    from biomech.validation import anatomy as AN
    from biomech.validation import fusion as VF
    from biomech.validation import kinematics as VK
    from biomech.validation import registration as REG
    from biomech.validation import selection as SEL
    from biomech.validation.evaluate import holds_from_table
    from biomech.validation.stages import _systems
    from biomech.viz.derived_systems import _range_lowpass

    part = dc.cohort.get(pid)
    ctx = ParticipantContext(config=cfg, cohort=dc.cohort, params=cfg.params("ref_fusion"),
                             store=dc.store, participant=part, cache=UnitCache(dc.cohort, part))
    sy, *_ = _systems(ctx)
    lm = ctx.upstream("ref_tip", "landmarks")
    fs_ = AN.anatomical_frames(holds_from_table(lm, "jtsmm", "-"))
    fq = AN.anatomical_frames(holds_from_table(lm, "qualisys", "primary"))
    qa = ctx.upstream_arrays("ref_quality")
    gate = qa.get("gate_at_s")
    gate = np.zeros(len(sy.tS), bool) if gate is None else np.asarray(gate, bool)
    stored = ctx.upstream("ref_fusion", "segments")
    stored = stored[stored["query"] == "frames"].set_index(["segment", "estimator"])
    global STORED_F2
    STORED_F2 = "F2_intake" if (stored.index.get_level_values(1) == "F2_intake").any() else "F2"
    fp = dict(ctx.params.get("fusion", {}))
    fp.pop("imu_mounting", None)
    fp["seed"] = cfg.seed_of("fusion_calibrate")
    align_seed = int(cfg.seed_of("fusion_align_init_xy"))
    e = tag_lines()
    session = ctx.session("motion")
    fs = 1.0 / float(np.median(np.diff(sy.tS)))

    M_Q = AN.jaw_in_head(sy.q_at_s("HP"), sy.q_at_s("MP"), fq)
    M_opt = AN.jaw_in_head(sy.S["HP"], sy.S["MP"], fs_)
    ok_al = se3.valid(M_opt) & se3.valid(M_Q) & ~gate
    mov = [h for h in sy.held if h.name in SEL.MOVEMENT_TASKS]
    rest = [h for h in sy.held if h.name in SEL.STATIC_TASKS]
    if len(mov) != 5 or not rest:
        raise SystemExit(f"{pid}: {len(mov)} movement tasks, {len(rest)} rest intervals")

    def rms(x: np.ndarray) -> float:
        return float(np.sqrt(np.nanmean(x ** 2))) if np.isfinite(x).any() else np.nan

    fold_rows: list[dict] = []
    checks: dict[str, Any] = {"repro_max_rel": 0.0, "identity_max_abs": 0.0, "sigma_L_deg": {}}
    for h in mov:
        others = [m for m in mov if m is not h]
        train = list(sy.windows) + others
        ctx_f = VF.prepare(session, fp, lambda t: VK.mask_of(t, train) & ~VK.mask_of(t, [h]),
                           lambda t: VK.mask_of(t, [h]))
        k = VK.mask_of(sy.tS, [h]) & ~gate
        ktr = VK.mask_of(sy.tS, others) & ok_al
        A0, B0 = REG.init_xy(M_Q[ktr], M_opt[ktr], seed=align_seed)
        rg = REG.register_paired({"jaw": (M_Q[ktr], M_opt[ktr])}, A0, {"jaw": B0})
        X, Y = rg.X, rg.Y["jaw"]
        out = VF.fuse(ctx_f, estimators=("F0", "F2", "F2_causal"))
        checks["identity_max_abs"] = max(checks["identity_max_abs"],
                                         _identity_check(f2l, ctx_f, out, e))
        s2 = {}
        for name, b in ctx_f.bodies.items():
            tr = [iv for iv in train]
            s2[name] = sigma_l2(b, ctx_f.t_frames_s, tr, e[name], fs)
            checks["sigma_L_deg"][f"{h.name}:{name}"] = float(np.degrees(np.sqrt(s2[name])))
        res = run_f2l(f2l, ctx_f, out, e, s2)
        poses = {"F0": (out["HP"]["T"]["F0"], out["MP"]["T"]["F0"]),
                 "F2": (out["HP"]["T"]["F2"], out["MP"]["T"]["F2"]),
                 "F2L": (res["F2L"]["HP"], res["F2L"]["MP"]),
                 "F2L_causal": (res["F2L_causal"]["HP"], res["F2L_causal"]["MP"])}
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
    if not checks["identity_max_abs"] < 1e-12:
        raise SystemExit(f"{pid}: F2L with sigma_L2 = 0 differs from F2 "
                         f"({checks['identity_max_abs']:.3g})")

    # -- (b) rest, as VD48 --------------------------------------------------------------------
    arr = ctx.upstream_arrays("ref_kinematics")
    train = list(sy.windows) + mov
    ctx_r = VF.prepare(session, fp, lambda t: VK.mask_of(t, train) & ~VK.mask_of(t, rest),
                       lambda t: VK.mask_of(t, rest))
    out = VF.fuse(ctx_r, estimators=("F0", "F2", "F2_causal"))
    s2 = {name: sigma_l2(b, ctx_r.t_frames_s, train, e[name], fs)
          for name, b in ctx_r.bodies.items()}
    for name, v in s2.items():
        checks["sigma_L_deg"][f"rest:{name}"] = float(np.degrees(np.sqrt(v)))
    res = run_f2l(f2l, ctx_r, out, e, s2)
    ph = np.asarray(arr["phase"]).astype(str)
    js, qs = np.asarray(arr["incisor_s_mm"], float), np.asarray(arr["incisor_q_mm"], float)
    ok = (np.asarray(arr["evaluated"], bool) & ~np.asarray(arr["gate"], bool)
          & np.isfinite(js - qs).all(axis=1) & np.isfinite(np.asarray(arr["err_rot_deg"], float)))
    r = ph == "rest"
    k = r & ok
    series = {"optics": AN.jaw_in_head(out["HP"]["T"]["F0"], out["MP"]["T"]["F0"], fs_),
              "kalman_smoother": AN.jaw_in_head(out["HP"]["T"]["F2"], out["MP"]["T"]["F2"], fs_),
              "tagline_smoother": AN.jaw_in_head(res["F2L"]["HP"], res["F2L"]["MP"], fs_),
              "tagline_causal": AN.jaw_in_head(res["F2L_causal"]["HP"], res["F2L_causal"]["MP"],
                                               fs_)}
    series = {n_: M[:, :3, 3] for n_, M in series.items()}
    repro = float(np.abs(series["optics"][k] - js[k]).max())
    if not repro < REPRO_TOL_MM:
        raise SystemExit(f"{pid}: optical incisor not reproduced at rest ({repro:.3g} mm)")
    series["qualisys"] = qs
    k = k & np.all([np.isfinite(v).all(axis=1) for v in series.values()], axis=0)
    t = np.asarray(arr["t_s"], float)
    idx = np.flatnonzero(r)
    kr = k[r]
    fsr = 1.0 / float(np.median(np.diff(t[r])))
    rest_rows: list[dict] = []
    frames = pd.DataFrame({"pid": pid, "take": PIDS[pid], "t_s": t[r] - t[r][0], "keep": kr})
    for name, p in series.items():
        x = np.where(kr[:, None], p[idx] - p[k].mean(axis=0), np.nan)
        lp = _range_lowpass(x, fsr, SLOW_HZ)
        frames[f"{name}_x_mm"] = x[:, 0]
        frames[f"{name}_slow_x_mm"] = lp[:, 0]
        for kind, v in (("raw", x), ("slow", lp)):
            c = v[kr] - v[kr].mean(axis=0)
            for m, val in (("sd_anterior_mm", float(c[:, 0].std(ddof=0))),
                           ("rms3d_mm", float(np.sqrt((c ** 2).sum(axis=1).mean())))):
                rest_rows.append({"pid": pid, "take": PIDS[pid], "series": name, "kind": kind,
                                  "measure": m, "value": val})
    for name in ("HP", "MP"):
        g2 = np.asarray(out[name]["diagnostics"]["F2"]["gated"], bool)
        gl = np.asarray(res["_gated"][name], bool)
        for est, g in (("kalman_smoother", g2), ("tagline_smoother", gl)):
            rest_rows.append({"pid": pid, "take": PIDS[pid], "series": est, "kind": name,
                              "measure": "gated_share_rest", "value": float(g[r].mean())})
    checks.update({"rest_optics_max_abs_diff_mm": repro, "n_rest_frames": int(r.sum()),
                   "n_kept": int(k.sum())})
    return fold_rows, rest_rows, frames, checks


def reading(folds: pd.DataFrame, rest: pd.DataFrame) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for tk in PIDS.values():
        sl = rest[(rest["take"] == tk) & (rest["kind"] == "slow")
                  & (rest["measure"] == "sd_anterior_mm")].set_index("series")["value"]
        lim = sl["qualisys"] + 0.5 * (sl["optics"] - sl["qualisys"])
        med = (folds[folds["take"] == tk].groupby(["estimator", "measure"])["value"].median()
               .unstack())
        ratio = (med.loc["F2L"] / med.loc["F2"]).to_dict()
        out[tk] = {"slow_sd_mm": sl.to_dict(), "wander_limit_mm": float(lim),
                   "removes_wander": bool(sl["tagline_smoother"] <= lim),
                   "removes_wander_causal": bool(sl["tagline_causal"] <= lim),
                   "median_ratio_F2L_over_F2": ratio,
                   "no_worse_in_motion": bool(all(v <= 1.05 for v in ratio.values())),
                   "medians": med.round(4).to_dict(orient="index")}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--snapshot", default=_pins.systems())
    ap.add_argument("--out", type=Path, default=None,
                    help="output folder (default: <store>/audit, read by the export)")
    a = ap.parse_args()
    from biomech.io.context import DataContext

    t0 = time.perf_counter()
    f2l = _f2l()
    cfg = _config(a.snapshot)
    dc = DataContext(cfg)
    folds, rests, frames, checks = [], [], [], {}
    try:
        for pid in PIDS:
            fr_, rr_, f_, c_ = take(cfg, dc, pid, f2l)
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
    files = {"folds": out_dir / f"vd49_tagline_fusion_{a.snapshot}.parquet",
             "rest": out_dir / f"vd49_tagline_fusion_rest_{a.snapshot}.parquet",
             "frames": out_dir / f"vd49_tagline_fusion_frames_{a.snapshot}.parquet"}
    fo.to_parquet(files["folds"], index=False)
    re_.to_parquet(files["rest"], index=False)
    fr.to_parquet(files["frames"], index=False)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=_pins.ROOT).stdout.strip()
    meta = {"plan": "experiments/jtsmm_validation/change_log.md VD49 (J48)", "snapshot": a.snapshot, "git_sha": sha,
            "pids": PIDS, "settings": {"slow_hz": SLOW_HZ, "tags": TAGS,
                                       "seed": int(cfg.seed_of("fusion_calibrate")),
                                       "align_seed": int(cfg.seed_of("fusion_align_init_xy"))},
            "reproduction": checks, "reading": rd, "runtime_s": round(time.perf_counter() - t0, 1),
            "sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in files.values()}}
    files["folds"].with_suffix(".json").write_text(json.dumps(meta, indent=1, default=float))
    with pd.option_context("display.width", 200):
        print(fo.pivot_table(index=["take", "estimator"], columns="measure", values="value",
                             aggfunc="median").round(3))
        print(re_.pivot_table(index=["take", "series"], columns=["kind", "measure"],
                              values="value").round(3))
    print(json.dumps({"reading": rd, "checks": checks}, indent=1, default=float))


if __name__ == "__main__":
    main()
