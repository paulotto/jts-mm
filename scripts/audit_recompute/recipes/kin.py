# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J32 A3 recipes: the JNER kinematics numbers (S1 reference values, reliability, C1 hinge
against its noise nulls, the requirements rows, C3a IMU opening, the coupling and workspace
descriptions), recomputed from the stored per-participant tables and arrays of the frozen
store.

Independent of ``biomech.stats`` / ``biomech.viz`` (J32): every definition is
re-implemented here from its documentation (module docstrings of
``stats/cohort_kinematics.py``, ``stats/requirements.py``, ``stats/cohort_misc.py``,
``uncertainty/montecarlo.py``, ``viz/derived*.py``); bootstrap intervals are own resamples
(own seed, ``kind="mc"``) except the BCa of a median, the own exact-bootstrap BCa (change log
D40); exact tests / order statistics / F intervals are deterministic.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats as sps

from recipes._common import (OWN_SEED, harrell_davis, holm_sm, median,
                             signed_rank_exact)

KEYS = [
    # derived tables
    "axisBehindPlausibleN", "axisBelowPlausibleN", "axisDirMeasured", "axisDirPredicted",
    "condPathIncl", "couplingSlopeNegN", "tmjSmallTenAbove", "tmjSmallTenPHolm",
    "tmjSmallTenRatio", "tmjSmallTenTested", "tmjSmallTwelveDegPHolm", "tmjSmallTwentyPHolm",
    "incSpeedChewing", "incSpeedOpenClose", "reqMaxAboveConf", "reqUpperMinN",
    "wsAboveHeightMax", "wsAboveHeightMedian", "wsBehindMedian", "wsOutsideMedian",
    "wsFillFrontal", "wsFillSagittal",
    # requirements
    "reqFreeOpenVel", "reqHingeFit", "reqHingeTmj", "reqImuLoaGenericUpper",
    "reqImuLoaOwnUpper", "reqImuRmse", "reqLowerOrder", "reqOpeningAngleLower",
    "reqOpeningLower", "reqPosteriorExcursion", "reqTranslationLower",
    "reqOpening", "reqOpeningAngle",
    "reqPeakVelocityLower",
    # sensitivity
    "lpTwelveOpening", "lpTwelvePeakVelocity",
    # stats_imu
    "imuPropSlopeGeneric", "imuPropSlopeOwn", "imuOpeningCycles",
    # stats_kinematics
    "geoAxisOffset", "couplingGenericRms", "couplingSlope", "couplingSlopeMin",
    "hingeRatio", "hingeInvivoP", "hingeMotionAbove", "hingeMotionP", "hingeMotionRatio",
    "hingeMotionTested", "hingeSlowAbove", "hingeSlowP", "hingeSlowRatio", "hingeSlowTested",
    "tmjInvivoAbove", "tmjInvivoP", "tmjInvivoRatio", "tmjInvivoTested",
    "tmjInvivoPlausibleAbove", "tmjInvivoPlausibleTested", "tmjInvivoPlausibleRatio",
    "tmjInvivoPlausibleP",
    "hingeTmjMax", "hingeTmjMin", "geoHingeRadius",
    "iccOpening", "iccOpeningAngle", "iccPeakVelocity", "iccProtrusion",
    "mdcOpening", "mdcOpeningAngle", "mdcPeakVelocity", "mdcProtrusion",
    # uncertainty
    "hingeBenchNoiseMax", "hingeBenchNoiseMin", "hingeInvivoNoiseMax", "hingeInvivoNoiseMin",
]

P95 = 0.95              # E31 design quantile
CONF = 0.95             # one-sided order-statistic confidence (E31)
MOVE_TASKS = ("open_close", "protrusion_retrusion", "left_right", "chewing", "free_motion")
N_BOOT = 4000           # as the pipeline's describe (own seed)
N_BOOT_CLUSTER = 2000   # as the pipeline's cluster bootstrap (own seed)


def run(ctx: Any, R: Any) -> None:
    cache: dict[str, Any] = {}
    for fn in (_hinge_noise, _hinge_small, _reliability, _geometry, _coupling, _condyle_path,
               _requirements_capacity, _requirements_perf, _imu, _workspace, _incisal_speed,
               _lowpass12):
        fn(ctx, R, cache)


# ---------------------------------------------------------------------------------------------
# small independent helpers
# ---------------------------------------------------------------------------------------------
def _finite(v: Any) -> np.ndarray:
    x = np.asarray(v, float)
    return x[np.isfinite(x)]


def _cohort_median(R: Any, key: str, values: Any) -> None:
    """Cohort median with the own exact-bootstrap BCa interval (``R.median_interval``,
    change log D40; the pipeline: ``describe`` gives a CI only for n >= 4 and a non-constant
    sample) and n = finite values."""
    x = _finite(values)
    R.value(key, median(x))
    e = R.numbers.get(key) or {}
    if e.get("ci") is not None:
        R.median_interval(key, x, n_boot=N_BOOT)
    if e.get("n") is not None:
        R.n(key, int(x.size))


def _order_lower(n: int, p: float = P95, conf: float = CONF) -> int:
    """Largest k with P(X(k) <= Q_p) = P(Bin(n, p) >= k) >= conf (0 if none); written out
    with the binomial pmf summed from k to n."""
    best = 0
    for k in range(1, n + 1):
        cov = sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))
        if cov >= conf:
            best = k
    return best


