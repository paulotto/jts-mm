#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Integrity audit A4, layer 2 (J32): independent minimal re-derivation of the
headline per-participant values of two participants from a frozen snapshot.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/a4_rederive.py \
        --snapshot r21a --variant reporting_population --pids s03 s13 --out <scratch dir>

The participants and tolerances are fixed by J32 A4 (P3 and P12: the lowest and highest
pseudonym among the participants who enter every headline outcome). Only the store reader
is used for input (``biomech.config`` / ``DataContext``: stored trajectories, cycle windows,
onsets, windows); every value is re-derived here with numpy / scipy / pandas / scikit-learn.
Nothing from ``biomech.stats``, ``biomech.viz``, ``biomech.kinematics``, ``biomech.uncertainty``,
``biomech.imu``, ``biomech.timing`` or ``ml`` is imported.

Quantities (per participant, compared with what the snapshot stores):

1. hinge residual at the incisor (C1): own least-squares fixed-axis fit (own axis
   parametrization, closed-form per-frame angle) on the frames the definition uses (good
   open-close openings, start -> peak, each subsampled to ``max_frames_per_cycle``);
2. Monte-Carlo null P99 (bench noise; own draws, own seed, the configured number of draws);
   the primary in-vivo null needs the unsmoothed rest poses, which the snapshot does not
   store (reported, with the P99 of the stored draws and a white-noise approximation);
3. requirement inputs per participant (opening angle, peak opening velocity, protrusion,
   laterotrusion, condylar translation, largest observed opening, IMU bandwidth);
4. C2 lead (TKEO, opening, digastric group, pooled median over usable channel-cycles,
   rules first and drive, open-close and chewing) from the stored onset times;
5. C3a IMU opening-angle RMSE and bias (quaternion estimator) against the optical angle;
6. C3b balanced accuracy, nested LOSO refit (SVM, the configured grid, inner folds and
   training subsample).

Status: PASS (deterministic, rel. diff < 1e-6), PASS-MC (Monte Carlo within 15 % of the
stored P99; decoding within 0.02 balanced accuracy), FAIL, NOT-REPRODUCED (reason given).
"""

from __future__ import annotations

import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent))
import _pins  # noqa: E402
import argparse
import math
import sys
import time
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.signal import butter, coherence, filtfilt, savgol_filter, sosfiltfilt, welch
from scipy.spatial.transform import Rotation

REPO = Path(__file__).resolve().parents[2]
RTOL = 1e-6
ATOL = 1e-9
MC_TOL = 0.15
BA_TOL = 0.02
ROLES = ("incisor", "left", "right", "tmj_left", "tmj_right")
OPEN_GROUP = ("digastric_l", "digastric_r")
# Bench precision of the optical system (IEEE SENSORS 2025), total 3-D, split over the axes
BENCH_T_MM = 0.182
BENCH_R_DEG = 0.126


# ---------------------------------------------------------------------------------------------
# rows
# ---------------------------------------------------------------------------------------------
ROWS: list[dict[str, Any]] = []


def add(pid: str, qty: str, stored: Any, red: Any, kind: str = "det", note: str = "",
        ) -> None:
    s, r = _f(stored), _f(red)
    if kind == "det":
        tol = f"rel < {RTOL:g}"
        if not (np.isfinite(s) and np.isfinite(r)):
            d = math.nan
            status = "PASS" if (not np.isfinite(s) and not np.isfinite(r)) else \
                "NOT-REPRODUCED"
        else:
            d = 0.0 if abs(r - s) <= ATOL else abs(r - s) / max(abs(s), ATOL)
            status = "PASS" if d < RTOL else "FAIL"
    elif kind == "mc":
        tol = f"rel < {MC_TOL:g}"
        d = abs(r - s) / abs(s) if np.isfinite(s) and np.isfinite(r) and s != 0 else math.nan
        status = "PASS-MC" if np.isfinite(d) and d < MC_TOL else \
            ("FAIL" if np.isfinite(d) else "NOT-REPRODUCED")
    elif kind == "ba":
        tol = f"abs < {BA_TOL:g}"
        d = abs(r - s) if np.isfinite(s) and np.isfinite(r) else math.nan
        status = "PASS-MC" if np.isfinite(d) and d < BA_TOL else \
            ("FAIL" if np.isfinite(d) else "NOT-REPRODUCED")
    elif kind == "nr":                      # not reproducible from the snapshot: say why
        tol = "-"
        d = abs(r - s) / abs(s) if np.isfinite(s) and np.isfinite(r) and s != 0 else math.nan
        status = "NOT-REPRODUCED"
    else:                                   # info: context, not judged
        tol = "info"
        d = abs(r - s) / abs(s) if np.isfinite(s) and np.isfinite(r) and s != 0 else math.nan
        status = "INFO"
    ROWS.append({"pid": pid, "quantity": qty, "stored": s, "rederived": r,
                 "rel_diff_or_abs": d, "tolerance": tol, "status": status, "note": note})
    print(f"  {pid:4s} {qty:48s} stored={s:.10g} red={r:.10g} d={d:.3g} {status}",
          flush=True)


def _f(x: Any) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


# ---------------------------------------------------------------------------------------------
# small geometry helpers (written here)
# ---------------------------------------------------------------------------------------------
def finite_pose(T: np.ndarray) -> np.ndarray:
    return np.isfinite(T.reshape(len(T), -1)).all(axis=1)


def theta_y_deg(T: np.ndarray, T0: np.ndarray) -> np.ndarray:
    """Opening angle: y component (deg) of the rotation vector of R R0^T (maxillary y)."""
    out = np.full(len(T), np.nan)
    ok = finite_pose(T)
    if ok.any():
        D = np.einsum("nij,kj->nik", T[ok, :3, :3], T0[:3, :3])
        out[ok] = np.degrees(Rotation.from_matrix(D).as_rotvec()[:, 1])
    return out


def idx_of(t: np.ndarray, t_us: float) -> int:
    i = int(np.searchsorted(t, int(t_us)))
    if i >= len(t) or t[i] != int(t_us):
        raise ValueError(f"time {t_us} not a frame of the phase")
    return i


# ---------------------------------------------------------------------------------------------
# 1. fixed-axis (hinge) fit, own parametrization
# ---------------------------------------------------------------------------------------------
def axis_from(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """n = unit([nx, 1, nz]) (the axis is near the maxillary y axis), s = (sx, 0, sz): the
    point where the axis crosses y = 0 (the free position along the axis fixed this way)."""
    n = np.array([x[0], 1.0, x[1]])
    n = n / np.linalg.norm(n)
    return n, np.array([x[2], 0.0, x[3]])


def hinge_predict(A: np.ndarray, B: np.ndarray, n: np.ndarray, s: np.ndarray
                  ) -> tuple[np.ndarray, np.ndarray]:
    """Per frame the rotation angle about (n, s) that best maps A to B (least squares over
    the K points; closed form atan2 of the summed perpendicular cross / dot products), and
    the predicted points."""
    a, b = A - s, B - s
    an = a @ n
    a_perp = a - an[..., None] * n
    b_perp = b - (b @ n)[..., None] * n
    nxa = np.cross(n, a_perp)
    sin = np.einsum("fkd,fkd->f", nxa, b_perp)
    cos = np.einsum("fkd,fkd->f", a_perp, b_perp)
    th = np.arctan2(sin, cos)
    pred = an[..., None] * n + np.cos(th)[:, None, None] * a_perp \
        + np.sin(th)[:, None, None] * nxa + s
    return pred, th


def fit_axis(A: np.ndarray, B: np.ndarray, x0: np.ndarray, tight: bool = True
             ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Least-squares fixed axis over all frames and points; returns (n, s, residual norms
    (F, K))."""
    def res(x: np.ndarray) -> np.ndarray:
        n, s = axis_from(x)
        return (hinge_predict(A, B, n, s)[0] - B).ravel()

    kw = dict(xtol=1e-15, ftol=1e-15, gtol=1e-15, max_nfev=20000) if tight else {}
    sol = least_squares(res, x0, method="lm", **kw)
    n, s = axis_from(sol.x)
    pred, _ = hinge_predict(A, B, n, s)
    return n, s, np.linalg.norm(pred - B, axis=2)


