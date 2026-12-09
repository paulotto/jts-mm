# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J44 recipes (review round of the Sensors paper, 2026-11-27): rest against motion,
rest-phase scatter, residual lag, effect ratios and the Qualisys noise ratio (VD34), from the
frozen validation store.

* ``motionRestRatio{Incisor,Rotation}*``: the bias-removed RMS difference to Qualisys (sqrt of
  the summed per-axis variances, ddof 1, of ``incisor_s_mm - incisor_q_mm`` resp.
  ``rot_s_deg - rot_q_deg``; each system in its own frames) over the frames of the five
  movement tasks pooled, divided by that of the rest phase (frames evaluated, not gated,
  finite), from the per-frame ``ref_kinematics`` arrays.
* ``restIncisor{Jts,Qualisys}*``: the 3-D SD (sqrt of the summed per-axis variances, ddof 1)
  of each system's incisor over the same rest frames. ``restIncisorLowShare*``: the JTS-MM
  rest incisor low-passed here (zero-phase 2nd-order Butterworth at the split frequency, frames
  in sequence), variance of the low part over (that variance + mean squared remainder).
* ``restSlow{Jts,Fused,Qualisys}*`` (J49): the anterior (x) incisor coordinate over the same rest
  frames, low-passed here at the split frequency (as above), population SD; JTS-MM optical
  (``incisor_s_mm``), fused (``ref_fusion`` array ``rest_incisor_F2_mm``) and Qualisys.
  ``restIncisorFused*``: the 3-D SD of the fused incisor over those frames.
* ``clockLagResidTasks*``: the largest absolute value of the five per-task residual lags of
  the jaw array stored by the stage (``ref_sync:heldout``, body MP); only this aggregation is
  recomputed, the per-task lags are stage values.
* ``effectRatio*`` / ``datasetMedian*``: the dataset medians are read from the
  ``requirements:requirements`` table of the pinned dataset store, the margins from
  ``ref_agreement:features_aligned`` (their own recompute: ``val_agree._margins``); ratio of
  the two for the matching task, and the smallest ratio with the median margin over the tasks.
* ``refNoiseRatio{Head,Mouth}*`` (VD34): per movement task the observed orientation scatter of
  the Qualisys body above 6 Hz (frames of the task with a valid pose and outside the body's
  consistency gate; per run of at least 15 consecutive frames the rotation vector relative to
  the run's mean orientation, zero-phase 4th-order Butterworth low-pass at 6 Hz, RMS of the
  3-D rotation vector of R_lp^T R) over the white-noise prediction. The prediction is NOT the
  stored Monte Carlo: it is the first-order covariance of a least-squares rigid fit with
  isotropic marker noise sigma_m, sigma_rot = sigma_m sqrt(1/s2^2 + 1/s1^2 + 1/(s1^2 + s2^2))
  for a planar template with singular values s1, s2 (``ref_quality:marker_geometry``), times
  sqrt((f_N - 6) / f_N), f_N = 100 Hz; sigma_m is the stage's per-task value
  (``ref_quality:sigma_ref``). Median over the five tasks. The stored value uses 200 Monte
  Carlo draws per body, so the comparison allows 10 % (about two standard errors of an RMS
  from 200 draws dominated by one axis).

* ``peakSpeedBiasOwn{Min,Max}*``: per task the mean over the stored cycle windows
  (``ref_agreement:cycles``) of the difference JTS-MM minus Qualisys of the largest speed
  between successive frames of the unfiltered incisor (each system in its own frames, frame
  times ``t_s``), smallest and largest over the tasks with at least three cycles.

None of ``biomech.viz``, ``biomech.stats``, ``biomech.validation.quality`` / ``.evaluate`` or
``scripts/audit_recompute/vd34_qualisys_noise.py`` is imported (``read_qtm_mat`` and the
reference paths: data loading only).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

KEYS = [*[f"{k}{p}" for k in ("motionRestRatioIncisor", "motionRestRatioRotation",
                              "restIncisorJts", "restIncisorQualisys", "restIncisorLowShare",
                              "restSlowJts", "restSlowFused", "restSlowQualisys",
                              "restIncisorFused",
                              "clockLagResidTasks", "refNoiseRatioHead", "refNoiseRatioMouth")
          for p in ("POne", "PTwo")],
        "effectRatioTaskRotationPOne", "effectRatioTaskCondylePTwo", "effectRatioMedianMin",
        "datasetMedianOpening", "datasetMedianProtrusion", "datasetMedianLaterotrusion",
        "datasetMedianRotation", "datasetMedianCondyle",
        *[f"peakSpeedBiasOwn{m}{p}" for m in ("Min", "Max") for p in ("POne", "PTwo")]]

