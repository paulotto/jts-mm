#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Independent recomputation of the headline numbers (calculation audit).

Reads a frozen store (``--snapshot TAG``) through ``biomech.config`` / ``DataContext`` only
for *loading*; every statistic is re-derived here with independent code (numpy, scipy,
statsmodels) -- never with ``biomech.stats`` helpers -- and compared with the exported
``numbers.json`` (macro keys) or with the stored table cell it should equal.

    software/jtsmm/.venv/bin/python scripts/audit_recompute/recompute.py \
        --study icorr2027 --snapshot r9
    software/jtsmm/.venv/bin/python scripts/audit_recompute/recompute.py \
        --study jtsmm_validation --snapshot v7

Output: ``data/analysis/<study>/audit/recompute_<TAG>.csv`` with columns
``key, pipeline, recomputed, rel_diff, status, note``:

* ``PASS`` / ``FAIL``: deterministic value, relative tolerance 1e-6 (absolute 1e-9 near 0);
* ``INFO``: a comparison that is not expected to be equal (bootstrap point values with an
  independent resampling, or an alternative method, e.g. a t-interval next to the
  percentile bootstrap); ``rel_diff`` is reported for reading, not judged;
* ``NEW``: a value the pipeline does not produce yet (e.g. the per-participant impedance
  test of E30, the order-statistic bound of E31); ``pipeline`` is empty;
* ``MISSING``: the pipeline value or its inputs are absent.

Participants appear as pseudonyms (P1, P2, ...) in the keys, never as study ids.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import sys
import warnings
from pathlib import Path
from typing import Any, Callable, Iterable

import numpy as np
import pandas as pd
from scipy import signal as sps_signal
from scipy import stats as sps
from statsmodels.stats.multitest import multipletests

REPO = Path(__file__).resolve().parents[2]
# study id -> folder under experiments/ (the dataset study icorr2027 lives in dataset_study)
STUDY_FOLDERS = {"icorr2027": "dataset_study"}
NUMBERS = {
    "icorr2027": REPO / "data/analysis/icorr2027/paper_dataset/journal/numbers.json",
    "jtsmm_validation": REPO / "data/analysis/jtsmm_validation/paper_systems/numbers.json",
}
RTOL = 1e-6
ATOL = 1e-9


# ---------------------------------------------------------------------------------------------
# result collection
# ---------------------------------------------------------------------------------------------
class Audit:
    def __init__(self, numbers: dict[str, Any] | None) -> None:
        self.rows: list[dict[str, Any]] = []
        self.numbers = numbers or {}

    def macro(self, key: str) -> float:
        e = self.numbers.get(key)
        if e is None or e.get("value") is None:
            return math.nan
        try:
            return float(e["value"])
        except (TypeError, ValueError):
            return math.nan

    def add(self, key: str, pipeline: Any, recomputed: Any, *, kind: str = "exact",
            note: str = "", rtol: float = RTOL) -> None:
        p = _num(pipeline)
        r = _num(recomputed)
        rel = math.nan
        if np.isfinite(p) and np.isfinite(r):
            rel = abs(r - p) / max(abs(p), ATOL) if abs(r - p) > ATOL else 0.0
        if kind == "new":
            status = "NEW" if np.isfinite(r) else "MISSING"
            p = math.nan
        elif not np.isfinite(r) and not np.isfinite(p):
            status = "PASS" if kind == "exact" else "INFO"
            note = (note + "; both NaN").strip("; ")
        elif not np.isfinite(p) or not np.isfinite(r):
            status = "MISSING" if not np.isfinite(p) else "FAIL"
        elif kind == "info":
            status = "INFO"
        else:
            status = "PASS" if rel <= rtol else "FAIL"
        self.rows.append({"key": key, "pipeline": p, "recomputed": r, "rel_diff": rel,
                          "status": status, "note": note})

    def macro_check(self, key: str, recomputed: Any, *, kind: str = "exact",
                    note: str = "") -> None:
        self.add(key, self.macro(key), recomputed, kind=kind, note=note)

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.rows, columns=["key", "pipeline", "recomputed", "rel_diff",
                                                "status", "note"])


def _num(x: Any) -> float:
    if x is None:
        return math.nan
    if isinstance(x, (bool, np.bool_)):
        return float(x)
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


