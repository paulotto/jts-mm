# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 recipes: timing, IMU and recorder numbers of the systems paper (IEEE Sensors), from
the frozen validation store and the comparison takes' session files.

* ``fault*`` (VD26): the frame-trigger association under injected faults, re-derived from
  the stored per-run replay rows (``ref_assoc:fault_runs``, both participants, both takes):
  per-run wrong / correct shares recounted from the per-camera counts, tolerance limit per
  fault = the largest level below the first level with a wrong frame in any run. The replay
  itself is not re-run.
* ``clockDrift*`` / ``clock*Se*`` (VD19): the drift is the fine-fit clock of ``ref_sync``
  (stored per participant, read only). The HAC standard errors are re-derived from the
  session (JTS-MM CT poses), the Qualisys CT poses and the stored clock and registration
  (``ref_sync:sync`` / ``registration`` / ``windows``): per fit window one Gauss-Newton step
  of the whitened 6-DoF residuals in the clock offset, Newey-West variance of the scores
  (Bartlett weights, Andrews AR(1) plug-in bandwidth), weighted line of the window offsets
  over time. The per-body residual scale of the fit is not stored; it is re-estimated here
  as the fit does (median residual norm / 1.538 of the non-gated frames) at the stored
  solution, which is why those keys carry rtol 1e-2 (the SE moves by up to 0.5 % for a
  0.5 % change of the scale, through frames crossing the 10-sigma gate).
* ``imuCamLag*`` (X11): IMU-to-camera lag of the jaw IMU on the comparison take, from the
  session file: body angular velocity of the optical MTA pose (exposure centre) and of the
  IMU quaternion, 1-kHz grid, Savitzky-Golay (175 ms, order 2) per component, magnitude,
  Pearson correlation over +-100 ms on the concatenated task intervals, parabolic peak.
* ``imuStamp*`` (VD37): backward-interval shares and the most negative interval recounted
  from ``t_master_us_quat`` / ``t_master_us_accel``; the jaw-orientation effect (sorted
  stream vs backward-step samples removed, 200-Hz SLERP grid) re-derived with scipy's
  Rotation / Slerp (not the audit script).
* ``imuDrift*``: the heading drift per held-out fold and body is stored by ``ref_fusion``
  (``calibration``, primary variant); the median over the folds is what the macro adds.
* ``mountRepeat*`` (VD27): each run's mounting rotation refitted with the recorder's own
  fit (``jtsmm.imu.mounting.fit_session_slot``, the per-run unit value); chordal mean, the
  runs' rotation-vector deviations and their RMS angle computed here; ``mountRepeat*Max``
  the largest deviation angle of a run (supplement, since 2026-11-26).
