# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Change log D40 (J33 B10): exact-bootstrap BCa interval of a median.

The pipeline (``stats.core.median_boot_distribution`` / ``median_bca_exact``, used by
``describe(stat="median")``) against brute-force enumeration of every resample for small n,
against a large Monte Carlo BCa (scipy, the earlier method) for n = 12 / 13, and against the
independent implementation of the audit recipes (``recipes/_common.median_bca_exact_ci``).
"""

from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

from biomech.stats.core import (_boot_ci, describe, median_bca_exact,
                                median_boot_distribution)

AUDIT = Path(__file__).resolve().parents[3] / "scripts" / "audit_recompute"


def _brute_pmf(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Every one of the n^n index tuples, equally likely."""
    n = x.size
    idx = np.array(list(itertools.product(range(n), repeat=n)))
    med = np.median(x[idx], axis=1)
    s, c = np.unique(med, return_counts=True)
    return s, c / idx.shape[0]


def _bca_from_pmf(x: np.ndarray, sup: np.ndarray, pmf: np.ndarray) -> tuple[float, float]:
    """BCa ends from a given bootstrap distribution (mid-rank z0, jackknife a, left-continuous
    quantile), written out for the test."""
    n = x.size
    theta = np.median(x)
    z0 = stats.norm.ppf(pmf[sup < theta].sum() + 0.5 * pmf[sup == theta].sum())
    jack = np.array([np.median(np.delete(x, i)) for i in range(n)])
    d = jack.mean() - jack
    a = np.sum(d ** 3) / (6 * np.sum(d ** 2) ** 1.5)
    cdf = np.cumsum(pmf)
    ends = []
    for z in (stats.norm.ppf(0.025), stats.norm.ppf(0.975)):
        lv = stats.norm.cdf(z0 + (z0 + z) / (1 - a * (z0 + z)))
        ends.append(float(sup[np.flatnonzero(cdf >= lv - 1e-12)[0]]))
    return ends[0], ends[1]


def _samples(n: int, seed: int) -> list[np.ndarray]:
    rng = np.random.default_rng(seed)
    x = rng.lognormal(0, 0.5, n)
    t = x.copy()
    t[1], t[-1] = t[0], t[2]                       # ties
    r = np.round(rng.normal(1, 0.3, n), 1)         # coarse grid: many ties
    return [x, t, r]


@pytest.mark.parametrize("n", [3, 4, 5, 6, 7])
def test_distribution_equals_enumeration(n):
    for x in _samples(n, n):
        s1, p1 = median_boot_distribution(x)
        s2, p2 = _brute_pmf(x)
        assert np.array_equal(s1, s2)
        assert np.allclose(p1, p2, atol=1e-14, rtol=0)
        assert abs(p1.sum() - 1) < 1e-14


@pytest.mark.parametrize("n", [5, 6, 7])
def test_interval_equals_enumeration(n):
    for x in _samples(n, 10 + n):
        if np.ptp(x) == 0:
            continue
        lo, hi, how = median_bca_exact(x)
        jack = np.array([np.median(np.delete(x, i)) for i in range(n)])
        if np.ptp(jack) == 0:
            assert how == "percentile"
            continue
        assert how == "BCa-exact"
        assert (lo, hi) == _bca_from_pmf(x, *_brute_pmf(x))


@pytest.mark.parametrize("n", [12, 13])
def test_interval_is_the_monte_carlo_limit(n):
    """scipy's Monte Carlo BCa (the method before D40) with 10^6 resamples gives the exact
    ends (the levels do not sit on a jump of the bootstrap distribution in these samples)."""
    rng = np.random.default_rng(n)
    for k in range(3):
        x = rng.lognormal(0, 0.5, n)
        if k == 2:
            x = np.round(x, 1)
        r = stats.bootstrap((x,), np.median, n_resamples=1_000_000, method="BCa",
                            batch=200_000, random_state=np.random.default_rng(k))
        lo, hi, how = median_bca_exact(x)
        assert how == "BCa-exact"
        assert np.isclose(r.confidence_interval.low, lo, rtol=1e-12)
        assert np.isclose(r.confidence_interval.high, hi, rtol=1e-12)


def test_describe_uses_the_exact_interval_for_the_median_only():
    x = np.random.default_rng(3).lognormal(0, 0.5, 13)
    d1, d2 = describe(x, seed=1, stat="median"), describe(x, seed=99, stat="median")
    lo, hi, _ = median_bca_exact(x)
    assert (d1["ci_lo"], d1["ci_hi"]) == (d2["ci_lo"], d2["ci_hi"]) == (lo, hi)
    m = describe(x, seed=5, stat="mean")
    assert (m["ci_lo"], m["ci_hi"]) == _boot_ci(x, np.mean, 4000, 5)[:2]
    # E25 fallback kept: jackknife medians all equal -> exact percentile interval
    d = describe(np.array([1, 1, 1, 1, 1, 1, 1, 1, 5.0]), stat="median")
    assert d["ci_percentile"] and (d["ci_lo"], d["ci_hi"]) == (1.0, 1.0)
    assert np.isnan(describe(np.array([1.0, 2.0, 3.0]), stat="median")["ci_lo"])  # n < 4


def test_audit_recipe_implementation_agrees():
    sys.path.insert(0, str(AUDIT))
    from recipes._common import median_bca_exact_ci, median_boot_pmf_exact, mc_median_store

    for n in range(4, 15):
        for x in _samples(n, 100 + n):
            if np.ptp(x) == 0:
                continue
            s1, p1 = median_boot_distribution(x)
            s2, p2 = median_boot_pmf_exact(x)
            assert np.array_equal(s1, s2)
            assert np.allclose(p1, [float(q) for q in p2], atol=1e-13, rtol=0)
            assert sum(p2) == 1
            assert median_bca_exact(x) == median_bca_exact_ci(x)
    assert mc_median_store("r18a") and mc_median_store("v16") and mc_median_store("r9")
    assert not (mc_median_store("r19") or mc_median_store("r19a") or mc_median_store("v17")
                or mc_median_store(None) or mc_median_store("live"))
