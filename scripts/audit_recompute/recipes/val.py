# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 recipes: numbers of the systems paper (IEEE Sensors), from the frozen validation store.

* ``frameIntervalSd*``: the SD of the JTS-MM camera-frame intervals that are not longer than
  1.5 x the median interval, re-derived from the frame times stored by ``ref_kinematics``
  (``arrays.npz`` ``t_s``), population SD as in the method text (val_table_methods).
* ``imuQuatRate*``: the achieved orientation rate of each IMU, 1 / median interval of the
  session's ``t_master_us_quat`` stamps, read here from the session files (h5py), and the mean
  over the two takes. The recipe also notes the count-based rate (reports / span), which the
  BNO085's mixed 2.5 / 5 ms intervals above 200 Hz make lower than 1 / median (J39.1).
* ``imu*Delivered*`` (VD38): the delivered rate of each IMU stream, (reports - 1) / (last -
  first stamp), from the session files, smallest and largest over the two takes and both IMUs.
* ``ladderJtsmm*``: the trueness of the printed length artifact, the mean over the steps of
  (distance between the static means of neighbouring slots - nominal step) with its
  two-sided 95 % t interval, re-derived from the per-slot static means
  (``ref_trueness`` ``slots.parquet`` ``mean_[xyz]_mm``), not from its ``step_dev_mm`` column.
* ``refHeadHeight*`` (VD31, 2026-11-24): the smallest height of the triangle of the three
  Qualisys head-array markers, from the raw marker trajectories and the head-body pose of
  the QTM export: the markers in the body frame, R^T (p - t), their median over the frames
  with the pose and all three markers (the template), and twice the area over the longest
  side. The note adds the same height from the medians of the per-frame inter-marker
  distances (label-free), a cross-check of the definition.

