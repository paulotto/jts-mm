#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""VD47 (J47, definitions fixed on 2026-12-08 before this ran; post hoc): sources of the
JTS-MM rest wander. Pinned validation snapshot, no stage change, no re-run; per take (T1 = s10,
T2 = s14), never pooled.

Frames: the rest phase, evaluated, Qualisys gate passed, finite (as ``derived:rest_motion`` and
Fig. 5c, d). Chain as the stage: M = F_max⁻¹ T_HP⁻¹ T_MP F_mand with the JTS-MM poses of the
stage (``_systems``) and the JTS-MM frames of ``ref_tip:landmarks``; the incisor must equal the
stored ``incisor_s_mm`` (max |Δ| < 1e-6 mm). "Slow" = the zero-phase 6 Hz low-pass of the
figure (``derived_systems._range_lowpass``). Measures: SD of the anterior coordinate (x of the
maxillary frame), 3-D RMS about the mean.

(a) ``split``: full; jaw only (head array at its rest mean pose); head only (jaw array at its
    rest mean pose); head rotation only (head translation at its mean); head translation only
    (head rotation at its mean). Mean pose: chordal L2 mean rotation, mean translation. Head
    share = var(head only) / (var(head only) + var(jaw only)) of the anterior coordinate,
    remainder = var(full) - var(head only) - var(jaw only); rules of the plan (2/3, 1/3).
(c) ``axis``: the slow rotation vector of the head array against its rest mean, in its frame,
    on the tag baseline axis (tag 1 -> tag 8 centres) and two perpendicular axes (e3 = body z
    made orthogonal to it, e2 = e3 x e1); share about the baseline (rule: >= 2/3) and the slow
    anterior incisor from the baseline component alone.
(b) ``tags``: per frame and array the set of (camera, tag id) pairs of the array's tags
    (``optical/corners``); distinct sets, modal share, changes, eta² of the slow anterior
    incisor by set (sets < 10 frames pooled as "other") with the circular-shift null (200
    offsets evenly spaced between 1 s and the phase length minus 1 s, no seed); the same for the
    number of cameras. Rule: "explains" if eta² >= 0.25 and shift share <= 0.05.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/vd47_rest_wander.py [--snapshot v20] [--out DIR]

Output: ``<store>/audit/vd47_rest_wander_<snapshot>.parquet`` (summary rows),
``vd47_rest_wander_frames_<snapshot>.parquet`` (per-frame series for the figure) and a ``.json``
with the settings, reproduction and rule outcomes.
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
SLOW_HZ = 6.0                 # cut-off of the dataset chain (figure, derived rest_motion)
REPRO_TOL_MM = 1e-6
MIN_SET_FRAMES = 10
N_SHIFTS = 200
MIN_SHIFT_S = 1.0
DOMINATES, SMALL_SHARE = 2.0 / 3.0, 1.0 / 3.0
ETA_RULE, SHIFT_RULE = 0.25, 0.05
TAGS = {"HP": (1, 8), "MP": (13, 17)}   # etc/optical.yaml (bodies HP, MP); checked against n_tags


def _config(snapshot: str):
    from biomech import sensitivity as S
    from biomech.config import load_config

    return S.store_config(load_config(str(STUDY)), None, snapshot)


def baseline_axis() -> np.ndarray:
    """Unit direction from the centre of tag 1 to that of tag 8 of the head array (marker model,
    body frame), as ``jts_x`` of VD31."""
    from biomech.qc.stereo_cal import marker_model

    model, _ = marker_model()
    c = [model[t].mean(axis=0) for t in TAGS["HP"]]
    v = c[1] - c[0]
    return v / np.linalg.norm(v)


def chordal_mean(R: np.ndarray) -> np.ndarray:
    U, _, Vt = np.linalg.svd(R.sum(axis=0))
    return U @ np.diag([1.0, 1.0, np.sign(np.linalg.det(U @ Vt))]) @ Vt


def held(T: np.ndarray, k: np.ndarray, rot: bool, trans: bool) -> np.ndarray:
    """T with its rotation and/or translation replaced by the mean over frames ``k``."""
    out = T.copy()
    if rot:
        out[:, :3, :3] = chordal_mean(T[k, :3, :3])
    if trans:
        out[:, :3, 3] = T[k, :3, 3].mean(axis=0)
    return out


def measures(p: np.ndarray, k: np.ndarray) -> dict[str, float]:
    x = p[k]
    c = x - x.mean(axis=0)
    return {"sd_anterior_mm": float(c[:, 0].std(ddof=0)),
            "var_anterior_mm2": float(c[:, 0].var(ddof=0)),
            "rms3d_mm": float(np.sqrt((c ** 2).sum(axis=1).mean()))}


