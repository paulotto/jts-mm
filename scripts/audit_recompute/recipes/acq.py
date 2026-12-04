# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J32 A3 recipes: the JNER data-quality numbers (acquisition, calibration check, cohort flow,
data at a glance, mains share, electrode impedance).

Each value is re-derived here from the stored per-participant tables of the frozen store
(``acquisition:*``, ``qc:emg``, ``qc:emg_check``, ``kinematics:cycles``, ``timing:onsets``),
the cohort-level tables that hold per-draw / per-pair rows (``acquisition_cohort:cross_test``,
``sensitivity_draws``, ``sensitivity_rom``), the audit file of J21
(``audit/cal_fit_residual_<snap>.parquet``, sha256 checked against its json) and the
snapshot's ``cohort.yaml``. The definitions follow ``biomech.qc.acquisition_cohort``,
``biomech.qc.impedance.summary`` and the derived tables ``cal_check``, ``cohort_flow``,
``data_glance`` and ``mains_share_counts`` (``biomech.viz.derived_dataset``); none of these
functions is imported or called.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from recipes._common import median, pct_linear

KEYS = [
    # acquisition_cohort:sensitivity_summary
    "calSensRom", "calSensSnapRom", "calSensTraj",
    # acquisition_cohort:summary
    "acqBurstMax", "acqBurstSingle", "acqCalDistinct", "acqCalStored", "acqDays",
    "acqDropRate", "acqEpiForeignMin", "acqEpiOwnMax", "acqFrames", "acqImuLag",
    "acqImuLagExcess", "acqImuLagOutliers", "acqImuLagQOne", "acqImuLagQThree",
    "acqResidRms", "acqResidTasksMax", "acqSpanDays",
    # derived:cal_check
    "acqCalEarlyN", "acqCalSharedN", "acqCalStoredFromDay", "calFitConsistentN",
    "calFitEarlyMaxCra", "calFitEarlyMinCra", "calFitFlaggedN", "calFitForeignMinCra",
    "calFitForeignMinMta", "calFitLateMaxCra", "calFitLateMinCra", "calFitOwnMaxCra",
    "calFitOwnMaxMta", "calFitReproDevCra", "calFitReproDevMta",
    # derived:cohort_flow
    "cohortExcludedOutsideProtocol", "cohortRecorded",
    # derived:data_glance
    "dataCTwoChannelCycles", "dataCTwoUsable", "dataCTwoUsableShare",
    "dataCyclesChewingMedian", "dataCyclesLaterotrusionMedian", "dataCyclesOpenCloseMedian",
    "dataCyclesProtrusionMedian",
    # derived:mains_share_counts
    "mainsCleanMax", "mainsRawMax",
    # qc_cohort:impedance
    "impDropNegative",
    # qc:imu_intervals
    "imuRateQuat", "imuRateAccel",
    # derived:imu_stamps (D38 / D39), recounted from the session files
    "acqImuQuatDelivered", "acqImuQuatDeliveredMin", "acqImuQuatDeliveredMax",
    "acqImuAccelDelivered", "acqImuStampBackQuatMin", "acqImuStampBackQuatMax",
    "acqImuStampBackAccelMin", "acqImuStampBackAccelMax", "acqImuStampMinInterval",
    "acqImuStampOriMedian", "acqImuStampOriPMax", "acqImuStampOriMax",
]

LAG_OUTLIER_MS = 5.0     # X11 / an20: a take's IMU lag more than 5 ms above the cohort median
OPENING_MUSCLES = ("digastric_l", "digastric_r")   # the jaw openers of C2 (an03)


def _per_participant(ctx: Any, stage: str, table: str) -> pd.DataFrame:
    return ctx.table(stage, table).copy()


def _day_index(rec: pd.DataFrame) -> dict[str, int]:
    """Recording day 1, 2, ... of each participant (distinct dates in calendar order)."""
    dates = sorted(set(rec["date"].astype(str)))
    idx = {d: i + 1 for i, d in enumerate(dates)}
    return {str(p): idx[str(d)] for p, d in zip(rec["pid"], rec["date"])}