def guard(audit: Audit, label: str, fn: Callable[[], None]) -> None:
    """Run one block; a failure becomes a MISSING row instead of stopping the audit."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fn()
    except Exception as exc:  # noqa: BLE001 -- the audit must report, not crash
        audit.rows.append({"key": f"{label}.error", "pipeline": math.nan,
                           "recomputed": math.nan, "rel_diff": math.nan, "status": "MISSING",
                           "note": f"{type(exc).__name__}: {exc}"[:300]})


# ---------------------------------------------------------------------------------------------
# independent statistics (written here; not biomech.stats)
# ---------------------------------------------------------------------------------------------
def pct_linear(v: np.ndarray, q: float) -> float:
    """Percentile with linear interpolation between order statistics (Hyndman-Fan type 7),
    written out: h = (n - 1) q / 100, x_(floor h) + frac * (x_(floor h + 1) - x_(floor h))."""
    x = np.sort(np.asarray(v, float)[np.isfinite(np.asarray(v, float))])
    if x.size == 0:
        return math.nan
    h = (x.size - 1) * q / 100.0
    lo = int(math.floor(h))
    hi = min(lo + 1, x.size - 1)
    return float(x[lo] + (h - lo) * (x[hi] - x[lo]))


def median(v: Iterable[float]) -> float:
    x = np.sort(np.asarray(list(v), float))
    x = x[np.isfinite(x)]
    if x.size == 0:
        return math.nan
    m = x.size // 2
    return float(x[m]) if x.size % 2 else float((x[m - 1] + x[m]) / 2)


def signed_rank_exact(d: np.ndarray, alternative: str = "two-sided") -> tuple[float, float]:
    """Wilcoxon signed-rank by full enumeration of the 2^n sign flips (zeros dropped,
    average ranks for ties); n > 20 falls back to the normal approximation with the tie
    correction (no continuity correction). Returns (W+, p)."""
    d = np.asarray(d, float)
    d = d[np.isfinite(d) & (d != 0)]
    n = d.size
    if n == 0:
        return math.nan, math.nan
    ranks = sps.rankdata(np.abs(d))
    w_plus = float(ranks[d > 0].sum())
    if n <= 20:
        signs = np.array(list(itertools.product((0.0, 1.0), repeat=n)))
        dist = signs @ ranks
        eps = 1e-9
        p_ge = float(np.mean(dist >= w_plus - eps))
        p_le = float(np.mean(dist <= w_plus + eps))
        if alternative == "greater":
            return w_plus, p_ge
        if alternative == "less":
            return w_plus, p_le
        return w_plus, min(1.0, 2 * min(p_ge, p_le))
    mu = n * (n + 1) / 4.0
    _, counts = np.unique(ranks, return_counts=True)
    var = n * (n + 1) * (2 * n + 1) / 24.0 - np.sum(counts ** 3 - counts) / 48.0
    z = (w_plus - mu) / math.sqrt(var)
    if alternative == "greater":
        return w_plus, float(sps.norm.sf(z))
    if alternative == "less":
        return w_plus, float(sps.norm.cdf(z))
    return w_plus, float(2 * sps.norm.sf(abs(z)))


def holm_sm(p: list[float]) -> list[float]:
    """Holm adjustment by statsmodels (NaN entries kept out of the family)."""
    p = np.asarray(p, float)
    out = np.full(p.shape, np.nan)
    ok = np.isfinite(p)
    if ok.any():
        out[ok] = multipletests(p[ok], method="holm")[1]
    return out.tolist()


def ba_rm_2007(d: np.ndarray, g: np.ndarray) -> dict[str, float]:
    """Bland & Altman (2007) limits for repeated measures, true value varying: one-way
    ANOVA of the differences by subject; var(single difference) = s_b^2 + s_w^2 with
    s_b^2 = (MS_b - MS_w) / D, D = (N^2 - sum m_i^2) / ((n - 1) N); written with pandas."""
    df = pd.DataFrame({"d": np.asarray(d, float), "g": np.asarray(g)}).dropna()
    N = len(df)
    grp = df.groupby("g")["d"]
    m = grp.size()
    k = len(m)
    if k < 2 or N - k < 1:
        return {"bias": math.nan, "loa_lo": math.nan, "loa_hi": math.nan}
    gm = df["d"].sum() / N
    ss_b = float((m * (grp.mean() - gm) ** 2).sum())
    ss_w = float(((df["d"] - grp.transform("mean")) ** 2).sum())
    ms_b, ms_w = ss_b / (k - 1), ss_w / (N - k)
    D = (N ** 2 - float((m ** 2).sum())) / ((k - 1) * N)
    s2_b = max((ms_b - ms_w) / D, 0.0)
    sd = math.sqrt(s2_b + ms_w)
    return {"bias": gm, "loa_lo": gm - 1.96 * sd, "loa_hi": gm + 1.96 * sd, "sd": sd,
            "sd_within": math.sqrt(ms_w), "sd_between": math.sqrt(s2_b), "n": N, "k": k}


def lin_ccc(x: np.ndarray, y: np.ndarray, ddof: int = 1) -> float:
    """Lin's concordance correlation; ``ddof=0``: Lin (1989) moments (1/n);
    ``ddof=1``: the unbiased moments the pipeline uses."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    ok = np.isfinite(x) & np.isfinite(y)
    x, y = x[ok], y[ok]
    n = x.size
    if n < 3:
        return math.nan
    mx, my = x.sum() / n, y.sum() / n
    sxy = ((x - mx) * (y - my)).sum() / (n - ddof)
    sx2 = ((x - mx) ** 2).sum() / (n - ddof)
    sy2 = ((y - my) ** 2).sum() / (n - ddof)
    return float(2 * sxy / (sx2 + sy2 + (mx - my) ** 2))


def icc_2_1(Y: np.ndarray) -> float:
    """Shrout & Fleiss (1979) ICC(2,1) = McGraw & Wong ICC(A,1) from the two-way ANOVA mean
    squares (targets x raters), via statsmodels ``anova_lm``."""
    import statsmodels.formula.api as smf
    from statsmodels.stats.anova import anova_lm

    Y = np.asarray(Y, float)
    Y = Y[np.isfinite(Y).all(axis=1)]
    n, k = Y.shape
    if n < 3:
        return math.nan
    long = pd.DataFrame({"y": Y.ravel(), "t": np.repeat(np.arange(n), k),
                         "r": np.tile(np.arange(k), n)})
    a = anova_lm(smf.ols("y ~ C(t) + C(r)", long).fit(), typ=1)
    bms = a.loc["C(t)", "mean_sq"]
    jms = a.loc["C(r)", "mean_sq"]
    ems = a.loc["Residual", "mean_sq"]
    return float((bms - ems) / (bms + (k - 1) * ems + k * (jms - ems) / n))


def os_lower_bound(v: np.ndarray, p: float = 0.95, conf: float = 0.95) -> tuple[float, int, float]:
    """Distribution-free one-sided lower confidence bound of the p-quantile: X_(r) with the
    largest r such that P(X_(r) <= Q_p) = P(Bin(n, p) >= r) >= conf. (value, r, coverage)."""
    x = np.sort(np.asarray(v, float)[np.isfinite(np.asarray(v, float))])
    n = x.size
    best = (math.nan, 0, math.nan)
    for r in range(1, n + 1):
        cov = float(sps.binom.sf(r - 1, n, p))          # P(Bin >= r)
        if cov >= conf:
            best = (float(x[r - 1]), r, cov)
    return best


def harrell_davis(v: np.ndarray, p: float = 0.95) -> float:
    """Harrell-Davis quantile estimate, weights from the Beta((n+1)p, (n+1)(1-p)) cdf."""
    x = np.sort(np.asarray(v, float)[np.isfinite(np.asarray(v, float))])
    n = x.size
    if n == 0:
        return math.nan
    a, b = (n + 1) * p, (n + 1) * (1 - p)
    edges = sps.beta.cdf(np.arange(n + 1) / n, a, b)
    return float(np.dot(np.diff(edges), x))


def pseudo_map(pids: list[str]) -> dict[str, str]:
    return {p: f"P{i + 1}" for i, p in enumerate(sorted(pids))}


# ---------------------------------------------------------------------------------------------
# dataset study (icorr2027)
# ---------------------------------------------------------------------------------------------
OPEN_GROUP = ("digastric_l", "digastric_r")