def eta2(y: np.ndarray, lab: np.ndarray) -> float:
    tot = ((y - y.mean()) ** 2).sum()
    if tot <= 0:
        return float("nan")
    s = pd.Series(y).groupby(pd.Series(lab).values)
    return float((s.count() * (s.mean() - y.mean()) ** 2).sum() / tot)


def pooled(lab: np.ndarray, keep: np.ndarray) -> np.ndarray:
    vc = pd.Series(lab[keep]).value_counts()
    small = set(vc[vc < MIN_SET_FRAMES].index)
    return np.array(["other" if v in small else v for v in lab], dtype=object)


def shift_null(y_all: np.ndarray, lab_all: np.ndarray, keep: np.ndarray, fs: float
               ) -> tuple[float, float, float]:
    """eta² over ``keep`` frames (y_all, lab_all over the whole rest phase) and the circular
    shift null of the labels."""
    obs = eta2(y_all[keep], lab_all[keep])
    n = len(lab_all)
    lo, hi = int(round(MIN_SHIFT_S * fs)), n - int(round(MIN_SHIFT_S * fs))
    offs = np.unique(np.linspace(lo, hi, N_SHIFTS).round().astype(int))
    null = np.array([eta2(y_all[keep], np.roll(lab_all, o)[keep]) for o in offs])
    return obs, float(np.nanmedian(null)), float(np.mean(null >= obs - 1e-12))