def _stored_calibrations(ctx: Any) -> tuple[pd.DataFrame, dict[str, str]]:
    """Takes that stored their calibration (per-participant ``acquisition:calibration``) in
    recording order, and the label A, B, ... of each take's calibration by first use."""
    cal = _per_participant(ctx, "acquisition", "calibration")
    rec = _per_participant(ctx, "acquisition", "recording")
    st = cal[cal["stored"].astype("boolean").fillna(False).astype(bool)]
    st = st.merge(rec[["pid", "recording_utc"]], on="pid").sort_values("recording_utc")
    lab_of_key: dict[str, str] = {}
    labels: dict[str, str] = {}
    for pid, key in zip(st["pid"], st["cal_key"]):
        if key not in lab_of_key:
            lab_of_key[key] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[len(lab_of_key)]
        labels[str(pid)] = lab_of_key[key]
    return st, labels


# -- acquisition_cohort:summary -----------------------------------------------------------------
def _summary(ctx: Any, R: Any) -> None:
    cams = _per_participant(ctx, "acquisition", "cameras")
    rec = _per_participant(ctx, "acquisition", "recording")
    lag = _per_participant(ctx, "acquisition", "lag")

    # recording days: distinct dates; span first to last day inclusive
    dates = pd.to_datetime(sorted(set(rec["date"].astype(str))))
    R.value("acqDays", len(dates))
    R.value("acqSpanDays", (dates.max() - dates.min()).days + 1)

    # frames of both cameras over all takes
    R.value("acqFrames", int(np.sum(cams["n_frames"].to_numpy(np.int64))))
    # pooled drop rate: all dropped frames over all triggers of regular operation
    R.value("acqDropRate", 100.0 * float(cams["dropped"].sum())
            / float(cams["regular_triggers"].sum()))
    # longest run of consecutive drops; share of single-frame drop events (pooled events)
    R.value("acqBurstMax", float(cams["burst_max"].max()))
    singles = np.round(cams["burst_single_frac"].to_numpy(float)
                       * cams["n_bursts"].to_numpy(float))
    R.value("acqBurstSingle", 100.0 * singles.sum() / cams["n_bursts"].to_numpy(float).sum(),
            note="single-frame events per stream = round(frac x n_bursts), pooled over streams")
    # camera time base: RMS pooled over all residuals of all streams (n-weighted mean square)
    n = cams["resid_n"].to_numpy(float)
    rms = cams["resid_rms_us"].to_numpy(float)
    R.value("acqResidRms", math.sqrt(float(np.sum(n * rms ** 2) / np.sum(n))))
    R.value("acqResidTasksMax", float(np.nanmax(cams["resid_tasks_max_us"].to_numpy(float))))

    # IMU-to-camera lag over the takes (median, quartiles type 7)
    v = lag["lag_ms"].to_numpy(float)
    v = v[np.isfinite(v)]
    med = median(v)
    R.value("acqImuLag", med)
    R.n("acqImuLag", int(v.size))
    R.value("acqImuLagQOne", pct_linear(v, 25))
    R.value("acqImuLagQThree", pct_linear(v, 75))
    thr = _lag_threshold(ctx)
    out, rest = v[v > med + thr], v[v <= med + thr]
    R.value("acqImuLagOutliers", int(out.size))
    R.value("acqImuLagExcess", median(out) - median(rest) if out.size else math.nan)

    # stereo calibration: stored takes, distinct calibrations, cross test own / foreign
    st, labels = _stored_calibrations(ctx)
    R.value("acqCalStored", len(st))
    R.value("acqCalDistinct", len(set(st["cal_key"])))
    cross = ctx.table("acquisition_cohort", "cross_test")
    own = np.array([labels[str(p)] == str(c) for p, c in zip(cross["pid"],
                                                              cross["calibration"])])
    e = cross["epipolar_median_px"].to_numpy(float)
    R.value("acqEpiOwnMax", float(e[own].max()),
            note="own/foreign re-derived from cal_key; per-pair epipolar medians as stored")
    R.value("acqEpiForeignMin", float(e[~own].min()),
            note="own/foreign re-derived from cal_key; per-pair epipolar medians as stored")


def _lag_threshold(ctx: Any) -> float:
    p = (ctx.config.stages or {}).get("acquisition_cohort") or {}
    return float(p.get("lag_outlier_ms", LAG_OUTLIER_MS))