def _upper_exists(n: int, p: float = P95, conf: float = CONF) -> bool:
    """A one-sided upper conf bound X(k) of the p-quantile exists for some k <= n:
    P(X(k) >= Q_p) = P(Bin(n, p) <= k - 1) >= conf; the largest attainable is k = n,
    P(Bin <= n - 1) = 1 - p^n."""
    return any(sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(0, k))
               >= conf for k in range(1, n + 1))


def _theil_sen(y: np.ndarray, x: np.ndarray) -> float:
    """Median of the pairwise slopes (Sen 1968), pairs with distinct x."""
    i, j = np.triu_indices(len(x), k=1)
    dx = x[j] - x[i]
    ok = dx != 0
    return float(np.median((y[j] - y[i])[ok] / dx[ok]))


def _ba_rm(d: np.ndarray, g: np.ndarray) -> dict[str, float]:
    """Bland & Altman (2007) repeated-measures pieces from a one-way ANOVA of the differences
    by participant (true value varying)."""
    df = pd.DataFrame({"d": d, "g": g})
    grp = df.groupby("g")["d"]
    m = grp.size().to_numpy(float)
    means = grp.mean().to_numpy(float)
    N, k = float(len(df)), len(m)
    mu = float(df["d"].mean())
    msb = float(np.sum(m * (means - mu) ** 2) / (k - 1))
    msw = float(((df["d"] - grp.transform("mean")) ** 2).sum() / (N - k))
    D = float((N ** 2 - np.sum(m ** 2)) / ((k - 1) * N))
    return {"mu": mu, "msb": msb, "msw": msw, "D": D, "k": k, "N": N, "m": m}


def _mover_max_abs_loa(d: np.ndarray, g: np.ndarray, alpha: float = 0.05
                       ) -> tuple[float, float, float]:
    """max |LoA| = |mu| + z s with its MOVER interval (Zou 2013; Donner & Zou 2012), written
    from the definition: s^2 = MSB/D + (1 - 1/D) MSW (each term an exact scaled chi-square
    with k - 1 and N - k df), mu with a t interval on k - 1 df and variance
    s_b^2 sum m_i^2 / N^2 + s_w^2 / N; the interval of |mu| is [0 or min |limits|,
    max |limits|]. A negative between-participant variance falls back to MSW alone."""
    a = _ba_rm(d, g)
    z = 1.96
    k, N, m, D = a["k"], a["N"], a["m"], a["D"]
    s2b = max((a["msb"] - a["msw"]) / D, 0.0)
    terms = ([(a["msb"] / D, k - 1), (a["msw"] * (1 - 1 / D), N - k)] if s2b > 0
             else [(a["msw"], N - k)])
    s2 = sum(t for t, _ in terms)
    lo_sq, hi_sq = 0.0, 0.0
    for t, df in terms:
        l1 = t * df / sps.chi2.ppf(1 - alpha / 2, df)
        u1 = t * df / sps.chi2.ppf(alpha / 2, df)
        l1, u1 = min(l1, u1), max(l1, u1)
        lo_sq += (t - l1) ** 2
        hi_sq += (u1 - t) ** 2
    s = math.sqrt(s2)
    ls = math.sqrt(max(s2 - math.sqrt(lo_sq), 0.0))
    us = math.sqrt(s2 + math.sqrt(hi_sq))
    mu = a["mu"]
    se = math.sqrt(s2b * float(np.sum(m ** 2)) / N ** 2 + a["msw"] / N)
    tq = sps.t.ppf(1 - alpha / 2, k - 1)
    lmu, umu = mu - tq * se, mu + tq * se
    amu = abs(mu)
    u_a = max(abs(lmu), abs(umu))
    l_a = 0.0 if lmu <= 0.0 <= umu else min(abs(lmu), abs(umu))
    theta = amu + z * s
    return (theta, theta - math.sqrt((amu - l_a) ** 2 + z ** 2 * (s - ls) ** 2),
            theta + math.sqrt((u_a - amu) ** 2 + z ** 2 * (us - s) ** 2))


def _plausible(ctx: Any) -> set[str]:
    """D18 condyle plausibility as stored by the kinematics stage (anatomy, flag == 1)."""
    an = ctx.table("kinematics", "anatomy").drop_duplicates("pid")
    cp = pd.to_numeric(an["condyles_plausible"], errors="coerce")
    return set(an.loc[cp.eq(1), "pid"])


def _arrays(ctx: Any, cache: dict, pid: str) -> dict:
    key = f"arr:{pid}"
    if key not in cache:
        try:
            cache[key] = ctx.arrays("kinematics", pid)
        except (KeyError, FileNotFoundError, ValueError):
            cache[key] = {}
    return cache[key]


# ---------------------------------------------------------------------------------------------
# C1: hinge residual against the noise nulls (uncertainty:hinge_noise per participant)
# ---------------------------------------------------------------------------------------------
NULLS = {  # key prefix -> (null tag, observed model column)
    "hingeInvivo": ("invivo", "obs_hinge_fit_mm"),
    "hingeSlow": ("invivo_slow", "obs_hinge_fit_mm"),
    "hingeMotion": ("invivo_motion", "obs_hinge_fit_mm"),
    "tmjInvivo": ("invivo_tmj", "obs_hinge_tmj_mm"),
}