PARTS = {"POne": "s10", "PTwo": "s14"}
MOVEMENT = ("open_close", "protrusion_retrusion", "left_right", "chewing", "free_motion")
EFFECTS = {"opening_mm": ("amp_mm", "open_close"),
           "protrusion_mm": ("amp_mm", "protrusion_retrusion"),
           "laterotrusion_mm": ("amp_mm", "left_right"),
           "opening_angle_deg": ("rot_excursion_deg", "open_close"),
           "translation_mm": ("tmj_excursion_mm", "open_close")}
MEDIAN_KEYS = {"datasetMedianOpening": "opening_mm", "datasetMedianProtrusion": "protrusion_mm",
               "datasetMedianLaterotrusion": "laterotrusion_mm",
               "datasetMedianRotation": "opening_angle_deg",
               "datasetMedianCondyle": "translation_mm"}
MC_RTOL = 0.10           # refNoiseRatio*: analytic prediction against 200 Monte Carlo draws


def run(ctx: Any, R: Any) -> None:
    _peak_speed(ctx, R)
    _rest_motion(ctx, R)
    _effects(ctx, R)
    _noise_ratio(ctx, R)


def _sd3(x: np.ndarray) -> float:
    return float(np.sqrt(np.sum(np.var(x, axis=0, ddof=1))))


def _rest_motion(ctx: Any, R: Any) -> None:
    from scipy.signal import butter, filtfilt

    for part, pid in PARTS.items():
        keys = [k for k in KEYS if k.endswith(part) and not k.startswith(("refNoise", "effect"))
                and k in R.numbers]
        if not keys:
            continue
        a = ctx.arrays("ref_kinematics", pid)
        ph = np.asarray(a["phase"]).astype(str)
        js, qs = np.asarray(a["incisor_s_mm"], float), np.asarray(a["incisor_q_mm"], float)
        e = js - qs
        r = np.asarray(a["rot_s_deg"], float) - np.asarray(a["rot_q_deg"], float)
        keep = (np.asarray(a["evaluated"], bool) & ~np.asarray(a["gate"], bool)
                & np.isfinite(e).all(axis=1) & np.isfinite(np.asarray(a["err_rot_deg"], float)))
        rest, move = (ph == "rest") & keep, np.isin(ph, MOVEMENT) & keep
        note = f"{pid}: {int(rest.sum())} rest and {int(move.sum())} movement frames"
        for key, x in ((f"motionRestRatioIncisor{part}", e),
                       (f"motionRestRatioRotation{part}", r)):
            if key in R.numbers:
                R.value(key, _sd3(x[move]) / _sd3(x[rest]),
                        note=f"{note}; {_sd3(x[move]):.4f} / {_sd3(x[rest]):.4f}")
        if f"restIncisorJts{part}" in R.numbers:
            R.value(f"restIncisorJts{part}", _sd3(js[rest]), note=note)
        if f"restIncisorQualisys{part}" in R.numbers:
            R.value(f"restIncisorQualisys{part}", _sd3(qs[rest]), note=note)
        if f"restIncisorLowShare{part}" in R.numbers:
            decl = R.numbers.get("restSplitHz") or {}
            fc = float(decl.get("value") or 6.0)
            t = np.asarray(a["t_s"], float)[rest]
            fs = 1.0 / float(np.median(np.diff(t)))
            b, c = butter(2, fc / (fs / 2.0))
            x = js[rest]
            lp = np.column_stack([filtfilt(b, c, x[:, j]) for j in range(3)])
            low = float(np.sum(np.var(lp, axis=0, ddof=1)))
            high = float(np.mean(np.sum((x - lp) ** 2, axis=1)))
            R.value(f"restIncisorLowShare{part}", 100.0 * low / (low + high),
                    note=f"{note}; own {fc:g}-Hz split at {fs:.1f} Hz")
        slow_keys = [f"{k}{part}" for k in ("restSlowJts", "restSlowFused", "restSlowQualisys",
                                             "restIncisorFused")]
        if any(k in R.numbers for k in slow_keys):
            decl = R.numbers.get("restSplitHz") or {}
            fc = float(decl.get("value") or 6.0)
            t = np.asarray(a["t_s"], float)[rest]
            fs = 1.0 / float(np.median(np.diff(t)))
            b, c = butter(2, fc / (fs / 2.0))
            fz = np.asarray(ctx.arrays("ref_fusion", pid)["rest_incisor_F2_mm"], float)[rest]
            if not np.isfinite(fz).all():
                raise ValueError(f"{pid}: fused rest incisor not finite on the rest frames")
            for key, x in ((f"restSlowJts{part}", js[rest]), (f"restSlowFused{part}", fz),
                           (f"restSlowQualisys{part}", qs[rest])):
                if key in R.numbers:
                    R.value(key, float(np.std(filtfilt(b, c, x[:, 0]), ddof=0)),
                            note=f"{note}; anterior, own {fc:g}-Hz low-pass at {fs:.1f} Hz")
            if f"restIncisorFused{part}" in R.numbers:
                R.value(f"restIncisorFused{part}", _sd3(fz), note=note)
        if f"clockLagResidTasks{part}" in R.numbers:
            h = ctx.table("ref_sync", "heldout")
            h = h[(h["pid"] == pid) & (h["body"] == "MP") & h["interval"].isin(MOVEMENT)]
            R.value(f"clockLagResidTasks{part}", float(h["lag_resid_ms"].abs().max()),
                    note=f"{pid}: largest |lag| of {len(h)} stored per-task values "
                         f"({', '.join(f'{v:.2f}' for v in h['lag_resid_ms'])} ms)")