# -- acquisition_cohort:sensitivity_summary ------------------------------------------------------
def _sensitivity(ctx: Any, R: Any) -> None:
    d = ctx.table("acquisition_cohort", "sensitivity_draws")
    r = ctx.table("acquisition_cohort", "sensitivity_rom")
    rs = r[r["scenario"] == "snapshot"]
    d = d[d["scenario"] == "expected"]
    r = r[r["scenario"] == "expected"]
    R.value("calSensSnapRom", pct_linear(np.abs(rs["d_rom_mm"].to_numpy(float)), 95),
            note=f"P95 of |dROM|, single-snapshot scatter, over {len(rs)} draws x takes x tasks")
    R.value("calSensTraj", median(d["traj_rms_mm"].to_numpy(float)),
            note=f"median over {len(d)} draws x takes")
    R.value("calSensRom", pct_linear(np.abs(r["d_rom_mm"].to_numpy(float)), 95),
            note=f"P95 of |dROM| over {len(r)} draws x takes x tasks")


# -- derived:cal_check ---------------------------------------------------------------------------
def _cal_check(ctx: Any, R: Any) -> None:
    rec = _per_participant(ctx, "acquisition", "recording")
    cal = _per_participant(ctx, "acquisition", "calibration")
    day = _day_index(rec)
    stored = cal["stored"].astype("boolean").fillna(False).astype(bool).to_numpy()
    late = set(cal["pid"][stored].astype(str))
    R.value("acqCalStoredFromDay", min(day[p] for p in late))
    R.value("acqCalEarlyN", int(len(cal) - len(late)))
    keys = cal.loc[stored, "cal_key"]
    counts = keys.value_counts()
    R.value("acqCalSharedN", int(sum(c for c in counts if c > 1)))

    snap = str(getattr(ctx.config, "snapshot", "") or "live")
    from biomech.results import audit as AU   # the verified audit-file reader (J33 B3)

    f = AU.verified(ctx.config, f"cal_fit_residual_{snap}.parquet")
    meta = AU.read_json(ctx.config, f"cal_fit_residual_{snap}.json")
    sha_ok = hashlib.sha256(f.read_bytes()).hexdigest() == meta.get("sha256")
    d = pd.read_parquet(f)
    snap_ok = meta.get("snapshot") == snap and set(d["snapshot"].astype(str)) == {snap}
    ok = sha_ok and snap_ok
    note = (f"audit file sha256 {'matches' if sha_ok else 'DIFFERS from'} its json, "
            f"snapshot {'= ' + snap if snap_ok else 'MISMATCH'}")
    keymap = {"cra": ("Cra", "calFitEarlyMinCra", "calFitEarlyMaxCra", "calFitLateMinCra",
                      "calFitLateMaxCra", "calFitOwnMaxCra", "calFitForeignMinCra",
                      "calFitReproDevCra"),
              "mta": ("Mta", None, None, None, None, "calFitOwnMaxMta",
                      "calFitForeignMinMta", "calFitReproDevMta")}
    for body, (_, kemin, kemax, klmin, klmax, kown, kfor, krep) in keymap.items():
        s = d[(d["part"] == "stored") & (d["body"] == body)]
        s = dict(zip(s["pid"].astype(str), s["median_mm"].astype(float)))
        c = d[(d["part"] == "cross") & (d["body"] == body)]
        early = np.array([v for p, v in s.items() if p not in late])
        late_v = np.array([v for p, v in s.items() if p in late])
        own_m = c["own"].astype(bool).to_numpy()
        own = dict(zip(c["pid"][own_m].astype(str), c["median_mm"][own_m].astype(float)))
        own_max = max(own.values())
        foreign_min = float(c["median_mm"][~own_m].min())
        dev = max(abs(100.0 * (own[p] / s[p] - 1.0)) for p in own)

        def put(k: str | None, v: float) -> None:
            if k:
                R.value(k, v if ok else math.nan, note=note)

        put(kemin, float(early.min()))
        put(kemax, float(early.max()))
        put(klmin, float(late_v.min()))
        put(klmax, float(late_v.max()))
        put(kown, own_max)
        put(kfor, foreign_min)
        put(krep, dev)
        if body == "cra":
            sep = foreign_min > own_max
            put("calFitConsistentN", int(np.sum(early <= own_max)) if sep else math.nan)
            put("calFitFlaggedN", int(np.sum(early > foreign_min)) if sep else math.nan)


# -- derived:cohort_flow -------------------------------------------------------------------------
def _cohort_flow(ctx: Any, R: Any) -> None:
    doc = yaml.safe_load(Path(ctx.config.cohort_path).read_text(encoding="utf-8")) or {}
    rows = list(doc.get("participants") or [])
    R.value("cohortRecorded", len(rows), note=f"participants of {Path(ctx.config.cohort_path).name}")
    outside = [r for r in rows if r.get("age") is not None and int(r["age"]) < 18]
    excluded = [r for r in outside if r.get("include", True) is False]
    R.value("cohortExcludedOutsideProtocol", len(excluded),
            note="participants the manifest excludes by its age rule (not the flag)")