def _hinge_noise(ctx: Any, R: Any, cache: dict) -> None:
    """Per participant ratio = observed RMS incisal residual of the null's model (best-fit
    hinge; the hinge through the condyle points for the *_tmj nulls, D33) / the null's P99;
    tested = the null exists (finite P99 > 0), above = observed > P99. Cohort: median ratio
    with BCa CI, one-sided exact signed-rank of log(ratio) > 0 (D24)."""
    hn = ctx.table("uncertainty", "hinge_noise")
    hinge = ctx.table("kinematics", "hinge")
    for prefix, (tag, obs_col) in NULLS.items():
        model = "hinge_tmj" if tag.endswith("_tmj") else "hinge_fit"
        # the observed residual from kinematics:hinge (the fit table), not the copy in hinge_noise
        obs = hn.pid.map(hinge[hinge.model == model].set_index("pid").rms_incisor_mm) \
            .to_numpy(float)
        p99 = pd.to_numeric(hn[f"null_{tag}_p99_mm"], errors="coerce").to_numpy(float)
        tested = np.isfinite(p99) & (p99 > 0) & np.isfinite(obs)
        ratio = np.where(tested, obs / np.where(tested, p99, 1.0), np.nan)
        above = tested & (obs > p99)
        r = ratio[tested]
        _, p = signed_rank_exact(np.log(r[r > 0]), "greater")
        if f"{prefix}Tested" in KEYS:
            R.value(f"{prefix}Tested", int(tested.sum()))
        if f"{prefix}Above" in KEYS:
            R.value(f"{prefix}Above", int(above.sum()))
            R.n(f"{prefix}Above", int(tested.sum()))
        if f"{prefix}Ratio" in KEYS:
            _cohort_median(R, f"{prefix}Ratio", r)
        R.value(f"{prefix}P", p)
        if tag == "invivo":   # hinge_noise_summary: describe(ratio_invivo), stat median
            _cohort_median(R, "hingeRatio", r)
        if tag == "invivo_tmj":   # D18 subset: participants with plausible condyle points
            pl = np.isin(hn.pid.to_numpy(), list(_plausible(ctx))) & tested
            rp = ratio[pl]
            _, pp = signed_rank_exact(np.log(rp[rp > 0]), "greater")
            R.value("tmjInvivoPlausibleTested", int(pl.sum()))
            R.value("tmjInvivoPlausibleAbove", int((above & pl).sum()))
            R.n("tmjInvivoPlausibleAbove", int(pl.sum()))
            from recipes.emg_ml import median_ci   # adds the study-seed check (J32.2)
            median_ci(R, "tmjInvivoPlausibleRatio", rp)
            R.value("tmjInvivoPlausibleP", pp)
    for key in ("hingeBenchNoiseMax", "hingeBenchNoiseMin", "hingeInvivoNoiseMax",
                "hingeInvivoNoiseMin"):
        R.no_recompute(key, "extreme (min/max) of the stored per-participant Monte-Carlo null "
                            "P99 (uncertainty:hinge_noise); the draws are not stored, the null "
                            "itself is re-derived for P3/P12 in A4 layer 2")


# ---------------------------------------------------------------------------------------------
# J29: hinge at the joint over the first part of the opening (audit file, per participant)
# ---------------------------------------------------------------------------------------------
def _hinge_small(ctx: Any, R: Any, cache: dict) -> None:
    """From the per-participant rows of ``audit/j29_hinge_small_<snap>.parquet``: per level
    (mm10, mm20, deg12; purpose primary) ratio = obs / P99 over the tested participants,
    above = obs > P99, median ratio with BCa CI, exact one-sided signed-rank of log ratio > 0,
    Holm over the three levels (the J29 family)."""
    snap = getattr(ctx.config, "snapshot", None) or "live"
    from biomech.results import audit as AU   # the verified audit-file reader (J33 B3)

    d = AU.read_parquet(ctx.config, f"j29_hinge_small_{snap}.parquet")
    res = {}
    for kind, lv, lk in (("mm", 10.0, "mm10"), ("mm", 20.0, "mm20"), ("deg", 12.0, "deg12")):
        g = d[(d.purpose == "primary") & (d.kind == kind) & (d.level == lv)]
        t = g[g.tested.astype(bool)]
        ratio = t.obs_mm.to_numpy(float) / t.p99_mm.to_numpy(float)
        ok = np.isfinite(ratio) & (ratio > 0)
        _, p = signed_rank_exact(np.log(ratio[ok]), "greater")
        res[lk] = {"n": len(t), "above": int((t.obs_mm > t.p99_mm).sum()), "ratio": ratio,
                   "p": p}
    ph = holm_sm([res[k]["p"] for k in ("mm10", "mm20", "deg12")])
    R.value("tmjSmallTenPHolm", ph[0])
    R.value("tmjSmallTwentyPHolm", ph[1])
    R.value("tmjSmallTwelveDegPHolm", ph[2])
    R.value("tmjSmallTenTested", res["mm10"]["n"])
    R.value("tmjSmallTenAbove", res["mm10"]["above"])
    R.n("tmjSmallTenAbove", res["mm10"]["n"])
    _cohort_median(R, "tmjSmallTenRatio", res["mm10"]["ratio"])


# ---------------------------------------------------------------------------------------------
# reliability: ICC(3,1), SEM, MDC95 across cycles (kinematics:cycles)
# ---------------------------------------------------------------------------------------------
REL = {("open_close", "opening_mm"): ("iccOpening", "mdcOpening"),
       ("open_close", "theta_y_deg"): ("iccOpeningAngle", "mdcOpeningAngle"),
       ("open_close", "peak_open_vel_dps"): ("iccPeakVelocity", "mdcPeakVelocity"),
       ("protrusion_retrusion", "protrusion_mm"): ("iccProtrusion", "mdcProtrusion")}
K_REPS = 8