None of the pipeline functions (``biomech.validation.diagnostics.frame_timing``,
``biomech.validation.trueness``, ``biomech.viz.derived_systems.recorder``) is imported.
"""

from __future__ import annotations

from typing import Any

import numpy as np

KEYS = ["frameIntervalSdPOne", "frameIntervalSdPTwo", "frameIntervalSdUmPOne", "frameIntervalSdUmPTwo", "frameIntervalSdMean",
        "imuQuatRateJawPOne", "imuQuatRateJawPTwo", "imuQuatRateJawMean",
        "imuQuatRateHeadPOne", "imuQuatRateHeadPTwo", "imuQuatRateHeadMean",
        "imuQuatDeliveredMin", "imuQuatDeliveredMax",
        "imuAccelDeliveredMin", "imuAccelDeliveredMax",
        "ladderJtsmmFrontalFar", "ladderJtsmmFrontalNear",
        "ladderJtsmmLateralFar", "ladderJtsmmLateralNear",
        "refHeadHeightPOne", "refHeadHeightPTwo"]

LONG_FACTOR = 1.5          # intervals longer than this x median are dropped frames
SLOT = {"Jaw": "imu_mta", "Head": "imu_cra"}


def _pid(R: Any, key: str) -> str | None:
    return ((R.numbers.get(key) or {}).get("filter") or {}).get("pid")


def run(ctx: Any, R: Any) -> None:
    _frame_sd(ctx, R)
    _imu_rates(ctx, R)
    _imu_delivered(ctx, R)
    _ladder(ctx, R)
    _head_height(ctx, R)


def _head_height(ctx: Any, R: Any) -> None:
    from pathlib import Path

    from biomech.io.reference import read_qtm_mat          # data loading only
    from biomech.validation.stages import (load_reference, participant_reference,
                                           reference_path)

    keys = [k for k in ("refHeadHeightPOne", "refHeadHeightPTwo") if k in R.numbers]
    if not keys:
        return
    doc = load_reference(reference_path(ctx.config, "reference.yaml"))
    for key in keys:
        pid = _pid(R, key)
        qtm = read_qtm_mat(participant_reference(doc, pid, Path(ctx.session_path(pid)))["qtm_mat"])
        names = sorted(k for k in qtm.markers if k.split(" - ")[0].strip() == "HP")
        if len(names) != 3:
            raise ValueError(f"{pid}: {len(names)} HP markers")
        P = np.stack([np.asarray(qtm.markers[n], float) for n in names], axis=1)   # (N, 3, 3)
        T = np.asarray(qtm.pose("HP"), float)                                      # (N, 4, 4)
        ok = np.isfinite(P).all(axis=(1, 2)) & np.isfinite(T).all(axis=(1, 2))
        R_, t_ = T[ok, :3, :3], T[ok, :3, 3]
        loc = np.einsum("nji,nmj->nmi", R_, P[ok] - t_[:, None, :])               # R^T (p - t)
        tm = np.median(loc, axis=0)
        d = [float(np.linalg.norm(tm[i] - tm[j])) for i, j in ((0, 1), (0, 2), (1, 2))]
        area = 0.5 * float(np.linalg.norm(np.cross(tm[1] - tm[0], tm[2] - tm[0])))
        # cross-check: the medians of the per-frame distances (label-free, measured frames)
        dd = [float(np.median(np.linalg.norm(P[ok, i] - P[ok, j], axis=1)))
              for i, j in ((0, 1), (0, 2), (1, 2))]
        s_ = sum(dd) / 2
        h_d = 2 * float(np.sqrt(max(s_ * (s_ - dd[0]) * (s_ - dd[1]) * (s_ - dd[2]), 0.0))) / max(dd)
        R.value(key, 2 * area / max(d),
                note=f"{pid}: template sides {', '.join(f'{x:.1f}' for x in d)} mm from "
                     f"{int(ok.sum())} of {ok.size} frames; from the median distances "
                     f"{h_d:.2f} mm")


def _frame_sd(ctx: Any, R: Any) -> None:
    vals = []
    for part in ("POne", "PTwo"):
        key = f"frameIntervalSd{part}"
        pid = _pid(R, key) or _pid(R, f"frameIntervalSdUm{part}")
        if pid is None:
            continue
        t = np.asarray(ctx.arrays("ref_kinematics", pid)["t_s"], float)
        t = t[np.isfinite(t)]
        dt = np.diff(t)
        keep = dt <= LONG_FACTOR * np.median(dt)
        d = dt[keep]
        sd_us = float(np.sqrt(np.mean((d - d.mean()) ** 2)) * 1e6)
        vals.append(sd_us)
        if key in R.numbers:
            R.value(key, sd_us, note=f"{pid}: {d.size} of {dt.size} intervals kept")
        if f"frameIntervalSdUm{part}" in R.numbers:   # incisor travel at 100 mm/s
            R.value(f"frameIntervalSdUm{part}", sd_us * 1e-6 * 100.0 * 1e3,
                    note=f"{pid}: SD {sd_us:.3f} us x 100 mm/s")
    if len(vals) == 2 and "frameIntervalSdMean" in R.numbers:
        R.value("frameIntervalSdMean", sum(vals) / 2)


def _imu_rates(ctx: Any, R: Any) -> None:
    import h5py

    for body, slot in SLOT.items():
        rates = []
        for part in ("POne", "PTwo"):
            key = f"imuQuatRate{body}{part}"
            pid = _pid(R, key) or {"POne": "s10", "PTwo": "s14"}[part]
            d = ctx.session_path(pid)
            with h5py.File(d / "session.h5", "r") as h:
                t = h[slot]["t_master_us_quat"][:].astype(np.int64)
            dt = np.diff(t)
            rate = 1e6 / float(np.median(dt))
            span_rate = (t.size - 1) / ((t.max() - t.min()) * 1e-6)
            rates.append(rate)
            if key in R.numbers:
                R.value(key, rate, note=f"{pid}: 1/median interval; reports/span "
                                        f"{span_rate:.1f} Hz (J39.1)")
        mk = f"imuQuatRate{body}Mean"
        if mk in R.numbers:
            R.value(mk, sum(rates) / 2)
            R.n(mk, 2, note="two takes")


def _imu_delivered(ctx: Any, R: Any) -> None:
    import h5py

    if not any(k.startswith(("imuQuatDelivered", "imuAccelDelivered")) for k in R.numbers):
        return
    rates: dict[str, list[float]] = {"quat": [], "accel": []}
    for pid in ("s10", "s14"):
        with h5py.File(ctx.session_path(pid) / "session.h5", "r") as h:
            for slot in SLOT.values():
                for stream in rates:
                    t = h[slot][f"t_master_us_{stream}"][:].astype(np.int64)
                    rates[stream].append((len(t) - 1) / ((int(t.max()) - int(t.min())) * 1e-6))
    for stream, name in (("quat", "Quat"), ("accel", "Accel")):
        for agg, f in (("Min", min), ("Max", max)):
            key = f"imu{name}Delivered{agg}"
            if key in R.numbers:
                R.value(key, f(rates[stream]), note="4 streams (2 takes x 2 IMUs)")
                R.n(key, 2, note="participants (takes)")


def _ladder(ctx: Any, R: Any) -> None:
    from scipy import stats

    slots = ctx.table("ref_trueness", "slots")
    for ori in ("Frontal", "Lateral"):
        for dist in ("Far", "Near"):
            key = f"ladderJtsmm{ori}{dist}"
            if key not in R.numbers:
                continue
            s = slots[(slots["system"] == "jtsmm") & (slots["orientation"] == ori.lower())
                      & (slots["distance"] == dist.lower()) & (slots["n_static"] >= 2)]
            s = s.sort_values("nominal_mm")
            p = s[["mean_x_mm", "mean_y_mm", "mean_z_mm"]].to_numpy(float)
            step = np.linalg.norm(np.diff(p, axis=0), axis=1) - np.diff(s["nominal_mm"].to_numpy(float))
            m = float(step.mean())
            h = float(stats.t.ppf(0.975, step.size - 1) * step.std(ddof=1) / np.sqrt(step.size))
            R.value(key, m, note=f"{step.size} steps")
            R.ci(key, m - h, m + h)