def _dataset_medians(ctx: Any) -> tuple[dict[str, float], str]:
    """Medians over the dataset participants from the requirements table of the dataset store
    the systems numbers cite (``cite: dataset`` of numbers_systems.yaml)."""
    import yaml

    from biomech.config import load_config
    from biomech.io.context import DataContext
    from biomech.sensitivity import store_config

    here = Path(__file__).resolve().parents[3] / "experiments" / "jtsmm_validation"
    cite = yaml.safe_load((here / "numbers_systems.yaml").read_text())["cite"]["dataset"]
    c = DataContext(store_config(load_config((here / cite["study"]).resolve()),
                                 cite.get("variant"), cite["snapshot"]))
    try:
        r = c.table("requirements", "requirements")
    finally:
        close = getattr(c, "close", None)
        if close:
            close()
    return dict(zip(r["key"], r["median"].astype(float))), str(cite["snapshot"])


def _effects(ctx: Any, R: Any) -> None:
    keys = [k for k in KEYS if k.startswith(("effectRatio", "datasetMedian")) and k in R.numbers]
    if not keys:
        return
    med, snap = _dataset_medians(ctx)
    f = ctx.table("ref_agreement", "features_aligned")
    for key, eff in MEDIAN_KEYS.items():
        if key in R.numbers:
            R.value(key, med[eff], note=f"requirements:requirements of the dataset store {snap}")

    def ratio(pid: str, eff: str, how: str) -> float:
        feat, task = EFFECTS[eff]
        g = f[(f["pid"] == pid) & (f["feature"] == feat)]
        if how == "task":
            g = g[g["task"] == task]
            return med[eff] / float(g["equiv_margin"].iloc[0]) if len(g) else float("nan")
        return med[eff] / float(np.median(g["equiv_margin"].to_numpy(float)))

    for key, pid, eff in (("effectRatioTaskRotationPOne", "s10", "opening_angle_deg"),
                          ("effectRatioTaskCondylePTwo", "s14", "translation_mm")):
        if key in R.numbers:
            R.value(key, ratio(pid, eff, "task"),
                    note=f"{pid}: dataset median {med[eff]:.3f} ({snap}) over the stored "
                         f"margin of {EFFECTS[eff][1]}")
    if "effectRatioMedianMin" in R.numbers:
        allr = {(pid, eff): ratio(pid, eff, "median") for pid in PARTS.values() for eff in EFFECTS}
        k = min(allr, key=allr.get)
        R.value("effectRatioMedianMin", allr[k],
                note=f"smallest of {len(allr)} ratios: {k[0]} {k[1]}")
        if (R.numbers.get("effectRatioMedianMin") or {}).get("n") is not None:
            R.n("effectRatioMedianMin", len(PARTS), note="participants")