* ``tipRepeatSd`` (VD27): each pivot run refitted here by an own least-squares pivot fit
  (``R_i p_tip + t_i = p_world`` over the run's poses from ``poses.json``), the SD of the
  tips over the runs (ddof 1) per axis, combined in 3-D.
* ``dur*`` (supplement, protocol): the phase durations read from the session file's
  ``/phases`` datasets with h5py (``t_end_us - t_start_us``), not through the analysis loader.
* ``openImuQualisys*`` / ``openOpticalQualisysRmse*``: per task the RMSE from the stored n,
  bias and SD (``RMSE^2 = bias^2 + SD^2 (n-1)/n``), and the median over the tasks of RMSE, bias,
  SD (IMU alone or the optics against Qualisys).
* ``cam*`` / ``stream*``: recomputed from ``session.h5`` (MCU trigger config, the live
  tracker's camera calibration: baseline = distance of the two camera centres, field of
  view from the focal lengths and image size, stream size from the metadata).
* ``clockRescoreMax*`` (VD19, text since 2026-12-04): the stored ``ref_kinematics:robustness``
  rows of the clock factor, per outcome the absolute difference of each sliding-window variant
  from ``ct``, the largest over the variants and the mm (incisor) or degree (rotation)
  outcomes, computed row by row here.
* ``emgMissedDrdy*``: missed sEMG data-ready events during the take, the MCU counter
  difference end - start in the session's sync report; the note cross-checks it against the
  gaps of the sEMG sample sequence numbers.

None of ``biomech.validation.assoc_faults.summarise``, ``biomech.validation.sync``'s
``window_offsets`` / ``drift_from_windows`` / ``newey_west_var``,
``biomech.qc.acquisition.imu_camera_lag``, ``biomech.validation.calrepeat``,
``biomech.viz.derived_systems`` or ``scripts/audit_recompute/imu_stamps.py`` is imported.
The sync recompute uses biomech only to load data (reference entry, QTM file).
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

KEYS = ["faultTakes", "faultSeeds", "faultCleanCorrect", "faultCadenceOffWrong",
        "faultDropTol", "faultBurstTol", "faultBurstFail", "faultBurstWrong", "faultLossTol",
        "faultTrigJitTol", "faultTrigJitFail", "faultSensJitTol", "faultDelayTol",
        "clockDriftPOne", "clockDriftPTwo", "clockDriftSePOne", "clockDriftSePTwo",
        "clockOffsetSePOne", "clockOffsetSePTwo",
        "clockRescoreMaxMmPTwo", "clockRescoreMaxDegPTwo",
        "imuCamLagPOne", "imuCamLagPTwo",
        "imuStampBackQuatMin", "imuStampBackQuatMax", "imuStampMinInterval",
        "imuStampOriPOne", "imuStampOriPTwo", "imuStampOriMax",
        "imuDriftHeadPOne", "imuDriftHeadPTwo", "imuDriftJawPOne", "imuDriftJawPTwo",
        "mountRepeatJaw", "mountRepeatHead", "mountRepeatJawMax", "mountRepeatHeadMax",
        "tipRepeatSd", "tipRepeatMax", "tipRepeatRmsMin", "tipRepeatRmsMax", "tipLengthMean",
        "tipTiltN", "tipTiltRho", "clockDriftMsHourPOne", "clockDriftMsHourPTwo",
        "imuCamLagMmPOne", "imuCamLagMmPTwo",
        *[f"dur{ph}{p}" for ph in ("Rest", "OpenClose", "Protrusion", "Laterotrusion",
                                   "Chewing", "FreeMotion") for p in ("POne", "PTwo")],
        "openImuQualisysRmsePOne", "openImuQualisysRmsePTwo", "openImuQualisysBiasPOne",
        "openImuQualisysBiasPTwo", "openImuQualisysSdPOne", "openImuQualisysSdPTwo",
        "openOpticalQualisysRmsePOne", "openOpticalQualisysRmsePTwo",
        "camBaselinePOne", "camBaselinePTwo", "camExposurePOne", "camHfovPOne",
        "camVfovPOne", "streamWidthPOne", "streamHeightPOne",
        "emgMissedDrdyPOne", "emgMissedDrdyPTwo",
        "emgStampSdPOne", "emgStampSdPTwo", "emgStampPNineNinePOne", "emgStampPNineNinePTwo",
        "emgStampMax"]

PART = {"POne": "s10", "PTwo": "s14"}


def _pid(R: Any, key: str) -> str | None:
    return ((R.numbers.get(key) or {}).get("filter") or {}).get("pid")


def _h5(ctx: Any, pid: str) -> Path:
    return Path(ctx.session_path(pid)) / "session.h5"


def run(ctx: Any, R: Any) -> None:
    _faults(ctx, R)
    _recorder(ctx, R)
    _missed_drdy(ctx, R)
    _emg_stamps(ctx, R)
    _stamps(ctx, R)
    _imu_cam_lag(ctx, R)
    _drift_heading(ctx, R)
    _opening(ctx, R)
    _mount_repeat(ctx, R)
    _tip_repeat(ctx, R)
    _durations(ctx, R)
    _clock(ctx, R)
    _clock_per_hour(ctx, R)
    _clock_rescore(ctx, R)


# ---------------------------------------------------------------------------------------------
# VD26 fault injection
# ---------------------------------------------------------------------------------------------
FAULT_KEYS = {"frame_drop": ("faultDropTol", None, None),
              "burst": ("faultBurstTol", "faultBurstFail", "faultBurstWrong"),
              "trigger_loss": ("faultLossTol", None, None),
              "trigger_jitter": ("faultTrigJitTol", "faultTrigJitFail", None),
              "sensor_jitter": ("faultSensJitTol", None, None),
              "delivery_delay": ("faultDelayTol", None, None)}


def _faults(ctx: Any, R: Any) -> None:
    if not any(k.startswith("fault") for k in R.numbers):
        return
    runs = ctx.table("ref_assoc", "fault_runs")
    cams = sorted({c.split("_")[0] for c in runs.columns if c.startswith("cam") and
                   c.endswith("_n")})
    n = sum(runs[f"{c}_n"].astype(float) for c in cams)
    wrong = sum(runs[f"{c}_wrong"].astype(float) for c in cams)
    correct = sum(runs[f"{c}_correct"].astype(float) for c in cams)
    runs = runs.assign(_n=n, _wrong=wrong, _wrong_pct=100.0 * wrong / n,
                       _correct_pct=100.0 * correct / n)
    note_n = f"{runs[['pid', 'take']].drop_duplicates().shape[0]} takes, {len(runs)} runs"

    clean = runs[runs["fault"] == "clean"]
    if "faultTakes" in R.numbers:
        R.value("faultTakes", clean[["pid", "take"]].drop_duplicates().shape[0], note=note_n)
    if "faultSeeds" in R.numbers:
        f = runs[~runs["fault"].isin(["clean", "cadence_off"])]
        per = f.groupby(["pid", "take", "fault", "level"])["seed"].nunique()
        R.value("faultSeeds", int(per.max()) if per.min() == per.max() else math.nan,
                note=f"distinct seeds per take and fault level: {per.min()}..{per.max()}")
    if "faultCleanCorrect" in R.numbers:
        R.value("faultCleanCorrect", float(clean["_correct_pct"].min()),
                note="correct / n over both cameras, smallest over the takes")
    if "faultCadenceOffWrong" in R.numbers:
        co = runs[runs["fault"] == "cadence_off"]
        R.value("faultCadenceOffWrong",
                float((100.0 * co["cam0_wrong"].astype(float) / co["cam0_n"].astype(float)).max()),
                note="cam0 wrong / cam0 n, largest over the takes")
    for fault, (k_tol, k_fail, k_wrong) in FAULT_KEYS.items():
        g = runs[runs["fault"] == fault]
        if g.empty:
            continue
        levels = np.sort(g["level"].unique().astype(float))
        bad = [lv for lv in levels if (g.loc[g["level"] == lv, "_wrong"] > 0).any()]
        first_bad = min(bad) if bad else math.nan
        ok = [lv for lv in levels if not bad or lv < first_bad]
        tol = max(ok) if ok else math.nan
        note = (f"{len(levels)} levels, {len(g)} runs; first level with a wrong frame: "
                f"{first_bad}")
        if k_tol in R.numbers:
            R.value(k_tol, tol, note=note)
        if k_fail and k_fail in R.numbers:
            R.value(k_fail, first_bad, note=note)
        if k_wrong and k_wrong in R.numbers:
            R.value(k_wrong, float(g.loc[g["level"] == first_bad, "_wrong_pct"].mean())
                    if bad else math.nan, note="mean over the runs at the first failing level")


# ---------------------------------------------------------------------------------------------
# recorder metadata
# ---------------------------------------------------------------------------------------------
def _recorder(ctx: Any, R: Any) -> None:
    import h5py

    for part, pid in PART.items():
        keys = [k for k in (f"camBaseline{part}", f"camExposure{part}", f"camHfov{part}",
                            f"camVfov{part}", f"streamWidth{part}", f"streamHeight{part}")
                if k in R.numbers]
        if not keys:
            continue
        with h5py.File(_h5(ctx, pid), "r") as h:
            m = h["meta"].attrs

            def s(k: str) -> str:
                v = m[k]
                return v.decode() if isinstance(v, bytes) else str(v)

            mcu = json.loads(s("mcu_config_json"))
            pulse_us = float(mcu["trigger"]["pulse"]["width_us"])
            w_px, h_px = (int(v) for v in s("optical_rgb_size").lower().split("x"))
            cal = h["optical/corners/calibration"]
            T0 = np.asarray(cal["cam0/T_world_cam"][:], float)
            T1 = np.asarray(cal["cam1/T_world_cam"][:], float)
            K = np.asarray(cal["cam0/K"][:], float)
            iw, ih = (float(v) for v in cal["cam0"].attrs["image_size"])
        out = {f"camBaseline{part}": (float(np.linalg.norm(T1[:3, 3] - T0[:3, 3])),
                                      "|centre cam1 - centre cam0| of the live tracker's "
                                      "calibration"),
               f"camExposure{part}": (pulse_us * 1e-3, "MCU trigger pulse width (ms)"),
               f"camHfov{part}": (math.degrees(2.0 * math.atan2(iw / 2.0, K[0, 0])),
                                  f"2 atan(w/2 / fx), w = {iw:.0f} px"),
               f"camVfov{part}": (math.degrees(2.0 * math.atan2(ih / 2.0, K[1, 1])),
                                  f"2 atan(h/2 / fy), h = {ih:.0f} px"),
               f"streamWidth{part}": (float(w_px), f"optical_rgb_size; calibration image "
                                                   f"{iw:.0f} px"),
               f"streamHeight{part}": (float(h_px), f"optical_rgb_size; calibration image "
                                                    f"{ih:.0f} px")}
        for k in keys:
            R.value(k, out[k][0], note=f"{pid}: {out[k][1]}")


def _missed_drdy(ctx: Any, R: Any) -> None:
    """sEMG data-ready events missed during the take: the MCU counter ``missed_drdy`` at the
    end minus at the start of the take (sync report); the note adds the independent count of
    the sample-sequence gaps in ``/emg/seq`` (missing samples = sum of (step - 1))."""
    import h5py

    for part, pid0 in PART.items():
        key = f"emgMissedDrdy{part}"
        if key not in R.numbers:
            continue
        pid = _pid(R, key) or pid0
        with h5py.File(_h5(ctx, pid), "r") as h:
            s = h["sync"].attrs["report_json"]
            rep = json.loads(s.decode() if isinstance(s, bytes) else s)
            seq = h["emg/seq"][:].astype(np.int64)
        start, end = rep.get("mcu_stats_start") or {}, rep.get("mcu_stats_end") or {}
        v = float(end.get("missed_drdy", math.nan)) - float(start.get("missed_drdy", 0))
        step = np.diff(seq)
        R.value(key, v, note=f"{pid}: missed_drdy {start.get('missed_drdy')} -> "
                             f"{end.get('missed_drdy')}; /emg/seq: {int(np.sum(step > 1))} gaps, "
                             f"{int(np.sum(step[step > 1] - 1))} missing samples, "
                             f"{int(np.sum(step <= 0))} non-increasing steps")


# ---------------------------------------------------------------------------------------------
# VD37 IMU time stamps
# ---------------------------------------------------------------------------------------------
def _sorted_unique(t: np.ndarray, q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Time-sorted stream with repeated stamps dropped (first occurrence kept)."""
    tu, first = np.unique(t, return_index=True)
    return tu, q[first]


def _slerp_on(t_us: np.ndarray, q_wxyz: np.ndarray, grid: np.ndarray) -> Any:
    from scipy.spatial.transform import Rotation, Slerp

    rot = Rotation.from_quat(np.c_[q_wxyz[:, 1:], q_wxyz[:, :1]])
    return Slerp(t_us.astype(float), rot)(grid)


def _stamps(ctx: Any, R: Any) -> None:
    import h5py

    if not any(k.startswith("imuStamp") for k in R.numbers):
        return
    back_quat, min_iv = [], []
    ori: dict[str, tuple[float, float, int]] = {}
    for pid in PART.values():
        with h5py.File(_h5(ctx, pid), "r") as h:
            for slot, name in (("imu_mta", "jaw"), ("imu_cra", "head")):
                for stream in ("quat", "accel"):
                    t = h[slot][f"t_master_us_{stream}"][:].astype(np.int64)
                    d = np.diff(t)
                    if stream == "quat":
                        back_quat.append(100.0 * np.count_nonzero(d < 0) / d.size)
                    min_iv.append(d.min() / 1000.0)
                    if name == "jaw" and stream == "quat":
                        q = h[slot]["quat"][:].astype(np.float64)
                        drop = np.zeros(t.size, bool)
                        b = np.flatnonzero(d < 0)
                        drop[b] = drop[b + 1] = True
                        ta, qa = _sorted_unique(t, q)
                        tb, qb = _sorted_unique(t[~drop], q[~drop])
                        lo, hi = max(ta[0], tb[0]), min(ta[-1], tb[-1])
                        grid = np.arange(lo, hi, 1e6 / 200.0)
                        ang = np.degrees((_slerp_on(ta, qa, grid).inv()
                                          * _slerp_on(tb, qb, grid)).magnitude())
                        ori[pid] = (float(np.percentile(ang, 99.9)), float(ang.max()),
                                    int(drop.sum()))
    if "imuStampBackQuatMin" in R.numbers:
        R.value("imuStampBackQuatMin", min(back_quat), note="2 takes x 2 IMUs")
        R.n("imuStampBackQuatMin", 2)
    if "imuStampBackQuatMax" in R.numbers:
        R.value("imuStampBackQuatMax", max(back_quat), note="2 takes x 2 IMUs")
        R.n("imuStampBackQuatMax", 2)
    if "imuStampMinInterval" in R.numbers:
        R.value("imuStampMinInterval", min(min_iv), note="2 takes x 2 IMUs x 2 streams")
        R.n("imuStampMinInterval", 2)
    for part, pid in PART.items():
        k = f"imuStampOriP{part[1:]}"
        if k in R.numbers and pid in ori:
            R.value(k, ori[pid][0],
                    note=f"{pid}: P99.9 angle, {ori[pid][2]} samples removed")
    if "imuStampOriMax" in R.numbers and ori:
        R.value("imuStampOriMax", max(v[1] for v in ori.values()),
                note="largest angle over both takes")
        R.n("imuStampOriMax", len(ori))


# ---------------------------------------------------------------------------------------------
# X11 IMU-to-camera lag
# ---------------------------------------------------------------------------------------------
LAG_TASKS = ("open_close", "protrusion_retrusion", "left_right", "chewing", "free_motion")
LAG_FS = 1000.0           # grid (Hz)
LAG_KMAX = 100            # +-100 ms
LAG_SG = 175              # 175-ms Savitzky-Golay window (odd), order 2
LAG_GAP_OPT_US = 62500.0  # optical gaps > 2.5 frame periods are not bridged
LAG_GAP_IMU_US = 50e3
LAG_WMAX = 1000.0         # deg/s: faster sample-to-sample rotations are glitches
EXPOSURE_CENTRE_US = 6000.0


def _omega(t: np.ndarray, Rm: np.ndarray, gap_us: float) -> tuple[np.ndarray, np.ndarray]:
    from scipy.spatial.transform import Rotation

    dt = np.diff(t)
    rel = np.einsum("nji,njk->nik", Rm[:-1], Rm[1:])
    with np.errstate(divide="ignore", invalid="ignore"):
        w = np.degrees(Rotation.from_matrix(rel).as_rotvec()) / (dt[:, None] * 1e-6)
    bad = ~np.isfinite(w).all(axis=1) | (dt <= 0) | (dt > gap_us)
    w[bad] = np.nan
    w[np.linalg.norm(w, axis=1) > LAG_WMAX] = np.nan
    return 0.5 * (t[:-1] + t[1:]), w


def _grid_speed(t: np.ndarray, w: np.ndarray, grid: np.ndarray, gap_us: float) -> np.ndarray:
    from scipy.signal import savgol_filter

    comps = []
    for k in range(3):
        ok = np.isfinite(w[:, k])
        tv, xv = t[ok], w[ok, k]
        y = np.interp(grid, tv, xv, left=np.nan, right=np.nan)
        j = np.clip(np.searchsorted(tv, grid), 1, tv.size - 1)
        y[(tv[j] - tv[j - 1]) > gap_us] = np.nan
        sm = np.full(y.shape, np.nan)
        e = np.diff(np.r_[0, np.isfinite(y).astype(int), 0])
        for a, b in zip(np.flatnonzero(e == 1), np.flatnonzero(e == -1)):
            if b - a >= LAG_SG:
                sm[a:b] = savgol_filter(y[a:b], LAG_SG, 2)
        comps.append(sm)
    return np.linalg.norm(np.stack(comps, axis=1), axis=1)


def _pearson_peak(a: np.ndarray, b: np.ndarray, kmax: int, min_pairs: int = 200
                  ) -> tuple[float, float]:
    n = a.size
    lags = np.arange(-kmax, kmax + 1)
    c = np.full(lags.size, np.nan)
    for j, L in enumerate(lags):
        x, y = a[max(0, -L): n - max(0, L)], b[max(0, L): n - max(0, -L)]
        v = np.isfinite(x) & np.isfinite(y)
        if v.sum() < min_pairs:
            continue
        x, y = x[v] - x[v].mean(), y[v] - y[v].mean()
        den = math.sqrt(float(x @ x) * float(y @ y))
        if den > 0:
            c[j] = float(x @ y) / den
    j = int(np.nanargmax(c))
    off = 0.0
    if 0 < j < c.size - 1 and np.isfinite(c[j - 1]) and np.isfinite(c[j + 1]):
        den = c[j - 1] - 2 * c[j] + c[j + 1]
        off = 0.5 * (c[j - 1] - c[j + 1]) / den if den < 0 else 0.0
    return float(lags[j] + off), float(c[j])


def _imu_cam_lag(ctx: Any, R: Any) -> None:
    import h5py
    from scipy.spatial.transform import Rotation

    for part, pid0 in PART.items():
        key = f"imuCamLag{part}"
        key_mm = f"imuCamLagMm{part}"      # the same lag as incisor travel at 100 mm/s
        if key not in R.numbers and key_mm not in R.numbers:
            continue
        filt = (R.numbers.get(key, R.numbers.get(key_mm)).get("filter") or {})
        pid = filt.get("pid", pid0)
        if filt.get("take", "comparison") != "comparison":
            continue
        with h5py.File(_h5(ctx, pid), "r") as h:
            to = h["optical/t_master_us"][:].astype(np.int64).astype(float) + EXPOSURE_CENTRE_US
            Ro = h["optical/pose_mta"][:].astype(np.float64)[:, :3, :3]
            ti = h["imu_mta/t_master_us_quat"][:].astype(np.int64).astype(float)
            q = h["imu_mta/quat"][:].astype(np.float64)
            names = [x.decode() if isinstance(x, bytes) else str(x) for x in h["phases/name"][:]]
            p0 = h["phases/t_start_us"][:].astype(np.int64)
            p1 = h["phases/t_end_us"][:].astype(np.int64)
        ok = np.isfinite(Ro).all(axis=(1, 2))
        t_o, w_o = _omega(to[ok], Ro[ok], LAG_GAP_OPT_US)
        t_i, w_i = _omega(ti, Rotation.from_quat(np.c_[q[:, 1:], q[:, :1]]).as_matrix(),
                          LAG_GAP_IMU_US)
        sa, sb, used = [], [], []
        sep = np.full(LAG_KMAX + 1, np.nan)
        for name, a0, a1 in zip(names, p0, p1):
            if name not in LAG_TASKS:
                continue
            grid = np.arange(a0, a1, 1e6 / LAG_FS)
            if grid.size < 4 * LAG_KMAX:
                continue
            sa += [_grid_speed(t_o, w_o, grid, LAG_GAP_OPT_US), sep]
            sb += [_grid_speed(t_i, w_i, grid, LAG_GAP_IMU_US), sep]
            used.append(name)
        L, r = _pearson_peak(np.concatenate(sa), np.concatenate(sb), LAG_KMAX)
        note = f"{pid} comparison take: {len(used)} task intervals, peak r = {r:.3f}"
        if key in R.numbers:
            R.value(key, L / LAG_FS * 1e3, note=note)
        if key_mm in R.numbers:
            R.value(key_mm, L / LAG_FS * 1e3 * 100.0 * 1e-3, note=note + "; ms x 100 mm/s")


# ---------------------------------------------------------------------------------------------
# heading drift, opening angle (per-fold / per-task rows of ref_fusion)
# ---------------------------------------------------------------------------------------------
def _drift_heading(ctx: Any, R: Any) -> None:
    if not any(k.startswith("imuDrift") for k in R.numbers):
        return
    cal = ctx.table("ref_fusion", "calibration")
    cal = cal[cal["variant"].isna()]
    for body, b in (("Head", "HP"), ("Jaw", "MP")):
        for part, pid0 in PART.items():
            key = f"imuDrift{body}{part}"
            if key not in R.numbers:
                continue
            pid = _pid(R, key) or pid0
            v = cal[(cal["pid"] == pid) & (cal["body"] == b)]["drift_heading_deg_min"]
            v = v.dropna().to_numpy(float)
            R.value(key, float(np.median(v)) if v.size else math.nan,
                    note=f"{pid} {b}: median over {v.size} held-out folds (primary variant)")
            if R.numbers[key].get("n") is not None:
                R.n(key, 1, note="one participant")


def _opening(ctx: Any, R: Any) -> None:
    if not any(k.startswith(("openImuQualisys", "openOpticalQualisys")) for k in R.numbers):
        return
    t = ctx.table("ref_fusion", "imu_opening")
    combos = [(prefix, comp, part, pid0, stat)
              for prefix, comp in (("openImuQualisys", "imu_vs_qualisys"),
                                   ("openOpticalQualisys", "optical_vs_qualisys"))
              for part, pid0 in PART.items() for stat in ("Rmse", "Bias", "Sd")]
    for prefix, comp, part, pid0, stat in combos:
        key = f"{prefix}{stat}{part}"
        if key not in R.numbers:
            continue
        filt = R.numbers[key].get("filter") or {}
        pid = filt.get("pid", pid0)
        if filt.get("comparison", comp) != comp:
            R.value(key, math.nan, note=f"filter comparison {filt.get('comparison')} != {comp}")
            continue
        g = t[(t["pid"] == pid) & (t["comparison"] == comp)]
        n = g["n"].to_numpy(float)
        bias, sd = g["bias_deg"].to_numpy(float), g["sd_deg"].to_numpy(float)
        if stat == "Rmse":
            v = np.sqrt(bias ** 2 + sd ** 2 * (n - 1) / n)
            note = (f"{pid}: per task sqrt(bias^2 + SD^2 (n-1)/n) from n, bias, SD; "
                    f"max |diff| to the stored per-task RMSE "
                    f"{np.max(np.abs(v - g['rmse_deg'].to_numpy(float))):.1e} deg")
        else:
            v = bias if stat == "Bias" else sd
            note = f"{pid}: stored per-task value"
        R.value(key, float(np.median(v)), note=f"{note}; median over {v.size} tasks")
        if R.numbers[key].get("n") is not None:
            R.n(key, 1, note="one participant")


# ---------------------------------------------------------------------------------------------
# VD27 mounting repeatability
# ---------------------------------------------------------------------------------------------
def _mount_repeat(ctx: Any, R: Any) -> None:
    import re

    from scipy.spatial.transform import Rotation

    keys = {"imu_mta": "mountRepeatJaw", "imu_cra": "mountRepeatHead"}
    if not any(k in R.numbers or f"{k}Max" in R.numbers for k in keys.values()):
        return
    from jtsmm.imu.mounting import MountingFitError, fit_session_slot

    folder = Path(ctx.config.data_dir) / "calibration_repeatability" / "recordings_imu"
    rx = re.compile(r"_(\d+)_\d{8}T\d{6}Z$")
    leaves = sorted((q for q in folder.iterdir() if (q / "session.h5").is_file()),
                    key=lambda q: int(rx.search(q.name).group(1)) if rx.search(q.name) else -1)
    stored = ctx.table("ref_cal_repeat", "imu_runs")
    for slot, key in keys.items():
        if key not in R.numbers and f"{key}Max" not in R.numbers:
            continue
        Rs, runs = [], []
        for leaf in leaves:
            try:
                Rs.append(np.asarray(fit_session_slot(leaf / "session.h5", slot,
                                                      strict=False).R_mount, float))
                runs.append(int(rx.search(leaf.name).group(1)))
            except MountingFitError:
                continue
        Rs = np.stack(Rs)
        U, _, Vt = np.linalg.svd(Rs.sum(axis=0))          # chordal mean
        Rm = U @ np.diag([1.0, 1.0, np.linalg.det(U @ Vt)]) @ Vt
        dev = np.degrees(Rotation.from_matrix(np.einsum("ji,njk->nik", Rm, Rs)).as_rotvec())
        ang = np.linalg.norm(dev, axis=1)
        s = stored[stored["slot"] == slot].set_index("run")
        diff = max(float(np.max(np.abs(dev[i] - s.loc[r, ["dev_x_deg", "dev_y_deg",
                                                            "dev_z_deg"]].to_numpy(float))))
                   for i, r in enumerate(runs))
        note = f"{slot}: {len(runs)} runs refitted; max |deviation - stored| {diff:.1e} deg"
        if key in R.numbers:
            R.value(key, float(np.sqrt(np.mean(ang ** 2))), note=note)
        if f"{key}Max" in R.numbers:
            R.value(f"{key}Max", float(np.max(ang)), note=note + "; largest run angle")


def _tip_repeat(ctx: Any, R: Any) -> None:
    import json
    import re

    keys = ("tipRepeatSd", "tipRepeatMax", "tipRepeatRmsMin", "tipRepeatRmsMax",
            "tipLengthMean", "tipTiltN", "tipTiltRho")
    if not any(k in R.numbers for k in keys):
        return
    from scipy.stats import spearmanr

    folder = Path(ctx.config.data_dir) / "calibration_repeatability" / "ct_recordings"
    tips, rms, res_all, tilt_all = [], [], [], []
    for leaf in sorted(q for q in folder.iterdir() if (q / "poses.json").is_file()):
        doc = json.loads((leaf / "poses.json").read_text())
        T = np.asarray(doc["poses_world_body"], float).reshape(-1, 4, 4)
        A = np.concatenate([np.concatenate([T[:, :3, :3], -np.broadcast_to(np.eye(3), (len(T), 3, 3))],
                                           axis=2)]).reshape(-1, 6)
        b = -T[:, :3, 3].reshape(-1)
        x, *_ = np.linalg.lstsq(A, b, rcond=None)
        tips.append(x[:3])
        # residual per pose: distance of the transformed tip from the pivot point
        r = np.linalg.norm(T[:, :3, :3] @ x[:3] + T[:, :3, 3] - x[3:], axis=1)
        rms.append(float(np.sqrt(np.mean(r ** 2))))
        # tilt from the run's mean orientation (chordal L2 mean: projection of the summed
        # rotation matrices onto SO(3))
        U, _, Vt = np.linalg.svd(T[:, :3, :3].sum(axis=0))
        Rm = U @ np.diag([1.0, 1.0, np.sign(np.linalg.det(U @ Vt))]) @ Vt
        cosang = (np.einsum("ij,nij->n", Rm, T[:, :3, :3]) - 1.0) / 2.0
        tilt = np.degrees(np.arccos(np.clip(cosang, -1.0, 1.0)))
        res_all.append(r)
        tilt_all.append(tilt)
    tips = np.asarray(tips)
    sd = tips.std(axis=0, ddof=1)
    note = f"{len(tips)} pivot runs refitted by an own least-squares pivot fit"
    if "tipRepeatSd" in R.numbers:
        R.value("tipRepeatSd", float(np.sqrt((sd ** 2).sum())), note=note)
    if "tipRepeatMax" in R.numbers:
        R.value("tipRepeatMax", float(np.linalg.norm(tips - tips.mean(axis=0), axis=1).max()),
                note=note + "; largest distance of a run's tip from the mean tip")
    if "tipRepeatRmsMin" in R.numbers:
        R.value("tipRepeatRmsMin", min(rms), note=note + "; smallest RMS residual of a run")
    if "tipRepeatRmsMax" in R.numbers:
        R.value("tipRepeatRmsMax", max(rms), note=note + "; largest RMS residual of a run")
    if "tipLengthMean" in R.numbers:
        R.value("tipLengthMean", float(np.linalg.norm(tips, axis=1).mean()),
                note=note + "; mean tip distance from the array frame")
    res, tilt = np.concatenate(res_all), np.concatenate(tilt_all)
    if "tipTiltN" in R.numbers:
        R.value("tipTiltN", float(res.size), note=note + "; poses over all runs")
    if "tipTiltRho" in R.numbers:
        R.value("tipTiltRho", float(spearmanr(tilt, res)[0]),
                note=note + "; Spearman of residual with tilt from the chordal mean")


def _durations(ctx: Any, R: Any) -> None:
    import h5py

    keys = [k for k in KEYS if k.startswith("dur") and k in R.numbers]
    for k in keys:
        flt = (R.numbers.get(k) or {}).get("filter") or {}
        pid, phase = flt.get("pid"), flt.get("phase")
        with h5py.File(_h5(ctx, pid), "r") as f:
            g = f["phases"]
            names = [n.decode() if isinstance(n, bytes) else str(n) for n in g["name"][()]]
            hit = [i for i, n in enumerate(names) if n == phase]
            assert len(hit) == 1, f"{k}: {len(hit)} phases named {phase} in {pid}"
            i = hit[0]
            d = (int(g["t_end_us"][i]) - int(g["t_start_us"][i])) * 1e-6
        R.value(k, d, note=f"{pid} {phase}: /phases of session.h5 read with h5py")


# ---------------------------------------------------------------------------------------------
# VD19 clock: drift (read) and the HAC standard errors (recomputed)
# ---------------------------------------------------------------------------------------------
def _clock(ctx: Any, R: Any) -> None:
    sync = ctx.table("ref_sync", "sync")
    for part, pid0 in PART.items():
        k = f"clockDrift{part}"
        if k in R.numbers:
            R.no_recompute(k, "a value stored per unit and only read with no aggregation: "
                              "the fine-fit clock drift of ref_sync (re-deriving it means "
                              "re-running the stage's robust fit)")
        ks = [x for x in (f"clockDriftSe{part}", f"clockOffsetSe{part}") if x in R.numbers]
        if not ks:
            continue
        pid = _pid(R, ks[0]) or pid0
        row = sync[sync["pid"] == pid].iloc[0]
        se_off, se_alpha, info = _clock_se(ctx, pid, row)
        if f"clockOffsetSe{part}" in R.numbers:
            R.value(f"clockOffsetSe{part}", se_off, rtol=1e-2, note=f"{pid}: {info}")
        if f"clockDriftSe{part}" in R.numbers:
            R.value(f"clockDriftSe{part}", se_alpha, rtol=1e-2, note=f"{pid}: {info}")


def _clock_per_hour(ctx: Any, R: Any) -> None:
    """``clockDriftMsHour*``: the drift in ppm times 3.6 (ms per hour), from the fine-fit clock
    of ``ref_sync`` read like ``clockDrift*`` (the conversion is recomputed, the drift read)."""
    sync = ctx.table("ref_sync", "sync")
    for part, pid0 in PART.items():
        k = f"clockDriftMsHour{part}"
        if k not in R.numbers:
            continue
        pid = _pid(R, k) or pid0
        alpha = float(sync[sync["pid"] == pid].iloc[0]["alpha_ppm"])
        R.value(k, alpha * 1e-6 * 3600 * 1e3, note=f"{pid}: {alpha:.3f} ppm x 3600 s x 1000")


SYNC_EXPOSURE_S = 0.012     # frame time = trigger + exposure / 2
SYNC_SIGMA0 = (0.3, math.radians(0.15))   # initial residual scales of the fine fit (mm, rad)
SYNC_GATE = 10.0            # frames beyond 10 sigma are gated
SYNC_MARGIN_S = 0.0025
SYNC_HT = 2e-4              # central-difference step of the time derivative (s)


class _QSpline:
    """Qualisys pose interpolant per run of valid frames (>= 4): cubic spline of the
    positions, scipy RotationSpline of the rotations; NaN outside the runs."""

    def __init__(self, t: np.ndarray, T: np.ndarray) -> None:
        from scipy.interpolate import CubicSpline
        from scipy.spatial.transform import Rotation, RotationSpline

        ok = np.isfinite(T.reshape(len(T), -1)).all(axis=1)
        e = np.diff(np.r_[0, ok.astype(int), 0])
        self.runs = []
        for a, b in zip(np.flatnonzero(e == 1), np.flatnonzero(e == -1)):
            if b - a >= 4:
                self.runs.append((t[a], t[b - 1], CubicSpline(t[a:b], T[a:b, :3, 3], axis=0),
                                  RotationSpline(t[a:b], Rotation.from_matrix(T[a:b, :3, :3]))))
        self.t0 = np.array([r[0] for r in self.runs])
        self.t1 = np.array([r[1] for r in self.runs])

    def _run(self, tq: np.ndarray) -> np.ndarray:
        return np.searchsorted(self.t0, tq, "right") - 1

    def covered(self, tq: np.ndarray, margin: float) -> np.ndarray:
        k = self._run(tq)
        kk = np.clip(k, 0, None)
        return (k >= 0) & (tq >= self.t0[kk] + margin) & (tq <= self.t1[kk] - margin)

    def __call__(self, tq: np.ndarray) -> np.ndarray:
        out = np.full((len(tq), 4, 4), np.nan)
        k = self._run(tq)
        kk = np.clip(k, 0, None)
        inside = (k >= 0) & (tq >= self.t0[kk]) & (tq <= self.t1[kk])
        for run in np.unique(k[inside]):
            sel = inside & (k == run)
            _, _, ps, rs = self.runs[run]
            out[sel, :3, 3] = ps(tq[sel])
            out[sel, :3, :3] = rs(tq[sel]).as_matrix()
            out[sel, 3] = (0.0, 0.0, 0.0, 1.0)
        return out


def _whitened(P: np.ndarray, Q: np.ndarray, sp: float, sr: float) -> np.ndarray:
    from scipy.spatial.transform import Rotation

    dp = (P[:, :3, 3] - Q[:, :3, 3]) / sp
    D = np.einsum("nji,njk->nik", Q[:, :3, :3], P[:, :3, :3])
    dr = np.full((len(P), 3), np.nan)
    ok = np.isfinite(D.reshape(len(D), -1)).all(axis=1) & np.isfinite(dp).all(axis=1)
    dr[ok] = Rotation.from_matrix(D[ok]).as_rotvec() / sr
    dp[~ok] = np.nan
    return np.hstack([dp, dr])


def _hac_var(u: np.ndarray) -> tuple[float, int]:
    """Newey-West variance of sum(u): Bartlett weights 1 - l/(L+1); L = the Andrews AR(1)
    plug-in ceil(1.1447 (a n)^(1/3)), a = 4 rho^2 / ((1-rho)^2 (1+rho)^2), rho = lag-1
    autocorrelation clipped to [0, 0.97], at least floor(4 (n/100)^(2/9)), at most n - 1."""
    n = u.size
    x = u - u.mean()
    den = float(x @ x)
    rho = float(np.clip(float(x[1:] @ x[:-1]) / den, 0.0, 0.97)) if den > 0 else 0.0
    a = 4 * rho ** 2 / ((1 - rho) ** 2 * (1 + rho) ** 2)
    L = int(min(max(math.ceil(1.1447 * (a * n) ** (1 / 3)), math.floor(4 * (n / 100) ** (2 / 9))),
                n - 1))
    v = float(u @ u) + sum(2.0 * (1.0 - l / (L + 1.0)) * float(u[l:] @ u[:-l])
                           for l in range(1, L + 1))
    return max(v, 0.0), L


def _clock_se(ctx: Any, pid: str, row: pd.Series) -> tuple[float, float, str]:
    import h5py
    from scipy.spatial.transform import Rotation

    from biomech.io.reference import read_qtm_mat          # data loading only
    from biomech.validation.stages import (load_reference, participant_reference,
                                           reference_path)

    def pose(r: pd.Series) -> np.ndarray:
        T = np.eye(4)
        T[:3, :3] = Rotation.from_rotvec(np.radians([r["rx_deg"], r["ry_deg"],
                                                     r["rz_deg"]])).as_matrix()
        T[:3, 3] = [r["tx_mm"], r["ty_mm"], r["tz_mm"]]
        return T

    if str(row.get("clock_primary", "ct")) != "ct":
        raise ValueError(f"{pid}: clock_primary {row.get('clock_primary')} (recipe handles ct)")
    reg = ctx.table("ref_sync", "registration")
    reg = reg[reg["pid"] == pid].set_index("transform")
    X, Y = pose(reg.loc["X"]), pose(reg.loc["Y_CT"])
    win = ctx.table("ref_sync", "windows")
    win = win[(win["pid"] == pid) & (win["role"] == "fit")]
    doc = load_reference(reference_path(ctx.config, "reference.yaml"))
    qtm = read_qtm_mat(participant_reference(doc, pid, Path(ctx.session_path(pid)))["qtm_mat"])
    Qs = _QSpline(np.asarray(qtm.t_s, float), np.asarray(qtm.pose("CT"), float))
    with h5py.File(_h5(ctx, pid), "r") as h:
        tS = h["optical/t_master_us"][:].astype(np.float64) * 1e-6 + 0.5 * SYNC_EXPOSURE_S
        S = h["optical/pose_ct"][:].astype(np.float64)
    c, a, t_ref = float(row["offset_s"]), float(row["alpha_ppm"]) * 1e-6, float(row["t_ref_s"])

    def to_q(t: np.ndarray) -> np.ndarray:
        return t + c + a * (t - t_ref)

    valid = np.isfinite(S.reshape(len(S), -1)).all(axis=1)
    in_win = np.zeros(len(tS), bool)
    for w in win.itertuples():
        in_win |= (tS >= w.t0_s) & (tS <= w.t1_s)
    # the fit's per-body robust scale, re-estimated at the stored solution: median residual
    # norm / 1.538 of the frames inside the 10-sigma gate (iterated to its fixed point)
    idx = np.flatnonzero(in_win & valid)
    idx = idx[Qs.covered(to_q(tS[idx]), SYNC_MARGIN_S)]
    P, Q = X @ S[idx] @ Y, Qs(to_q(tS[idx]))
    ep = np.linalg.norm(P[:, :3, 3] - Q[:, :3, 3], axis=1)
    er = np.linalg.norm(Rotation.from_matrix(
        np.einsum("nji,njk->nik", Q[:, :3, :3], P[:, :3, :3])).as_rotvec(), axis=1)
    sp, sr = SYNC_SIGMA0
    for _ in range(50):
        keep = (ep / sp <= SYNC_GATE) & (er / sr <= SYNC_GATE)
        nsp = max(float(np.median(ep[keep])) / 1.538, 0.2 * SYNC_SIGMA0[0])
        nsr = max(float(np.median(er[keep])) / 1.538, 0.2 * SYNC_SIGMA0[1])
        if nsp == sp and nsr == sr:
            break
        sp, sr = nsp, nsr
    # per fit window: Gauss-Newton step in the clock offset, HAC SE of the step
    tc, lag, se, info = [], [], [], []
    for w in win.itertuples():
        sel = np.flatnonzero((tS >= w.t0_s) & (tS <= w.t1_s) & valid)
        tq = to_q(tS[sel])
        ok = Qs.covered(tq, SYNC_MARGIN_S + SYNC_HT)
        sel, tq = sel[ok], tq[ok]
        P = X @ S[sel] @ Y
        r = _whitened(P, Qs(tq), sp, sr)
        j = (_whitened(P, Qs(tq + SYNC_HT), sp, sr)
             - _whitened(P, Qs(tq - SYNC_HT), sp, sr)) / (2 * SYNC_HT)
        g = (np.isfinite(r).all(axis=1) & np.isfinite(j).all(axis=1)
             & (np.linalg.norm(r[:, :3], axis=1) <= SYNC_GATE)
             & (np.linalg.norm(r[:, 3:], axis=1) <= SYNC_GATE))
        r, j = r[g], j[g]
        jj = float(np.sum(j * j))
        d = -float(np.sum(j * r)) / jj
        hv, L = _hac_var(np.sum(j * (r + d * j), axis=1))
        tc.append(float(np.mean(tS[sel][g])) - t_ref)
        lag.append(d * 1e3)
        se.append(math.sqrt(hv) / jj * 1e3)
        info.append(f"{w.window} n={len(r)} L={L} se={se[-1]:.3f} ms")
    # weighted line of the window offsets over time (known SEs)
    A = np.c_[np.ones(len(tc)), np.asarray(tc)]
    W = 1.0 / np.asarray(se) ** 2
    cov = np.linalg.inv((A * W[:, None]).T @ A)
    note = (f"sigma re-estimated {sp:.3f} mm / {math.degrees(sr):.3f} deg; " + "; ".join(info)
            + "; rtol 1e-2: sigma is not stored, a 0.5 % change of sigma moves the SE by up to "
              "0.5 % through frames crossing the 10-sigma gate")
    return math.sqrt(cov[0, 0]), math.sqrt(cov[1, 1]) * 1e3, note


# ---------------------------------------------------------------------------------------------
# VD40 sEMG stamp scatter (polled data-ready line), recounted from the session files
# ---------------------------------------------------------------------------------------------
def _emg_stamps(ctx: Any, R: Any) -> None:
    """Own count: a missed data-ready event is an interval that, with the next one, spans at
    least 2.5 nominal periods while itself exceeding 1.5 periods; every other interval enters
    the scatter (SD, P99.9 and maximum of the deviation from the median)."""
    import h5py

    keys = [k for k in KEYS if k.startswith("emgStamp") and k in R.numbers]
    if not keys:
        return
    per: dict[str, dict[str, float]] = {}
    for part, pid in PART.items():
        with h5py.File(_h5(ctx, pid), "r") as h:
            t = h["emg"]["t_master_us"][:].astype(np.int64)
        d = np.diff(t).astype(float)
        med = float(np.median(d))
        nxt = np.append(d[1:], med)
        missed = (d > 1.5 * med) & (d + nxt >= 2.5 * med)
        keep = d[(d > 0) & ~missed]
        dev = np.abs(keep - med)
        per[part] = {"sd": float(np.sqrt(np.mean((keep - keep.mean()) ** 2))),
                     "p999": float(np.percentile(dev, 99.9)), "max": float(dev.max()),
                     "n": int(keep.size), "missed": int(missed.sum())}
    for k in keys:
        if k == "emgStampMax":
            R.value(k, max(v["max"] for v in per.values()),
                    note="largest deviation over both takes, own count from the session files")
            R.n(k, len(per), note="takes")
            continue
        part = "PTwo" if k.endswith("PTwo") else "POne"
        v = per[part]
        R.value(k, v["sd"] if "Sd" in k else v["p999"],
                note=f"{PART[part]}: {v['n']} intervals, {v['missed']} missed data-ready "
                     f"event(s) excluded, own count from the session file")


# ---------------------------------------------------------------------------------------------
# VD19 sensitivity: re-score with the sliding-window time models
# ---------------------------------------------------------------------------------------------
def _clock_rescore(ctx: Any, R: Any) -> None:
    rob = ctx.table("ref_kinematics", "robustness")
    groups = {"Mm": ("incisor_rms_mm", "incisor_dyn_rms_mm", "incisor_aligned_rms_mm"),
              "Deg": ("rot_rms_deg", "rot_aligned_rms_deg")}
    for suffix, cols in groups.items():
        key = f"clockRescoreMax{suffix}PTwo"
        pid = _pid(R, key) or PART["PTwo"]
        rows = rob[(rob["pid"] == pid) & (rob["factor"] == "clock")]
        base = rows[rows["variant"] == "ct"]
        if len(base) != 1:
            R.value(key, math.nan, note=f"{pid}: no unique ct row")
            continue
        worst, which = 0.0, ""
        for _, r in rows[rows["variant"].isin(["sliding_omega", "sliding_pose"])].iterrows():
            for c in cols:
                d = abs(float(r[c]) - float(base.iloc[0][c]))
                if d > worst:
                    worst, which = d, f"{r['variant']} {c}"
        R.value(key, worst, note=f"{pid}: largest |variant - ct| ({which})")