def _icc31_f(Y: np.ndarray, alpha: float = 0.05) -> tuple[float, float, float]:
    """ICC(3,1) (consistency, single) from the two-way ANOVA mean squares and its exact
    F-based interval (Shrout & Fleiss 1979; McGraw & Wong 1996, case 3):
    F = MSR / MSE, F_L = F / F_{1-a/2}(n-1, (n-1)(k-1)), F_U = F * F_{1-a/2}((n-1)(k-1), n-1),
    limits (F_x - 1) / (F_x + k - 1)."""
    n, k = Y.shape
    gm = Y.mean()
    ssr = k * np.sum((Y.mean(axis=1) - gm) ** 2)
    ssc = n * np.sum((Y.mean(axis=0) - gm) ** 2)
    sse = np.sum((Y - gm) ** 2) - ssr - ssc
    msr, mse = ssr / (n - 1), sse / ((n - 1) * (k - 1))
    icc = (msr - mse) / (msr + (k - 1) * mse)
    F = msr / mse
    df1, df2 = n - 1, (n - 1) * (k - 1)
    fl = F / sps.f.ppf(1 - alpha / 2, df1, df2)
    fu = F * sps.f.ppf(1 - alpha / 2, df2, df1)
    return float(icc), float((fl - 1) / (fl + k - 1)), float((fu - 1) / (fu + k - 1))


def _reliability(ctx: Any, R: Any, cache: dict) -> None:
    """Per task/metric over the ok cycles: participants with >= 8 cycles, their first 8 by
    cycle number (raters = the j-th kept cycle in the table's row order); ICC(3,1) with its F
    interval (reported to 2 decimals: the pipeline's pingouin rounds the CI), SEM = SD of all
    kept values (ddof 1) * sqrt(1 - ICC), MDC95 = 1.96 sqrt(2) SEM; n = participants kept."""
    cyc = ctx.table("kinematics", "cycles")
    ok = cyc[cyc.ok.astype(bool)]
    for (task, col), (k_icc, k_mdc) in REL.items():
        g = ok[ok.task == task][["pid", "cycle", col]].dropna()
        cnt = g.groupby("pid")["cycle"].nunique()
        keep = cnt[cnt >= K_REPS].index
        g = g[g.pid.isin(keep)]
        g = g[g.groupby("pid")["cycle"].rank(method="first") <= K_REPS]
        g = g.assign(_r=g.groupby("pid").cumcount())
        Y = g.pivot(index="pid", columns="_r", values=col).to_numpy(float)
        icc, lo, hi = _icc31_f(Y)
        sd = float(g[col].std(ddof=1))
        mdc = 1.96 * math.sqrt(2) * sd * math.sqrt(max(1 - icc, 0.0))
        R.value(k_icc, icc)
        R.ci(k_icc, round(lo, 2), round(hi, 2), kind="exact",
             note="F interval rounded to 2 decimals as pingouin reports it")
        R.n(k_icc, len(keep))
        R.value(k_mdc, mdc)


# ---------------------------------------------------------------------------------------------
# D21 geometry: hinge radius, axis offset, axis location
# ---------------------------------------------------------------------------------------------
def _geometry(ctx: Any, R: Any, cache: dict) -> None:
    """Per-participant geometry (kinematics:geometry, the per-participant stage table):
    hinge radius median over all; axis offset = hypot(dx, dz) of the axis pierce point from
    the condyle midpoint, median over the plausible participants (anatomy flag); counts of
    dx < 0 (behind) and dz < 0 (below) among the plausible participants with an axis."""
    geo = ctx.table("kinematics", "geometry").drop_duplicates("pid").set_index("pid")
    pl = _plausible(ctx)
    _cohort_median(R, "geoHingeRadius", geo.hinge_radius_mm)
    off = np.hypot(geo.hinge_axis_dx_mm.astype(float), geo.hinge_axis_dz_mm.astype(float))
    _cohort_median(R, "geoAxisOffset", off[off.index.isin(pl)])
    g = geo[geo.index.isin(pl)].dropna(subset=["hinge_axis_dx_mm", "hinge_axis_dz_mm"])
    R.value("axisBehindPlausibleN", int((g.hinge_axis_dx_mm < 0).sum()))
    R.n("axisBehindPlausibleN", len(g))
    R.value("axisBelowPlausibleN", int((g.hinge_axis_dz_mm < 0).sum()))
    R.n("axisBelowPlausibleN", len(g))
    # hinge_summary hinge_tmj extremes: from the per-participant fit table
    h = ctx.table("kinematics", "hinge")
    v = _finite(h[h.model == "hinge_tmj"].rms_incisor_mm)
    R.value("hingeTmjMax", float(v.max()))
    R.n("hingeTmjMax", v.size)
    R.value("hingeTmjMin", float(v.min()))
    R.n("hingeTmjMin", v.size)


