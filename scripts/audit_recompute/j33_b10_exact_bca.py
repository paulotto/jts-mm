# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 B10 / change log D40: verdict check of the exact-bootstrap BCa of a median.

Read-only, on the pinned dataset paper store (r18a, reporting_population; run with
``BIOMECH_ALLOW_STALE_SNAPSHOT=1``). For every cohort median whose BCa interval decides or is
printed, the stored (Monte Carlo, 4000 resamples, study seed) interval against the exact one
(``biomech.stats.core.median_bca_exact``, cross-checked with the independent
``recipes._common.median_bca_exact_ci``), from the stored per-participant values:

* ``camerafree_cohort:cf_cohort`` (all 54 rows; verdict against the stored bound, the rule of
  ``stats/cohort_camerafree.verdict``), ``cf_oracle_cohort`` (all rows; verdict against
  2.0 mm, informative), ``derived:cf_free_motion`` (rows of the export, values from
  ``camerafree:cf_rotation`` / ``cf_translation`` task ``free_motion``; verdict against the
  bound of the outcome), JNER ``reqImuRmse`` (``imu:agreement`` open_close, quaternion RMSE);
* ``stats_timing:c2e_cohort``: the table recomputed with ``describe`` switched to the exact
  interval (the stored table is first reproduced exactly with the Monte Carlo one), H1 / veto
  / decision compared.

Prints a markdown report (``--out`` writes it).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from recompute_used import REPO, make_ctx  # noqa: E402
from recipes._common import median_bca_exact_ci  # noqa: E402

from biomech.stats import core as C  # noqa: E402
from biomech.stats.cohort_camerafree import verdict  # noqa: E402

BOUND = {"rmse_open_deg": 1.2, "rmse_inc_mm": 2.0, "rmse_inc_mm_rot": 2.0,
         "rmse_inc_mm_trans": 2.0}
PAPER = {  # macro -> (paper, table, estimator, outcome)
    "cfOpenEOne": ("ICORR", "cf_cohort", "E1", "rmse_open_deg"),
    "cfOpenETwoA": ("ICORR", "cf_cohort", "E2a", "rmse_open_deg"),
    "cfOpenEThreeB": ("ICORR", "cf_cohort", "E3b", "rmse_open_deg"),
    "cfGeoETwoA": ("ICORR", "cf_cohort", "E2a", "rmse_geo_deg"),
    "cfGeoEThree": ("ICORR", "cf_cohort", "E3", "rmse_geo_deg"),
    "cfIncEFourOwnRot": ("ICORR", "cf_cohort", "E4own", "rmse_inc_mm_rot"),
    "cfIncEFourGenRot": ("ICORR", "cf_cohort", "E4gen", "rmse_inc_mm_rot"),
    "cfIncEFourHingeRot": ("ICORR", "cf_cohort", "E4hinge", "rmse_inc_mm_rot"),
    "cfOracleModel": ("ICORR", "cf_oracle_cohort", "X5b_model", "rmse_inc_mm"),
    "cfOracleRotation": ("ICORR", "cf_oracle_cohort", "X5b_rotation", "rmse_inc_mm"),
    "cfOracleTask": ("ICORR", "cf_oracle_cohort", "X5c", "rmse_inc_mm"),
    "cfFreeOpenETwoA": ("ICORR", "cf_free_motion", "E2a", "rmse_open_deg"),
    "cfFreeOpenEThree": ("ICORR", "cf_free_motion", "E3", "rmse_open_deg"),
    "reqImuRmse": ("JNER", "requirements", "quat", "rmse_quat_deg"),
}


def exact(v: np.ndarray) -> tuple[float, float, str]:
    """Pipeline exact interval with describe's rules (n >= 4, non-constant), cross-checked
    with the independent recipe implementation."""
    v = np.asarray(v, float)
    v = v[np.isfinite(v)]
    if v.size < 4 or np.ptp(v) == 0:
        return math.nan, math.nan, ""
    lo, hi, how = C.median_bca_exact(v)
    lo2, hi2, _ = median_bca_exact_ci(v)
    if not (np.isclose(lo, lo2, rtol=1e-12) and np.isclose(hi, hi2, rtol=1e-12)):
        raise AssertionError(f"pipeline and recipe exact intervals differ: {lo, hi} {lo2, hi2}")
    return lo, hi, how


