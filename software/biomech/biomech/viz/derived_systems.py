# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Derived tables for the systems paper's in-text numbers (``source: derived:<name>``, see
:mod:`biomech.viz.derived`; 2026-11-05, the Sensors draft's TODOs).

Each table summarises what the pinned validation store (or, for ``recorder``, the two
comparison takes' own ``session.h5`` metadata, which the recorder writes once and the store
fingerprints) already holds; nothing here changes a result:

* ``imu_lag`` -- per participant and held-out task: the lag of the JTS-MM IMU orientation
  against the JTS-MM optical orientation fitted by the fusion calibration (``ref_fusion``,
  pooled over both bodies), the lag of the IMU accelerometer against Qualisys
  (``ref_imu_accel``, sensor variant, median over the bodies; 5-ms grid) and the heading drift
  of the magnetometer-free fusion per body. A wrong-by-one frame association would shift the
  optical lag by a whole frame period (25 ms at 40 Hz); the IMU has no association step.
* ``lp_agreement`` -- per participant and axis (incisor x, y, z; rotation about x, y, z from
  rest), frames aligned, movement-task frames: least-products regression of JTS-MM on
  Qualisys (slope = sign(r) sd(JTS-MM) / sd(Qualisys), intercept), r, RMSE and NRMSE (RMSE /
  range of Qualisys, %), the form of Mostashiri et al. (2018). Descriptive (frames are
  autocorrelated: no CIs).
* ``recorder`` -- per participant: trigger rate and pulse width (``/meta`` MCU config), the
  tracking stream size, the calibrated camera baseline and field of view (the live tracker's
  camera model in ``/optical/corners/calibration``), the working distance (median distance of
  the mandibular array from each camera over the take), the sEMG poll and DRDY statistics of
  the MCU (``/sync`` report; ``poll_max_us`` is a high-water mark since boot, the firmware
  keeps no distribution), and the achieved IMU quaternion / accelerometer rates.