def c2_rows(ctx: Any, a: Audit) -> None:
    on = ctx.table("timing", "onsets")
    tc = ctx.table("stats_timing", "timing_cohort")
    tc = tc[tc.metric == "lead_ms"]
    family = []
    for task, rule in (("open_close", "first"), ("open_close", "drive"),
                       ("chewing", "first"), ("chewing", "drive")):
        o = on[(on.task == task) & (on.direction == "opening") & (on.detector == "tkeo")
               & (on.rule == rule) & on.muscle.isin(OPEN_GROUP)]
        cand = set(o.pid)
        u = o[o.usable.astype(bool)]
        n_use = u.groupby("pid").size()
        per = {pid: median(g.lead_ms) for pid, g in u.groupby("pid")}
        keep = {pid: v for pid, v in per.items() if n_use.get(pid, 0) >= 3}
        excl = sum(1 for pid in cand if n_use.get(pid, 0) < 3)
        vals = np.array(list(keep.values()), float)
        w, p = signed_rank_exact(vals, "greater")
        family.append((task, rule, vals, p, excl))
        row = tc[(tc.task == task) & (tc.direction == "opening") & (tc.detector == "tkeo")
                 & (tc.rule == rule)]
        r = row.iloc[0] if len(row) else {}
        tag = f"c2.{task}.{rule}"
        a.add(f"{tag}.n", r.get("n"), len(vals))
        a.add(f"{tag}.median", r.get("median"), median(vals))
        a.add(f"{tag}.W", r.get("W"), w)
        a.add(f"{tag}.p", r.get("p"), p, note="exact signed-rank by enumeration, one-sided")
        a.add(f"{tag}.n_excluded", r.get("n_excluded_min_cycles"), excl)
        # The same per-participant medians with a two-sided test and a sign test (context)
        a.add(f"{tag}.p_two_sided", None, signed_rank_exact(vals)[1], kind="new",
              note="two-sided exact signed-rank")
    padj = holm_sm([f[3] for f in family])
    names = {("open_close", "first"): "leadOpenFirst", ("open_close", "drive"): "leadOpenDrive",
             ("chewing", "first"): "leadChewFirst", ("chewing", "drive"): "leadChewDrive"}
    for (task, rule, vals, p, excl), ph in zip(family, padj):
        m = names[(task, rule)]
        a.macro_check(m, median(vals))
        a.macro_check(f"{m}PHolm", ph, note="Holm (statsmodels) over the 4 confirmatory rows")
        if f"{m}Excluded" in a.numbers:
            a.macro_check(f"{m}Excluded", excl)
    # requirements table rows must equal the stats_timing rows (H2.4 consistency)
    req = ctx.table("requirements", "requirements").set_index("key")
    for rule in ("first", "drive"):
        row = tc[(tc.task == "open_close") & (tc.direction == "opening")
                 & (tc.detector == "tkeo") & (tc.rule == rule)].iloc[0]
        for col_req, col_t in (("value", "median"), ("ci_lo", "ci_lo"), ("ci_hi", "ci_hi"),
                               ("n", "n")):
            a.add(f"req_vs_stats_timing.lead_{rule}.{col_req}", row[col_t],
                  req.loc[f"lead_{rule}_ms", col_req],
                  note="requirements row vs stats_timing:timing_cohort")
        a.macro_check(f"reqLead{rule.capitalize()}", row["median"])


def impedance_rows(ctx: Any, a: Audit) -> None:
    chk = ctx.table("qc", "emg_check")
    imp = ctx.table("qc_cohort", "impedance")
    mot = chk[chk["take"] == "motion"]
    z = mot.z_kohm.dropna()
    a.macro_check("impMedian", median(z))
    a.macro_check("impQone", pct_linear(z, 25))
    a.macro_check("impQthree", pct_linear(z, 75))
    a.macro_check("impMax", float(z.max()))
    # the right digastric channel (CH3; called digastric_l before the montage fix E37),
    # as numbers_dataset.yaml filters it (J32: the old key named the other side)
    dr = mot[mot.muscle == "digastric_r"].z_kohm.dropna()
    a.macro_check("impDigastricMedian", median(dr))
    # impAboveMotion / impAboveMvc removed 2026-11-09: no contact limit in the dataset paper
    # impNoiseFailMotion / impChecksPassed removed 2026-11-09: the check's noise and line
    # limits have no source; the dataset paper reports no check verdict (J26)
    # second take minus first, same electrodes
    w = chk.pivot_table(index=["pid", "muscle"], columns="order", values="z_kohm")
    d = (w[2] - w[1]).dropna()
    mins = chk[chk.order == 2].groupby("pid").minutes.first()
    a.macro_check("impDropMinutes", median(mins))
    # E30: one value per participant (median change over its muscles), exact test
    per = d.groupby(level="pid").median()
    w_pp, p_pp = signed_rank_exact(per.to_numpy(), "two-sided")
    a.macro_check("impDrop", median(per), note="E30: median of the per-participant medians")
    a.macro_check("impDropP", p_pp, note=f"E30: exact two-sided Wilcoxon over n = {len(per)}")
    a.add("impedance.participants.n", imp[imp["take"] == "second_minus_first"].n.iloc[0],
          len(per))
    _, p_pairs = signed_rank_exact(d.to_numpy(), "two-sided")
    a.add("impedance.pairs.p", None, p_pairs, kind="new",
          note=f"pre-E30: pairs (participant x muscle) as units, n = {len(d)}")
    a.add("impedance.per_participant.n", None, len(per), kind="new")
    a.add("impedance.per_participant.n_negative", None, int((per < 0).sum()), kind="new")
    a.add("impedance.per_participant.median_kohm", None, median(per), kind="new")
    a.add("impedance.per_participant.min_kohm", None, float(per.min()), kind="new")
    a.add("impedance.per_participant.max_kohm", None, float(per.max()), kind="new")
    a.add("impedance.per_participant.p_exact", None, p_pp, kind="new",
          note="E30: exact two-sided Wilcoxon over participants")
    # associations: pooled Spearman and the rank regression with participant + muscle fixed
    import statsmodels.formula.api as smf

    emg = ctx.table("qc", "emg")
    m = mot.drop(columns="unit", errors="ignore").merge(
        emg.drop(columns="unit", errors="ignore"), on=["pid", "muscle"], how="inner")
    assoc = ctx.table("qc_cohort", "impedance_assoc").set_index(
        ["check_quantity", "recorded_quantity"])
    rel = [("z_kohm", "snr_db"), ("z_kohm", "rest_rms_uv"), ("z_kohm", "rest_lf_uv"),
           ("z_kohm", "mains_share_raw"), ("noise_rms_uv", "rest_rms_uv"),
           ("line_peak_uv", "mains_share_raw")]
    res = {}
    for x, y in rel:
        dd = m[["pid", "muscle", x, y]].dropna().reset_index(drop=True)
        rx, ry = dd[x].rank(), dd[y].rank()
        rho = float(np.corrcoef(rx, ry)[0, 1])
        fit = smf.ols("ry ~ rx + C(pid) + C(muscle)",
                      pd.DataFrame({"ry": ry, "rx": rx, "pid": dd.pid, "muscle": dd.muscle})).fit()
        res[(x, y)] = (rho, float(fit.params["rx"]), float(fit.pvalues["rx"]), len(dd))
    # E30: Holm within each family: |Z| against the recorded signal, and check vs check
    fam = {"z_kohm": "recorded", "noise_rms_uv": "check", "line_peak_uv": "check"}
    keys = list(res)
    ph = [np.nan] * len(keys)
    for f in set(fam.values()):
        idx = [i for i, (x, _) in enumerate(keys) if fam[x] == f]
        for i, v in zip(idx, holm_sm([res[keys[i]][2] for i in idx])):
            ph[i] = v
    for ((x, y), (rho, b, p, n)), pa in zip(res.items(), ph):
        r = assoc.loc[(x, y)] if (x, y) in assoc.index else {}
        tag = f"impedance_assoc.{x}.{y}"
        a.add(f"{tag}.n", r.get("n"), n)
        a.add(f"{tag}.rho_pooled", r.get("rho_pooled"), rho)
        a.add(f"{tag}.rho_adj", r.get("rho_adj"), b, note="rank slope, statsmodels OLS")
        a.add(f"{tag}.p_adj", r.get("p_adj"), p)
        a.add(f"{tag}.p_holm", r.get("p_holm"), pa)
    for (x, y), mac in (((("z_kohm", "rest_lf_uv")), "impLf"), (("z_kohm", "snr_db"), "impSnr"),
                        (("z_kohm", "mains_share_raw"), "impMains")):
        rho, b, _, _ = res[(x, y)]
        idx = list(res).index((x, y))
        if f"{mac}Rho" in a.numbers:
            a.macro_check(f"{mac}Rho", rho)
        a.macro_check(f"{mac}Slope", b)
        a.macro_check(f"{mac}PHolm", ph[idx])