def _reported_pids(ctx: Any) -> list[str]:
    doc = yaml.safe_load(Path(ctx.config.cohort_path).read_text(encoding="utf-8")) or {}
    return [str(r["pid"]) for r in doc.get("participants") or [] if r.get("include", True)]


# -- derived:data_glance -------------------------------------------------------------------------
def _data_glance(ctx: Any, R: Any) -> None:
    pids = _reported_pids(ctx)
    cyc = ctx.table("kinematics", "cycles")
    cyc = cyc[cyc["ok"].astype(bool)]
    for task, key in (("open_close", "dataCyclesOpenCloseMedian"),
                      ("protrusion_retrusion", "dataCyclesProtrusionMedian"),
                      ("left_right", "dataCyclesLaterotrusionMedian"),
                      ("chewing", "dataCyclesChewingMedian")):
        g = cyc[cyc["task"] == task]
        per = [int((g["pid"].astype(str) == p).sum()) for p in pids]
        R.value(key, median(per), note=f"valid cycles of {len(pids)} reported participants")
    on = ctx.table("timing", "onsets")
    sel = on[(on["detector"] == "tkeo") & (on["rule"] == "first")
             & (on["direction"] == "opening") & on["muscle"].isin(OPENING_MUSCLES)]
    u = sel["usable"].astype(bool).to_numpy()
    R.value("dataCTwoChannelCycles", int(u.size))
    R.value("dataCTwoUsable", int(u.sum()))
    R.value("dataCTwoUsableShare", 100.0 * u.sum() / u.size,
            note="pooled over channel-cycles, in percent")


# -- derived:mains_share_counts ------------------------------------------------------------------
def _mains(ctx: Any, R: Any) -> None:
    q = ctx.table("qc", "emg")
    raw = q["mains_share_raw"].to_numpy(float)
    clean = q["mains_share_clean"].to_numpy(float)
    n = int(q["pid"].nunique())
    R.value("mainsRawMax", float(np.nanmax(raw)), note="largest over participants x channels")
    R.n("mainsRawMax", n)
    R.value("mainsCleanMax", float(np.nanmax(clean)), note="largest over participants x channels")
    R.n("mainsCleanMax", n)


# -- qc_cohort:impedance -------------------------------------------------------------------------
def _impedance(ctx: Any, R: Any) -> None:
    scale = ((ctx.config.stages or {}).get("qc_cohort") or {}).get("impedance_scale")
    chk = ctx.table("qc", "emg_check")
    if scale:   # the B1 bench erratum is off in the frozen config; refuse rather than guess
        R.value("impDropNegative", math.nan, note=f"impedance_scale set ({scale}): not handled")
        return
    neg = 0
    for _pid, g in chk.groupby("pid"):
        first = g[g["order"] == 1].set_index("muscle")["z_kohm"]
        second = g[g["order"] == 2].set_index("muscle")["z_kohm"]
        dd = (second - first.reindex(second.index)).to_numpy(float)
        dd = dd[np.isfinite(dd)]
        if dd.size and median(dd) < 0:
            neg += 1
    R.value("impDropNegative", neg,
            note="participants whose median paired |Z| change (2nd minus 1st take) < 0")


def _imu_rates(ctx: Any, R: Any) -> None:
    """Achieved IMU sample rates: median over the participants and both IMUs of the stored
    rate per stream (``qc:imu_intervals``)."""
    t = _per_participant(ctx, "qc", "imu_intervals")
    for key, streams in (("imuRateQuat", ("MTA quat", "CRA quat")),
                         ("imuRateAccel", ("MTA accel", "CRA accel"))):
        g = t[t["stream"].isin(streams)]
        v = g["rate_hz"].to_numpy(float)
        R.value(key, median(v), note=f"median of {v.size} rows (participants x IMU)")
        R.n(key, int(g["pid"].nunique()))