* ``phase_durations`` -- per participant and phase: the duration of the operator-marked phase.
* ``imu_mounting`` -- per participant: the hand-eye mounting session the take uses (VD14 rule in
  ``reference.yaml``: a participant's own ``imu_mounting``, else the study-level one) and, per
  IMU (mta / cra), the duration of its tumble phase (``imu_mount_mta`` / ``imu_mount_cra``),
  the fit RMS and the selected / paired sample counts of ``/calibration/imu_<body>``.
* ``chewing_opening`` -- for the DATA-SET store (cited by the systems paper): per participant
  the median incisal opening of the usable chewing cycles (``kinematics:cycles``).
* ``range_shortening`` -- J42 post hoc diagnostic (defined in a6e8cd9a before
  computing; ``scripts/audit_recompute/j42_range_shortening.py``): per participant, task and
  filter version (``raw``; ``lp6`` / ``lp3``: the same zero-phase 2nd-order Butterworth on all
  three series, gaps bridged linearly for the filter only), over the stored cycle windows of
  ``ref_agreement:cycles_aligned`` and the aligned per-frame arrays (``ref_kinematics`` optics
  and Qualisys, ``ref_fusion`` ``fused_F2__*_aligned``): the mean amplitude bias against
  Qualisys of the optics and of the fused poses (amplitude = largest task-signal value of the
  cycle minus its start value, as ref_agreement), and the gains of the displacement from the
  cycle start along the task axis (least squares through the origin): fused on optical and
  optical on Qualisys, with the shrink ``100 (1 - gain)``; since 2026-11-26 also the
  accelerometer-fused position (F2P, ``ref_fusion`` ``incisor_aligned_F2P_mm``; J42
  extension, defined before computing): ``amp_bias_f2p_mm``, ``gain_f2p_vs_optical``,
  ``shrink_f2p_pct``. Descriptive.
* ``rest_motion`` -- J44 (review round of 2026-11-27, post hoc, descriptive): per
  participant the bias-removed RMS difference to Qualisys at rest and over the pooled movement
  tasks with their ratio (``ref_kinematics:segments``, gated rows; incisor and rotation: the
  four ratios the dataset study cites as its motion-to-rest factor), the largest absolute
  residual lag of the jaw array over the movement tasks (``ref_sync:heldout``, body MP), and,
  over the frames of the rest phase that the budget uses (phase ``rest``, evaluated, not
  gated, finite), the 3-D SD of the incisor of each system in its own frames and the split of
  the JTS-MM scatter at ``REST_SPLIT_HZ`` (zero-phase 2nd-order Butterworth on the frames in
  sequence: SD of the low part, RMS of the remainder, variance share of the low part).
  Since J49 (2026-12-08) also the fused incisor at rest (``ref_fusion`` array
  ``rest_incisor_F2_mm``: Kalman smoother, hand-eye mounting, calibrated on the sync windows and
  all movement tasks): its 3-D SD on the same frames (``fused_rest_sd3_mm``), and for JTS-MM
  optical, fused and Qualisys the SD of the anterior incisor coordinate after the same
  low-pass (``*_rest_slow_ant_mm``, the curves of Sensors Fig. 5c, d).
* ``rest_sources`` -- J47 (VD47): sources of the slow wander at rest (head pose, head
  rotation, rotation of the head array about its tag line), from the VD47 audit file.
* ``gated_in_tasks`` -- J46 (VD44): per take and array the smallest and largest share
  (percent, over the folds) of camera frames whose orientation the fusion's gate rejected,
  inside the held-out task and over the whole take, from the VD44 audit file.
* ``head_tilt`` -- J46 (VD45, post hoc): per take the RMS and the largest difference of
  the head-tilt change of the head IMU against the JTS-MM head array and against the Qualisys
  head body, first phase and (sensitivity) rest phase as the reference, from the VD45 audit file.
* ``bench_distance`` -- J44 (planned 2026-11-30): per bench distance condition the
  distance of the JTS-MM two-camera ladder slots from camera 0 (norm of the stored slot mean,
  ``ref_trueness:slots``), median, smallest and largest over the slots of both orientations.
* ``assoc_cadence`` -- J44: per camera the largest share of frames assigned to a wrong
  trigger over the replayed takes without the cadence step (``ref_assoc_cohort:baseline``).
* ``effect_ratio`` -- J44: per participant and range of motion of the dataset study
  (median over its participants, ``requirements:requirements`` of the pinned dataset store)
  the equivalence margin of the matching cycle feature (``ref_agreement:features_aligned``)
  as the median over the tasks with cycles and for the matching task alone, with both ratios
  and the cycles of the matching task.
* ``clock_rescore`` -- review round of 2026-12-04: per participant the largest absolute
  change of the headline outcomes of ``ref_kinematics:robustness`` (incisor RMS own,
  bias-removed and aligned in mm; rotation RMS own and aligned in degrees) when the take is
  re-scored with either sliding-window time model (VD19 variants ``sliding_omega`` and
  ``sliding_pose``) instead of the primary clock ``ct``. Replaces the value of the v8 record
  (0.006 mm / 0.006 deg) that the text had quoted.
* ``dataset_emg_snr`` -- supplement S8 (10 Dec 2026): per muscle the sEMG signal-to-noise
  ratio of the dataset study (``qc:emg`` of the pinned dataset store, median pooled over the
  left and right channels of all participants, as the dataset paper's emgSnr* macros).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from biomech.viz.derived import _table

AXES = (("incisor_x", "incisor_s_aligned_mm", "incisor_q_mm", 0),
        ("incisor_y", "incisor_s_aligned_mm", "incisor_q_mm", 1),
        ("incisor_z", "incisor_s_aligned_mm", "incisor_q_mm", 2),
        ("rot_x", "rot_s_aligned_deg", "rot_q_aligned_deg", 0),
        ("rot_y", "rot_s_aligned_deg", "rot_q_aligned_deg", 1),
        ("rot_z", "rot_s_aligned_deg", "rot_q_aligned_deg", 2))


@_table("imu_lag")
def imu_lag(ctx: Any) -> pd.DataFrame:
    cal = ctx.table("ref_fusion", "calibration")
    acc = ctx.table("ref_imu_accel", "calibration")
    if cal.empty:
        return pd.DataFrame()
    cal = cal[cal["variant"].isna()] if "variant" in cal else cal
    rows = []
    for (pid, fold), g in cal.groupby(["pid", "fold"], sort=False):
        a = acc[(acc["pid"] == pid) & (acc["fold"] == fold) & acc["primary"].astype(bool)
                & (acc["variant"] == "sensor")] if not acc.empty else acc
        drift = {str(b): float(v) for b, v in zip(g["body"], g["drift_heading_deg_min"])}
        rows.append({"pid": pid, "fold": fold,
                     "lag_opt_ms": float(g["lag_ms"].median()),       # pooled: same per body
                     "lag_opt_se_ms": float(g["lag_se_ms"].median()),
                     "lag_ref_ms": float(a["lag_ms"].median()) if len(a) else np.nan,
                     "drift_hp_deg_min": drift.get("HP", np.nan),
                     "drift_mp_deg_min": drift.get("MP", np.nan)})
    return pd.DataFrame(rows)


def _lp(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    r = float(np.corrcoef(x, y)[0, 1])
    sx, sy = float(np.std(x, ddof=1)), float(np.std(y, ddof=1))
    slope = float(np.sign(r) * sy / sx) if sx > 0 else np.nan
    rmse = float(np.sqrt(np.mean((y - x) ** 2)))
    rng = float(np.max(x) - np.min(x))
    return {"lp_slope": slope, "lp_intercept": float(np.mean(y) - slope * np.mean(x)),
            "lp_r": r, "lp_rmse": rmse, "range_ref": rng,
            "nrmse_pct": 100.0 * rmse / rng if rng > 0 else np.nan}


@_table("lp_agreement")
def lp_agreement(ctx: Any) -> pd.DataFrame:
    from biomech.validation.selection import MOVEMENT_TASKS

    rows = []
    for pid in ctx.pids():
        a = ctx.arrays("ref_kinematics", pid)
        if "phase" not in a:
            continue
        k = np.isin(np.asarray(a["phase"]).astype(str), MOVEMENT_TASKS)
        if "evaluated" in a:
            k &= np.asarray(a["evaluated"], bool)
        for axis, s_key, q_key, j in AXES:
            if s_key not in a or q_key not in a:
                continue
            y, x = np.asarray(a[s_key], float)[:, j], np.asarray(a[q_key], float)[:, j]
            ok = k & np.isfinite(x) & np.isfinite(y)
            if ok.sum() < 10:
                continue
            rows.append({"pid": pid, "axis": axis, "n": int(ok.sum()), **_lp(x[ok], y[ok])})
    return pd.DataFrame(rows)


def _rate(t_us: np.ndarray) -> float:
    t = np.asarray(t_us, float)
    t = t[np.isfinite(t)]
    return float(1e6 / np.median(np.diff(t))) if t.size > 2 else np.nan


@_table("recorder")
def recorder(ctx: Any) -> pd.DataFrame:
    import json

    import h5py

    rows = []
    for pid in ctx.pids():
        d = ctx.session_path(pid)
        f = (d / "session.h5") if d is not None else None
        if f is None or not f.is_file():
            continue
        with h5py.File(f, "r") as h:
            m = h["meta"].attrs

            def attr(k: str) -> Any:
                v = m.get(k)
                return v.decode() if isinstance(v, bytes) else v

            trig = (json.loads(attr("mcu_config_json") or "{}").get("trigger") or {})
            row: dict[str, Any] = {"pid": pid, "trigger_rate_hz": float(trig.get("rate_hz",
                                                                                np.nan)),
                                   "trigger_pulse_us": float((trig.get("pulse") or {})
                                                             .get("width_us", np.nan))}
            size = str(attr("optical_rgb_size") or "x").split("x")
            row["stream_w_px"], row["stream_h_px"] = (float(size[0]), float(size[1])) \
                if len(size) == 2 and size[0] else (np.nan, np.nan)
            if "optical/corners/calibration" in h:
                cal = h["optical/corners/calibration"]
                K0, T1 = cal["cam0"]["K"][:], cal["cam1"]["T_world_cam"][:]
                w, hh = (float(v) for v in cal["cam0"].attrs["image_size"])
                row["baseline_mm"] = float(np.linalg.norm(T1[:3, 3]))
                row["hfov_deg"] = float(np.degrees(2 * np.arctan(0.5 * w / K0[0, 0])))
                row["vfov_deg"] = float(np.degrees(2 * np.arctan(0.5 * hh / K0[1, 1])))
                P = h["optical/pose_mta"][:]
                ok = np.isfinite(P[:, :3, 3]).all(axis=1)
                p = P[ok, :3, 3].astype(float)
                if len(p):
                    row["dist_cam0_mm"] = float(np.median(np.linalg.norm(p, axis=1)))
                    row["dist_cam1_mm"] = float(np.median(np.linalg.norm(p - T1[:3, 3],
                                                                         axis=1)))
            if "sync" in h and "report_json" in h["sync"].attrs:
                s = h["sync"].attrs["report_json"]
                rep = json.loads(s.decode() if isinstance(s, bytes) else s)
                e, b = rep.get("mcu_stats_end") or {}, rep.get("mcu_stats_start") or {}
                row["poll_max_us"] = float(e.get("poll_max_us", np.nan))
                row["drdy_gap_max_us"] = float(e.get("max_drdy_gap_us", np.nan))
                row["missed_drdy_take"] = float(e.get("missed_drdy", np.nan)
                                                - b.get("missed_drdy", 0))
                row["drdy_take"] = float(e.get("drdy_count", np.nan) - b.get("drdy_count", 0))
            for body in ("mta", "cra"):
                g = h.get(f"imu_{body}")
                if g is not None:
                    row[f"quat_rate_{body}_hz"] = _rate(g["t_master_us_quat"][:])
                    row[f"accel_rate_{body}_hz"] = _rate(g["t_master_us_accel"][:])
        rows.append(row)
    return pd.DataFrame(rows)


@_table("phase_durations")
def phase_durations(ctx: Any) -> pd.DataFrame:
    rows = []
    for pid in ctx.pids():
        for ph in ctx.phases(pid):
            rows.append({"pid": pid, "phase": ph.name,
                         "duration_s": (ph.t_end_us - ph.t_start_us) * 1e-6})
    return pd.DataFrame(rows)


@_table("chewing_opening")
def chewing_opening(ctx: Any) -> pd.DataFrame:
    c = ctx.table("kinematics", "cycles")
    if c.empty:
        return pd.DataFrame()
    c = c[(c["task"] == "chewing") & c["ok"].astype(bool)]
    return (c.groupby("pid")["opening_mm"].median().rename("chew_opening_mm").reset_index())


@_table("imu_mounting")
def imu_mounting(ctx: Any) -> pd.DataFrame:
    import h5py

    from biomech.validation.stages import load_reference, reference_path

    rel = (ctx.config.params("ref_camerafree") or {}).get("reference", "reference.yaml")
    doc = load_reference(reference_path(ctx.config, rel))
    rows = []
    for pid in ctx.pids():
        entry = (doc.get("participants") or {}).get(pid) or {}
        f = entry.get("imu_mounting") if "imu_mounting" in entry else doc.get("imu_mounting")
        if not f or isinstance(f, dict):
            continue
        path = ctx.config.data_dir / str(f)
        if not path.is_file():
            continue
        row: dict[str, Any] = {"pid": pid, "session": Path(str(f)).parent.name}
        with h5py.File(path, "r") as h:
            ph = h["phases"]
            names = [n.decode() if isinstance(n, bytes) else str(n) for n in ph["name"][()]]
            dur = {n: (b - a) * 1e-6 for n, a, b in zip(names, ph["t_start_us"][()],
                                                         ph["t_end_us"][()])}
            for body in ("mta", "cra"):
                row[f"mount_{body}_s"] = float(dur.get(f"imu_mount_{body}", np.nan))
                g = h.get(f"calibration/imu_{body}")
                row[f"mount_{body}_rms_deg"] = float(g.attrs["rms_deg"]) if g is not None \
                    else np.nan
                row[f"mount_{body}_n_selected"] = int(g.attrs["n_selected"]) if g is not None \
                    else 0
                row[f"mount_{body}_n_pairs"] = int(g.attrs["n_pairs"]) if g is not None else 0
        rows.append(row)
    return pd.DataFrame(rows)



# -- J30: audit files of VD29-VD32 on the pinned snapshot -----------------------
def _audit_file(ctx: Any, name: str) -> pd.DataFrame:
    """``<store>/audit/<name>_<snapshot>.parquet`` (``scripts/audit_recompute/<script>.py``),
    with its sha256 so that the export provenance changes when the file does."""
    import hashlib

    snap = getattr(ctx.config, "snapshot", None) or "live"
    f = Path(ctx.config.out_dir) / "audit" / f"{name}_{snap}.parquet"
    if not f.exists():
        raise FileNotFoundError(f"{f} missing: run scripts/audit_recompute/{name}.py")
    from biomech.results import audit as AU

    f = AU.verified(ctx.config, f.name)     # against the snapshot's audit manifest (J33 B3)
    return pd.read_parquet(f).assign(sha256=hashlib.sha256(f.read_bytes()).hexdigest())


@_table("head_cluster")
def head_cluster(ctx: Any) -> pd.DataFrame:
    """VD31 (post hoc, descriptive): the Qualisys head-plate cluster's principal axes u1 (long),
    u2, u3. Rows pid x part x component x task: ``mc`` the section-5.4 Monte Carlo rotation of
    the head body alone split into the u1 and (u2, u3) parts (median over the movement tasks,
    with the analytic sigma_m / sqrt(s2^2 + s3^2)); ``heldout`` / ``heldout_const`` /
    ``heldout_varying`` the held-out head-plate rotation difference (pooled, its per-interval
    constant and the remainder) projected on u1, (u2, u3) and the JTS-MM tag baseline
    (``jts_x``), shares of the mean square; ``marking_frame`` the maxillary frame error of the
    marking in the same axes; ``aligned_rms`` offset and scatter of the pooled aligned incisor
    RMS."""
    return _audit_file(ctx, "vd31_head_cluster")


@_table("hinge_floor")
def hinge_floor(ctx: Any) -> pd.DataFrame:
    """VD32 (post hoc, descriptive): per participant and hinge model (``fit`` best-fit fixed
    axis, ``tmj`` axis through the condyle points) the observed Qualisys incisor residual on
    the open-close openings and its noise floor (P50 / P95 / P99 of the same fit on the noise-
    free model reconstruction plus the section-5.4 Qualisys marker noise, independent per pose,
    1000 draws), ratio observed / P99 and above."""
    return _audit_file(ctx, "vd32_hinge_floor")


@_table("array_noise")
def array_noise(ctx: Any) -> pd.DataFrame:
    """VD29 (post hoc, descriptive; with the disclosed addendum 2): lever arms of the two JTS-MM
    arrays (``source`` rest), their pose noise per body axis (``mc`` Monte Carlo from the
    corner reprojection residual, ``bench_calibrated`` scaled by the bench ratio k,
    ``rest_jitter`` / ``movement_jitter`` the in-vivo upper bound) and the first-order sigma_p at
    the incisor and the condyle mean with the CRA share (``equation_exact``), the what-ifs
    (50-mm tags, head lever halved) and the bench k. Rows pid x array x quantity x axis x point x
    source x variant."""
    return _audit_file(ctx, "vd29_array_noise")


@_table("tag_viewing")
def tag_viewing(ctx: Any) -> pd.DataFrame:
    """VD30 (post hoc, descriptive): per take, array (``paper_array`` HP / MP), camera and tag
    (``all`` = pooled) over the movement frames: incidence angle of the tag normal to the line of
    sight, tag side in pixels, reprojection residual (median, quartiles) and detection rate."""
    return _audit_file(ctx, "vd30_tag_viewing")


@_table("rest_sources")
def rest_sources(ctx: Any) -> pd.DataFrame:
    """VD47 (J47, post hoc, definitions fixed before computing): sources of the slow
    wander at rest, one row per take. From the ``split`` part, the shares of the slow anterior
    variance of the full JTS-MM incisor carried by the head pose alone (``head_share``) and by
    the head rotation alone (``head_rotation_share``); from the ``axis`` part, the SD of the slow
    head-array rotation about its tag line (``tagline_sd_deg``), its share of the head rotation
    variance (``tagline_rot_share``), and the slow anterior variance of the incisor with only
    that rotation varying over that of the full incisor (``tagline_var_share``; above 100 when
    the head translation partly cancels the rotation at the incisor, as in T2, so not a share of
    the wander for the text). Shares in percent."""
    d = _audit_file(ctx, "vd47_rest_wander")
    d = d[d["kind"] == "slow"]
    rows = []
    for pid, g in d.groupby("pid"):
        def v(part: str, series: str, measure: str) -> float:
            x = g[(g["part"] == part) & (g["series"] == series) & (g["measure"] == measure)]
            return float(x["value"].iloc[0]) if len(x) else np.nan
        full = v("split", "full", "var_anterior_mm2")
        rows.append({"pid": pid, "take": str(g["take"].iloc[0]),
                     "head_share": 100.0 * v("split", "summary", "head_share"),
                     "head_rotation_share": 100.0 * v("split", "summary", "head_rotation_share"),
                     "tagline_sd_deg": v("axis", "head_rotation", "sd_baseline_deg"),
                     "tagline_rot_share": 100.0 * v("axis", "head_rotation", "baseline_share"),
                     "tagline_var_share": 100.0 * v("axis", "head_baseline_rotation_only",
                                                    "var_anterior_mm2") / full,
                     "sha256": str(g["sha256"].iloc[0])})
    return pd.DataFrame(rows)


@_table("gated_in_tasks")
def gated_in_tasks(ctx: Any) -> pd.DataFrame:
    """VD44 (J46): one row per take and array (``body`` HP head, MP jaw) with the
    smallest and largest share over the five folds of camera frames whose orientation update
    the gate of the fusion (F2) rejected, inside the held-out task (``task_min_pct``,
    ``task_max_pct``) and over the whole take (``take_min_pct``, ``take_max_pct``). The audit
    reproduces the stored ``n_gated`` of ``ref_fusion:diagnostics`` exactly."""
    d = _audit_file(ctx, "vd44_gated_in_tasks")
    rows = []
    for (pid, body), g in d.groupby(["pid", "body"]):
        rows.append({"pid": pid, "take": str(g["take"].iloc[0]), "body": body,
                     "task_min_pct": 100.0 * float(g["share_task"].min()),
                     "task_max_pct": 100.0 * float(g["share_task"].max()),
                     "take_min_pct": 100.0 * float(g["share_take"].min()),
                     "take_max_pct": 100.0 * float(g["share_take"].max()),
                     "sha256": str(g["sha256"].iloc[0])})
    return pd.DataFrame(rows)


@_table("head_tilt")
def head_tilt(ctx: Any) -> pd.DataFrame:
    """VD45 (J46, post hoc): one row per take. The head-tilt change of each protocol
    phase against the first phase from (a) the gravity direction of the head IMU, (b) the
    JTS-MM head array and (c) the Qualisys head body; ``imu_jts_*`` = |(a) - (b)|,
    ``imu_qualisys_*`` = |(a) - (c)|, RMS over the later phases and largest value (deg);
    ``*_rest_*`` the same with the rest phase as the reference (sensitivity, added after the
    first run)."""
    d = _audit_file(ctx, "vd45_head_tilt")
    rows = []
    for pid, g in d.groupby("pid"):
        later, other = g.iloc[1:], g[g["phase"] != "rest"]
        r = {"pid": pid, "take": str(g["take"].iloc[0]), "n_phases": len(g)}
        for name, col, sub in (("imu_jts", "a_minus_b_deg", later),
                               ("imu_qualisys", "a_minus_c_deg", later),
                               ("imu_jts_rest", "a_minus_b_rest_ref_deg", other),
                               ("imu_qualisys_rest", "a_minus_c_rest_ref_deg", other)):
            r[f"{name}_rms_deg"] = float(np.sqrt((sub[col] ** 2).mean()))
            r[f"{name}_max_deg"] = float(sub[col].max())
        rows.append({**r, "sha256": str(g["sha256"].iloc[0])})
    return pd.DataFrame(rows)


@_table("dataset_emg_snr")
def dataset_emg_snr(ctx: Any) -> pd.DataFrame:
    """sEMG signal-to-noise ratio of the dataset study (supplement S8), read from the dataset
    paper's pinned store: per muscle the median of ``qc:emg`` ``snr_db`` pooled over the left and
    right channels of all participants (the definition of the dataset paper's emgSnr* macros),
    with the number of channels and participants and the store label."""
    from biomech import papers
    from biomech.config import load_config
    from biomech.io.context import DataContext
    from biomech.viz.views.validation_r8 import DATASET_PAPER, DATASET_STUDY

    ps = papers.load(DATASET_PAPER)
    c = DataContext(ps.store_config(load_config(DATASET_STUDY)))
    try:
        q = c.table("qc", "emg")
    finally:
        close = getattr(c, "close", None)
        if close:
            close()
    rows = []
    for m in ("masseter", "temporalis", "digastric"):
        g = q[q["muscle"].isin([f"{m}_l", f"{m}_r"])]
        v = pd.to_numeric(g["snr_db"], errors="coerce")
        ok = v.notna()
        rows.append({"muscle": m, "snr_db_median": float(v[ok].median()),
                     "n_channels": int(ok.sum()), "n_participants": int(g.loc[ok, "pid"].nunique()),
                     "dataset_snapshot": str(ps.snapshot or "live")})
    return pd.DataFrame(rows)


@_table("array_noise_checks")
def array_noise_checks(ctx: Any) -> pd.DataFrame:
    """VD29 checks of the propagation: per participant and point (incisor, condyle) on the
    computed scale, the first-order exact sigma_p against the Monte Carlo of the refitted
    jaw-in-head point (``exact_vs_mc_pct`` = 100 (exact / MC - 1)) and the isotropic form's
    shortfall against the exact one (``iso_gap_pct`` = 100 (1 - isotropic / exact)); and, from
    VD30, the smallest per-tag detection rate over arrays, cameras and tags (``point`` =
    ``detection``, column ``detection_min``)."""
    d = _audit_file(ctx, "vd29_array_noise")
    v = _audit_file(ctx, "vd30_tag_viewing")
    rows = []
    for pid in sorted(set(d.pid) - {"bench"}):
        g = d[(d.pid == pid) & (d.quantity == "sigma_p") & (d.variant == "computed")]
        for pt in ("incisor", "condyle"):
            val = {s: float(g[(g.point == pt) & (g.source == s)].value.iloc[0])
                   for s in ("equation_exact", "equation_isotropic", "mc_direct")}
            rows.append({"pid": pid, "point": pt,
                         "exact_vs_mc_pct": 100 * (val["equation_exact"] / val["mc_direct"] - 1),
                         "iso_gap_pct": 100 * (1 - val["equation_isotropic"]
                                               / val["equation_exact"]),
                         "detection_min": np.nan})
        t = v[(v.pid == pid) & (v.quantity == "detection_rate") & v.camera.isin(["cam0", "cam1"])
              & (v.tag != "all")]
        rows.append({"pid": pid, "point": "detection", "exact_vs_mc_pct": np.nan,
                     "iso_gap_pct": np.nan, "detection_min": float(t["median"].min())})
    return pd.DataFrame(rows)


@_table("qualisys_noise")
def qualisys_noise(ctx: Any) -> pd.DataFrame:
    """VD34 (post hoc, descriptive): ``rho`` the observed Qualisys orientation scatter above 6 Hz
    over the white-noise prediction of the section-5.4 Monte Carlo per body and axis group;
    ``sigma_q`` and ``budget`` the stored values and the sensitivity with each body's marker
    noise scaled by its 3-D rho (a lower bound of the Qualisys noise). Rows with ``task`` =
    ``median`` are the medians over the movement tasks."""
    return _audit_file(ctx, "vd34_qualisys_noise")


@_table("tag_model")
def tag_model(ctx: Any) -> pd.DataFrame:
    """VD35 (post hoc, descriptive): the comparison chain rerun with the JTS-MM poses refitted on
    the nominal tag model and on the tag model estimated from each take's own corners
    (``model`` stored / nominal / estimated): sync registration and held-out values, the
    held-out head-plate split (VD31 b), the aligned offset / scatter / RMS (VD31 d) and the
    own-frame RMS; ``corner_offset`` the estimated corners' distance from the nominal model."""
    return _audit_file(ctx, "vd35_tag_model")


@_table("hinge_floor_scaled")
def hinge_floor_scaled(ctx: Any) -> pd.DataFrame:
    """VD36 (post hoc, descriptive): the VD32 noise floor of the Qualisys hinge residuals with
    each body's marker noise scaled by its VD34 ratio, the lower bound of the floor (VD32 is the
    upper bound); same columns as ``hinge_floor`` plus the two scale factors."""
    return _audit_file(ctx, "vd36_hinge_floor_scaled")


@_table("emg_stamps")
def emg_stamps(ctx: Any) -> pd.DataFrame:
    """VD40 (J39.6, descriptive): scatter of the sEMG time stamps of the comparison
    takes (polled data-ready line): per take the median interval, SD of the intervals, P99.9
    and maximum of |interval - median|, share above 100 us; missed data-ready events excluded.
    From ``scripts/audit_recompute/emg_stamps.py``."""
    return _audit_file(ctx, "emg_stamps")


@_table("imu_stamps")
def imu_stamps(ctx: Any) -> pd.DataFrame:
    """VD37 (J39, descriptive): IMU time stamps of the comparison takes per take and stream
    (backward share, most negative interval) and the effect on the jaw orientation (sorted as
    analysed vs. backward-step samples removed, 200-Hz SLERP grid: P99.9 and maximum angle).
    From ``scripts/audit_recompute/imu_stamps.py``."""
    return _audit_file(ctx, "imu_stamps")


RANGE_LP_HZ = 3.0            # J42 diagnostic: the common low-pass of the range comparison
_RANGE_SIGNAL = {("open_close", ""): (2, -1.0), ("chewing", ""): (2, -1.0),
                 ("protrusion_retrusion", ""): (0, 1.0), ("left_right", "left"): (1, 1.0),
                 ("left_right", "right"): (1, -1.0)}


def _range_lowpass(x: np.ndarray, fs: float, fc: float) -> np.ndarray:
    from scipy.signal import butter, filtfilt

    x = np.asarray(x, float)
    out = np.full_like(x, np.nan)
    b, a = butter(2, fc / (fs / 2))
    for j in range(x.shape[1]):
        y = x[:, j]
        ok = np.isfinite(y)
        if ok.sum() < 20:
            continue
        i = np.arange(len(y))
        out[:, j] = np.where(ok, filtfilt(b, a, np.interp(i, i[ok], y[ok])), np.nan)
    return out


@_table("range_shortening")
def range_shortening(ctx: Any) -> pd.DataFrame:
    cyc = ctx.table("ref_agreement", "cycles_aligned")
    if cyc.empty:
        return pd.DataFrame()
    rows = []
    for pid in ctx.pids():
        c = cyc[cyc["pid"] == pid]
        if c.empty:
            continue
        k, f = ctx.arrays("ref_kinematics", pid), ctx.arrays("ref_fusion", pid)
        if "fused_F2__incisor_s_aligned_mm" not in f:
            continue
        t = np.asarray(k["t_master_s"], float)
        fs = 1.0 / float(np.median(np.diff(t)))
        raw = {"o": np.asarray(k["incisor_s_aligned_mm"], float),
               "f": np.asarray(f["fused_F2__incisor_s_aligned_mm"], float),
               "q": np.asarray(k["incisor_q_mm"], float)}
        if "incisor_aligned_F2P_mm" in f:
            raw["p"] = np.asarray(f["incisor_aligned_F2P_mm"], float)
        ver = {"raw": raw}
        for fc in (6.0, RANGE_LP_HZ):
            ver[f"lp{fc:g}"] = {n: _range_lowpass(x, fs, fc) for n, x in raw.items()}
        for task, g in c.groupby("task", sort=False):
            for v, d in ver.items():
                amp = {n: [] for n in d}
                disp = {n: [] for n in d}
                for r in g.itertuples():
                    ax, sign = _RANGE_SIGNAL[(r.task, r.side if isinstance(r.side, str) else "")]
                    i0, i1 = int(r.start), int(r.end)
                    for n, x in d.items():
                        sig = sign * x[i0:i1 + 1, ax]
                        amp[n].append(float(np.nanmax(sig) - sig[0]))
                        disp[n].append(sig - sig[0])
                A = {n: np.asarray(x, float) for n, x in amp.items()}
                D = {n: np.concatenate(x) for n, x in disp.items()}
                ok = np.isfinite(D["o"]) & np.isfinite(D["f"]) & np.isfinite(D["q"])

                def gain(y: np.ndarray, x: np.ndarray) -> float:
                    return float(np.sum(x[ok] * y[ok]) / np.sum(x[ok] ** 2))
                g_fo, g_oq = gain(D["f"], D["o"]), gain(D["o"], D["q"])
                if "p" in D:
                    okp = ok & np.isfinite(D["p"])
                    g_po = float(np.sum(D["o"][okp] * D["p"][okp]) / np.sum(D["o"][okp] ** 2))
                    g_pq = float(np.sum(D["q"][okp] * D["p"][okp]) / np.sum(D["q"][okp] ** 2))
                else:
                    g_po = g_pq = np.nan
                rows.append({"pid": pid, "task": task, "version": v, "n_cycles": len(g),
                             "amp_bias_optical_mm": float(np.nanmean(A["o"] - A["q"])),
                             "amp_bias_fused_mm": float(np.nanmean(A["f"] - A["q"])),
                             "gain_fused_vs_optical": g_fo,
                             "gain_optical_vs_qualisys": g_oq,
                             "shrink_fused_pct": 100.0 * (1.0 - g_fo),
                             "optical_share_pct": 100.0 * g_oq,
                             "amp_bias_f2p_mm": float(np.nanmean(A["p"] - A["q"]))
                             if "p" in A else np.nan,
                             "gain_f2p_vs_optical": g_po, "gain_f2p_vs_qualisys": g_pq,
                             "shrink_f2p_pct": 100.0 * (1.0 - g_po)})
    return pd.DataFrame(rows)



# -- J44 (review round of 2026-11-27): rest against motion, effect ratios ------------
REST_SPLIT_HZ = 6.0          # the pose low-pass of the dataset chain
_MOVEMENT = ("open_close", "protrusion_retrusion", "left_right", "chewing", "free_motion")


@_table("rest_motion")
def rest_motion(ctx: Any) -> pd.DataFrame:
    seg = ctx.table("ref_kinematics", "segments")
    if seg.empty:
        return pd.DataFrame()
    if "gated" in seg:
        seg = seg[seg["gated"].astype(bool)]
    held = ctx.table("ref_sync", "heldout")
    rows = []
    for pid in ctx.pids():
        s = seg[seg["pid"] == pid].set_index("segment")
        if "rest" not in s.index or "movement_pooled" not in s.index:
            continue
        r: dict[str, Any] = {"pid": pid}
        for name, col in (("inc", "incisor_dyn_rms_mm"), ("rot", "rot_dyn_rms_deg")):
            rest, move = float(s.loc["rest", col]), float(s.loc["movement_pooled", col])
            r.update({f"{name}_rest": rest, f"{name}_move": move, f"{name}_ratio": move / rest})
        if not held.empty:
            h = held[(held["pid"] == pid) & (held["body"] == "MP")
                     & held["interval"].isin(_MOVEMENT)]
            r["lag_resid_tasks_ms"] = float(h["lag_resid_ms"].abs().max()) if len(h) else np.nan
        a = ctx.arrays("ref_kinematics", pid)
        ph = np.asarray(a["phase"]).astype(str)
        js, qs = np.asarray(a["incisor_s_mm"], float), np.asarray(a["incisor_q_mm"], float)
        m = ((ph == "rest") & np.asarray(a["evaluated"], bool) & ~np.asarray(a["gate"], bool)
             & np.isfinite(js - qs).all(axis=1) & np.isfinite(np.asarray(a["err_rot_deg"], float)))
        t = np.asarray(a["t_s"], float)[m]
        x = js[m]
        fs = 1.0 / float(np.median(np.diff(t)))
        lp = _range_lowpass(x, fs, REST_SPLIT_HZ)
        low = float(np.sqrt(np.sum(np.var(lp, axis=0, ddof=1))))
        high = float(np.sqrt(np.mean(np.sum((x - lp) ** 2, axis=1))))
        try:
            fz = np.asarray(ctx.arrays("ref_fusion", pid).get("rest_incisor_F2_mm"), float)
        except Exception:          # noqa: BLE001 -- no ref_fusion arrays for this take
            fz = np.full_like(js, np.nan)
        if fz.shape != js.shape:
            fz = np.full_like(js, np.nan)
        fm = fz[m]
        slow = {k_: float(np.std(_range_lowpass(v_[:, :1], fs, REST_SPLIT_HZ)[:, 0], ddof=0))
                for k_, v_ in (("jts", x), ("qual", qs[m]))}
        okf = bool(np.isfinite(fm).all())
        slow["fused"] = (float(np.std(_range_lowpass(fm[:, :1], fs, REST_SPLIT_HZ)[:, 0], ddof=0))
                         if okf else np.nan)
        r.update({"fused_rest_sd3_mm": float(np.sqrt(np.sum(np.var(fm, axis=0, ddof=1))))
                  if okf else np.nan,
                  **{f"{k_}_rest_slow_ant_mm": v_ for k_, v_ in slow.items()}})
        r.update({"n_rest": int(m.sum()),
                  "jts_rest_sd3_mm": float(np.sqrt(np.sum(np.var(x, axis=0, ddof=1)))),
                  "qual_rest_sd3_mm": float(np.sqrt(np.sum(np.var(qs[m], axis=0, ddof=1)))),
                  "jts_rest_low_mm": low, "jts_rest_high_mm": high,
                  "jts_low_share_pct": 100.0 * low ** 2 / (low ** 2 + high ** 2)})
        rows.append(r)
    return pd.DataFrame(rows)


@_table("effect_ratio")
def effect_ratio(ctx: Any) -> pd.DataFrame:
    from biomech.viz.views.validation_r8 import EFFECTS, dataset_requirements

    f = ctx.table("ref_agreement", "features_aligned")
    req, snap = dataset_requirements()
    if f.empty or req.empty:
        return pd.DataFrame()
    req = req.set_index("key")
    rows = []
    for pid in ctx.pids():
        for _lab, _unit, feat, task, key in EFFECTS:
            g = f[(f["pid"] == pid) & (f["feature"] == feat)]
            if g.empty or key not in req.index:
                continue
            med = float(req.loc[key, "median"])
            m_med = float(g["equiv_margin"].median())
            gt = g[g["task"] == task]
            m_task = float(gt["equiv_margin"].iloc[0]) if len(gt) else np.nan
            rows.append({"pid": pid, "effect": key, "feature": feat, "task": task,
                         "dataset_median": med, "dataset_snapshot": snap,
                         "n_tasks": int(len(g)), "margin_median": m_med,
                         "ratio_median": med / m_med, "margin_task": m_task,
                         "ratio_task": med / m_task if np.isfinite(m_task) else np.nan,
                         "n_cycles_task": int(gt["n"].iloc[0]) if len(gt) else 0})
    return pd.DataFrame(rows)


@_table("bench_distance")
def bench_distance(ctx: Any) -> pd.DataFrame:
    s = ctx.table("ref_trueness", "slots")
    s = s[s["system"] == "jtsmm"]
    rows = []
    for dist, g in s.groupby("distance"):
        d = np.sqrt(g["mean_x_mm"].astype(float) ** 2 + g["mean_y_mm"].astype(float) ** 2
                    + g["mean_z_mm"].astype(float) ** 2).dropna()
        rows.append({"distance": dist, "n_slots": int(d.size),
                     "dist_median_mm": float(d.median()), "dist_min_mm": float(d.min()),
                     "dist_max_mm": float(d.max())})
    return pd.DataFrame(rows)


@_table("assoc_cadence")
def assoc_cadence(ctx: Any) -> pd.DataFrame:
    b = ctx.table("ref_assoc_cohort", "baseline")
    b = b[b["fault"] == "cadence_off"]
    rows = []
    for cam in ("cam0", "cam1"):
        pct = 100.0 * b[f"{cam}_wrong"].astype(float) / b[f"{cam}_n"].astype(float)
        rows.append({"camera": cam, "n_takes": int(len(b)), "wrong_pct_max": float(pct.max()),
                     "wrong_pct_min": float(pct.min())})
    return pd.DataFrame(rows)


CLOCK_RESCORE_MM = ("incisor_rms_mm", "incisor_dyn_rms_mm", "incisor_aligned_rms_mm")
CLOCK_RESCORE_DEG = ("rot_rms_deg", "rot_aligned_rms_deg")


@_table("clock_rescore")
def clock_rescore(ctx: Any) -> pd.DataFrame:
    r = ctx.table("ref_kinematics", "robustness")
    r = r[r["factor"] == "clock"]
    rows = []
    for pid, g in r.groupby("pid"):
        g = g.set_index("variant")
        if "ct" not in g.index:
            continue
        alt = g.loc[[v for v in ("sliding_omega", "sliding_pose") if v in g.index]]
        if alt.empty:
            continue
        dmm = (alt[list(CLOCK_RESCORE_MM)].astype(float)
               - g.loc["ct", list(CLOCK_RESCORE_MM)].astype(float)).abs()
        ddeg = (alt[list(CLOCK_RESCORE_DEG)].astype(float)
                - g.loc["ct", list(CLOCK_RESCORE_DEG)].astype(float)).abs()
        rows.append({"pid": pid, "n_variants": int(len(alt)),
                     "max_change_mm": float(dmm.to_numpy().max()),
                     "max_change_deg": float(ddeg.to_numpy().max())})
    return pd.DataFrame(rows)