def requirements_rows(ctx: Any, a: Audit, pmap: dict[str, str]) -> None:
    s = ctx.table("stats_kinematics", "subjects").set_index("pid")
    req = ctx.table("requirements", "requirements").set_index("key")
    caps = {
        "opening_mm": ("reqOpening", s.max_observed_opening_mm),
        "protrusion_mm": ("reqProtrusion", s.protrusion_mm),
        "laterotrusion_mm": ("reqLaterotrusion",
                             s[["laterotrusion_left_mm", "laterotrusion_right_mm"]].max(axis=1)),
        "opening_angle_deg": ("reqOpeningAngle", s.opening_angle_deg),
        "translation_mm": ("reqTranslation",
                           s[["condyle_left_disp_mm", "condyle_right_disp_mm"]].max(axis=1)),
        "peak_vel_dps": ("reqPeakVelocity", s.peak_open_vel_max_dps),
    }
    bw = ctx.table("imu", "bandwidth")
    use = bw[bw.task.isin(("open_close", "chewing", "free_motion"))
             & ~bw.noise_limited.astype(bool)]
    caps["bandwidth_hz"] = ("reqBandwidth", use.groupby("pid").f95_coh_hz.max())
    outside = {p.pid for p in ctx.cohort.included() if "outside_protocol" in (p.flags or [])}
    adults = [p for p in s.index if p not in outside]
    for key, (mac, ser) in caps.items():
        v = ser.to_numpy(float)
        v = v[np.isfinite(v)]
        p95 = harrell_davis(v)                       # E31: the design value since r10
        a.macro_check(mac, p95, note=f"P95 Harrell-Davis (E31), n = {v.size}")
        a.add(f"req.{key}.p95_linear", None, pct_linear(v, 95), kind="new",
              note="pre-E31 linear interpolation, for comparison")
        a.add(f"req.{key}.n", req.loc[key, "n"], v.size)
        a.add(f"req.{key}.median", req.loc[key, "median"], median(v))
        lb, r, cov = os_lower_bound(v)
        a.add(f"req.{key}.os_lower_bound", None, lb, kind="new",
              note=f"E31: X_({r}) of n = {v.size}, P(X_({r}) <= Q95) = {cov:.3f}")
        a.add(f"req.{key}.harrell_davis_p95", None, harrell_davis(v), kind="new", note="E31")
        a.add(f"req.{key}.max", None, float(v.max()), kind="new",
              note=f"covers >= 80 % of the population with confidence "
                   f"{1 - 0.8 ** v.size:.3f}")
        a.add(f"req.{key}.p_max_above_p95", None, 1 - 0.95 ** v.size, kind="new",
              note="P(sample max > true P95): no finite two-sided upper bound when < 0.975")
        va = ser.reindex(adults).to_numpy(float)
        va = va[np.isfinite(va)]
        a.add(f"req.{key}.p95_adults", None, pct_linear(va, 95), kind="new",
              note=f"reporting population, n = {va.size} (H0)")
        if key == "translation_mm":
            a.macro_check("reqTranslationMedian", median(v))
    # C1 rows: medians of the per-participant RMS residuals. All participants with a hinge
    # fit (n = 14; the participant without jaw IMU has optics). The requirements stage depends on ``imu`` and its cohort
    # context drops participants whose imu stage failed, so its C1 rows are n = 13 (finding,
    # see the note); the macro is compared with the all-participant value.
    h = ctx.table("kinematics", "hinge")
    with_imu = set(ctx.table("imu", "agreement").pid)
    for m, mac in (("hinge_fit", "reqHingeFit"), ("hinge_tmj", "reqHingeTmj")):
        v = h[h.model == m].rms_incisor_mm.to_numpy(float)
        a.macro_check(mac, median(v), note=f"all participants with a hinge fit, n = {v.size}; "
                                           "pipeline row has n = "
                                           f"{int(req.loc[f'misalign_{m}_mm', 'n'])}")
        vi = h[(h.model == m) & h.pid.isin(with_imu)].rms_incisor_mm.to_numpy(float)
        a.add(f"{mac}.imu_subset", a.macro(mac), median(vi),
              note=f"only participants with IMU data (n = {vi.size}): what the requirements "
                   "stage computes after its upstream drop")
        hs = ctx.table("stats_kinematics", "hinge_summary")
        r = hs[(hs.model == m) & (hs.metric == "rms_incisor_mm")]
        if len(r):
            a.add(f"req_vs_hinge_summary.{m}.median", r["median"].iloc[0],
                  req.loc[f"misalign_{m}_mm", "value"],
                  note="requirements row vs stats_kinematics:hinge_summary (C1)")
            a.add(f"req_vs_hinge_summary.{m}.n", r["n"].iloc[0],
                  req.loc[f"misalign_{m}_mm", "n"])
    # hinge vs in-vivo noise: counts and the median ratio
    hn = ctx.table("uncertainty", "hinge_noise")
    ratio = hn.obs_hinge_fit_mm / hn.null_invivo_p99_mm
    a.add("hinge.ratio_invivo.per_participant_max_reldiff", 0.0,
          float(np.nanmax(np.abs(ratio - hn.ratio_invivo) / hn.ratio_invivo)),
          note="stored ratio_invivo vs obs / null P99 (0 expected)", rtol=1e-6)
    tested = ratio.notna()
    a.macro_check("hingeTested", int(tested.sum()))
    a.macro_check("hingeAboveInvivo", int(((hn.obs_hinge_fit_mm > hn.null_invivo_p99_mm)
                                          & tested).sum()))
    a.macro_check("hingeAboveBench", int(((hn.obs_hinge_fit_mm > hn.null_bench_p99_mm)
                                         & hn.null_bench_p99_mm.notna()).sum()))
    a.macro_check("hingeRatio", median(ratio[tested]))
    # one-sided exact test of log(ratio) > 0 over participants (D24 preview)
    a.add("hinge.log_ratio.p_exact_greater", None,
          signed_rank_exact(np.log(ratio[tested].to_numpy()), "greater")[1], kind="new",
          note="D24 preview: cohort Wilcoxon of log(ratio) > 0")
    a.macro_check("condylesPlausible", int(s.condyles_plausible.fillna(0).astype(bool).sum()))