# ---------------------------------------------------------------------------------------------
# X9 coupling: per-participant slope and generic-model RMS from the stored cycle curves
# ---------------------------------------------------------------------------------------------
def _coupling(ctx: Any, R: Any, cache: dict) -> None:
    """From the per-participant arrays ``coupling__tmj_mid_ant_mm`` (cycles x angle grid):
    the participant curve = pointwise median where >= 3 cycles are finite; slope = Theil-Sen
    over 5..15 deg (>= 3 points); generic RMS = RMS of the curve minus the pointwise median
    of the other participants' curves where >= max(3, (N-1) // 2) of them are finite
    (>= 3 common angles). Participant order and set: the store's participants."""
    pids = list(ctx.pids())
    grid, curves = None, []
    for pid in pids:
        a = _arrays(ctx, cache, pid)
        if grid is None and "coupling__grid_deg" in a:
            grid = np.asarray(a["coupling__grid_deg"], float)
        curves.append(a.get("coupling__tmj_mid_ant_mm"))
    M = []
    for arr in curves:
        arr = np.asarray(arr if arr is not None else np.empty((0, 0)), float)
        if arr.ndim != 2 or arr.shape[0] == 0 or arr.shape[1] != grid.size:
            M.append(np.full(grid.size, np.nan))
            continue
        cnt = np.isfinite(arr).sum(axis=0)
        med = np.array([np.median(c[np.isfinite(c)]) if n >= 3 else np.nan
                        for c, n in zip(arr.T, cnt)])
        M.append(med)
    M = np.array(M)
    win = (grid >= 5.0) & (grid <= 15.0)
    slopes, rms = [], []
    for i in range(len(M)):
        m = M[i]
        sel = win & np.isfinite(m)
        slopes.append(_theil_sen(m[sel], grid[sel]) if sel.sum() >= 3 else np.nan)
        oth = np.delete(M, i, axis=0)
        need = max(3, len(oth) // 2)
        gen = np.array([np.median(c[np.isfinite(c)]) if np.isfinite(c).sum() >= need
                        else np.nan for c in oth.T])
        both = np.isfinite(m) & np.isfinite(gen)
        rms.append(float(np.sqrt(np.mean((m[both] - gen[both]) ** 2))) if both.sum() >= 3
                   else np.nan)
    s = _finite(slopes)
    R.value("couplingSlope", median(s))
    if (R.numbers.get("couplingSlope") or {}).get("n") is not None:
        R.n("couplingSlope", s.size)
    R.value("couplingSlopeMin", float(s.min()))
    if (R.numbers.get("couplingSlopeMin") or {}).get("n") is not None:
        R.n("couplingSlopeMin", s.size)
    r = _finite(rms)
    R.value("couplingGenericRms", median(r))
    if (R.numbers.get("couplingGenericRms") or {}).get("n") is not None:
        R.n("couplingGenericRms", r.size)
    R.value("couplingSlopeNegN", int((s < 0).sum()))
    R.n("couplingSlopeNegN", s.size)


# ---------------------------------------------------------------------------------------------
# condyle path: open-close midpoint displacement, axis direction measured/predicted
# ---------------------------------------------------------------------------------------------
def _condyle_path(ctx: Any, R: Any, cache: dict) -> None:
    """Per participant (open-close arrays): condyle-point midpoint; closed = opening angle
    < 1 deg, wide = above the angle's 90th percentile; d = median(wide) - median(closed);
    inclination alpha = atan2(-dz, dx) (below the horizontal); measured axis direction
    = atan2(-dz_axis, -dx_axis) of the axis pierce point relative to the condyle midpoint
    (kinematics:geometry); predicted = 90 - alpha. Medians over the plausible participants."""
    geo = ctx.table("kinematics", "geometry").drop_duplicates("pid").set_index("pid")
    pl = _plausible(ctx)
    rows = []
    for pid in ctx.pids():
        a = _arrays(ctx, cache, pid)
        if "open_close__theta_deg" not in a or "open_close__tmj_left" not in a:
            continue
        th = np.asarray(a["open_close__theta_deg"], float)
        C = (np.asarray(a["open_close__tmj_left"], float)
             + np.asarray(a["open_close__tmj_right"], float)) / 2.0
        ok = np.isfinite(th) & np.all(np.isfinite(C), axis=1)
        if ok.sum() < 10:
            continue
        q90 = np.percentile(th[ok], 90)
        closed, wide = ok & (th < 1.0), ok & (th > q90)
        if not closed.any() or not wide.any():
            continue
        d = np.median(C[wide], axis=0) - np.median(C[closed], axis=0)
        alpha = math.degrees(math.atan2(-d[2], d[0]))
        dx = float(geo.hinge_axis_dx_mm.get(pid, np.nan))
        dz = float(geo.hinge_axis_dz_mm.get(pid, np.nan))
        rows.append({"pid": pid, "pl": pid in pl, "incl": alpha,
                     "dir": math.degrees(math.atan2(-dz, -dx)), "pred": 90.0 - alpha})
    t = pd.DataFrame(rows)
    t = t[t.pl]
    for key, col in (("condPathIncl", "incl"), ("axisDirMeasured", "dir"),
                     ("axisDirPredicted", "pred")):
        x = t[col].to_numpy(float)
        R.value(key, median(x))
        R.n(key, int(t.loc[np.isfinite(x), "pid"].nunique()))


# ---------------------------------------------------------------------------------------------
# requirements: capacity rows (E31) from per-participant values re-derived here
# ---------------------------------------------------------------------------------------------
def _subject_values(ctx: Any, cache: dict) -> pd.DataFrame:
    """Per-participant inputs of the capacity rows, re-derived from the kinematics stage's
    per-participant tables and arrays (not from stats_kinematics:subjects):
    opening = largest observed opening (kinematics:anatomy); opening angle = median theta_y
    over the ok open-close cycles; translation = larger side of the median condyle-point
    excursion of the ok open-close cycles; free-motion peak opening velocity = largest
    positive theta_vel of the free-motion take; posterior excursion = P99 over the five
    movement tasks of max(0, median rest x - x) of the incisal point."""
    if "subj" in cache:
        return cache["subj"]
    cyc = ctx.table("kinematics", "cycles")
    oc = cyc[(cyc.task == "open_close") & cyc.ok.astype(bool)]
    an = ctx.table("kinematics", "anatomy").drop_duplicates("pid").set_index("pid")
    rows = []
    for pid in ctx.pids():
        g = oc[oc.pid == pid]

        def med(c: str) -> float:
            v = _finite(g[c])
            return float(np.median(v)) if v.size else np.nan
        left, right = med("condyle_left_disp_mm"), med("condyle_right_disp_mm")
        tr = np.nanmax([left, right]) if np.isfinite([left, right]).any() else np.nan
        pv = _finite(g["peak_open_vel_dps"])
        a = _arrays(ctx, cache, pid)
        v = _finite(a.get("free_motion__theta_vel", []))
        free = float(v.max()) if v.size and v.max() > 0 else np.nan
        Rr = np.asarray(a.get("rest__incisor", np.empty((0, 3))), float)
        Rr = Rr[np.all(np.isfinite(Rr), axis=1)] if Rr.ndim == 2 else np.empty((0, 3))
        parts = []
        for t in MOVE_TASKS:
            P = np.asarray(a.get(f"{t}__incisor", np.empty((0, 3))), float)
            if P.ndim == 2 and P.shape[1] == 3:
                parts.append(P[np.all(np.isfinite(P), axis=1)])
        P = np.vstack(parts) if parts else np.empty((0, 3))
        post = (float(np.percentile(np.maximum(np.median(Rr[:, 0]) - P[:, 0], 0.0), 99))
                if len(Rr) and len(P) else np.nan)
        rows.append({"pid": pid,
                     "opening_mm": float(an.max_observed_opening_mm.get(pid, np.nan)),
                     "opening_angle_deg": med("theta_y_deg"), "translation_mm": tr,
                     "peak_vel_dps": float(pv.max()) if pv.size else np.nan,
                     "free_peak_open_vel_dps": free, "posterior_excursion_mm": post})
    cache["subj"] = pd.DataFrame(rows).set_index("pid")
    return cache["subj"]


def _requirements_capacity(ctx: Any, R: Any, cache: dict) -> None:
    """E31: value = Harrell-Davis P95 of the participant values, lower bound = X(k) with the
    largest k such that P(Bin(n, 0.95) >= k) >= 0.95; n = finite values. The upper-bound
    facts (p95_upper_bound): smallest n with a one-sided upper bound (1 - 0.95^n >= 0.95)
    and 1 - 0.95^n at the opening row's n."""
    s = _subject_values(ctx, cache)

    def lower(col: str) -> tuple[float, int, int]:
        v = np.sort(_finite(s[col]))
        k = _order_lower(v.size)
        return (float(v[k - 1]) if k else math.nan), k, v.size

    for key, col in (("reqOpeningLower", "opening_mm"),
                     ("reqOpeningAngleLower", "opening_angle_deg"),
                     ("reqTranslationLower", "translation_mm"),
                     ("reqPeakVelocityLower", "peak_vel_dps")):
        lb, k, n = lower(col)
        R.value(key, lb)
        R.n(key, n)
    _, k, n = lower("opening_mm")
    R.value("reqLowerOrder", k)
    R.n("reqLowerOrder", n)
    # the design values themselves (cited by the systems paper as the basis of its application
    # bound): Harrell-Davis P95 of the same participant values (E31)
    for key, col in (("reqOpening", "opening_mm"), ("reqOpeningAngle", "opening_angle_deg")):
        v = _finite(s[col])
        R.value(key, harrell_davis(v, P95))
        R.n(key, v.size)
    for key, col in (("reqFreeOpenVel", "free_peak_open_vel_dps"),
                     ("reqPosteriorExcursion", "posterior_excursion_mm")):
        v = _finite(s[col])
        R.value(key, harrell_davis(v, P95))
        R.n(key, v.size)
    n_open = _finite(s["opening_mm"]).size
    R.value("reqMaxAboveConf", 1.0 - P95 ** n_open)
    R.value("reqUpperMinN", next(m for m in range(1, 10_000) if _upper_exists(m)))
    cache["box_values"] = {
        "opening_mm": harrell_davis(_finite(s["opening_mm"]), P95),
        "posterior_excursion_mm": harrell_davis(_finite(s["posterior_excursion_mm"]), P95),
    }


def _requirements_perf(ctx: Any, R: Any, cache: dict) -> None:
    """C1 misalignment rows: median RMS incisal residual of the hinge model over the
    participants (kinematics:hinge) with BCa CI; C3a angle row: median RMSE of the quaternion
    estimator over the open-close takes (imu:agreement, calibration takes excluded)."""
    h = ctx.table("kinematics", "hinge")
    for key, m in (("reqHingeFit", "hinge_fit"), ("reqHingeTmj", "hinge_tmj")):
        _cohort_median(R, key, h[h.model == m].rms_incisor_mm)
    ag = ctx.table("imu", "agreement")
    oc = ag[(ag.task == "open_close") & ~ag.is_calibration.astype(bool)]
    _cohort_median(R, "reqImuRmse", oc.rmse_quat_deg)


# ---------------------------------------------------------------------------------------------
# C3a IMU opening (cycle level, repeated measures)
# ---------------------------------------------------------------------------------------------
def _imu(ctx: Any, R: Any, cache: dict) -> None:
    """Open-close cycles of imu:cycles, quaternion angle. Generic (LOSO) opening = mean
    coefficients a1, a2 of every other participant's optical model (kinematics:opening_model)
    applied to the IMU peak angle; own model = the participant's model fitted without the
    cycle (kinematics:opening_model_loco where the cycle entered the fit, else the full fit).
    max |LoA| with its MOVER interval (upper end = the macro); proportional bias = OLS slope
    of the difference on the mean, its 95 % interval by an own participant-cluster
    percentile bootstrap."""
    cyc = ctx.table("imu", "cycles")
    g = cyc[cyc.task == "open_close"].reset_index(drop=True)
    R.value("imuOpeningCycles", len(g))
    R.n("imuOpeningCycles", g.pid.nunique())
    om = ctx.table("kinematics", "opening_model").drop_duplicates("pid").set_index("pid")
    th = g.theta_peak_quat_deg.to_numpy(float)
    ref = g.opening_opt_mm.to_numpy(float)
    a1 = g.pid.map(lambda p: om.drop(index=p, errors="ignore").a1_mm_per_deg.mean())
    a2 = g.pid.map(lambda p: om.drop(index=p, errors="ignore").a2_mm_per_deg2.mean())
    loso = a1.to_numpy(float) * th + a2.to_numpy(float) * th ** 2
    c1 = g.pid.map(om.a1_mm_per_deg).to_numpy(float).copy()
    c2 = g.pid.map(om.a2_mm_per_deg2).to_numpy(float).copy()
    try:
        loco = ctx.table("kinematics", "opening_model_loco")
    except (KeyError, FileNotFoundError, ValueError):
        loco = pd.DataFrame()
    if not loco.empty:
        lo = loco.drop_duplicates(["pid", "cycle"]).set_index(["pid", "cycle"])
        for i, (pid, cy) in enumerate(zip(g.pid, g.cycle)):
            if (pid, cy) in lo.index:
                c1[i] = float(lo.loc[(pid, cy), "a1_mm_per_deg"])
                c2[i] = float(lo.loc[(pid, cy), "a2_mm_per_deg2"])
    own = c1 * th + c2 * th ** 2
    pid = g.pid.to_numpy()
    for model, est, k_loa, k_slope in (("loso", loso, "reqImuLoaGenericUpper",
                                        "imuPropSlopeGeneric"),
                                       ("subject", own, "reqImuLoaOwnUpper", "imuPropSlopeOwn")):
        ok = np.isfinite(est) & np.isfinite(ref)
        e, r, p = est[ok], ref[ok], pid[ok]
        _, _, hi = _mover_max_abs_loa(e - r, p)
        R.value(k_loa, hi)
        R.value(k_slope, _slope(e, r))
        lo_b, hi_b = _cluster_boot_slope(e, r, p)
        R.ci(k_slope, lo_b, hi_b, kind="mc")


def _slope(e: np.ndarray, r: np.ndarray) -> float:
    """OLS slope of d = e - r on the mean (e + r) / 2, written out."""
    m, d = (e + r) / 2.0, e - r
    mc = m - m.mean()
    den = float(np.sum(mc ** 2))
    return float(np.sum(mc * (d - d.mean())) / den) if den > 0 else math.nan


def _cluster_boot_slope(e: np.ndarray, r: np.ndarray, g: np.ndarray,
                        n_boot: int = N_BOOT_CLUSTER) -> tuple[float, float]:
    labels = np.unique(g)
    idx = {lab: np.flatnonzero(g == lab) for lab in labels}
    rng = np.random.default_rng(OWN_SEED)
    out = np.full(n_boot, np.nan)
    for b in range(n_boot):
        sel = np.concatenate([idx[lab] for lab in rng.choice(labels, labels.size)])
        out[b] = _slope(e[sel], r[sel])
    v = out[np.isfinite(out)]
    return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


# ---------------------------------------------------------------------------------------------
# workspace (J31): the incisal cloud against the P95 design box
# ---------------------------------------------------------------------------------------------
def _cloud(a: dict) -> np.ndarray:
    """Incisal positions of the five movement tasks minus the rest position (median of the
    rest phase; without one the highest position)."""
    parts = []
    for t in MOVE_TASKS:
        P = a.get(f"{t}__incisor")
        if P is None:
            continue
        P = np.asarray(P, float)
        if P.ndim == 2:
            P = P[np.all(np.isfinite(P), axis=1)]
            if len(P):
                parts.append(P)
    if not parts:
        return np.empty((0, 3))
    P = np.vstack(parts)
    Rr = np.asarray(a.get("rest__incisor", np.empty((0, 3))), float)
    Rr = Rr[np.all(np.isfinite(Rr), axis=1)] if Rr.ndim == 2 else np.empty((0, 3))
    ref = np.median(Rr, axis=0) if len(Rr) else P[int(np.argmax(P[:, 2]))]
    return P - ref


def _box(ctx: Any, cache: dict) -> tuple[np.ndarray, np.ndarray]:
    """P95 design box from the rest position: x from -posterior excursion to +protrusion,
    y +-laterotrusion (larger side), z from -opening to 0; the P95 (Harrell-Davis) values
    recomputed here from the per-participant values."""
    s = _subject_values(ctx, cache)
    cyc = ctx.table("kinematics", "cycles")
    ok = cyc[cyc.ok.astype(bool)]
    pro, lat = [], []
    for pid in ctx.pids():
        pr = _finite(ok[(ok.pid == pid) & (ok.task == "protrusion_retrusion")].protrusion_mm)
        lr = ok[(ok.pid == pid) & (ok.task == "left_right")]
        le = _finite(lr[lr.side == "left"].lateral_mm)
        ri = _finite(-lr[lr.side == "right"].lateral_mm)
        pro.append(pr.max() if pr.size else np.nan)
        sides = [x.max() for x in (le, ri) if x.size]
        lat.append(max(sides) if sides else np.nan)
    P_pro = harrell_davis(_finite(pro), P95)
    P_lat = harrell_davis(_finite(lat), P95)
    P_op = harrell_davis(_finite(s["opening_mm"]), P95)
    P_back = harrell_davis(_finite(s["posterior_excursion_mm"]), P95)
    return np.array([-P_back, -P_lat, -P_op]), np.array([P_pro, P_lat, 0.0])


def _hull(P: np.ndarray) -> np.ndarray | None:
    from scipy.spatial import ConvexHull

    if len(P) < 3:
        return None
    try:
        h = ConvexHull(P)
    except Exception:  # noqa: BLE001 -- collinear / degenerate
        return None
    return P[h.vertices]          # counter-clockwise (2-D qhull order)


def _in_convex(V: np.ndarray, pts: np.ndarray, eps: float = 1e-9) -> np.ndarray:
    """Points inside (or on) the convex polygon V (counter-clockwise vertices): every edge
    cross product >= -eps."""
    inside = np.ones(len(pts), bool)
    for i in range(len(V)):
        a, b = V[i], V[(i + 1) % len(V)]
        cr = (b[0] - a[0]) * (pts[:, 1] - a[1]) - (b[1] - a[1]) * (pts[:, 0] - a[0])
        inside &= cr >= -eps
    return inside


def _workspace(ctx: Any, R: Any, cache: dict) -> None:
    """Per participant with >= 5 positions: share outside the box (any axis), share behind it
    only (x < lower x while inside the y and z ranges), P99 of the height above rest (>= 0).
    Fill per plane (sagittal x-z, frontal y-z): share of a 0.2-mm raster of the box (cell
    centres) inside the union of the participants' convex outlines."""
    lo, hi = _box(ctx, cache)
    eps = 1e-9
    rows, clouds = [], {}
    for pid in ctx.pids():
        P = _cloud(_arrays(ctx, cache, pid))
        if len(P) < 5:
            continue
        clouds[pid] = P
        inside = np.all((P >= lo - eps) & (P <= hi + eps), axis=1)
        side = np.all((P[:, 1:] >= lo[1:] - eps) & (P[:, 1:] <= hi[1:] + eps), axis=1)
        rows.append({"pid": pid, "outside": 100.0 * np.mean(~inside),
                     "behind": 100.0 * np.mean(side & (P[:, 0] < lo[0] - eps)),
                     "above": max(float(np.percentile(P[:, 2], 99)), 0.0)})
    t = pd.DataFrame(rows)
    for key, col, agg in (("wsOutsideMedian", "outside", median),
                          ("wsBehindMedian", "behind", median),
                          ("wsAboveHeightMedian", "above", median),
                          ("wsAboveHeightMax", "above", lambda x: float(np.max(x)))):
        x = t[col].to_numpy(float)
        R.value(key, agg(x))
        R.n(key, int(t.loc[np.isfinite(x), "pid"].nunique()))
    res = 0.2
    for key, (i, j) in (("wsFillSagittal", (0, 2)), ("wsFillFrontal", (1, 2))):
        xs = np.arange(lo[i] + res / 2, hi[i], res)
        ys = np.arange(lo[j] + res / 2, hi[j], res)
        X, Y = np.meshgrid(xs, ys)
        pts = np.column_stack([X.ravel(), Y.ravel()])
        cov = np.zeros(len(pts), bool)
        for P in clouds.values():
            V = _hull(P[:, [i, j]])
            if V is not None:
                cov |= _in_convex(V, pts)
        R.value(key, 100.0 * cov.mean())


# ---------------------------------------------------------------------------------------------
# J22.1 incisal speed
# ---------------------------------------------------------------------------------------------
def _incisal_speed(ctx: Any, R: Any, cache: dict) -> None:
    """Per participant the median peak incisal speed over the ok cycles of the task
    (kinematics:cycles); cohort median with BCa CI, n participants."""
    c = ctx.table("kinematics", "cycles")
    c = c[c.ok.astype(bool)]
    for key, task in (("incSpeedOpenClose", "open_close"), ("incSpeedChewing", "chewing")):
        g = c[c.task == task].dropna(subset=["peak_incisal_speed_mm_s"])
        per = g.groupby("pid")["peak_incisal_speed_mm_s"].apply(lambda s: median(s))
        _cohort_median(R, key, per.to_numpy(float))


# ---------------------------------------------------------------------------------------------
# D20 low-pass 12 Hz sensitivity: the variant's per-participant values from its comparison
# ---------------------------------------------------------------------------------------------
def _lowpass12(ctx: Any, R: Any, cache: dict) -> None:
    """The variant's requirement value = Harrell-Davis P95 of the variant's per-participant
    values, read from the variant column of the frozen comparison (stats_kinematics
    subjects rows; one variant row per participant)."""
    read = Path(getattr(ctx.config, "read_dir", None) or ctx.config.out_dir)
    f = read / "sensitivity" / "lowpass_12hz" / "comparison.parquet"
    if not f.exists():
        snap = getattr(ctx.config, "snapshot", None)
        f = Path(ctx.config.out_dir) / "snapshots" / str(snap) / "sensitivity" / \
            "lowpass_12hz" / "comparison.parquet"
    d = pd.read_parquet(f)
    s = d[(d.stage == "stats_kinematics") & (d.table == "subjects")]
    for key, col in (("lpTwelveOpening", "max_observed_opening_mm"),
                     ("lpTwelvePeakVelocity", "peak_open_vel_max_dps")):
        g = s[(s.column == col)].copy()
        g["pid"] = g.key.str.extract(r"(?:^|\|)pid=([^|]+)")[0]
        g = g[pd.to_numeric(g.variant, errors="coerce").notna()]
        assert g.pid.is_unique, f"{col}: more than one variant row per participant"
        R.value(key, harrell_davis(g.variant.to_numpy(float), P95),
                note=f"variant values of {len(g)} participants")