def x_of_axis(n: np.ndarray, s: np.ndarray) -> np.ndarray:
    """Parameters of an axis (n, s): direction scaled to n_y = 1, point moved along n to
    y = 0."""
    nn = n / n[1]
    p = s - (s[1] / n[1]) * n
    return np.array([nn[0], nn[2], p[0], p[2]])


def rms(v: np.ndarray) -> float:
    return float(np.sqrt(np.nanmean(np.asarray(v, float) ** 2)))


def subsample_pick(valid: np.ndarray, max_frames: int) -> np.ndarray | None:
    ok = np.flatnonzero(valid)
    if ok.size < 3:
        return None
    return ok[np.unique(np.linspace(1, ok.size - 1, min(max_frames, ok.size - 1)).astype(int))]


def openings(a: dict[str, np.ndarray], cyc: pd.DataFrame) -> list[dict[str, Any]]:
    """Good open-close cycles, start -> peak (frames of the stored open_close phase)."""
    t = a["open_close__t_us"].astype(np.int64)
    T = a["open_close__T"].astype(np.float64)
    X = np.stack([a[f"open_close__{r}"].astype(np.float64) for r in ROLES], axis=1)
    out = []
    g = cyc[(cyc.task == "open_close") & cyc.ok.astype(bool)].sort_values("cycle")
    for _, c in g.iterrows():
        i0, ip = idx_of(t, c.t_start_us), idx_of(t, c.t_peak_us)
        Ts = T[i0:ip + 1]
        v = finite_pose(Ts)
        if v.sum() < 5 or not v[0]:
            continue
        out.append({"cycle": int(c.cycle), "T": Ts, "X": X[i0:ip + 1], "valid": v,
                    "theta": theta_y_deg(Ts, Ts[0])})
    return out


def stack_tracks(ops: list[dict[str, Any]], max_frames: int) -> tuple[np.ndarray, np.ndarray]:
    A, B = [], []
    for op in ops:
        pick = subsample_pick(op["valid"], max_frames)
        if pick is None:
            continue
        b = op["X"][pick]
        A.append(np.broadcast_to(op["X"][0], b.shape))
        B.append(b)
    return np.ascontiguousarray(np.concatenate(A)), np.concatenate(B)


def body_points(a: dict[str, np.ndarray]) -> np.ndarray:
    """The five points in the mandibular body frame: R^T (track - t), averaged over the
    tracked open-close frames (the snapshot stores poses and tracks, not the points)."""
    T = a["open_close__T"].astype(np.float64)
    ok = finite_pose(T)
    R, tt = T[ok, :3, :3], T[ok, :3, 3]
    P = []
    for r in ROLES:
        x = a[f"open_close__{r}"].astype(np.float64)[ok]
        P.append(np.einsum("nji,nj->ni", R, x - tt).mean(axis=0))
    return np.array(P)