def imu_rows(ctx: Any, a: Audit) -> None:
    ag = ctx.table("imu", "agreement")
    oc = ag[(ag.task == "open_close") & ~ag.is_calibration.astype(bool)]
    a.macro_check("reqImuRmse", median(oc.rmse_quat_deg), note=f"n = {len(oc)}")
    cyc = ctx.table("imu", "cycles")
    om = ctx.table("kinematics", "opening_model").set_index("pid")
    ba = ctx.table("stats_imu", "imu_opening_ba")
    # D26: an open-close cycle that entered the participant's own fit is predicted by the fit
    # without it (stored leave-one-cycle-out coefficients); every other cycle by the full fit
    loco = ctx.table("kinematics", "opening_model_loco")
    lo = loco.drop_duplicates(["pid", "cycle"]).set_index(["pid", "cycle"]) \
        if not loco.empty else None

    def own_coef(g: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
        c1 = g.pid.map(om.a1_mm_per_deg).to_numpy(float).copy()
        c2 = g.pid.map(om.a2_mm_per_deg2).to_numpy(float).copy()
        if lo is not None:
            for i, (pid, cy, task) in enumerate(zip(g.pid, g.cycle, g.task)):
                if task == "open_close" and (pid, cy) in lo.index:
                    c1[i] = float(lo.loc[(pid, cy), "a1_mm_per_deg"])
                    c2[i] = float(lo.loc[(pid, cy), "a2_mm_per_deg2"])
        return c1, c2
    for est in ("quat", "comp"):
        for task in ("open_close", "chewing"):
            g = cyc[cyc.task == task].copy()
            th = g[f"theta_peak_{est}_deg"].to_numpy(float)
            a1, a2 = own_coef(g)
            own = a1 * th + a2 * th ** 2
            # generic (LOSO) model: mean coefficients of every other participant's model.
            # The pipeline's cohort context holds only participants with IMU data, so the
            # generic model averages the other 12 (not 13: the optical model of the participant without jaw-IMU data is unused).
            om_imu = om[om.index.isin(set(cyc.pid))]
            l1 = g.pid.map(lambda p: om_imu.drop(index=p).a1_mm_per_deg.mean()).to_numpy(float)
            l2 = g.pid.map(lambda p: om_imu.drop(index=p).a2_mm_per_deg2.mean()).to_numpy(float)
            loso = l1 * th + l2 * th ** 2
            m1 = g.pid.map(lambda p: om.drop(index=p).a1_mm_per_deg.mean()).to_numpy(float)
            m2 = g.pid.map(lambda p: om.drop(index=p).a2_mm_per_deg2.mean()).to_numpy(float)
            loso_all = m1 * th + m2 * th ** 2
            ref = g.opening_opt_mm.to_numpy(float)
            ok = np.isfinite(loso_all) & np.isfinite(ref)
            r_all = ba_rm_2007(loso_all[ok] - ref[ok], g.pid.to_numpy()[ok])
            row = ba[(ba.task == task) & (ba.estimator == est) & (ba.model == "loso")]
            a.add(f"imu_ba.{task}.{est}.loso_all_others.max_abs_loa",
                  max(abs(row.loa_lo.iloc[0]), abs(row.loa_hi.iloc[0])) if len(row) else None,
                  max(abs(r_all["loa_lo"]), abs(r_all["loa_hi"])), kind="info",
                  note="generic model from all 13 other optical models (including the participant without jaw-IMU data)")
            for model, est_mm in (("subject", own), ("loso", loso)):
                ok = np.isfinite(est_mm) & np.isfinite(ref)
                r = ba_rm_2007(est_mm[ok] - ref[ok], g.pid.to_numpy()[ok])
                row = ba[(ba.task == task) & (ba.estimator == est) & (ba.model == model)]
                tag = f"imu_ba.{task}.{est}.{model}"
                for k in ("bias", "loa_lo", "loa_hi", "sd_within", "sd_between"):
                    a.add(f"{tag}.{k}", row[k].iloc[0] if len(row) else None, r[k])
                worst = max(abs(r["loa_lo"]), abs(r["loa_hi"]))
                if task == "open_close" and est == "quat":
                    mac = "reqImuLoaOwn" if model == "subject" else "reqImuLoaGeneric"
                    a.macro_check(mac, worst, note="max |LoA|, B&A 2007 rewritten")
    # the stored cycle table carries the own-model column: same formula?
    if "opening_subject_quat_mm" in cyc:
        c1, c2 = own_coef(cyc)
        own = c1 * cyc.theta_peak_quat_deg.to_numpy(float) + \
            c2 * cyc.theta_peak_quat_deg.to_numpy(float) ** 2
        dif = np.nanmax(np.abs(own - cyc.opening_subject_quat_mm.to_numpy(float)))
        a.add("imu_cycles.opening_subject_quat_mm.max_abs_diff", 0.0, float(dif))


def ml_rows(ctx: Any, a: Audit) -> None:
    loso = ctx.table("ml_eval", "loso")
    blk = ctx.table("ml_eval", "blocked")
    var = ctx.table("ml_eval", "variants")
    tests = ctx.table("ml_eval", "tests").set_index("test")
    svm = loso[loso.model == "svm"]
    # balanced accuracy re-derived from the stored window-level predictions (primary model):
    # mean over the classes present of the per-class recall, written out
    arr = ctx.store.read_arrays("ml_eval", "_cohort")
    pmap = pseudo_map(ctx.pids())
    worst = 0.0
    n_cmp = 0
    for fs in ("emg_imu", "imu", "emg"):
        for _, r in svm[svm.feature_set == fs].iterrows():
            base = f"pred__{r.pid}__{fs}"
            if f"{base}__y" not in arr:
                continue
            y, yh = arr[f"{base}__y"].astype(int), arr[f"{base}__yhat"].astype(int)
            ba = float(np.mean([np.mean(yh[y == c] == c) for c in np.unique(y)]))
            worst = max(worst, abs(ba - r.balanced_accuracy))
            n_cmp += 1
            if fs == "emg_imu":
                a.add(f"ml.loso.svm.{fs}.{pmap[r.pid]}.ba_from_predictions",
                      r.balanced_accuracy, ba)
    a.add("ml.loso.svm.ba_from_predictions.max_abs_diff", 0.0, worst,
          note=f"{n_cmp} participant x feature-set cells")
    for fs, mac in (("emg_imu", "baLosoEmgImu"), ("imu", "baLosoImu"), ("emg", "baLosoEmg")):
        a.macro_check(mac, median(svm[svm.feature_set == fs].balanced_accuracy))
    bs = blk[blk.model == "svm"]
    for fs, mac in (("emg_imu", "baBlockedEmgImu"), ("imu", "baBlockedImu"),
                    ("emg", "baBlockedEmg")):
        a.macro_check(mac, median(bs[bs.feature_set == fs].balanced_accuracy))
    w = svm.pivot(index="pid", columns="feature_set", values="balanced_accuracy").dropna()
    others = [c for c in w.columns if c != "emg_imu"]
    ps = [signed_rank_exact((w["emg_imu"] - w[c]).to_numpy())[1] for c in others]
    for c, p, ph in zip(others, ps, holm_sm(ps)):
        t = f"wilcoxon|svm|emg_imu_vs_{c}"
        r = tests.loc[t] if t in tests.index else {}
        a.add(f"ml.{t}.p", r.get("p"), p)
        a.add(f"ml.{t}.p_holm", r.get("p_holm"), ph)
        a.add(f"ml.{t}.stat", r.get("stat"), median(w["emg_imu"] - w[c]))
        if c == "imu":
            a.macro_check("losoEmgImuVsImuPHolm", ph)
            a.macro_check("losoEmgImuVsImuPUnadj", p)
    fr = sps.friedmanchisquare(*[w[c].to_numpy() for c in w.columns])
    if "friedman|svm" in tests.index:
        a.add("ml.friedman|svm.stat", tests.loc["friedman|svm", "stat"], fr.statistic)
    f = var[var.variant == "few_shot"]
    for k, mac in ((0, "baFewShotZero"), (20, "baFewShotTwenty"), (50, "baFewShotFifty"),
                   (100, "baFewShotHundred")):
        a.macro_check(mac, median(f[(f.feature_set == "emg_imu") & (f.k == k)].balanced_accuracy))
    pw = f.pivot_table(index="pid", columns=["feature_set", "k"], values="balanced_accuracy")
    ks = sorted({int(c[1]) for c in pw.columns})
    fam = []
    for k in ks:
        d = (pw[("emg_imu", k)] - pw[("imu", k)]).dropna().to_numpy(float)
        fam.append((k, d, signed_rank_exact(d)[1]))
    for (k, d, p), ph in zip(fam, holm_sm([x[2] for x in fam])):
        t = f"fewshot|svm|emg_imu_vs_imu|k={k}"
        r = tests.loc[t] if t in tests.index else {}
        a.add(f"ml.{t}.p", r.get("p"), p)
        a.add(f"ml.{t}.p_holm", r.get("p_holm"), ph)
        a.add(f"ml.{t}.n_better", r.get("n_better"), int((d > 0).sum()))
        if k == 100:
            a.macro_check("fewShotHundredPHolm", ph)
            a.macro_check("fewShotHundredPUnadj", p)
            a.macro_check("nBetterFewShotHundred", int((d > 0).sum()))
    # H1.3 / investigation: few-shot k = 0 vs LOSO, same participants and features
    k0 = f[(f.feature_set == "emg_imu") & (f.k == 0)].set_index("pid")
    lo = svm[svm.feature_set == "emg_imu"].set_index("pid")
    common = k0.index.intersection(lo.index)
    a.add("ml.fewshot_k0_minus_loso.emg_imu.median_diff", None,
          median(k0.loc[common, "balanced_accuracy"] - lo.loc[common, "balanced_accuracy"]),
          kind="new", note="same model, features and hyperparameters; differs in the "
                           "evaluation windows (after the calibration block)")
    a.add("ml.fewshot_k0.n_test_over_loso_n.median", None,
          median(k0.loc[common, "n_test"] / lo.loc[common, "n"]), kind="new")


def relevance_rows(ctx: Any, a: Audit) -> None:
    rel = ctx.table("emg_relevance", "relevance")
    thr = np.maximum(rel.rest_mean_pct + 3 * rel.rest_sd_pct, 5.0)
    act = rel.p95_pct >= thr
    a.add("relevance.active_rule.n_disagree", 0, int((act != rel.active.astype(bool)).sum()),
          note="active = p95 >= max(rest mean + 3 SD, 5 %)")
    for task in ("open_close", "chewing"):
        for mus in ("masseter_r", "masseter_l", "temporalis_r", "temporalis_l",
                    "digastric_r", "digastric_l"):
            name = "".join(x.capitalize() for x in mus.split("_"))
            t = "OpenClose" if task == "open_close" else "Chewing"
            k = (rel.task == task) & (rel.muscle == mus)
            a.macro_check(f"active{name}{t}", int(rel[k].active.astype(bool).sum()))


def run_dataset(ctx: Any, a: Audit) -> None:
    pmap = pseudo_map(ctx.pids())
    guard(a, "c2", lambda: c2_rows(ctx, a))
    guard(a, "impedance", lambda: impedance_rows(ctx, a))
    guard(a, "requirements", lambda: requirements_rows(ctx, a, pmap))
    guard(a, "imu", lambda: imu_rows(ctx, a))
    guard(a, "ml", lambda: ml_rows(ctx, a))
    guard(a, "relevance", lambda: relevance_rows(ctx, a))


# ---------------------------------------------------------------------------------------------
# validation study (jtsmm_validation)
# ---------------------------------------------------------------------------------------------
def boot_margin(d: np.ndarray, n_boot: int = 4000, seed: int = 20261029) -> float:
    """Percentile cycle bootstrap of the mean difference (own resampling) -> margin."""
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, d.size, (n_boot, d.size))
    m = d[idx].mean(axis=1)
    lo, hi = np.quantile(m, [0.025, 0.975])
    return float(max(abs(lo), abs(hi)))