def _imu_stamps(ctx: Any, R: Any) -> None:
    """D38 / D39 from the motion-take session file of every reported participant, without
    ``scripts/audit_recompute/imu_stamps.py`` or ``jtsmm.imu.batch``: per IMU (jaw = ``imu_mta``,
    head = ``imu_cra``) and stream the share of backward stamp intervals, the most negative
    interval and the delivered rate (reports - 1 over the stamp span); for the jaw orientation
    the angle between the sorted, de-duplicated stream and the same stream with both samples of
    every backward interval removed, on a 200-Hz SLERP grid (scipy Rotation / Slerp), its
    99.9th percentile and maximum. Aggregates as the macros declare (median / min / max over
    the rows); n = participants."""
    import h5py
    from scipy.spatial.transform import Rotation, Slerp

    if not any(k.startswith("acqImuStamp") or k.startswith(("acqImuQuatDeliv",
               "acqImuAccelDeliv")) for k in R.numbers):
        return

    def uniq(t: np.ndarray, q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        order = np.argsort(t, kind="stable")
        t, q = t[order], q[order]
        keep = np.r_[True, np.diff(t) > 0]
        return t[keep], q[keep]

    def slerp(t: np.ndarray, q: np.ndarray, grid: np.ndarray) -> Any:
        rot = Rotation.from_quat(np.c_[q[:, 1:], q[:, :1]])     # stored w, x, y, z
        return Slerp(t.astype(float), rot)(grid)

    rows = []
    for pid in ctx.pids():
        d = ctx.session_path(pid)
        f = Path(d) / "session.h5" if d is not None else None
        if f is None or not f.is_file():
            continue
        with h5py.File(f, "r") as h:
            for slot, imu in (("imu_mta", "jaw"), ("imu_cra", "head")):
                if slot not in h:
                    continue
                for stream in ("quat", "accel"):
                    t = h[slot][f"t_master_us_{stream}"][:].astype(np.int64)
                    dt = np.diff(t)
                    if dt.size == 0:
                        continue
                    row = {"pid": pid, "imu": imu, "stream": stream,
                           "back": 100.0 * np.count_nonzero(dt < 0) / dt.size,
                           "min_iv": dt.min() / 1000.0,
                           "rate": (t.size - 1) / ((t.max() - t.min()) * 1e-6)}
                    if imu == "jaw" and stream == "quat":
                        q = h[slot]["quat"][:].astype(np.float64)
                        drop = np.zeros(t.size, bool)
                        b = np.flatnonzero(dt < 0)
                        drop[b] = drop[b + 1] = True
                        ta, qa = uniq(t, q)
                        tb, qb = uniq(t[~drop], q[~drop])
                        grid = np.arange(max(ta[0], tb[0]), min(ta[-1], tb[-1]), 1e6 / 200.0)
                        ang = np.degrees((slerp(ta, qa, grid).inv()
                                          * slerp(tb, qb, grid)).magnitude())
                        row.update(p999=float(np.percentile(ang, 99.9)), amax=float(ang.max()))
                    rows.append(row)
    df = pd.DataFrame(rows)
    if df.empty:
        return
    quat, acc = df[df.stream == "quat"], df[df.stream == "accel"]
    jaw = quat[quat.imu == "jaw"]
    spec = {
        "acqImuQuatDelivered": (quat, "rate", median), "acqImuQuatDeliveredMin": (quat, "rate", np.min),
        "acqImuQuatDeliveredMax": (quat, "rate", np.max), "acqImuAccelDelivered": (acc, "rate", median),
        "acqImuStampBackQuatMin": (quat, "back", np.min), "acqImuStampBackQuatMax": (quat, "back", np.max),
        "acqImuStampBackAccelMin": (acc, "back", np.min), "acqImuStampBackAccelMax": (acc, "back", np.max),
        "acqImuStampMinInterval": (df, "min_iv", np.min), "acqImuStampOriMedian": (jaw, "p999", median),
        "acqImuStampOriPMax": (jaw, "p999", np.max), "acqImuStampOriMax": (jaw, "amax", np.max)}
    for key, (g, col, fn) in spec.items():
        if key not in R.numbers:
            continue
        v = g[col].to_numpy(float)
        R.value(key, float(fn(v)), note=f"{v.size} rows (participants x IMU) from session.h5")
        R.n(key, int(g["pid"].nunique()))


def run(ctx: Any, R: Any) -> None:
    _imu_stamps(ctx, R)
    _imu_rates(ctx, R)
    _summary(ctx, R)
    _sensitivity(ctx, R)
    _cal_check(ctx, R)
    _cohort_flow(ctx, R)
    _data_glance(ctx, R)
    _mains(ctx, R)
    _impedance(ctx, R)
