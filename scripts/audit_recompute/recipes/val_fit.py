# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 recipes: fitness-for-purpose numbers of the systems paper (IEEE Sensors), from the
frozen validation store.

* ``emgProfile*`` (VD-EMG profiles): per muscle, the Pearson r and Kadaba's CMC of the two
  ensemble-mean cycle profiles (JTS-MM vs Delsys), re-derived from the stored per-cycle
  profiles (``ref_emg`` arrays ``profile__<system>__<key>__pct``, cycles x 101 x 6, float32):
  cycles with a masked (non-finite) point dropped per muscle, mean over cycles, r from the
  z-scored means (population SD), CMC written here from its definition (NaN where the
  radicand is negative: the curves differ more in level than in shape); then the median over
  the six muscles (r) or over the muscles with a defined CMC, and the count of those.
* ``hingeTmj*`` (VD21): the incisor RMS residual of the hinge through the two condyle points,
  re-derived from the ``ref_kinematics`` trajectories (incisor and both condyle points per
  system) and the ``ref_agreement`` cycles: per opening (start -> peak, tracked at its start,
  >= 4 tracked frames) the closed pose at the start and up to ``max_frames_per_cycle``
  frames spread over the opening, axis through the mean closed condyle points, per frame the
  closed-form least-squares angle about that axis (1-D Wahba), rotation by scipy.
* ``hingeFit*`` (VD21): the incisor RMS residual of the best-fit fixed axis on the same
  openings, the axis fitted here (own gauge-free parametrization, Levenberg-Marquardt, tight
  tolerances) to the residuals of all three points; rtol 1e-5 because the stored fit stopped
  at scipy's default tolerances in a flat valley (``HINGE_FIT_RTOL``).
* ``cf*Rmse*`` (VD20): the pooled-movement RMSE re-derived from the per-task rows of
  ``cf_val_segments`` (frame-weighted mean square over the held-out tasks); for the incisor
  the recipe also re-forms the per-task RMSE from its x/y/z component columns.
* ``peakRatioOpen*`` (VD9/EV7): per cycle the ``ref40`` over the ``ref200`` peak opening
  velocity from ``ref_sampling`` ``peaks``, median over the cycles; the interval is the
  percentile bootstrap of the median, computed here from the complete bootstrap
  distribution (odd n: the median of a resample is an order statistic, its CDF a binomial
  tail), not by resampling.
* ``dropout*Half*`` (VD6): the median over the held-out tasks of the stored per-task aligned
  incisor RMS on the dropped frames (``ref_fusion`` ``dropout``). The per-gap trajectories
  are not stored and the fusion filters are not re-run (J33 rule), so the median over the
  tasks (what the macro adds) is the recompute; the recipe also re-derives the per-task row
  set (one row per held-out task, both estimators on the same dropped frames).

* ``fusion*Incisor*``, ``fusion*Rotation*`` (VD5/VD8, main text since 2026-11-24): the median
  over the held-out tasks of the stored per-task aligned RMS (``ref_fusion`` ``segments``,
  query ``frames``); the recipe re-forms the pooled RMS of every estimator from the stored
  per-frame errors (``arrays`` ``err_incisor_aligned_<e>_mm`` / ``err_rot_aligned_<e>_deg``) and
  checks that the per-task rows give it back (frame-weighted mean square), so the rows are
  tied to the frames. The filters are not re-run (J33 rule).
  ``fusionHead*`` / ``fusionHeadCausal*`` (VD42, J42): the same for F2_head / F2_head_causal,
  the smoother / filter of the head array only with the jaw orientation optical;
  ``fusionPosition*`` the same for F2P (accelerometer-fused position).