# ---------------------------------------------------------------------------------------------
# 2. Monte-Carlo null (perfect hinge + pose noise + the data's low-pass + refit)
# ---------------------------------------------------------------------------------------------
def segments(ok: np.ndarray) -> list[tuple[int, int]]:
    d = np.diff(np.r_[0, ok.astype(np.int8), 0])
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def lowpass_poses(T: np.ndarray, fs: float, fc: float, order: int, min_len: int = 15
                  ) -> np.ndarray:
    """Zero-phase Butterworth of translation and of the rotation vectors relative to the
    segment's mean rotation, per contiguous tracked segment (as the data were filtered)."""
    out = T.copy()
    sos = butter(order, fc / (0.5 * fs), output="sos")
    for a0, b0 in segments(finite_pose(T)):
        if b0 - a0 < min_len:
            continue
        seg = T[a0:b0]
        out[a0:b0, :3, 3] = sosfiltfilt(sos, seg[:, :3, 3], axis=0)
        rot = Rotation.from_matrix(seg[:, :3, :3])
        m = rot.mean()
        rv = sosfiltfilt(sos, (m.inv() * rot).as_rotvec(), axis=0)
        out[a0:b0, :3, :3] = (m * Rotation.from_rotvec(rv)).as_matrix()
    return out


def _mc_chunk(args: tuple) -> np.ndarray:
    (ideal, cuts, P, n_ax, s_ax, sd_t, sd_r_deg, fs, fc, order, max_frames, seed,
     n, runs, block) = args
    rng = np.random.default_rng(seed)
    if runs:
        lens = np.array([len(r) for r in runs], float)
        prob = lens / lens.sum()
    x0 = x_of_axis(n_ax, s_ax)
    out = np.full(n, np.nan)
    sd_r = np.radians(np.asarray(sd_r_deg, float)) * np.ones(3)
    sd_tt = np.asarray(sd_t, float) * np.ones(3)
    for k in range(n):
        A, B = [], []
        for T, c in zip(ideal, cuts):
            m = len(T)
            if runs:                      # block bootstrap of measured residuals
                parts, got = [], 0
                while got < m:
                    r = runs[int(rng.choice(len(runs), p=prob))]
                    L = min(block, len(r))
                    i0 = int(rng.integers(0, len(r) - L + 1))
                    parts.append(r[i0:i0 + L])
                    got += L
                e = np.concatenate(parts)[:m]
                rv, dt = np.radians(e[:, :3]), e[:, 3:]
            else:
                rv = rng.standard_normal((m, 3)) * sd_r
                dt = rng.standard_normal((m, 3)) * sd_tt
            dR = Rotation.from_rotvec(rv).as_matrix()
            Tn = T.copy()
            Tn[:, :3, :3] = dR @ T[:, :3, :3]
            Tn[:, :3, 3] = np.einsum("nij,nj->ni", dR, T[:, :3, 3]) + dt
            Tn[~finite_pose(T)] = np.nan
            Tf = lowpass_poses(Tn, fs, fc, order)[c]
            pick = subsample_pick(finite_pose(Tf), max_frames)
            if pick is None:
                continue
            a = Tf[0, :3, :3] @ P.T + Tf[0, :3, 3][:, None]
            b = np.einsum("fij,kj->fki", Tf[pick, :3, :3], P) + Tf[pick, None, :3, 3]
            A.append(np.broadcast_to(a.T, b.shape))
            B.append(b)
        if not A:
            continue
        A_, B_ = np.ascontiguousarray(np.concatenate(A)), np.concatenate(B)
        if len(A_) < 10:
            continue
        out[k] = rms(fit_axis(A_, B_, x0, tight=False)[2][:, 0])
    return out


def mc_null(ops, P, n_ax, s_ax, sd_t, sd_r_deg, fs, fc, order, max_frames, n_sims, seed,
            workers, runs=None, block=1) -> np.ndarray:
    n_pad = int(round(1.0 * fs))
    ideal, cuts = [], []
    for op in ops:
        th = np.pad(op["theta"], n_pad, mode="symmetric")
        pad = (th.size - len(op["theta"])) // 2
        T = np.full((len(th), 4, 4), np.nan)
        ok = np.isfinite(th)
        H = np.tile(np.eye(4), (ok.sum(), 1, 1))
        Rh = Rotation.from_rotvec(np.outer(np.radians(th[ok]), n_ax)).as_matrix()
        H[:, :3, :3] = Rh
        H[:, :3, 3] = s_ax - Rh @ s_ax
        T[ok] = H @ op["T"][0]
        ideal.append(T)
        cuts.append(slice(pad, pad + len(op["theta"])))
    chunks = np.array_split(np.arange(n_sims), max(workers, 1))
    ss = np.random.SeedSequence(seed).spawn(len(chunks))
    jobs = [(ideal, cuts, P, n_ax, s_ax, sd_t, sd_r_deg, fs, fc, order, max_frames,
             int(s.generate_state(1)[0]), len(c), runs, block) for s, c in zip(ss, chunks)]
    with ProcessPoolExecutor(max_workers=workers) as ex:
        return np.concatenate(list(ex.map(_mc_chunk, jobs)))


def rest_runs(T: np.ndarray, fs: float, hp_s: float = 1.0) -> tuple[list[np.ndarray], int]:
    """Pose fluctuation at rest per run of tracked frames: left-multiplied perturbation
    [rotvec(R R_mean^T) deg, t - dR t_mean mm] minus its centred running median over
    ``hp_s`` (odd window); runs shorter than the window dropped. Returns (runs, window)."""
    from scipy.ndimage import median_filter

    w = max(int(math.floor(hp_s * fs + 0.5)), 1)
    w = w if w % 2 else w + 1
    ok = finite_pose(T)
    if ok.sum() < w:
        return [], w
    idx = np.flatnonzero(ok)
    Tk = T[idx]
    Rm = Rotation.from_matrix(Tk[:, :3, :3]).mean().as_matrix()
    dR = Tk[:, :3, :3] @ Rm.T
    p = np.column_stack([np.degrees(Rotation.from_matrix(dR).as_rotvec()),
                         Tk[:, :3, 3] - np.einsum("nij,j->ni", dR, Tk[:, :3, 3].mean(axis=0))])
    out = []
    for run in np.split(p, np.flatnonzero(np.diff(idx) != 1) + 1):
        if len(run) >= w:
            out.append(run - median_filter(run, size=(w, 1), mode="nearest"))
    return out, w