def t_margin(d: np.ndarray) -> float:
    n = d.size
    h = sps.t.ppf(0.975, n - 1) * d.std(ddof=1) / math.sqrt(n)
    return float(max(abs(d.mean() - h), abs(d.mean() + h)))


def agreement_rows(ctx: Any, a: Audit, pmap: dict[str, str]) -> None:
    feats = {"amp_mm": "Amp", "excursion_mm": "Excursion", "rot_excursion_deg": "Rotation",
             "tmj_excursion_mm": "Condyle"}
    for table, ftab, suffix in (("cycles", "features", "Own"),
                                ("cycles_aligned", "features_aligned", "Aligned")):
        cyc = ctx.table("ref_agreement", table)
        fe = ctx.table("ref_agreement", ftab)
        per_feat: dict[str, list[tuple[str, float, float, float]]] = {f: [] for f in feats}
        for (pid, task), g in cyc.groupby(["pid", "task"]):
            for f in ("amp_mm", "excursion_mm", "peak_speed_mm_s", "rot_excursion_deg",
                      "tmj_excursion_mm"):
                es, rf = g[f"{f}_s"].to_numpy(float), g[f"{f}_q"].to_numpy(float)
                row = fe[(fe.pid == pid) & (fe.task == task) & (fe.feature == f)]
                if not len(row):
                    continue
                r = row.iloc[0]
                d = es - rf
                d = d[np.isfinite(d)]
                tag = f"agree_{suffix.lower()}.{pmap[pid]}.{task}.{f}"
                a.add(f"{tag}.n", r.n, d.size)
                a.add(f"{tag}.bias", r.bias, d.mean())
                a.add(f"{tag}.sd", r.sd, d.std(ddof=1))
                a.add(f"{tag}.loa_hi", r.loa_hi, d.mean() + 1.96 * d.std(ddof=1))
                a.add(f"{tag}.ccc", r.ccc, lin_ccc(es, rf, ddof=0),
                      note="Lin (1989) 1/n moments, as the pipeline since EV9")
                a.add(f"{tag}.ccc_unbiased", r.ccc, lin_ccc(es, rf, ddof=1), kind="info",
                      note="pre-EV9 n - 1 moments")
                ok = np.isfinite(es) & np.isfinite(rf)
                a.add(f"{tag}.icc_a1", r.icc_a1, icc_2_1(np.c_[es[ok], rf[ok]]),
                      note="ICC(2,1) via statsmodels anova_lm")
                if f in feats and np.isfinite(r.get("equiv_margin", np.nan)):
                    bm, tm = boot_margin(d), t_margin(d)
                    a.add(f"{tag}.margin_boot", r.equiv_margin, bm, kind="info",
                          note="percentile cycle bootstrap, independent resampling")
                    a.add(f"{tag}.margin_t", r.equiv_margin, tm, kind="info",
                          note="t-interval of the mean difference (EV6 comparison)")
                    per_feat[f].append((pid, float(r.equiv_margin), bm, tm))
        for f, lab in feats.items():
            v = per_feat[f]
            if not v:
                continue
            a.add(f"margin{lab}{suffix}.pooled", None, median(x[1] for x in v), kind="new",
                  note=f"pre-EV8 median over {len(v)} cells of both participants")
            for pid in sorted({x[0] for x in v}):
                mac = f"margin{lab}{suffix}{_word(pmap[pid])}"
                a.macro_check(mac, median(x[1] for x in v if x[0] == pid),
                              note="EV8: per participant, median over the tasks")
                a.add(f"{mac}.boot", a.macro(mac), median(x[2] for x in v if x[0] == pid),
                      kind="info")
                a.add(f"{mac}.t", a.macro(mac), median(x[3] for x in v if x[0] == pid),
                      kind="info", note="t-interval (EV6 comparison)")