* ``fusionPaired*`` (VD8; ``fusionPairedHead*`` VD42, estimator from the declaration's filter):
  the mean per-frame difference fused - optical, re-formed from the
  stored per-frame errors; the interval by an own 1-s block bootstrap (blocks of the master
  time stamps, 20000 resamples, kind ``mc``), written here.
* ``smoothErr*OpenClose*`` (VD16, post hoc in the text): the stored open-close row of
  ``ref_fusion`` ``smoothness_common`` (since v18, J42: the 200-Hz frames where F0, F0_lp6,
  F2 and F2P are all defined, as Fig. 8); the recipe re-forms the RMS error of the estimator
  on those common frames over all tasks from the stored 200-Hz trajectories
  (``incisor_q200_<e>_mm`` against ``incisor_q200_qualisys_mm``) and checks the
  frame-weighted rows and their frame count against it.

None of the pipeline functions (``biomech.validation.emg.compare_profiles``,
``biomech.stats.waveforms.cmc``, ``biomech.kinematics.hinge_fit``,
``biomech.validation.sampling.bias``, ``biomech.validation.stages_camerafree``) is imported.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

KEYS = ["emgProfileROpenClosePOne", "emgProfileROpenClosePTwo",
        "emgProfileRChewingPOne", "emgProfileRChewingPTwo",
        "emgProfileCmcOpenClosePOne", "emgProfileCmcOpenClosePTwo",
        "emgProfileCmcDefinedOpenClosePOne", "emgProfileCmcDefinedOpenClosePTwo",
        "hingeTmjJtsmmOpenPOne", "hingeTmjJtsmmOpenPTwo",
        "hingeTmjQualisysOpenPOne", "hingeTmjQualisysOpenPTwo",
        "hingeFitJtsmmOpenPOne", "hingeFitJtsmmOpenPTwo",
        "hingeFitQualisysOpenPOne", "hingeFitQualisysOpenPTwo",
        "cfOpenRmseAnchoredPOne", "cfOpenRmseAnchoredPTwo",
        "cfOpenRmseCalibratedPOne", "cfOpenRmseCalibratedPTwo",
        "cfOpenRmseOpticalPOne", "cfOpenRmseOpticalPTwo",
        "cfIncRmseOwnPOne", "cfIncRmseOwnPTwo",
        "cfIncRmseOpticalPOne", "cfIncRmseOpticalPTwo",
        "peakRatioOpenPOne", "peakRatioOpenPTwo",
        "dropoutOpticalHalfPOne", "dropoutOpticalHalfPTwo",
        "dropoutPositionHalfPOne", "dropoutPositionHalfPTwo",
        "dropoutPositionCausalHalfPOne", "dropoutPositionCausalHalfPTwo",
        "dropoutPositionCausalTwoPOne", "dropoutPositionCausalTwoPTwo",
        *[f"fusion{e}{q}{p}" for e in ("Optical", "Kalman", "Causal", "Head", "HeadCausal",
                                       "Position")
          for q in ("Incisor", "Rotation") for p in ("POne", "PTwo")],
        "fusionIntakeRotationPOne", "fusionIntakeRotationPTwo",      # VD14 / J49, supplement S6
        *[f"fusionPaired{h}{q}{p}" for h in ("", "Head") for q in ("Incisor", "Rotation")
          for p in ("POne", "PTwo")],
        *[f"smoothErr{e}OpenClose{p}" for e in ("Optical", "Lowpass", "Kalman")
          for p in ("POne", "PTwo")]]

PARTS = {"POne": "s10", "PTwo": "s14"}
EMG_RTOL = 1e-6     # float32 profiles: the recomputed r / CMC agree to ~2e-8


def _flt(R: Any, key: str) -> dict:
    return (R.numbers.get(key) or {}).get("filter") or {}


def _pid(R: Any, key: str, part: str) -> str:
    return _flt(R, key).get("pid") or PARTS[part]


def run(ctx: Any, R: Any) -> None:
    _emg_profiles(ctx, R)
    _hinge_tmj(ctx, R)
    _cf_rmse(ctx, R)
    _peak_ratio(ctx, R)
    _dropout(ctx, R)
    _fusion(ctx, R)
    _smooth_err(ctx, R)


# -- EMG profiles -----------------------------------------------------------------------------
def _kadaba_cmc(Y: np.ndarray) -> float:
    """CMC of the curves in the rows of Y (Kadaba 1989): sqrt(1 - within-point variance over
    the total variance about the grand mean); NaN when the radicand is negative."""
    m, n = Y.shape
    within = np.sum((Y - Y.mean(axis=0)) ** 2) / (n * (m - 1))
    total = np.sum((Y - Y.mean()) ** 2) / (m * n - 1)
    if not total > 0:
        return math.nan
    v = 1.0 - within / total
    return math.sqrt(v) if v >= 0 else math.nan


def _pearson(a: np.ndarray, b: np.ndarray) -> float:
    za = (a - a.mean()) / a.std()
    zb = (b - b.mean()) / b.std()
    return float(np.mean(za * zb))


def _profile_stats(ctx: Any, pid: str, key: str) -> list[tuple[str, int, int, float, float]]:
    a = ctx.arrays("ref_emg", pid)
    names = [str(x) for x in a["names"]]
    J = np.asarray(a[f"profile__jtsmm__{key}__pct"], float)
    D = np.asarray(a[f"profile__delsys__{key}__pct"], float)
    out = []
    for i, m in enumerate(names):
        ya = J[:, :, i][np.isfinite(J[:, :, i]).all(axis=1)]
        yb = D[:, :, i][np.isfinite(D[:, :, i]).all(axis=1)]
        if len(ya) < 2 or len(yb) < 2:
            out.append((m, len(ya), len(yb), math.nan, math.nan))
            continue
        ma, mb = ya.mean(axis=0), yb.mean(axis=0)
        out.append((m, len(ya), len(yb), _pearson(ma, mb), _kadaba_cmc(np.vstack([ma, mb]))))
    return out


def _emg_profiles(ctx: Any, R: Any) -> None:
    for prof, tag in (("open_close", "OpenClose"), ("chewing", "Chewing")):
        for part in PARTS:
            keys = {s: f"emgProfile{s}{tag}{part}" for s in ("R", "Cmc", "CmcDefined")}
            if not any(k in R.numbers for k in keys.values()):
                continue
            pid = _pid(R, next(k for k in keys.values() if k in R.numbers), part)
            st = _profile_stats(ctx, pid, prof)
            r = np.array([x[3] for x in st], float)
            c = np.array([x[4] for x in st], float)
            cyc = ", ".join(f"{x[0]} {x[1]}/{x[2]}" for x in st)
            if keys["R"] in R.numbers:
                R.value(keys["R"], float(np.median(r[np.isfinite(r)])), rtol=EMG_RTOL,
                        note=f"{pid} {prof}: median of {np.isfinite(r).sum()} muscle r from the "
                             f"per-cycle profiles (cycles JTS-MM/Delsys: {cyc})")
                R.n(keys["R"], 1, note="one participant")
            if keys["Cmc"] in R.numbers:
                ok = np.isfinite(c)
                R.value(keys["Cmc"], float(np.median(c[ok])) if ok.any() else math.nan,
                        rtol=EMG_RTOL,
                        note=f"{pid} {prof}: median over the {ok.sum()} muscles with a defined "
                             f"CMC ({', '.join(x[0] for x, o in zip(st, ok) if o)})")
                R.n(keys["Cmc"], 1, note="one participant")
            if keys["CmcDefined"] in R.numbers:
                R.value(keys["CmcDefined"], float(np.isfinite(c).sum()),
                        note=f"{pid} {prof}: muscles of {len(st)} with a real CMC")
                R.n(keys["CmcDefined"], 1, note="one participant")


# -- hinge models (through the condyle points; best-fit fixed axis) ---------------------------
HINGE_FIT_RTOL = 1e-5   # the stored best-fit value stops at scipy's default tolerances in a flat
                        # valley: the fit cost agrees to ~1e-12 while the incisor RMS (not the
                        # objective) still moves by up to ~4e-6 relative between stopping points


def _openings(P: np.ndarray, cycles: Any, max_frames: int
              ) -> tuple[np.ndarray, np.ndarray, int]:
    """Closed poses A and current poses B (F, 3, 3) of the openings: per cycle start -> peak,
    used when tracked at its start with >= 4 tracked frames, up to ``max_frames`` frames
    spread over the opening after the start. P (N, 3, 3) = incisor, left, right condyle."""
    closed, cur, used = [], [], 0
    for r in cycles.itertuples():
        frames = np.arange(int(r.start), int(r.peak) + 1)
        good = frames[np.isfinite(P[frames]).all(axis=(1, 2))]
        if good.size < 4 or good[0] != int(r.start):
            continue
        m = min(max_frames, good.size - 1)
        pick = good[np.unique(np.floor(np.linspace(1, good.size - 1, m)).astype(int))]
        closed += [P[good[0]]] * pick.size
        cur += [P[f] for f in pick]
        used += 1
    if not closed:
        return np.empty((0, 3, 3)), np.empty((0, 3, 3)), 0
    return np.array(closed), np.array(cur), used


def _hinge_tmj_rms(A: np.ndarray, B: np.ndarray) -> float:
    """Incisor RMS residual of the hinge through the mean closed condyle points."""
    from scipy.spatial.transform import Rotation

    left, right = A[:, 1].mean(axis=0), A[:, 2].mean(axis=0)
    axis = (left - right) / np.linalg.norm(left - right)
    origin = 0.5 * (left + right)
    sq = []
    for a_, b_ in zip(A - origin, B - origin):
        ap = a_ - np.outer(a_ @ axis, axis)
        bp = b_ - np.outer(b_ @ axis, axis)
        theta = math.atan2(float(np.sum(np.cross(ap, bp) @ axis)), float(np.sum(ap * bp)))
        pred = Rotation.from_rotvec(theta * axis).apply(a_)
        sq.append(float(np.sum((pred[0] - b_[0]) ** 2)))
    return math.sqrt(float(np.mean(sq)))


def _about_axis(A: np.ndarray, B: np.ndarray, n: np.ndarray, s: np.ndarray) -> np.ndarray:
    """Prediction of B from A by a rotation about the line (s, n), per frame the angle that
    minimizes the squared point error (closed form), Rodrigues written out."""
    a, b = A - s, B - s
    along = (a @ n)[..., None] * n
    ap, bp = a - along, b - (b @ n)[..., None] * n
    th = np.arctan2((np.cross(ap, bp) @ n).sum(axis=1), (ap * bp).sum(axis=(1, 2)))
    c, si = np.cos(th)[:, None, None], np.sin(th)[:, None, None]
    return ap * c + np.cross(n, ap) * si + along + s


def _hinge_fit_rms(A: np.ndarray, B: np.ndarray) -> tuple[float, float]:
    """Best-fit fixed axis (rotation only) over all frames and all three points: own
    parametrization without the gauge freedom (direction = start + two offsets in the plane
    normal to the start direction, the axis point moving in that fixed plane), started from
    the line through the closed condyle points, Levenberg-Marquardt to tight tolerances.
    Returns (incisor RMS residual, axis distance from the condyle midpoint)."""
    from scipy.optimize import least_squares

    left, right = A[:, 1].mean(axis=0), A[:, 2].mean(axis=0)
    mid = 0.5 * (left + right)
    n0 = (left - right) / np.linalg.norm(left - right)
    e1 = np.cross(n0, [0.0, 0.0, 1.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n0, e1)

    def line(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        v = n0 + x[0] * e1 + x[1] * e2
        return v / np.linalg.norm(v), mid + x[2] * e1 + x[3] * e2

    def resid(x: np.ndarray) -> np.ndarray:
        n, s = line(x)
        return (_about_axis(A, B, n, s) - B).ravel()

    sol = least_squares(resid, np.zeros(4), method="lm", xtol=1e-15, ftol=1e-15, gtol=1e-15,
                        max_nfev=20000)
    n, s = line(sol.x)
    err = np.linalg.norm(_about_axis(A, B, n, s) - B, axis=2)
    return (math.sqrt(float(np.mean(err[:, 0] ** 2))),
            float(np.linalg.norm(np.cross(mid - s, n))))


def _hinge_tmj(ctx: Any, R: Any) -> None:
    keys = [k for k in KEYS if k.startswith(("hingeTmj", "hingeFit")) and k in R.numbers]
    if not keys:
        return
    cyc = ctx.table("ref_agreement", "cycles")
    mf = int(ctx.config.params("kinematics")["hinge"]["max_frames_per_cycle"])
    for k in keys:
        f = _flt(R, k)
        pid, task, system = f["pid"], f["task"], f["system"]
        tag = {"jtsmm": "s", "qualisys": "q"}[system]
        a = ctx.arrays("ref_kinematics", pid)
        P = np.stack([np.asarray(a[f"{nm}_{tag}_mm"], float)
                      for nm in ("incisor", "tmj_left", "tmj_right")], axis=1)
        A, B, used = _openings(P, cyc[(cyc.pid == pid) & (cyc.task == task)], mf)
        base = f"{pid} {system} {task}: {used} openings, {len(A)} frames (<= {mf} per opening)"
        if len(A) < 10:
            R.value(k, math.nan, note=base + ", fewer than 10 frames: no fit")
        elif k.startswith("hingeTmj"):
            R.value(k, _hinge_tmj_rms(A, B), note=base + ", axis through the closed condyle points")
        else:
            v, dist = _hinge_fit_rms(A, B)
            R.value(k, v, rtol=HINGE_FIT_RTOL,
                    note=base + f", own best-fit axis {dist:.6g} mm from the condyle midpoint; "
                                f"rtol {HINGE_FIT_RTOL:g} (flat fit valley, see HINGE_FIT_RTOL)")


# -- camera-free RMSE, pooled movement tasks --------------------------------------------------
def _cf_rmse(ctx: Any, R: Any) -> None:
    keys = [k for k in KEYS if k.startswith("cf") and k in R.numbers]
    if not keys:
        return
    seg = ctx.table("ref_camerafree", "cf_val_segments")
    for k in keys:
        f = _flt(R, k)
        col = R.numbers[k]["column"]
        g = seg[(seg.pid == f["pid"]) & (seg.estimator == f["estimator"])
                & (seg.segment != f["segment"])]
        w = g["n"].to_numpy(float)
        if col == "rmse_inc_mm":
            ms = (g[["rmse_inc_x_mm", "rmse_inc_y_mm", "rmse_inc_z_mm"]].to_numpy(float) ** 2
                  ).sum(axis=1)
            alt = math.sqrt(float(np.sum(w * g[col].to_numpy(float) ** 2) / w.sum()))
            extra = f"; from the per-task {col} column itself: {alt:.10g}"
        else:
            ms = g[col].to_numpy(float) ** 2
            extra = ""
        v = math.sqrt(float(np.sum(w * ms) / w.sum()))
        R.value(k, v, note=f"{f['pid']} {f['estimator']}: frame-weighted over "
                           f"{len(g)} held-out tasks ({', '.join(g.segment)}; "
                           f"{int(w.sum())} frames){extra}")


# -- peak opening velocity ratio --------------------------------------------------------------
def _median_boot_quantile(x: np.ndarray, q: float) -> float:
    """Quantile of the complete bootstrap distribution of the median of x (odd n): the
    resample median is the k-th order statistic, k = (n + 1) / 2, and
    P(median <= x_(j)) = P(Binomial(n, j / n) >= k); the quantile is interpolated linearly
    between the support points as numpy's percentile does on equally weighted draws."""
    from scipy.stats import binom

    xs = np.sort(np.asarray(x, float))
    n = xs.size
    k = (n + 1) // 2
    cdf = np.array([binom.sf(k - 1, n, j / n) for j in range(1, n + 1)])
    # inverse of the step CDF with the 'linear' rule of an infinitely large draw set: the
    # q-quantile is the smallest support point whose CDF reaches q
    j = int(np.searchsorted(cdf, q - 1e-15))
    return float(xs[min(j, n - 1)])


def _peak_ratio(ctx: Any, R: Any) -> None:
    keys = [k for k in KEYS if k.startswith("peakRatio") and k in R.numbers]
    if not keys:
        return
    pk = ctx.table("ref_sampling", "peaks")
    for k in keys:
        f = _flt(R, k)
        q = f["quantity"]
        g = pk[(pk.pid == f["pid"]) & (pk.task == f["task"])]
        num = g[g.pipeline == f["pipeline"]].set_index(["side", "cycle"])[q]
        den = g[g.pipeline == "ref200"].set_index(["side", "cycle"])[q]
        r = (num / den.reindex(num.index)).to_numpy(float)
        r = r[np.isfinite(r) & (r > 0)]
        R.value(k, float(np.median(r)), note=f"{f['pid']}: median of {r.size} per-cycle "
                                             f"{f['pipeline']}/ref200 ratios")
        if r.size % 2 == 1:
            lo, hi = (_median_boot_quantile(r, 0.025), _median_boot_quantile(r, 0.975))
            how = "complete bootstrap distribution of the median (binomial order statistics)"
        else:
            rng = np.random.default_rng(20261114)
            bt = np.median(r[rng.integers(0, r.size, (200000, r.size))], axis=1)
            lo, hi = np.percentile(bt, [2.5, 97.5])
            how = "own percentile bootstrap, 200000 resamples"
        R.ci(k, lo, hi, kind="mc", note=how)
        R.n(k, int(r.size), note="cycles with both peaks")


# -- simulated dropouts -----------------------------------------------------------------------
def _dropout(ctx: Any, R: Any) -> None:
    keys = [k for k in KEYS if k.startswith("dropout") and k in R.numbers]
    if not keys:
        return
    dr = ctx.table("ref_fusion", "dropout")
    for k in keys:
        f = _flt(R, k)
        col = R.numbers[k]["column"]
        g = dr[(dr.pid == f["pid"]) & np.isclose(dr.dropout_s.astype(float), f["dropout_s"])]
        e = g[g.estimator == f["estimator"]]
        tasks = sorted(e.segment)
        # each held-out task once; F0 and F2P scored on the same dropped frames
        other = g[g.estimator == ("F2P" if f["estimator"] == "F0" else "F0")]
        same_n = e.set_index("segment")["n"].equals(other.set_index("segment")["n"]
                                                    .reindex(e.segment))
        assert len(set(tasks)) == len(tasks), f"duplicate task rows for {k}"
        v = float(np.median(e[col].to_numpy(float)))
        R.value(k, v, note=f"{f['pid']} {f['dropout_s']} s {f['estimator']}: median over "
                           f"{len(tasks)} held-out tasks ({', '.join(tasks)}); dropped frames "
                           f"{int(e['n'].sum())}, same frames as the other estimator: {same_n}; "
                           f"per-gap trajectories not stored, filters not re-run")
        R.n(k, 1, note="one participant")


# -- fusion in the main text (VD5/VD8/VD16) ---------------------------------------------------
FUSION_COL = {"Incisor": ("incisor_aligned_rms_mm", "err_incisor_aligned_{e}_mm"),
              "Rotation": ("rot_aligned_rms_deg", "err_rot_aligned_{e}_deg")}


def _rows_match_frames(seg: Any, arr: Any, e: str, q: str) -> bool:
    """The per-task rows of estimator ``e`` give back the pooled RMS of its stored per-frame
    errors (frame-weighted mean square over the tasks)."""
    col, akey = FUSION_COL[q]
    r = seg[(seg.estimator == e) & (seg["query"] == "frames")]
    x = np.asarray(arr[akey.format(e=e)], float)
    pooled = math.sqrt(float(np.nanmean(x ** 2)))
    rows = math.sqrt(float((r["n"] * r[col] ** 2).sum() / r["n"].sum()))
    return int(r["n"].sum()) == int(np.isfinite(x).sum()) and abs(rows - pooled) <= 1e-9 * pooled


def _block_boot(d: np.ndarray, t: np.ndarray, n_boot: int = 20000, seed: int = 20261124
                ) -> tuple[float, float]:
    ok = np.isfinite(d)
    d, t = d[ok], t[ok]
    blk = np.floor((t - t[0]) / 1.0).astype(int)
    _, inv = np.unique(blk, return_inverse=True)
    sums = np.bincount(inv, weights=d)
    cnts = np.bincount(inv)
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, len(sums), (n_boot, len(sums)))
    m = sums[pick].sum(axis=1) / cnts[pick].sum(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    return float(lo), float(hi)


def _fusion(ctx: Any, R: Any) -> None:
    keys = [k for k in KEYS if k.startswith("fusion") and k in R.numbers]
    if not keys:
        return
    # longest name first: "fusionHeadCausal..." must not match "Head"
    est = {"HeadCausal": "F2_head_causal", "Head": "F2_head", "Optical": "F0", "Kalman": "F2",
           "Causal": "F2_causal", "Position": "F2P", "Intake": "F2_intake"}
    for k in keys:
        part = "PTwo" if k.endswith("PTwo") else "POne"
        pid = _pid(R, k, part)
        seg = ctx.table("ref_fusion", "segments")
        seg = seg[seg.pid == pid]
        arr = ctx.arrays("ref_fusion", pid)
        if k.startswith("fusionPaired"):
            q = k[len("fusionPaired"):-len(part)]
            q = q[len("Head"):] if q.startswith("Head") else q      # VD42: estimator F2_head
            _, akey = FUSION_COL[q]
            e = _flt(R, k).get("estimator", "F2")
            d = (np.asarray(arr[akey.format(e=e)], float)
                 - np.asarray(arr[akey.format(e="F0")], float))
            R.value(k, float(np.nanmean(d)), note=f"{pid}: mean of {e} - F0 over "
                    f"{int(np.isfinite(d).sum())} frames of the held-out tasks")
            lo, hi = _block_boot(d, np.asarray(arr["t_master_s"], float))
            R.ci(k, lo, hi, kind="mc", note="own 1-s block bootstrap, 20000 resamples")
            continue
        name = next(n for n in est if k.startswith(f"fusion{n}"))
        q = k[len(f"fusion{name}"):-len(part)]
        col, _ = FUSION_COL[q]
        e = est[name]
        r = seg[(seg.estimator == e) & (seg["query"] == "frames")]
        assert r.segment.is_unique, f"duplicate task rows for {k}"
        ok = _rows_match_frames(seg, arr, e, q)
        R.value(k, float(np.median(r[col].to_numpy(float))),
                note=f"{pid} {e}: median over {len(r)} held-out tasks; rows reproduce the "
                     f"pooled RMS of the stored per-frame errors: {ok}")
        if not ok:
            R.value(k, math.nan, note="per-task rows do not reproduce the per-frame errors")
        R.n(k, 1, note="one participant")


def _smooth_err(ctx: Any, R: Any) -> None:
    keys = [k for k in KEYS if k.startswith("smoothErr") and k in R.numbers]
    if not keys:
        return
    est = {"Optical": "F0", "Lowpass": "F0_lp6", "Kalman": "F2"}
    for k in keys:
        part = "PTwo" if k.endswith("PTwo") else "POne"
        pid = _pid(R, k, part)
        e = est[k[len("smoothErr"):].split("OpenClose")[0]]
        sm = ctx.table("ref_fusion", "smoothness_common")
        sm = sm[(sm.pid == pid) & (sm.estimator == e)]
        arr = ctx.arrays("ref_fusion", pid)
        ref = np.asarray(arr["incisor_q200_qualisys_mm"], float)
        d2s = {c: np.sum((np.asarray(arr[f"incisor_q200_{c}_mm"], float) - ref) ** 2, axis=1)
               for c in ("F0", "F0_lp6", "F2", "F2P")}          # COMMON_EST of the stage
        common = np.all([np.isfinite(v) for v in d2s.values()], axis=0)
        d2 = d2s[e][common]
        pooled = math.sqrt(float(np.mean(d2)))
        nfin = int(common.sum())
        rows = math.sqrt(float((sm["n"] * sm["err_rms_mm"] ** 2).sum() / sm["n"].sum()))
        ok = int(sm["n"].sum()) == nfin and abs(rows - pooled) <= 1e-9 * pooled
        r = sm[sm.segment == "open_close"]
        assert len(r) == 1, f"one open-close row expected for {k}"
        R.value(k, float(r["err_rms_mm"].iloc[0]) if ok else math.nan,
                note=f"{pid} {e} open-close common-frame row; rows reproduce the pooled RMS "
                     f"of the stored 200-Hz trajectories on the common frames ({nfin}): {ok}")