# ---------------------------------------------------------------------------------------------
# 3. requirement inputs
# ---------------------------------------------------------------------------------------------
def sg_velocity(t_us: np.ndarray, x: np.ndarray, window_s: float = 0.15, poly: int = 3
                ) -> np.ndarray:
    """Savitzky-Golay first derivative (cubic, ~0.15 s) per finite, gap-free segment;
    segments shorter than the window: numpy.gradient; shorter than 3: NaN."""
    t = np.asarray(t_us, float) * 1e-6
    x = np.asarray(x, float)
    v = np.full(x.shape, np.nan)
    if len(t) < 3:
        return v
    dt = float(np.median(np.diff(t)))
    fs = 1.0 / dt
    n = max(int(round(window_s * fs)) | 1, poly + 2 + (poly % 2 == 0))
    n = n if n % 2 else n + 1
    for a0, b0 in segments(np.isfinite(x)):
        cut = np.flatnonzero(np.diff(t[a0:b0]) > 2.5 * dt) + 1
        edges = [0, *cut.tolist(), b0 - a0]
        for e0, e1 in zip(edges[:-1], edges[1:]):
            s0, s1 = a0 + e0, a0 + e1
            if s1 - s0 < 3:
                continue
            if s1 - s0 < n:
                v[s0:s1] = np.gradient(x[s0:s1], t[s0:s1])
            else:
                v[s0:s1] = savgol_filter(x[s0:s1], n, poly, deriv=1, delta=dt, mode="interp")
    return v