def take(cfg: Any, dc: Any, pid: str) -> tuple[list[dict], pd.DataFrame, dict]:
    import h5py

    from biomech.pipeline import ParticipantContext, UnitCache
    from biomech.validation import anatomy as AN
    from biomech.validation.evaluate import holds_from_table
    from biomech.validation.stages import _systems
    from biomech.viz.derived_systems import _range_lowpass

    part = dc.cohort.get(pid)
    ctx = ParticipantContext(config=cfg, cohort=dc.cohort, params=cfg.params("ref_kinematics"),
                             store=dc.store, participant=part, cache=UnitCache(dc.cohort, part))
    arr = ctx.upstream_arrays("ref_kinematics")
    sy, *_ = _systems(ctx)
    fr = AN.anatomical_frames(holds_from_table(ctx.upstream("ref_tip", "landmarks"), "jtsmm", "-"))
    S_hp, S_mp = sy.S["HP"].astype(float), sy.S["MP"].astype(float)

    ph = np.asarray(arr["phase"]).astype(str)
    js, qs = np.asarray(arr["incisor_s_mm"], float), np.asarray(arr["incisor_q_mm"], float)
    ok = (np.asarray(arr["evaluated"], bool) & ~np.asarray(arr["gate"], bool)
          & np.isfinite(js - qs).all(axis=1) & np.isfinite(np.asarray(arr["err_rot_deg"], float)))
    r = ph == "rest"
    k = r & ok
    if len(sy.tS) != len(js):
        raise SystemExit(f"{pid}: {len(sy.tS)} frames in the session, {len(js)} stored")

    def incisor(Th: np.ndarray, Tj: np.ndarray) -> np.ndarray:
        return AN.jaw_in_head(Th, Tj, fr)[:, :3, 3]

    full = incisor(S_hp, S_mp)
    repro = float(np.abs(full[k] - js[k]).max())
    if not repro < REPRO_TOL_MM:
        raise SystemExit(f"{pid}: incisor not reproduced (max |d| {repro:.3g} mm)")
    series = {"full": full,
              "jaw_only": incisor(held(S_hp, k, True, True), S_mp),
              "head_only": incisor(S_hp, held(S_mp, k, True, True)),
              "head_rotation_only": incisor(held(S_hp, k, False, True), held(S_mp, k, True, True)),
              "head_translation_only": incisor(held(S_hp, k, True, False),
                                               held(S_mp, k, True, True))}
    t = np.asarray(arr["t_s"], float)
    fs = 1.0 / float(np.median(np.diff(t[r])))
    idx = np.flatnonzero(r)
    kr = k[r]
    rows: list[dict] = []
    frames = pd.DataFrame({"pid": pid, "take": PIDS[pid], "t_s": t[r] - t[r][0], "keep": kr})
    slow: dict[str, np.ndarray] = {}
    for name, p in series.items():
        x = np.where(kr[:, None], p[idx] - p[k].mean(axis=0), np.nan)
        lp = _range_lowpass(x, fs, SLOW_HZ)
        slow[name] = lp[:, 0]
        frames[f"{name}_x_mm"] = x[:, 0]
        frames[f"{name}_slow_x_mm"] = lp[:, 0]
        for kind, v in (("raw", x), ("slow", lp)):
            for m, val in measures(v, kr).items():
                rows.append({"pid": pid, "take": PIDS[pid], "part": "split", "series": name,
                             "kind": kind, "measure": m, "value": val})
    share = {}
    for kind in ("raw", "slow"):
        g = {s: next(x["value"] for x in rows if x["series"] == s and x["kind"] == kind
                     and x["measure"] == "var_anterior_mm2")
             for s in series}
        hs = g["head_only"] / (g["head_only"] + g["jaw_only"])
        rot = g["head_rotation_only"] / (g["head_rotation_only"] + g["head_translation_only"])
        share[kind] = {"head_share": hs, "head_rotation_share": rot}
        for m, val in (("head_share", hs),
                       ("remainder_mm2", g["full"] - g["head_only"] - g["jaw_only"]),
                       ("head_rotation_share", rot)):
            rows.append({"pid": pid, "take": PIDS[pid], "part": "split", "series": "summary",
                         "kind": kind, "measure": m, "value": float(val)})

    # -- (c) axis of the head rotation ------------------------------------------------------
    from scipy.spatial.transform import Rotation

    Rm = chordal_mean(S_hp[k, :3, :3])
    dlt = np.full((len(idx), 3), np.nan)
    dlt[kr] = np.degrees(Rotation.from_matrix(np.einsum("ji,njk->nik", Rm,
                                                        S_hp[idx][kr, :3, :3])).as_rotvec())
    e1 = baseline_axis()
    z = np.array([0.0, 0.0, 1.0])
    e3 = z - (z @ e1) * e1
    e3 /= np.linalg.norm(e3)
    e2 = np.cross(e3, e1)
    comp = _range_lowpass(dlt @ np.c_[e1, e2, e3], fs, SLOW_HZ)
    var = np.nanvar(comp[kr], axis=0)
    for m, val in (("sd_baseline_deg", np.sqrt(var[0])), ("sd_perp2_deg", np.sqrt(var[1])),
                   ("sd_perp3_deg", np.sqrt(var[2])), ("baseline_share", var[0] / var.sum())):
        rows.append({"pid": pid, "take": PIDS[pid], "part": "axis", "series": "head_rotation",
                     "kind": "slow", "measure": m, "value": float(val)})
    # incisor from the head rotation about the baseline axis only (translation at its mean)
    Tb = held(S_hp, k, True, True)
    ang = np.radians(np.where(np.isfinite(dlt), dlt, 0.0) @ e1)
    Tb[idx, :3, :3] = np.einsum("ij,njk->nik", Rm,
                                Rotation.from_rotvec(ang[:, None] * e1).as_matrix())
    pb = incisor(Tb, held(S_mp, k, True, True))
    xb = np.where(kr[:, None], pb[idx] - pb[k].mean(axis=0), np.nan)
    lb = _range_lowpass(xb, fs, SLOW_HZ)
    frames["head_baseline_rotation_only_slow_x_mm"] = lb[:, 0]
    frames["head_rot_baseline_deg"] = dlt @ e1
    frames["head_rot_baseline_slow_deg"] = comp[:, 0]
    for m, val in measures(lb, kr).items():
        rows.append({"pid": pid, "take": PIDS[pid], "part": "axis",
                     "series": "head_baseline_rotation_only", "kind": "slow", "measure": m,
                     "value": val})

    # -- (b) detected tags ------------------------------------------------------------------
    sp = Path(dc.cohort.session_path(part.motion))
    with h5py.File(sp / "session.h5" if sp.is_dir() else sp, "r") as h:
        c_row = h["optical/corners/optical_row"][:].astype(np.int64)
        c_cam = h["optical/corners/cam"][:].astype(np.int64)
        c_tag = h["optical/corners/tag_id"][:].astype(np.int64)
        nq = {b: h[f"optical/quality/{j}/n_tags"][:].astype(int)
              for b, j in (("HP", "cra"), ("MP", "mta"))}
        ncam = {b: h[f"optical/quality/{j}/n_cameras"][:].astype(int)
                for b, j in (("HP", "cra"), ("MP", "mta"))}
    checks: dict[str, Any] = {"incisor_max_abs_diff_mm": repro, "n_rest_frames": int(r.sum()),
                              "n_kept": int(k.sum()), "fs_hz": fs}
    y = slow["full"]
    for b, tags in TAGS.items():
        sel = np.isin(c_tag, tags) & np.isin(c_row, idx)
        sets: dict[int, set] = {}
        for rw, cm, tg in zip(c_row[sel], c_cam[sel], c_tag[sel]):
            sets.setdefault(int(rw), set()).add((int(cm), int(tg)))
        lab = np.array(["+".join(f"c{c}t{t_}" for c, t_ in sorted(sets.get(int(i), ())))
                        or "none" for i in idx], dtype=object)
        n_distinct_tags = np.array([len({t_ for _, t_ in sets.get(int(i), ())}) for i in idx])
        checks[f"{b}_n_tags_match"] = float(np.mean(n_distinct_tags[kr] == nq[b][idx][kr]))
        changes = int(np.sum(lab[1:] != lab[:-1]))
        vc = pd.Series(lab[kr]).value_counts()
        frames[f"{b}_tagset"] = lab
        frames[f"{b}_n_cameras"] = ncam[b][idx]
        for grp, labels in (("tagset", pooled(lab, kr)),
                            ("n_cameras", ncam[b][idx].astype(str).astype(object))):
            obs, nmed, sh = shift_null(y, labels, kr, fs)
            for m, val in (("eta2", obs), ("eta2_null_median", nmed), ("shift_share", sh)):
                rows.append({"pid": pid, "take": PIDS[pid], "part": "tags", "series": f"{b}_{grp}",
                             "kind": "slow", "measure": m, "value": val})
        for m, val in (("n_sets", float(len(vc))), ("modal_share", float(vc.iloc[0] / kr.sum())),
                       ("changes", float(changes))):
            rows.append({"pid": pid, "take": PIDS[pid], "part": "tags", "series": f"{b}_tagset",
                         "kind": "count", "measure": m, "value": val})
    return rows, frames, {"checks": checks, "shares": share}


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
    rows, frames, info = [], [], {}
    try:
        for pid in PIDS:
            r, f, i = take(cfg, dc, pid)
            rows += r
            frames.append(f)
            info[pid] = i
    finally:
        dc.close()
    out = pd.DataFrame(rows)
    fr = pd.concat(frames, ignore_index=True)
    out_dir = a.out or cfg.out_dir / "audit"
    out_dir.mkdir(parents=True, exist_ok=True)
    f = out_dir / f"vd47_rest_wander_{a.snapshot}.parquet"
    ff = out_dir / f"vd47_rest_wander_frames_{a.snapshot}.parquet"
    out.to_parquet(f, index=False)
    fr.to_parquet(ff, index=False)

    def val(pid, part, series, kind, measure):
        s = out[(out.pid == pid) & (out.part == part) & (out.series == series)
                & (out.kind == kind) & (out.measure == measure)]["value"]
        return float(s.iloc[0])

    rules = {}
    for pid in PIDS:
        hs = val(pid, "split", "summary", "slow", "head_share")
        rs = val(pid, "split", "summary", "slow", "head_rotation_share")
        rules[pid] = {"array": ("head dominates" if hs >= DOMINATES else
                                "jaw dominates" if hs <= SMALL_SHARE else "both contribute"),
                      "head_rotation_dominates": bool(rs >= DOMINATES),
                      **{f"{b}_{g}_explains": bool(val(pid, "tags", f"{b}_{g}", "slow", "eta2")
                                                    >= ETA_RULE and
                                                    val(pid, "tags", f"{b}_{g}", "slow",
                                                        "shift_share") <= SHIFT_RULE)
                         for b in TAGS for g in ("tagset", "n_cameras")}}
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=_pins.ROOT).stdout.strip()
    meta = {"plan": "experiments/jtsmm_validation/change_log.md VD47 (J47)", "snapshot": a.snapshot, "git_sha": sha,
            "pids": PIDS, "settings": {"slow_hz": SLOW_HZ, "min_set_frames": MIN_SET_FRAMES,
                                       "n_shifts": N_SHIFTS, "min_shift_s": MIN_SHIFT_S,
                                       "dominates": DOMINATES, "small_share": SMALL_SHARE,
                                       "eta_rule": ETA_RULE, "shift_rule": SHIFT_RULE,
                                       "tags": {b: list(t) for b, t in TAGS.items()}},
            "reproduction": {p: i["checks"] for p, i in info.items()}, "rules": rules,
            "runtime_s": round(time.perf_counter() - t0, 1),
            "sha256": {f.name: hashlib.sha256(f.read_bytes()).hexdigest(),
                       ff.name: hashlib.sha256(ff.read_bytes()).hexdigest()}}
    f.with_suffix(".json").write_text(json.dumps(meta, indent=1, default=float))
    pv = out.pivot_table(index=["take", "part", "series", "kind"], columns="measure",
                         values="value")
    with pd.option_context("display.width", 200, "display.max_rows", 200):
        print(pv.round(3))
    print(json.dumps(rules, indent=1))
    print(json.dumps({p: i["checks"] for p, i in info.items()}, indent=1, default=float))


if __name__ == "__main__":
    main()