def fmt(x: float, d: int = 3) -> str:
    return "" if not np.isfinite(x) else f"{x:.{d}f}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--snapshot", default="r18a")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    ctx = make_ctx("icorr2027", a.snapshot, "reporting_population")
    prim = ctx.config.params("camerafree").get("primary_e3", "E3b")
    seed = ctx.config.seed
    icorr = json.loads((REPO / "data/analysis/icorr2027/paper_camerafree/conference/"
                        "numbers.json").read_text())["numbers"]
    jner = json.loads((REPO / "data/analysis/icorr2027/paper_dataset/journal/numbers.json")
                      .read_text())["numbers"]
    out: list[str] = []
    flips: list[str] = []
    ident = {"paper": [0, 0], "rows": [0, 0]}

    def same_ends(group: str, slo: float, shi: float, lo: float, hi: float) -> None:
        ident[group][1] += 1
        ident[group][0] += int(np.allclose([slo, shi], [lo, hi], rtol=1e-12, atol=0,
                                           equal_nan=True))

    # -- per-participant values ---------------------------------------------------------------
    part = ctx.table("camerafree_cohort", "cf_participant")
    opart = ctx.table("camerafree_cohort", "cf_oracle_participant")
    # derived:cf_free_motion (viz/derived_dataset.py): cf_rotation + cf_translation +
    # cf_generic (E4gen), task free_motion, first finite row per participant
    fm = pd.concat([ctx.table("camerafree", "cf_rotation"),
                    ctx.table("camerafree", "cf_translation"),
                    ctx.table("camerafree_cohort", "cf_generic")], ignore_index=True)
    fm = fm[fm.task == "free_motion"]
    ag = ctx.table("imu", "agreement")
    imu = ag[(ag.task == "open_close") & ~ag.is_calibration.astype(bool)]

    def values(table: str, est: str, oc: str) -> np.ndarray:
        if table == "cf_cohort":
            g = part[(part.estimator == est) & (part.outcome == oc)]
        elif table == "cf_oracle_cohort":
            g = opart[(opart.estimator == est) & (opart.outcome == oc)]
        elif table == "cf_free_motion":
            src = prim if est == "E3" else est
            return (fm.loc[fm.estimator == src, ["pid", oc]].dropna().drop_duplicates("pid")
                    [oc].to_numpy(float))
        else:
            return imu.rmse_quat_deg.to_numpy(float)
        if g.pid.duplicated().any():
            raise ValueError(f"{table} {est} {oc}: more than one value per participant")
        return g["value"].to_numpy(float)

    # -- 1. the 14 paper macros ---------------------------------------------------------------
    out += ["## 1. The 14 paper macros (printed intervals)", "",
            "| Paper | Macro | n | Median | Stored BCa (MC, seed) | Exact BCa | Bound | "
            "Verdict stored | Verdict exact |", "|---|---|---|---|---|---|---|---|---|"]
    for key, (paper, table, est, oc) in PAPER.items():
        e = (icorr if paper == "ICORR" else jner)[key]
        v = values(table, est, oc)
        med = float(np.median(v[np.isfinite(v)]))
        if not np.isclose(med, e["value"], rtol=1e-12):
            raise AssertionError(f"{key}: median {med} != export {e['value']}")
        mc_lo, mc_hi = (float(C.describe(v, seed=seed, stat="median")[c])
                        for c in ("ci_lo", "ci_hi"))
        if not (np.isclose(mc_lo, e["ci"][0], rtol=1e-12)
                and np.isclose(mc_hi, e["ci"][1], rtol=1e-12)):
            raise AssertionError(f"{key}: stored interval not reproduced with the study seed")
        lo, hi, how = exact(v)
        same_ends("paper", e["ci"][0], e["ci"][1], lo, hi)
        b = BOUND.get(oc, math.nan) if paper == "ICORR" else math.nan
        vs, vx = verdict(e["ci"][0], med, e["ci"][1], b), verdict(lo, med, hi, b)
        if vs != vx:
            flips.append(f"{key}: {vs} -> {vx}")
        d = 2
        out.append(f"| {paper} | {key} | {np.isfinite(v).sum()} | {fmt(med, d)} | "
                   f"[{fmt(e['ci'][0], d)}, {fmt(e['ci'][1], d)}] | [{fmt(lo, d)}, {fmt(hi, d)}]"
                   f"{'' if how == 'BCa-exact' else ' (' + how + ')'} | "
                   f"{'' if not np.isfinite(b) else f'{b:g}'} | {vs or '-'} | {vx or '-'} |")

    out += ["", f"{ident['paper'][0]} of {ident['paper'][1]} intervals identical (both ends, "
                "rtol 1e-12)."]

    # -- 2. all cohort rows with a verdict ----------------------------------------------------
    out += ["", "## 2. Every row of cf_cohort, cf_oracle_cohort and the free-motion table", "",
            "| Table | Estimator | Outcome | n | Median | Stored | Exact | Bound | Verdict "
            "stored | Verdict exact |", "|---|---|---|---|---|---|---|---|---|---|"]
    n_rows = n_same = 0
    for table, stored in (("cf_cohort", ctx.table("camerafree_cohort", "cf_cohort")),
                          ("cf_oracle_cohort", ctx.table("camerafree_cohort",
                                                         "cf_oracle_cohort"))):
        for _, r in stored.iterrows():
            v = values(table, r.estimator, r.outcome)
            if np.isfinite(v).sum() == 0:
                continue
            lo, hi, how = exact(v)
            b = float(r.bound) if table == "cf_cohort" else BOUND.get(r.outcome, math.nan)
            vs = verdict(r.ci_lo, r["median"], r.ci_hi, b)
            if table == "cf_cohort" and vs != (r.verdict or ""):
                raise AssertionError(f"{table} {r.estimator} {r.outcome}: stored verdict")
            vx = verdict(lo, r["median"], hi, b)
            same_ends("rows", r.ci_lo, r.ci_hi, lo, hi)
            n_rows += 1
            n_same += int(vs == vx)
            if vs != vx:
                flips.append(f"{table} {r.estimator} {r.outcome}: {vs} -> {vx}")
            out.append(f"| {table} | {r.estimator} | {r.outcome} | {int(r.n)} | "
                       f"{fmt(r['median'])} | [{fmt(r.ci_lo)}, {fmt(r.ci_hi)}] | "
                       f"[{fmt(lo)}, {fmt(hi)}]{'' if how in ('BCa-exact', '') else ' (' + how + ')'}"
                       f" | {'' if not np.isfinite(b) else f'{b:g}'} | {vs or '-'} | "
                       f"{vx or '-'}{' **flip**' if vs != vx else ''} |")
    for key, e in sorted(icorr.items()):
        if e.get("source") != "derived:cf_free_motion" or e.get("ci") is None:
            continue
        est, oc = e["filter"]["estimator"], e["filter"]["outcome"]
        v = values("cf_free_motion", est, oc)
        d = C.describe(v, seed=seed, stat="median")
        if not (np.isclose(d["ci_lo"], e["ci"][0], rtol=1e-12)
                and np.isclose(d["ci_hi"], e["ci"][1], rtol=1e-12) and d["n"] == e["n"]):
            raise AssertionError(f"{key}: stored interval not reproduced with the study seed")
        lo, hi, how = exact(v)
        b = BOUND.get(oc, math.nan)
        same_ends("rows", e["ci"][0], e["ci"][1], lo, hi)
        vs, vx = verdict(e["ci"][0], e["value"], e["ci"][1], b), verdict(lo, e["value"], hi, b)
        n_rows += 1
        n_same += int(vs == vx)
        if vs != vx:
            flips.append(f"cf_free_motion {est} {oc}: {vs} -> {vx}")
        out.append(f"| cf_free_motion | {est} | {oc} | {e['n']} | {fmt(e['value'])} | "
                   f"[{fmt(e['ci'][0])}, {fmt(e['ci'][1])}] | [{fmt(lo)}, {fmt(hi)}] | {b:g} | "
                   f"{vs} | {vx}{' **flip**' if vs != vx else ''} |")
    out += ["", f"{n_rows} rows, {n_same} with the same verdict; {ident['rows'][0]} of "
                f"{ident['rows'][1]} intervals identical (both ends, rtol 1e-12)."]

    # -- 3. C2-E cohort decision --------------------------------------------------------------
    from biomech.stats.cohort_c2e import c2e_cohort

    c2e = ctx.config.params("timing").get("c2e") or {}
    null, coup = ctx.table("timing", "c2e_null"), ctx.table("timing", "coupling")
    stored = ctx.table("stats_timing", "c2e_cohort")
    mc = c2e_cohort(null, coup, c2e, seed)
    num = ["median", "ci_lo", "ci_hi", "p"]
    same = np.allclose(mc[num].to_numpy(float), stored[num].to_numpy(float), rtol=1e-12,
                       equal_nan=True) and list(mc.hypothesis) == list(stored.hypothesis)
    if not same:
        raise AssertionError("c2e_cohort not reproduced from the stored inputs")

    def describe_exact(x, *, n_boot=4000, seed=0, stat="mean"):
        d = C.describe(x, n_boot=n_boot, seed=seed, stat="mean")
        if stat == "median" and d["n"] >= 4 and np.isfinite(d["ci_lo"]):
            lo, hi, how = exact(x)
            d.update(ci_lo=lo, ci_hi=hi, ci_percentile=how == "percentile")
        return d

    import biomech.stats.cohort_c2e as M
    import biomech.stats.families as Fm
    with mock.patch.object(M, "describe", describe_exact), \
            mock.patch.object(Fm, "describe", describe_exact):
        ex = c2e_cohort(null, coup, c2e, seed)
    out += ["", "## 3. C2-E cohort table (stats_timing:c2e_cohort)", "",
            "| Key | n | Median | Stored | Exact | Veto stored | Veto exact |",
            "|---|---|---|---|---|---|---|"]
    for (_, s), (_, x) in zip(stored.iterrows(), ex.iterrows()):
        if s.key == "decision":
            out.append(f"| decision | | | {s.hypothesis} | {x.hypothesis} | | |")
            if s.hypothesis != x.hypothesis:
                flips.append(f"c2e decision: {s.hypothesis} -> {x.hypothesis}")
            continue
        if bool(s.veto) != bool(x.veto):
            flips.append(f"c2e {s.key} veto: {s.veto} -> {x.veto}")
        out.append(f"| {s.key} | {fmt(s.n, 0)} | {fmt(s['median'])} | "
                   f"[{fmt(s.ci_lo)}, {fmt(s.ci_hi)}] | [{fmt(x.ci_lo)}, {fmt(x.ci_hi)}] | "
                   f"{bool(s.veto)} | {bool(x.veto)} |")
    h1s, h1x = stored[stored.key == "h1"].iloc[0], ex[ex.key == "h1"].iloc[0]
    delta = float(c2e.get("delta_ms", math.nan))
    out += ["", f"H1 lower bound against delta = {delta:g} ms: stored "
                f"{h1s.ci_lo > delta}, exact {h1x.ci_lo > delta}."]
    if (h1s.ci_lo > delta) != (h1x.ci_lo > delta):
        flips.append("c2e H1 lower bound > delta")

    out += ["", "## Verdict flips", ""] + ([f"- {f}" for f in flips] or ["none"])
    text = "\n".join(out) + "\n"
    if a.out:
        a.out.write_text(text, encoding="utf-8")
    print(text)
    return 1 if flips else 0


if __name__ == "__main__":
    raise SystemExit(main())