def _word(pseudo: str) -> str:
    """Macro suffix of a pseudonym: P1 -> POne, P2 -> PTwo."""
    return {"P1": "POne", "P2": "PTwo"}[pseudo]


def _runs(ok: np.ndarray, min_len: int) -> list[tuple[int, int]]:
    out, start = [], None
    for i, v in enumerate(np.r_[ok, False]):
        if v and start is None:
            start = i
        elif not v and start is not None:
            if i - start >= min_len:
                out.append((start, i))
            start = None
    return out


def jitter(x: np.ndarray, fs: float, fc: float = 6.0) -> float:
    """RMS of the 3-D norm of the content above ``fc`` (4th-order zero-phase Butterworth),
    over finite runs of at least 1 s."""
    sos = sps_signal.butter(4, fc / (fs / 2.0), btype="low", output="sos")
    acc = []
    for a0, b0 in _runs(np.isfinite(x).all(axis=1), int(fs)):
        seg = x[a0:b0]
        acc.append(np.sum((seg - sps_signal.sosfiltfilt(sos, seg, axis=0)) ** 2, axis=1))
    if not acc:
        return math.nan
    return float(math.sqrt(np.mean(np.concatenate(acc))))


def fusion_rows(ctx: Any, a: Audit, pmap: dict[str, str]) -> None:
    sm = ctx.table("ref_fusion", "smoothness")
    win = ctx.table("ref_sync", "windows")
    seg = ctx.table("ref_fusion", "segments")
    rec_j: list[dict[str, Any]] = []
    for pid in sorted(sm.pid.unique()):
        arr = ctx.arrays("ref_fusion", pid)
        t = arr["t_q200_s"]
        q = arr["incisor_q200_qualisys_mm"]
        for _, w in win[(win.pid == pid) & (win.role == "heldout")].iterrows():
            k = (t >= w.t0_s) & (t <= w.t1_s)
            if k.sum() < 10:
                continue
            tk = t[k]
            fs = 1.0 / float(np.median(np.diff(tk)))
            for est in ("qualisys", "F0", "F0_lp6", "F2", "F2P"):
                key = f"incisor_q200_{est}_mm"
                if key not in arr:
                    continue
                x = arr[key][k]
                r = sm[(sm.pid == pid) & (sm.segment == w.window) & (sm.estimator == est)]
                if not len(r):
                    continue
                r = r.iloc[0]
                j = jitter(x, fs)
                je = 0.0 if est == "qualisys" else jitter(x - q[k], fs)
                tag = f"jitter.{pmap[pid]}.{w.window}.{est}"
                a.add(f"{tag}.own", r.jitter_rms_mm, j)
                a.add(f"{tag}.err", r.jitter_err_rms_mm, je)
                rec_j.append({"pid": pid, "segment": w.window, "estimator": est,
                              "own": j, "err": je})
    rj = pd.DataFrame(rec_j)
    for est, nm in (("qualisys", "Qualisys"), ("F0", "Optical"), ("F0_lp6", "Lowpass"),
                    ("F2", "Kalman"), ("F2P", "Position")):
        if rj.empty:
            break
        g = rj[rj.estimator == est]
        for pid in sorted(g.pid.unique()):
            gp, w = g[g.pid == pid], _word(pmap[pid])
            if f"smooth{nm}{w}" in a.numbers:
                a.macro_check(f"smooth{nm}{w}", median(gp.own),
                              note="EV8: trajectory content > 6 Hz")
            else:
                a.add(f"smooth{nm}{w}", None, median(gp.own), kind="new",
                      note="trajectory content > 6 Hz (no macro)")
            if est != "qualisys":
                a.macro_check(f"jitterErr{nm}{w}", median(gp.err),
                              note="VD18: error jitter per participant")
    # segment RMS (aligned incisor) per participant, recomputed from the stored error series
    for pid in sorted(seg.pid.unique()):
        arr = ctx.arrays("ref_fusion", pid)
        t = arr["t_master_s"]
        for _, w in win[(win.pid == pid) & (win.role == "heldout")].iterrows():
            k = (t >= w.t0_s) & (t <= w.t1_s)
            for est in ("F0", "F2", "F2P", "F2_intake"):
                key = f"err_incisor_aligned_{est}_mm"
                r = seg[(seg.pid == pid) & (seg.segment == w.window) & (seg.estimator == est)
                        & (seg["query"] == "frames")]
                if key not in arr or not len(r):
                    continue
                e = arr[key][k]
                e = e[np.isfinite(e)]
                rms = float(math.sqrt(np.mean(e ** 2))) if e.size else math.nan
                a.add(f"segment.{pmap[pid]}.{w.window}.{est}.incisor_aligned_rms_mm",
                      r.incisor_aligned_rms_mm.iloc[0], rms, note=f"n = {e.size}")
                er = arr.get(f"err_rot_aligned_{est}_deg")
                if er is not None:
                    e2 = er[k]
                    e2 = e2[np.isfinite(e2)]
                    a.add(f"segment.{pmap[pid]}.{w.window}.{est}.rot_aligned_rms_deg",
                          r.rot_aligned_rms_deg.iloc[0],
                          float(math.sqrt(np.mean(e2 ** 2))) if e2.size else math.nan)
    for pid in sorted(seg.pid.unique()):
        P = "POne" if pmap[pid] == "P1" else "PTwo"
        f = seg[(seg.pid == pid) & (seg["query"] == "frames")]
        for est, mac in (("F0", "fusionOptical"), ("F2", "fusionKalman")):
            r = f[(f.segment == "open_close") & (f.estimator == est)]
            a.macro_check(f"{mac}OpenClose{P}", r.incisor_aligned_rms_mm.iloc[0])
        mov = f[f.segment.isin(["open_close", "protrusion_retrusion", "left_right", "chewing",
                                "free_motion"])]
        for est, mac in (("F2", "fusionKalmanRotation"), ("F2_intake", "fusionIntakeRotation"),
                         ("F0", "fusionOpticalRotation")):
            a.macro_check(f"{mac}{P}", median(mov[mov.estimator == est].rot_aligned_rms_deg),
                          note="median over the tasks")
    # dropout: macros are medians over participants x tasks (pooled, EV8)
    dr = ctx.table("ref_fusion", "dropout")
    names = {"F0": "Optical", "F2": "Kalman", "F2P": "Position", "F2P_causal": "PositionCausal"}
    for est, nm in names.items():
        for ds, sfx in ((0.5, "Half"), (1.0, "One"), (2.0, "Two")):
            g = dr[(dr.estimator == est) & np.isclose(dr.dropout_s, ds)]
            a.add(f"dropout{nm}{sfx}.pooled", None, median(g.incisor_aligned_rms_mm),
                  kind="new", note=f"pre-EV8 median over {len(g)} participant-tasks")
            for pid in sorted(g.pid.unique()):
                a.macro_check(f"dropout{nm}{sfx}{_word(pmap[pid])}",
                              median(g[g.pid == pid].incisor_aligned_rms_mm),
                              note="EV8: per participant, median over the held-out tasks")
    cal = ctx.table("ref_fusion", "calibration")
    for pid in sorted(cal.pid.unique()):
        P = "POne" if pmap[pid] == "P1" else "PTwo"
        for body, nm in (("MP", "Jaw"), ("HP", "Head")):
            g = cal[(cal.pid == pid) & (cal.body == body) & (cal.variant == "intake")]
            a.macro_check(f"mountIntake{nm}{P}", median(g.mounting_vs_intake_deg),
                          note=f"median over {len(g)} folds; range "
                               f"{g.mounting_vs_intake_deg.min():.1f}-"
                               f"{g.mounting_vs_intake_deg.max():.1f} deg")