def requirement_inputs(a: dict[str, np.ndarray], cyc: pd.DataFrame,
                       imu: dict[str, np.ndarray] | None) -> dict[str, float]:
    out: dict[str, float] = {}
    t = a["open_close__t_us"].astype(np.int64)
    T = a["open_close__T"].astype(np.float64)
    inc = a["open_close__incisor"].astype(np.float64)
    tl = a["open_close__tmj_left"].astype(np.float64)
    tr = a["open_close__tmj_right"].astype(np.float64)
    oc = cyc[(cyc.task == "open_close") & cyc.ok.astype(bool)].sort_values("cycle")
    ang, vel, dl, dr = [], [], [], []
    for _, c in oc.iterrows():
        s, pk, e = (idx_of(t, c.t_start_us), idx_of(t, c.t_peak_us), idx_of(t, c.t_end_us))
        th = theta_y_deg(T[s:e + 1], T[s])
        j = pk - s
        ang.append(th[j])
        v = sg_velocity(t[s:e + 1], th) if e > s + 2 else np.full(th.shape, np.nan)
        vel.append(np.nanmax(v[:j + 1]) if j > 0 else np.nan)
        dl.append(np.linalg.norm(tl[pk] - tl[s]))
        dr.append(np.linalg.norm(tr[pk] - tr[s]))

    def med(x):
        x = np.asarray(x, float)
        x = x[np.isfinite(x)]
        return float(np.median(x)) if x.size else np.nan

    def mx(x):
        x = np.asarray(x, float)
        x = x[np.isfinite(x)]
        return float(np.max(x)) if x.size else np.nan

    out["opening_angle_deg"] = med(ang)
    out["peak_open_vel_max_dps"] = mx(vel)
    out["condyle_left_disp_mm"], out["condyle_right_disp_mm"] = med(dl), med(dr)
    out["translation_mm"] = max(out["condyle_left_disp_mm"], out["condyle_right_disp_mm"])
    # closed reference: the good open-close start with the median incisal height
    starts = np.array([idx_of(t, x) for x in oc.t_start_us], int)
    starts = starts[finite_pose(T[starts])]
    z = inc[starts, 2]
    closed = starts[np.argsort(z)[len(z) // 2]]
    r_inc = inc[closed]
    out["closed_T_maxabsdiff"] = float(np.nanmax(np.abs(T[closed] - a["T_closed"])))
    # protrusion and laterotrusion (referenced to the closed pose)
    for task, key in (("protrusion_retrusion", "protrusion"), ("left_right", "lateral")):
        tt = a[f"{task}__t_us"].astype(np.int64)
        xi = a[f"{task}__incisor"].astype(np.float64)
        g = cyc[(cyc.task == task) & cyc.ok.astype(bool)]
        if key == "protrusion":
            out["protrusion_mm"] = mx([xi[idx_of(tt, c.t_peak_us), 0] - r_inc[0]
                                       for _, c in g.iterrows()])
        else:
            out["laterotrusion_left_mm"] = mx([xi[idx_of(tt, c.t_peak_us), 1] - r_inc[1]
                                               for _, c in g[g.side == "left"].iterrows()])
            out["laterotrusion_right_mm"] = mx([-(xi[idx_of(tt, c.t_peak_us), 1] - r_inc[1])
                                                for _, c in g[g.side == "right"].iterrows()])
    out["laterotrusion_mm"] = max(out["laterotrusion_left_mm"], out["laterotrusion_right_mm"])
    # largest observed opening: closed incisal height minus the lowest incisal point of any
    # experiment phase
    phases = sorted(k[:-len("__t_us")] for k in a if k.endswith("__t_us")
                    and not k.startswith(("coupling", "hinge")))
    zmin = min(float(np.nanmin(a[f"{p}__incisor"][:, 2].astype(np.float64))) for p in phases
               if np.isfinite(a[f"{p}__incisor"][:, 2]).any())
    out["max_observed_opening_mm"] = float(r_inc[2] - zmin)
    # IMU bandwidth (coherence-weighted f95, D12/D27), max over the movement tasks whose
    # coherent band reaches 2 Hz
    if imu is not None:
        bw = {}
        for task in ("open_close", "chewing", "free_motion"):
            bw[task] = bandwidth_f95(a, imu, task)
        use = [v for v, lim in bw.values() if np.isfinite(v) and not lim]
        out["bandwidth_hz"] = max(use) if use else np.nan
        for task, (v, lim) in bw.items():
            out[f"f95_coh_hz__{task}"] = v
    return out


def f_quantile(f: np.ndarray, p: np.ndarray, q: float, f_min: float = 0.05) -> float:
    sel = f >= f_min
    fb, pb = f[sel], p[sel]
    tot = np.nansum(pb)
    if not np.isfinite(tot) or tot <= 0:
        return np.nan
    cum = np.nancumsum(pb) / tot
    i = int(np.argmax(cum >= q))
    return float(fb[min(i, fb.size - 1)])


def bandwidth_f95(kin: dict[str, np.ndarray], imu: dict[str, np.ndarray], task: str
                  ) -> tuple[float, bool]:
    if f"{task}__omega_dps" not in imu or f"{task}__theta_raw_deg" not in kin:
        return np.nan, True
    w = np.asarray(imu[f"{task}__omega_dps"], float)
    ti = np.asarray(imu[f"{task}__t_us"], float)
    to = np.asarray(kin[f"{task}__t_us"], float)
    tho = np.asarray(kin[f"{task}__theta_raw_deg"], float)
    ok = np.isfinite(tho)
    if np.isfinite(w).sum() < 4 * 200 or ok.sum() <= 8 * 40:
        return np.nan, True
    g = np.arange(max(to[ok][0], ti[0]), min(to[ok][-1], ti[-1]), 1e6 / 40.0)
    wo = np.gradient(np.interp(g, to[ok], tho[ok]), 1 / 40.0)
    fin = np.isfinite(w)
    x = w[fin]
    fs_i = 1e6 / float(np.median(np.diff(ti[fin])))
    if x.size >= 32 and 16.0 < 0.5 * fs_i:
        b, a_ = butter(4, 16.0 / (0.5 * fs_i))
        x = filtfilt(b, a_, x)
    wi = np.interp(g, ti[fin], x)
    if g.size < 2 * 160:
        return np.nan, True
    fc, C = coherence(wo, wi, 40.0, nperseg=160)
    _, Pi = welch(wi, 40.0, nperseg=160)
    K = max(1, 2 * (g.size // 160) - 1)
    Cu = np.clip((C - 1.0 / K) / (1.0 - 1.0 / K), 0.0, 1.0) if K > 1 else C
    band = (fc > 0) & (fc < 20.0)
    hi = np.flatnonzero(band)
    run = hi[np.cumprod(Cu[hi] >= 0.5).astype(bool)]
    edge = float(fc[run[-1]]) if run.size else 0.0
    lim = edge < 2.0
    P = (Cu * Pi)[band]
    return (f_quantile(fc[band], P, 0.95) if P.sum() > 0 else np.nan), lim


# ---------------------------------------------------------------------------------------------
# 5. C3a
# ---------------------------------------------------------------------------------------------
def c3a(kin: dict[str, np.ndarray], imu: dict[str, np.ndarray], task: str
        ) -> tuple[float, float, float]:
    """Optical angle interpolated on the IMU grid (gaps > 2.5 optical frames NaN); RMSE
    and mean of quaternion angle minus optical angle; plus max |own - stored| theta_opt."""
    tg = imu[f"{task}__t_us"].astype(np.int64)
    ko = kin[f"{task}__t_us"].astype(np.int64)
    th = kin[f"{task}__theta_deg"].astype(np.float64)
    ok = np.isfinite(th)
    opt = np.interp(tg, ko[ok], th[ok], left=np.nan, right=np.nan)
    j = np.clip(np.searchsorted(ko[ok], tg), 1, max(ok.sum() - 1, 1))
    gap = ko[ok][j] - ko[ok][j - 1]
    opt[gap > 2.5 * float(np.median(np.diff(ko.astype(float))))] = np.nan
    q = imu[f"{task}__theta_quat"].astype(np.float64)
    d = q - opt
    d = d[np.isfinite(d)]
    st = imu[f"{task}__theta_opt"].astype(np.float64)
    both = np.isfinite(st) & np.isfinite(opt)
    dd = float(np.max(np.abs(st[both] - opt[both]))) if both.any() else np.nan
    if (np.isfinite(st) != np.isfinite(opt)).any():
        dd = np.inf
    return float(np.sqrt(np.mean(d ** 2))), float(np.mean(d)), dd


# ---------------------------------------------------------------------------------------------
# 6. C3b: nested LOSO, SVM
# ---------------------------------------------------------------------------------------------
GRID = [{"C": C, "gamma_mult": g} for C in (0.01, 0.1, 1.0, 10.0) for g in (0.25, 1.0, 4.0)]
# sklearn ParameterGrid order: keys sorted (C, gamma_mult), last key fastest -- as above


def block_scale(Xtr: np.ndarray, widths: list[int]) -> tuple[np.ndarray, np.ndarray]:
    mu = Xtr.mean(axis=0)
    sd = Xtr.std(axis=0)
    sd = np.where(sd > 1e-12, sd, 1.0)
    d = Xtr.shape[1]
    w = np.ones(d)
    if len(widths) > 1:
        o = 0
        for wd in widths:
            w[o:o + wd] = np.sqrt(d / (len(widths) * wd))
            o += wd
    return mu, sd / w            # x_scaled = (x - mu) / (sd / w)


def svm_fit_predict(Xtr, ytr, Xte, widths, C, gmult, seed):
    from sklearn.svm import SVC

    mu, sc = block_scale(Xtr, widths)
    Ztr = (Xtr - mu) / sc
    v = float(Ztr.var())
    gamma = gmult / (Ztr.shape[1] * v) if v > 0 else gmult
    clf = SVC(C=C, gamma=gamma, kernel="rbf", class_weight="balanced", random_state=seed,
              cache_size=1000.0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        clf.fit(Ztr, ytr)
    return clf.predict((Xte - mu) / sc)


def macro_f1_present(y, p) -> float:
    from sklearn.metrics import f1_score

    return float(f1_score(y, p, labels=np.unique(y), average="macro", zero_division=0))


def bal_acc(y, p) -> float:
    cls = np.unique(y)
    return float(np.mean([np.mean(p[y == c] == c) for c in cls]))


def _inner_task(args):
    X, y, tr, te, widths, C, g, seed = args
    return macro_f1_present(y[te], svm_fit_predict(X[tr], y[tr], X[te], widths, C, g, seed))


def _refit_task(args):
    X, y, Xte, widths, C, g, seed = args
    return svm_fit_predict(X, y, Xte, widths, C, g, seed)


def c3b(ctx: Any, pids_all: list[str], targets: list[str], fsets: list[str], seed: int,
        inner: int, max_train: int, workers: int, free_code: int) -> dict:
    from sklearn.model_selection import GroupKFold

    data = {p: ctx.arrays("ml_windows", p) for p in pids_all}
    res = {}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        for fs in fsets:
            blocks = {"emg_imu": ["X_emg", "X_imu"], "imu": ["X_imu"], "emg": ["X_emg"]}[fs]
            Xs = {p: np.concatenate([data[p][b].astype(np.float64) for b in blocks], axis=1)
                  for p in pids_all}
            widths = [data[pids_all[0]][b].shape[1] for b in blocks]
            ys = {p: data[p]["y"].astype(np.int64) for p in pids_all}
            st = {p: data[p]["phase"].astype(int) != free_code for p in pids_all}
            for tp in targets:
                others = [p for p in pids_all if p != tp]
                Xtr = np.concatenate([Xs[p][st[p]] for p in others])
                ytr = np.concatenate([ys[p][st[p]] for p in others])
                gtr = np.concatenate([np.full(st[p].sum(), p) for p in others])
                if max_train and len(ytr) > max_train:
                    i = np.sort(np.random.default_rng(seed).choice(len(ytr), max_train,
                                                                    replace=False))
                    Xtr, ytr, gtr = Xtr[i], ytr[i], gtr[i]
                splits = list(GroupKFold(n_splits=min(inner, np.unique(gtr).size))
                              .split(Xtr, ytr, gtr))
                jobs = [(Xtr, ytr, tr_, te_, widths, pt["C"], pt["gamma_mult"], seed)
                        for pt in GRID for tr_, te_ in splits]
                t0 = time.time()
                sc = list(ex.map(_inner_task, jobs))
                means = [float(np.mean(sc[i * len(splits):(i + 1) * len(splits)]))
                         for i in range(len(GRID))]
                best = GRID[int(np.argmax(means))]      # first best in grid order
                Xte, yte = Xs[tp][st[tp]], ys[tp][st[tp]]
                pred = ex.submit(_refit_task, (Xtr, ytr, Xte, widths, best["C"],
                                               best["gamma_mult"], seed)).result()
                res[(tp, fs)] = {"ba": bal_acc(yte, pred), "best": best, "n": len(yte),
                                 "n_train": len(ytr), "secs": time.time() - t0}
                print(f"  C3b {tp} {fs}: ba={res[(tp, fs)]['ba']:.4f} best={best} "
                      f"n={len(yte)} train={len(ytr)} {time.time() - t0:.0f}s", flush=True)
    return res


# ---------------------------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--study", default="icorr2027")
    ap.add_argument("--snapshot", default=_pins.dataset_paper())
    ap.add_argument("--variant", default="reporting_population")
    ap.add_argument("--pids", nargs="+", default=["s03", "s13"])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=20261114, help="own Monte-Carlo seed")
    ap.add_argument("--workers", type=int, default=20)
    ap.add_argument("--skip", nargs="*", default=[],
                    help="parts to skip: hinge mc req c2 c3a c3b")
    ap.add_argument("--fsets", nargs="+", default=["emg_imu", "imu", "emg"])
    args = ap.parse_args(argv)

    from biomech.config import load_config
    from biomech.io.context import DataContext
    from biomech.sensitivity import store_config

    cfg = store_config(load_config(_pins.study_yaml(args.study)),
                       args.variant, args.snapshot)
    ctx = DataContext(cfg)
    pids_all = sorted(ctx.pids())
    pmap = {p: f"P{i + 1}" for i, p in enumerate(pids_all)}
    kpar = ctx.config.params("kinematics")
    upar = ctx.config.params("uncertainty")
    sig = (ctx.config.signals or {}).get("kinematics", {})
    max_frames = int(kpar["hinge"]["max_frames_per_cycle"])
    fc, order = float(sig.get("lowpass_hz", 6.0)), int(sig.get("lowpass_order", 2))
    n_sims = int(upar["n_sims"])
    print(f"snapshot {args.snapshot} ({args.variant}); pids {args.pids} -> "
          f"{[pmap[p] for p in args.pids]}; max_frames {max_frames}; lowpass {fc} Hz "
          f"order {order}; n_sims {n_sims}", flush=True)

    cyc_all = ctx.table("kinematics", "cycles")
    hinge = ctx.table("kinematics", "hinge")
    hn = ctx.table("uncertainty", "hinge_noise").set_index("pid")
    anat = ctx.table("kinematics", "anatomy").set_index("pid")
    subj = ctx.table("stats_kinematics", "subjects").set_index("pid")
    bw = ctx.table("imu", "bandwidth")

    for pid in args.pids:
        P_ = pmap[pid]
        a = ctx.arrays("kinematics", pid)
        cyc = cyc_all[cyc_all.pid == pid]
        t = a["open_close__t_us"].astype(np.float64)
        fs = 1e6 / float(np.median(np.diff(t)))
        ops = openings(a, cyc)
        A, B = stack_tracks(ops, max_frames)
        hrow = hinge[(hinge.pid == pid) & (hinge.model == "hinge_fit")].iloc[0]
        n_ax = s_ax = None
        if "hinge" not in args.skip or "mc" not in args.skip:
            # two starts (y axis through the mean condyle point; the stored axis) -> the
            # lower cost; both must agree
            c0 = 0.5 * (A[:, 3].mean(axis=0) + A[:, 4].mean(axis=0))
            fits = [fit_axis(A, B, np.array([0.0, 0.0, c0[0], c0[2]]))]
            fits.append(fit_axis(A, B, x_of_axis(
                np.array([hrow.axis_x, hrow.axis_y, hrow.axis_z]), c0)))
            costs = [float(np.nansum(f[2] ** 2)) for f in fits]
            n_ax, s_ax, res = fits[int(np.argmin(costs))]
            add(P_, "C1 hinge_fit n_frames", hrow.n_frames, len(A))
            add(P_, "C1 hinge_fit rms_incisor_mm", hrow.rms_incisor_mm, rms(res[:, 0]),
                note=f"own LM fit; start-to-start rel cost diff "
                     f"{abs(costs[0] - costs[1]) / min(costs):.1e}")
            add(P_, "C1 hinge_fit rms_condyles_mm", hrow.rms_condyles_mm, rms(res[:, 3:5]))
            sr = ctx.arrays("kinematics", pid)["hinge__residual_incisor"].astype(np.float64)
            add(P_, "C1 per-frame incisor residual max|diff| mm", 0.0,
                float(np.max(np.abs(sr - res[:, 0]))) if len(sr) == len(res) else np.nan,
                kind="info", note="stored hinge__residual_incisor vs own")
            ang = math.degrees(math.acos(min(1.0, abs(float(
                n_ax @ np.array([hrow.axis_x, hrow.axis_y, hrow.axis_z]))))))
            add(P_, "C1 axis angle own vs stored (deg)", 0.0, ang, kind="info")
            add(P_, "C1 obs_hinge_fit_mm (uncertainty) vs own", hn.loc[pid, "obs_hinge_fit_mm"],
                rms(res[:, 0]))
        if "mc" not in args.skip:
            P = body_points(a)
            t0 = time.time()
            d = mc_null(ops, P, n_ax, s_ax, BENCH_T_MM / np.sqrt(3), BENCH_R_DEG / np.sqrt(3),
                        fs, fc, order, max_frames, n_sims, args.seed + int(pid[1:]),
                        args.workers)
            d = d[np.isfinite(d)]
            add(P_, "C1 null_bench_p99_mm", hn.loc[pid, "null_bench_p99_mm"],
                float(np.percentile(d, 99)), kind="mc",
                note=f"{d.size} own draws, white bench noise; {time.time() - t0:.0f}s")
            add(P_, "C1 null_bench_p50_mm", hn.loc[pid, "null_bench_p50_mm"],
                float(np.median(d)), kind="mc")
            # primary in-vivo null: inputs (unsmoothed rest poses) are not in the snapshot
            sd_t = np.array([anat.loc[pid, f"floor_trans_sd_mm_raw_{x}"] for x in "xyz"], float)
            sd_r = np.array([anat.loc[pid, f"floor_rot_sd_deg_raw_{x}"] for x in "xyz"], float)
            stored_draws = ctx.arrays("uncertainty", pid)["null__invivo"].astype(np.float64)
            sd_ = stored_draws[np.isfinite(stored_draws)]
            add(P_, "C1 null_invivo_p99_mm from stored draws", hn.loc[pid, "null_invivo_p99_mm"],
                float(np.percentile(sd_, 99)), note="P99 of the stored 1000 draws (transport)")
            t0 = time.time()
            runs, wnd = rest_runs(a["rest__T"].astype(np.float64), fs)
            ds_ = mc_null(ops, P, n_ax, s_ax, sd_t, sd_r, fs, fc, order, max_frames, n_sims,
                          args.seed + 2000 + int(pid[1:]), args.workers, runs, wnd)
            ds_ = ds_[np.isfinite(ds_)]
            add(P_, "C1 null_invivo_p99_mm (own draws)", hn.loc[pid, "null_invivo_p99_mm"],
                float(np.percentile(ds_, 99)), kind="nr",
                note="input not in snapshot: the null resamples rest residuals of the "
                     "UNSMOOTHED poses (jm.T_raw), the store keeps only the 6 Hz smoothed rest "
                     f"poses. Shown: same {wnd}-frame block bootstrap of residuals of the "
                     "SMOOTHED rest poses (filtered twice, so expected somewhat low); "
                     f"{ds_.size} draws, {time.time() - t0:.0f}s")
            t0 = time.time()
            dw = mc_null(ops, P, n_ax, s_ax, sd_t, sd_r, fs, fc, order, max_frames, n_sims,
                         args.seed + 1000 + int(pid[1:]), args.workers)
            dw = dw[np.isfinite(dw)]
            add(P_, "C1 null_invivo_p99_mm white-noise approx.", hn.loc[pid, "null_invivo_p99_mm"],
                float(np.percentile(dw, 99)), kind="info",
                note="white noise at the stored per-axis raw floor SDs (ignores the lag-1 "
                     "autocorrelation of the rest fluctuation; lower bound)")
            add(P_, "C1 ratio_invivo (obs / stored P99)", hn.loc[pid, "ratio_invivo"],
                rms(res[:, 0]) / float(np.percentile(sd_, 99)))
        if "req" not in args.skip:
            imu = ctx.arrays("imu", pid)
            r = requirement_inputs(a, cyc, imu)
            add(P_, "req closed pose max|own - T_closed|", 0.0, r["closed_T_maxabsdiff"],
                kind="info", note="float32 phase pose vs float64 stored closed pose")
            for k, col in (("opening_angle_deg", "opening_angle_deg"),
                           ("peak_open_vel_max_dps", "peak_open_vel_max_dps"),
                           ("protrusion_mm", "protrusion_mm"),
                           ("laterotrusion_left_mm", "laterotrusion_left_mm"),
                           ("laterotrusion_right_mm", "laterotrusion_right_mm"),
                           ("condyle_left_disp_mm", "condyle_left_disp_mm"),
                           ("condyle_right_disp_mm", "condyle_right_disp_mm"),
                           ("max_observed_opening_mm", "max_observed_opening_mm")):
                add(P_, f"req {k}", subj.loc[pid, col], r[k])
            add(P_, "req laterotrusion_mm (max L/R)",
                max(subj.loc[pid, "laterotrusion_left_mm"], subj.loc[pid, "laterotrusion_right_mm"]),
                r["laterotrusion_mm"])
            add(P_, "req translation_mm (max L/R)",
                max(subj.loc[pid, "condyle_left_disp_mm"], subj.loc[pid, "condyle_right_disp_mm"]),
                r["translation_mm"])
            b = bw[(bw.pid == pid) & bw.task.isin(("open_close", "chewing", "free_motion"))]
            for task in ("open_close", "chewing", "free_motion"):
                rr = b[b.task == task]
                add(P_, f"req f95_coh_hz {task}", rr.f95_coh_hz.iloc[0] if len(rr) else np.nan,
                    r[f"f95_coh_hz__{task}"])
            use = b[~b.noise_limited.astype(bool)]
            add(P_, "req bandwidth_hz (max usable task)", use.f95_coh_hz.max(),
                r["bandwidth_hz"])

    if "c2" not in args.skip:
        on = ctx.table("timing", "onsets")
        tn = ctx.table("stats_timing", "timing_null")
        bmin = float(ctx.config.params("timing")["burst_min_db"])
        min_c = int(ctx.config.params("stats_timing").get("min_cycles", 3))
        for pid in args.pids:
            for task in ("open_close", "chewing"):
                for rule in ("first", "drive"):
                    o = on[(on.pid == pid) & (on.task == task) & (on.direction == "opening")
                           & (on.detector == "tkeo") & (on.rule == rule)
                           & on.muscle.isin(OPEN_GROUP)]
                    lead = (o.t_mech_us.to_numpy(float) - o.t_onset_us.to_numpy(float)) / 1e3
                    use = (np.isfinite(o.t_onset_us.to_numpy(float))
                           & ~o.active_at_start.astype(bool).to_numpy()
                           & (o.burst_db.to_numpy(float) >= bmin))
                    stored_use = o.usable.astype(bool).to_numpy()
                    # usable also requires the finite share of the EMG window (not stored):
                    # own rule may only be wider than the stored flag
                    extra = int((stored_use & ~use).sum())
                    u = stored_use
                    v = lead[u]
                    red = float(np.median(v)) if u.sum() >= min_c else np.nan
                    row = tn[(tn.pid == pid) & (tn.task == task) & (tn.direction == "opening")
                             & (tn.detector == "tkeo") & (tn.rule == rule)]
                    add(pmap[pid], f"C2 lead_ms {task} {rule}",
                        row.lead_ms.iloc[0] if len(row) else np.nan, red,
                        note=f"pooled median of {int(u.sum())} usable channel-cycles; own "
                             f"usable rule (onset, not active, burst >= {bmin:g} dB) agrees on "
                             f"{int((use == stored_use).sum())}/{len(use)} (stored usable not "
                             f"own: {extra})")
                    add(pmap[pid], f"C2 lead_ms column vs onset times {task} {rule}", 0.0,
                        float(np.nanmax(np.abs(lead - o.lead_ms.to_numpy(float))))
                        if np.isfinite(lead).any() else np.nan, kind="info")

    if "c3a" not in args.skip:
        ag = ctx.table("imu", "agreement")
        for pid in args.pids:
            kin, imu = ctx.arrays("kinematics", pid), ctx.arrays("imu", pid)
            for task in ("open_close", "chewing"):
                r_, b_, dd = c3a(kin, imu, task)
                row = ag[(ag.pid == pid) & (ag.task == task)].iloc[0]
                add(pmap[pid], f"C3a rmse_quat_deg {task}", row.rmse_quat_deg, r_,
                    note=f"max|own - stored theta_opt| = {dd:.2e} deg")
                add(pmap[pid], f"C3a bias_quat_deg {task}", row.bias_quat_deg, b_)

    if "c3b" not in args.skip:
        mp = ctx.config.params("ml_eval")
        loso = ctx.table("ml_eval", "loso")
        free_code = 5      # phase code of free_motion in ml_windows (rest, open_close,
        #                    protrusion_retrusion, left_right, chewing, free_motion)
        res = c3b(ctx, pids_all, args.pids, args.fsets, int(ctx.config.seed),
                  int(mp["inner_folds"]), int(mp["max_train"]), args.workers, free_code)
        for (pid, fs), r in res.items():
            row = loso[(loso.pid == pid) & (loso.model == "svm") & (loso.feature_set == fs)]
            stored_best = row.best_params.iloc[0] if len(row) else ""
            add(pmap[pid], f"C3b balanced_accuracy svm {fs}",
                row.balanced_accuracy.iloc[0] if len(row) else np.nan, r["ba"], kind="ba",
                note=f"n test {r['n']} (stored {int(row.n.iloc[0]) if len(row) else -1}); "
                     f"own best {r['best']} vs stored {stored_best}; train {r['n_train']}")

    args.out.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(ROWS)
    out = args.out / "a4_layer2_results.csv"
    if out.exists():                      # partial runs (--skip) merge into one file
        old = pd.read_csv(out)
        old = old[~old.set_index(["pid", "quantity"]).index.isin(
            df.set_index(["pid", "quantity"]).index)]
        df = pd.concat([old, df], ignore_index=True)
    df.to_csv(out, index=False, float_format="%.10g")
    print(f"{out}: {len(df)} rows {df.status.value_counts().to_dict()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
