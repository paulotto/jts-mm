# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Shared pieces of the J32 A3 recipes: the Recorder and independent statistics.

Independent of ``biomech.stats`` / ``biomech.viz`` (J32). The exact signed-rank test,
Holm, the Harrell-Davis quantile and the ICC helpers are re-used from ``recompute.py`` (the
earlier independent audit), the rest is written here.
"""

from __future__ import annotations

import math
from fractions import Fraction
import sys
from pathlib import Path
from typing import Any, Iterable

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from recompute import (harrell_davis, holm_sm, median, pct_linear,  # noqa: E402,F401
                       signed_rank_exact)

RTOL = 1e-6          # deterministic values (as recompute.py)
ATOL = 1e-9
MC_BAND = 0.15       # J32: an independent bootstrap end within 15 % of the stored width
OWN_SEED = 20261114  # own resampling seed (not the study seed 42)
# change log D40 (J33 B10): the pipeline's median interval is the exact-bootstrap BCa
# from r19 (dataset) / v17 (systems) on; the stores before computed the Monte Carlo BCa
# (4000 resamples, study seed). The last snapshot of each series before the change:
MC_MEDIAN_LAST = {"r": 18, "v": 16}


def rel_diff(p: float, r: float) -> float:
    if not (np.isfinite(p) and np.isfinite(r)):
        return math.nan
    return 0.0 if abs(r - p) <= ATOL else abs(r - p) / max(abs(p), ATOL)


class Recorder:
    """Collects recomputed values; the driver compares them with the export."""

    def __init__(self, numbers: dict[str, dict[str, Any]], module: str = "",
                 snapshot: str | None = None) -> None:
        self.numbers = numbers
        self.module = module
        self.snapshot = snapshot
        self.rows: list[dict[str, Any]] = []

    # -- comparison helpers ------------------------------------------------------------------
    def _entry(self, key: str) -> dict[str, Any]:
        return self.numbers.get(key) or {}

    def _row(self, key: str, part: str, pipeline: Any, recomputed: Any, status: str,
             note: str = "") -> None:
        self.rows.append({"key": key, "part": part, "pipeline": _f(pipeline),
                          "recomputed": _f(recomputed),
                          "rel_diff": rel_diff(_f(pipeline), _f(recomputed)),
                          "status": status, "module": self.module, "note": note})

    def value(self, key: str, v: Any, *, rtol: float = RTOL, note: str = "") -> None:
        """The point value, deterministic: PASS when the relative difference <= rtol."""
        p = _f(self._entry(key).get("value"))
        r = _f(v)
        if not np.isfinite(p) and not np.isfinite(r):
            st = "PASS"
        elif not (np.isfinite(p) and np.isfinite(r)):
            st = "FAIL"
        else:
            st = "PASS" if rel_diff(p, r) <= rtol else "FAIL"
        self._row(key, "value", p, r, st, note)

    def ci(self, key: str, lo: Any, hi: Any, *, kind: str = "exact", note: str = "") -> None:
        """The interval: ``exact`` (deterministic, rtol) or ``mc`` (independent resampling:
        PASS-MC when each end lies within 15 % of the stored width of the stored end)."""
        ci = self._entry(key).get("ci") or [math.nan, math.nan]
        plo, phi = _f(ci[0]), _f(ci[1])
        width = abs(phi - plo) if np.isfinite(plo) and np.isfinite(phi) else math.nan
        for part, p, r in (("ci_lo", plo, _f(lo)), ("ci_hi", phi, _f(hi))):
            if not np.isfinite(p) and not np.isfinite(r):
                st = "PASS"
            elif not (np.isfinite(p) and np.isfinite(r)):
                st = "FAIL"
            elif kind == "exact":
                st = "PASS" if rel_diff(p, r) <= RTOL else "FAIL"
            else:
                tol = MC_BAND * width if np.isfinite(width) and width > 0 else ATOL
                st = "PASS-MC" if abs(r - p) <= tol + ATOL else "FAIL"
            self._row(key, part, p, r, st, note)

    def n(self, key: str, n: Any, note: str = "") -> None:
        p = self._entry(key).get("n")
        st = "PASS" if (p is None and n is None) or (p is not None and n is not None
                                                     and int(p) == int(n)) else "FAIL"
        self._row(key, "n", p, n, st, note)

    def median_ci(self, key: str, values: Iterable[float], *, n_boot: int = 4000,
                  note: str = "", with_n: bool = True) -> None:
        """Cohort median of per-participant values (exact), its BCa interval
        (:meth:`median_interval`) and n = number of finite values."""
        x = np.asarray([v for v in values if v is not None and np.isfinite(v)], float)
        self.value(key, float(np.median(x)) if x.size else math.nan, note=note)
        if self._entry(key).get("ci") is not None:
            self.median_interval(key, x, n_boot=n_boot, note=note)
        if with_n and self._entry(key).get("n") is not None:
            self.n(key, int(x.size))

    def median_interval(self, key: str, x: np.ndarray, *, n_boot: int = 4000,
                        note: str = "") -> None:
        """The 95 % BCa interval of the median of ``x`` against the stored one: the exact
        bootstrap BCa written here (:func:`median_bca_exact_ci`, change log D40), compared
        exactly (``kind="exact"``). A store computed before D40 (:func:`mc_median_store`)
        holds the Monte Carlo BCa: where the exact interval does not reproduce it, the earlier
        check applies (own BCa with the own seed, PASS-MC within 15 % of the width)."""
        x = np.asarray(x, float)
        x = x[np.isfinite(x)]
        lo, hi, how = median_bca_exact_ci(x)
        n0 = len(self.rows)
        self.ci(key, lo, hi, kind="exact", note=f"{note}; exact-bootstrap BCa ({how or 'none'})"
                .lstrip("; "))
        if mc_median_store(self.snapshot) and any(
                r["status"] == "FAIL" for r in self.rows[n0:]):
            del self.rows[n0:]
            mlo, mhi = (bca_ci(x, np.median, n_boot=n_boot) if x.size >= 4 and np.ptp(x) > 0
                        else (math.nan, math.nan))
            self.ci(key, mlo, mhi, kind="mc",
                    note=f"{note}; store {self.snapshot} predates D40 (Monte Carlo BCa): own "
                         f"BCa, own seed; exact-bootstrap BCa [{lo:.6g}, {hi:.6g}]"
                    .lstrip("; "))

    def no_recompute(self, key: str, reason: str) -> None:
        self._row(key, "reason", math.nan, math.nan, "NO-RECOMPUTE-NEEDED", reason)


def mc_median_store(snapshot: str | None) -> bool:
    """Was this snapshot computed before change log D40 (Monte Carlo BCa of a median)?
    ``r<k>`` / ``v<k>`` with an optional letter suffix (``r18a``) and k at most
    :data:`MC_MEDIAN_LAST`; any other name (later snapshots, the live store) is after D40."""
    import re

    m = re.fullmatch(r"([rv])(\d+)[a-z]*", str(snapshot or ""))
    return bool(m) and int(m.group(2)) <= MC_MEDIAN_LAST[m.group(1)]


def _f(x: Any) -> float:
    if x is None:
        return math.nan
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


# -- independent statistics -------------------------------------------------------------------
def bca_ci(x: np.ndarray, stat=np.median, *, n_boot: int = 4000, conf: float = 0.95,
           seed: int = OWN_SEED) -> tuple[float, float]:
    """Bias-corrected and accelerated bootstrap interval (Efron 1987), written here:
    bias correction from the share of resamples below the estimate, acceleration from the
    jackknife; own generator and seed."""
    from scipy.stats import norm

    x = np.asarray(x, float)
    n = x.size
    if n < 2:
        return math.nan, math.nan
    theta = float(stat(x))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boot = np.array([stat(x[i]) for i in idx], float)
    prop = (np.sum(boot < theta) + 0.5 * np.sum(boot == theta)) / n_boot
    prop = min(max(prop, 1.0 / (2 * n_boot)), 1 - 1.0 / (2 * n_boot))
    z0 = norm.ppf(prop)
    jack = np.array([stat(np.delete(x, i)) for i in range(n)], float)
    d = jack.mean() - jack
    den = 6.0 * (np.sum(d ** 2) ** 1.5)
    a = float(np.sum(d ** 3) / den) if den > 0 else 0.0
    alpha = (1 - conf) / 2
    out = []
    for q in (alpha, 1 - alpha):
        z = norm.ppf(q)
        adj = norm.cdf(z0 + (z0 + z) / (1 - a * (z0 + z)))
        out.append(float(np.quantile(boot, adj)))
    return out[0], out[1]


def median_boot_pmf_exact(x: np.ndarray) -> tuple[np.ndarray, list[Fraction]]:
    """Exact bootstrap distribution of the sample median in rational arithmetic, written here
    (independent of ``biomech.stats.core.median_boot_distribution``, which uses binomial
    tails): a resample is a multinomial count vector over the distinct values u_1 < ... < u_K
    with probabilities p_k = count_k / n. With A = draws below u_i, C = draws at u_i, the
    multinomial terms are summed out directly:

    * odd n, k = (n + 1) / 2: P(median* = u_i) = sum over A <= k - 1, A + C >= k;
    * even n, m = n / 2: P(Y(m) = Y(m+1) = u_i) = sum over A <= m - 1, A + C >= m + 1;
      P(Y(m) = u_i, Y(m+1) = u_j), i < j = sum over A <= m - 1 (C = m - A), D >= 1 draws at
      u_j, none between u_i and u_j, the rest above u_j.

    Returns the distinct medians (``np.median`` of a resample: (a + b) / 2 for even n) and
    their probabilities as Fractions (sum exactly 1)."""
    v = np.sort(np.asarray(x, float))
    n = v.size
    u, cnt = np.unique(v, return_counts=True)
    p = [Fraction(int(c), n) for c in cnt]
    below = [sum(p[:i], Fraction(0)) for i in range(len(u))]
    fact = [math.factorial(k) for k in range(n + 1)]
    out: dict[float, Fraction] = {}

    def add(val: float, pr: Fraction) -> None:
        if pr:
            out[val] = out.get(val, Fraction(0)) + pr

    for i in range(len(u)):
        lo, at = below[i], p[i]
        hi = 1 - lo - at
        if n % 2:
            k = (n + 1) // 2
            s = Fraction(0)
            for A in range(0, k):
                for C in range(max(1, k - A), n - A + 1):
                    R = n - A - C
                    s += Fraction(fact[n], fact[A] * fact[C] * fact[R]) * lo ** A * at ** C \
                        * hi ** R
            add(float(u[i]), s)
            continue
        m = n // 2
        s = Fraction(0)
        for A in range(0, m):
            for C in range(m + 1 - A, n - A + 1):
                R = n - A - C
                s += Fraction(fact[n], fact[A] * fact[C] * fact[R]) * lo ** A * at ** C * hi ** R
        add(float(u[i]), s)
        for j in range(i + 1, len(u)):
            pj = p[j]
            above = 1 - below[j] - pj
            s = Fraction(0)
            for A in range(0, m):
                C = m - A
                for D in range(1, n - m + 1):
                    R = n - m - D
                    s += (Fraction(fact[n], fact[A] * fact[C] * fact[D] * fact[R])
                          * lo ** A * at ** C * pj ** D * above ** R)
            add(float((u[i] + u[j]) / 2), s)
    keys = sorted(out)
    return np.array(keys, float), [out[k] for k in keys]


def median_bca_exact_ci(x: np.ndarray, conf: float = 0.95) -> tuple[float, float, str]:
    """BCa interval of the median from the exact bootstrap distribution (change log D40),
    written here: z0 = Phi^-1(P*(< median) + P*(= median) / 2) (mid-rank ties, as ``bca_ci``),
    acceleration from the jackknife, levels Phi(z0 + (z0 + z) / (1 - a (z0 + z))), ends = the
    smallest distinct median whose cumulative probability reaches the level (within 1e-12).
    Where the jackknife medians are all equal (acceleration 0 / 0) the exact percentile
    interval, as the pipeline (E25). The pipeline's rules for an interval at all: n >= 4 and
    a non-constant sample, else NaN. Returns (lo, hi, method)."""
    from scipy.stats import norm

    v = np.asarray(x, float)
    v = v[np.isfinite(v)]
    n = v.size
    if n < 4 or np.ptp(v) == 0:
        return math.nan, math.nan, ""
    sup, pmf = median_boot_pmf_exact(v)
    cum, acc = [], Fraction(0)
    for q in pmf:
        acc += q
        cum.append(float(acc))
    theta = float(np.median(v))

    def q_at(level: float) -> float:
        for s, c in zip(sup, cum):
            if c >= level - 1e-12:
                return float(s)
        return float(sup[-1])

    alpha = (1 - conf) / 2
    jack = np.array([np.median(np.delete(v, i)) for i in range(n)], float)
    d = jack.mean() - jack
    ss = float(np.sum(d ** 2))
    if ss > 0:
        a = float(np.sum(d ** 3)) / (6.0 * ss ** 1.5)
        mid = float(sum((q for s, q in zip(sup, pmf) if s < theta), Fraction(0))
                    + sum((q for s, q in zip(sup, pmf) if s == theta), Fraction(0)) / 2)
        z0 = float(norm.ppf(mid))
        lv = [float(norm.cdf(z0 + (z0 + z) / (1 - a * (z0 + z))))
              for z in (norm.ppf(alpha), norm.ppf(1 - alpha))]
        if all(np.isfinite(lv)):
            return q_at(lv[0]), q_at(lv[1]), "BCa-exact"
    return q_at(alpha), q_at(1 - alpha), "percentile"


def walsh_hl(d: np.ndarray) -> float:
    """Hodges-Lehmann one-sample estimate: median of the Walsh averages (i <= j)."""
    d = np.asarray(d, float)
    i, j = np.triu_indices(d.size)
    return float(np.median((d[i] + d[j]) / 2.0))


def signed_rank_null_counts(n: int) -> np.ndarray:
    """Exact null distribution of the signed-rank statistic W+ (counts of 2**n sign sets)."""
    c = np.zeros(n * (n + 1) // 2 + 1, dtype=object)
    c[0] = 1
    for k in range(1, n + 1):
        nxt = c.copy()
        nxt[k:] = nxt[k:] + c[: len(c) - k]
        c = nxt
    return c


def hl_exact_ci(d: np.ndarray, conf: float = 0.95) -> tuple[float, float]:
    """Exact distribution-free interval of the HL shift from the ordered Walsh averages
    (Hollander & Wolfe): the k-th smallest and k-th largest, k from the W+ null with
    P(W+ <= k - 1) <= alpha / 2 (largest such k)."""
    d = np.asarray(d, float)
    n = d.size
    i, j = np.triu_indices(n)
    w = np.sort((d[i] + d[j]) / 2.0)
    counts = signed_rank_null_counts(n)
    cdf = np.cumsum(counts.astype(float)) / float(2 ** n)
    alpha = 1 - conf
    k = int(np.sum(cdf <= alpha / 2))   # number of W values with P(W <= w) <= alpha/2
    k = max(k, 1)
    return float(w[k - 1]), float(w[len(w) - k])


def icc_3_1(Y: np.ndarray) -> float:
    """ICC(3,1), two-way mixed, consistency, single measure (Shrout & Fleiss 1979), from the
    two-way ANOVA mean squares; rows subjects, columns sessions, complete cases."""
    Y = np.asarray(Y, float)
    Y = Y[np.all(np.isfinite(Y), axis=1)]
    n, k = Y.shape
    gm = Y.mean()
    ssr = k * np.sum((Y.mean(axis=1) - gm) ** 2)
    ssc = n * np.sum((Y.mean(axis=0) - gm) ** 2)
    sst = np.sum((Y - gm) ** 2)
    sse = sst - ssr - ssc
    msr = ssr / (n - 1)
    mse = sse / ((n - 1) * (k - 1))
    return float((msr - mse) / (msr + (k - 1) * mse))