def sync_rows(ctx: Any, a: Audit, pmap: dict[str, str]) -> None:
    import statsmodels.api as sm

    sy = ctx.table("ref_sync", "sync")
    sl = ctx.table("ref_sync", "sliding_lag")
    for _, r in sy.iterrows():
        P = "POne" if pmap[r.pid] == "P1" else "PTwo"
        a.macro_check(f"clockDrift{P}", r.alpha_ppm, note="stored fit value (pose fit; not "
                                                          "recomputable from the store)")
        d = sl[(sl.pid == r.pid) & (sl.body == "joint") & sl.ok.astype(bool)]
        d = d.sort_values("t_centre_s")
        t = d.t_centre_s.to_numpy() - r.t_ref_s
        y = d.lag_s.to_numpy() - r.offset_s
        w = 1.0 / np.maximum(d.se_ms.to_numpy() * 1e-3, 1e-5) ** 2
        keep = np.ones(len(d), bool)
        X = sm.add_constant(t)
        for _ in range(5):
            fit = sm.WLS(y[keep], X[keep], weights=w[keep]).fit()
            z = (y - fit.predict(X)) * np.sqrt(w)
            zk = z[keep]
            mad = 1.4826 * np.median(np.abs(zk - np.median(zk)))
            new = np.abs(z) <= max(4 * mad, 1e-9)
            if (new == keep).all() or new.sum() < 3:
                break
            keep = new
        fit = sm.WLS(y[keep], X[keep], weights=w[keep]).fit()
        a.add(f"clock.{pmap[r.pid]}.sliding_slope_ppm", r.sliding_omega_slope_ppm,
              fit.params[1] * 1e6, note=f"WLS line over {keep.sum()} sliding windows (joint)")
        ols = sm.OLS(y[keep], X[keep]).fit()
        a.add(f"clock.{pmap[r.pid]}.sliding_slope_ols_ppm", r.alpha_ppm, ols.params[1] * 1e6,
              kind="info", note="unweighted line vs the pose-fit alpha (VD19 context)")
        # delete-one-window jackknife SE of the weighted slope (VD19 preview)
        tk, yk, wk = t[keep], y[keep], w[keep]
        sl_j = []
        for i in range(tk.size):
            m = np.ones(tk.size, bool)
            m[i] = False
            sl_j.append(sm.WLS(yk[m], sm.add_constant(tk[m]), weights=wk[m]).fit().params[1])
        sl_j = np.asarray(sl_j)
        se_j = math.sqrt((tk.size - 1) / tk.size * np.sum((sl_j - sl_j.mean()) ** 2)) * 1e6
        a.add(f"clock.{pmap[r.pid]}.sliding_slope_jackknife_se_ppm",
              r.sliding_omega_slope_se_ppm, se_j, kind="info",
              note="delete-one-window jackknife (VD19 preview) vs the stored WLS SE")


def run_validation(ctx: Any, a: Audit) -> None:
    pmap = pseudo_map(ctx.pids())
    guard(a, "agreement", lambda: agreement_rows(ctx, a, pmap))
    guard(a, "fusion", lambda: fusion_rows(ctx, a, pmap))
    guard(a, "sync", lambda: sync_rows(ctx, a, pmap))


# ---------------------------------------------------------------------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--study", required=True, choices=sorted(NUMBERS))
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--numbers", type=Path, default=None,
                    help="numbers.json to compare with (default: the study's paper export)")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--variant", default=None,
                    help="store of a sensitivity variant (the dataset paper reads reporting_population)")
    args = ap.parse_args(argv)

    from biomech.config import load_config
    from biomech.io.context import DataContext
    from biomech.sensitivity import store_config

    study_yaml = REPO / "experiments" / STUDY_FOLDERS.get(args.study, args.study) / "study.yaml"
    cfg = store_config(load_config(study_yaml),
                       args.variant, args.snapshot)
    ctx = DataContext(cfg)
    npath = args.numbers or NUMBERS[args.study]
    doc = json.loads(npath.read_text(encoding="utf-8")) if npath.exists() else {}
    prov = (doc.get("provenance") or {}).get("snapshot")
    audit = Audit(doc.get("numbers"))
    if prov and prov != args.snapshot:
        print(f"warning: {npath.name} was exported from {prov}, not {args.snapshot}",
              file=sys.stderr)
    (run_dataset if args.study == "icorr2027" else run_validation)(ctx, audit)
    out = args.out or (REPO / "data/analysis" / args.study / "audit"
                       / f"recompute_{args.snapshot}.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    df = audit.frame()
    df.to_csv(out, index=False, float_format="%.10g")
    counts = df.status.value_counts().to_dict()
    print(f"{out}: {len(df)} rows {counts}")
    bad = df[df.status.isin(["FAIL", "MISSING"])]
    if len(bad):
        with pd.option_context("display.width", 200, "display.max_colwidth", 90):
            print(bad.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