def _noise_ratio(ctx: Any, R: Any) -> None:
    keys = [k for k in KEYS if k.startswith("refNoiseRatio") and k in R.numbers]
    if not keys:
        return
    from scipy.signal import butter, sosfiltfilt
    from scipy.spatial.transform import Rotation as Rot

    from biomech.io.reference import read_qtm_mat          # data loading only
    from biomech.validation.stages import (load_reference, participant_reference,
                                           reference_path)

    doc = load_reference(reference_path(ctx.config, "reference.yaml"))
    sref = ctx.table("ref_quality", "sigma_ref")
    geo = ctx.table("ref_quality", "marker_geometry")
    held = ctx.table("ref_sync", "heldout")
    sos = butter(4, 6.0 / 100.0, output="sos")
    white = float(np.sqrt((100.0 - 6.0) / 100.0))
    bodies = {"Head": ("HP", "sigma_head_mm"), "Mouth": ("MP", "sigma_jaw_mm")}
    for part, pid in PARTS.items():
        want = {n: f"refNoiseRatio{n}{part}" for n in bodies
                if f"refNoiseRatio{n}{part}" in R.numbers}
        if not want:
            continue
        qtm = read_qtm_mat(participant_reference(doc, pid, Path(ctx.session_path(pid)))["qtm_mat"])
        qa = ctx.arrays("ref_quality", pid)
        tq = np.asarray(qa["t_qm_s"], float)
        for name, key in want.items():
            body, col = bodies[name]
            T = np.asarray(qtm.pose(body), float)
            valid = np.isfinite(T).all(axis=(1, 2)) & ~np.asarray(qa[f"{body}_gate"], bool)
            g = geo[(geo["pid"] == pid) & (geo["body"] == body)].iloc[0]
            s1, s2 = float(g["sv1_mm"]), float(g["sv2_mm"])
            k = float(np.sqrt(1.0 / s2 ** 2 + 1.0 / s1 ** 2 + 1.0 / (s1 ** 2 + s2 ** 2)))
            rho = []
            for task in MOVEMENT:
                h = held[(held["pid"] == pid) & (held["interval"] == task)].iloc[0]
                idx = np.flatnonzero((tq >= h["t0_s"]) & (tq <= h["t1_s"]) & valid)
                sq = []
                for run_ in np.split(idx, np.flatnonzero(np.diff(idx) != 1) + 1):
                    if len(run_) < 15:
                        continue
                    rr = Rot.from_matrix(T[run_, :3, :3])
                    v = (rr.mean().inv() * rr).as_rotvec()
                    vl = sosfiltfilt(sos, v, axis=0)
                    d = (Rot.from_rotvec(vl).inv() * Rot.from_rotvec(v)).as_rotvec()
                    sq.append(np.sum(d ** 2, axis=1))
                obs = float(np.sqrt(np.mean(np.concatenate(sq))))
                sm = float(sref[(sref["pid"] == pid) & (sref["segment"] == task)][col].iloc[0])
                rho.append(obs / (sm * k * white))
            R.value(key, float(np.median(rho)), rtol=MC_RTOL,
                    note=f"{pid} {body}: per task {', '.join(f'{v:.3f}' for v in rho)}; "
                         f"prediction from the first-order covariance of the rigid fit "
                         f"(template singular values {s1:.1f}, {s2:.1f} mm), the stored "
                         f"value from 200 Monte Carlo draws (tolerance {MC_RTOL:.0%})")


def _peak_speed(ctx: Any, R: Any) -> None:
    cyc_all = ctx.table("ref_agreement", "cycles")
    for part, pid in PARTS.items():
        keys = {m: f"peakSpeedBiasOwn{m}{part}" for m in ("Min", "Max")
                if f"peakSpeedBiasOwn{m}{part}" in R.numbers}
        if not keys:
            continue
        a = ctx.arrays("ref_kinematics", pid)
        t = np.asarray(a["t_s"], float)
        inc = {"s": np.asarray(a["incisor_s_mm"], float), "q": np.asarray(a["incisor_q_mm"], float)}
        cyc = cyc_all[cyc_all["pid"] == pid]
        bias = {}
        for task, g in cyc.groupby("task", sort=False):
            d = []
            for r in g.itertuples():
                i0, i1 = int(r.start), int(r.end)
                pk = {}
                for s, x in inc.items():
                    v = np.linalg.norm(np.diff(x[i0:i1 + 1], axis=0), axis=1) / np.diff(t[i0:i1 + 1])
                    pk[s] = float(np.nanmax(v))
                d.append(pk["s"] - pk["q"])
            d = np.asarray(d, float)
            d = d[np.isfinite(d)]
            if d.size >= 3:
                bias[task] = float(d.mean())
        note = f"{pid}: " + ", ".join(f"{k} {v:.1f}" for k, v in bias.items()) + " mm/s"
        for m, key in keys.items():
            R.value(key, min(bias.values()) if m == "Min" else max(bias.values()), note=note)
            if (R.numbers.get(key) or {}).get("n") is not None:
                R.n(key, 1, note="one participant")
