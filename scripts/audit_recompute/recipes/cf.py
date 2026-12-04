# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J32 A3 recipes: the camera-free (ICORR) numbers.

Independent of ``biomech.stats`` / ``biomech.viz`` (J32). Definitions re-implemented
from the pipeline code (read, not called):

* participant value (``stats/cohort_camerafree.participant_values``): per participant and
  estimator the median over the scored tasks (``scored`` and ``task != "scored"``) of the
  per-task RMSE; opening / geodesic from ``camerafree:cf_rotation``, incisor from
  ``camerafree:cf_translation`` plus ``camerafree_cohort:cf_generic`` (E4gen's stored per-task
  rows), ``_rot`` / ``_trans`` restricted to the rotational / translational task group;
  ``E3`` is the primary E3 of the frozen config (``stages.camerafree.primary_e3``);
* cohort (``describe``): median of the finite participant values, 95 % BCa of the median
  (own exact-bootstrap BCa here, compared exactly; change log D40), n;
* paired contrast (``stats/families.paired_contrast``): d = a - b over the participants with
  both; HL = median of the Walsh averages of all finite d (zeros included) with the exact CI;
  p two-sided signed-rank over the finite non-zero d: exact when no ties, else the normal
  approximation with the tie-corrected variance (no continuity correction); Holm within the
  family (rotation 3, translation 4, drift 1; oracle X5b 2 outcomes, X5c 3 outcomes);
* drift slope (``drift``): per participant OLS slope of ``err_open_deg`` on minutes since the
  reference / the last anchor (``camerafree:cf_drift``; >= 10 samples, non-zero span);
  contrast |slope E3, anchor clock| - |slope E2a, reference clock|.
* derived tables (``viz/derived_dataset.py``): ``cf_anchor_offsets``, ``cf_free_motion``,
  ``cf_heading_identifiable``, ``cf_lever``, ``dyncal_participants`` re-derived from the
  participant-stage tables named at each recipe.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata

from recipes._common import RTOL, bca_ci, hl_exact_ci, holm_sm, rel_diff, signed_rank_exact, walsh_hl

KEYS = [
    "cfPsiIdent", "cfGeoEThree", "cfGeoETwoA", "cfIncBound", "cfIncEFiveRot",
    "cfDetPrecision", "cfDetSensitivity",
    "cfIncEFourGenRot", "cfIncEFourGenTrans", "cfIncEFourHingeRot", "cfIncEFourHingeTrans",
    "cfIncEFourOwnRot", "cfIncEFourOwnTrans", "cfIncEFourOwn", "cfIncESixRot", "cfOpenBound", "cfOpenEOne",
    "cfOpenEThreeB", "cfOpenETwoA",
    "cfConDriftEThreeETwoA", "cfConDriftEThreeETwoAPHolm", "cfConRotEThreeETwoA",
    "cfConRotEThreeETwoAPHolm", "cfConRotETwoAEOne", "cfConRotETwoAEOnePHolm",
    "cfConRotETwoBETwoA", "cfConRotETwoBETwoAPHolm", "cfConTransEFourGenEFourHinge",
    "cfConTransEFourOwnEFourGen", "cfConTransESixEFourOwnPHolm",
    "cfOracleModel", "cfOracleRotation", "cfOracleTask", "cfOracleConRotModelRot",
    "cfOracleConRotModelRotPHolm", "cfOracleConTaskOwnPHolm",
    "cfAnchorOffIncChewing", "cfAnchorOffIncLaterotrusion", "cfAnchorOffIncOpenClose",
    "cfAnchorOffIncProtrusion", "cfAnchorOffOpenChewing", "cfAnchorOffOpenLaterotrusion",
    "cfAnchorOffOpenOpenClose", "cfAnchorOffOpenProtrusion",
    "cfFreeOpenEThree", "cfFreeOpenETwoA",
    "cfPsiIdentDiffMax", "cfPsiIdentDiffMedian", "cfPsiIdentDiffMin", "cfPsiIdentDiffUpN",
    "cfLever", "cfLeverBoundAngle", "cfLeverQone", "cfLeverQthree", "cfLeverRotX",
    "cfLeverRotY", "cfLeverRotZ",
    "dyncalPpHl", "dyncalPpN", "dyncalPpOther", "dyncalPpP", "dyncalPpStill", "dyncalStillMin",
    # J35: incisal opening per cycle (audit file + derived:cf_opening_cycles)
    "cfOpeningLoaETwoA", "cfOpeningLoaETwoAUpper", "cfOpeningBiasETwoA", "cfOpeningLoaEThree",
    "cfOpeningLoaEThreeUpper", "cfOpeningBiasEThree", "cfOpeningCycles",
    "cfOpeningConETwoAEOne", "cfOpeningConETwoAEOnePHolm", "cfOpeningConEThreeEOne",
    "cfOpeningConEThreeEOnePHolm", "cfOpeningChewLoaETwoA", "cfOpeningChewLoaEThree",
]
OPENING_KEYS = [k for k in KEYS if k.startswith("cfOpening") and k != "cfOpeningCycles"] \
    + ["cfOpeningCycles"]

N_BOOT = 4000            # stages.camerafree_cohort.n_boot and the derived tables' 4000
INC_BOUND_MM = 2.0       # incisor bound (mm)
OPEN_BOUND_DEG = 1.2     # opening-angle bound (deg)
STILL_MIN_S = 2.0        # J23 / stage_dyncal: transitions after >= 2 s of stillness
PSI_MIN_TILT_DEG = 10.0  # H4.8: psi identifiable from a head-tilt range of 10 deg


# -- small independent pieces ----------------------------------------------------------------
def _tab(ctx: Any, stage: str, name: str) -> pd.DataFrame:
    try:
        return ctx.table(stage, name)
    except (KeyError, FileNotFoundError, LookupError):
        return pd.DataFrame()


def _cfg(ctx: Any, stage: str) -> dict[str, Any]:
    st = getattr(ctx.config, "stages", None) or {}
    node = st.get(stage) if isinstance(st, dict) else getattr(st, stage, None)
    return dict(node or {})


def _p_two_sided(d: np.ndarray) -> float:
    """Two-sided signed-rank p of the finite non-zero d: exact (enumeration) without ties,
    else the normal approximation with the tie-corrected variance; NaN below 2 values."""
    v = np.asarray(d, float)
    v = v[np.isfinite(v) & (v != 0)]
    n = v.size
    if n < 2:
        return math.nan
    if np.unique(np.abs(v)).size == n:
        return float(signed_rank_exact(v, "two-sided")[1])
    r = rankdata(np.abs(v))
    t_plus = float(r[v > 0].sum())
    mu = n * (n + 1) / 4.0
    _, c = np.unique(r, return_counts=True)
    var = n * (n + 1) * (2 * n + 1) / 24.0 - float(np.sum(c ** 3 - c)) / 48.0
    z = (t_plus - mu) / math.sqrt(var)
    return float(min(1.0, 2 * norm.sf(abs(z))))


def _contrast(wa: pd.Series, wb: pd.Series) -> dict[str, Any]:
    j = pd.concat([wa.rename("a"), wb.rename("b")], axis=1).dropna()
    d = (j["a"] - j["b"]).to_numpy(float)
    lo, hi = hl_exact_ci(d) if d.size else (math.nan, math.nan)
    return {"n": int(d.size), "hl": walsh_hl(d) if d.size else math.nan, "lo": lo, "hi": hi,
            "p": _p_two_sided(d)}


def _task_medians(rows: pd.DataFrame, col: str, groups: tuple[str, ...] | None = None
                  ) -> pd.DataFrame:
    """pid x estimator: median over the scored tasks of the per-task ``col``."""
    if rows.empty or col not in rows:
        return pd.DataFrame()
    d = rows[rows["scored"].astype(bool) & (rows["task"] != "scored")]
    if groups is not None:
        d = d[d["task_group"].isin(groups)]
    d = d[np.isfinite(d[col].astype(float))]
    return d.groupby(["pid", "estimator"])[col].median().unstack("estimator")


def _with_e3(w: pd.DataFrame, prim: str) -> pd.DataFrame:
    if prim in w:
        w = w.copy()
        w["E3"] = w[prim]
    return w


def _chain(R: Any, keys: list[str], mine: dict[str, pd.DataFrame], stored: pd.DataFrame,
           label: str) -> None:
    """Chain check: own participant values against the stored per-participant intermediate
    (one row per key: largest relative difference over the compared cells)."""
    worst, n = 0.0, 0
    for oc, w in mine.items():
        s = stored[stored["outcome"] == oc].pivot_table(index="pid", columns="estimator",
                                                        values="value")
        for est in w.columns:
            if est not in s:
                worst = math.inf
                continue
            j = pd.concat([w[est].rename("a"), s[est].rename("b")], axis=1)
            both = j.dropna()
            if len(both) != len(j):          # a value on one side only
                worst = math.inf
            for a, b in zip(both["a"], both["b"]):
                worst = max(worst, rel_diff(b, a))
                n += 1
    st = "PASS" if worst <= RTOL else "FAIL"
    for k in keys:
        R._row(k, "chain", 0.0, worst, st, f"{label}: max rel diff over {n} cells")


# -- recipes ---------------------------------------------------------------------------------
def _cohort_and_contrasts(ctx: Any, R: Any, prim: str) -> dict[str, pd.DataFrame]:
    rot = _tab(ctx, "camerafree", "cf_rotation")
    tr = _tab(ctx, "camerafree", "cf_translation")
    gen = _tab(ctx, "camerafree_cohort", "cf_generic")
    tr_all = pd.concat([tr, gen], ignore_index=True)
    P = {"rmse_open_deg": _task_medians(rot, "rmse_open_deg"),
         "rmse_geo_deg": _task_medians(rot, "rmse_geo_deg"),
         "rmse_inc_mm": _task_medians(tr_all, "rmse_inc_mm"),
         "rmse_inc_mm_rot": _task_medians(tr_all, "rmse_inc_mm", ("rotational",)),
         "rmse_inc_mm_trans": _task_medians(tr_all, "rmse_inc_mm", ("translational",))}
    P = {k: _with_e3(w, prim) for k, w in P.items()}

    cohort = {"cfGeoEThree": ("E3", "rmse_geo_deg"), "cfGeoETwoA": ("E2a", "rmse_geo_deg"),
              "cfIncEFiveRot": ("E5", "rmse_inc_mm_rot"),
              "cfIncEFourGenRot": ("E4gen", "rmse_inc_mm_rot"),
              "cfIncEFourGenTrans": ("E4gen", "rmse_inc_mm_trans"),
              "cfIncEFourHingeRot": ("E4hinge", "rmse_inc_mm_rot"),
              "cfIncEFourHingeTrans": ("E4hinge", "rmse_inc_mm_trans"),
              "cfIncEFourOwnRot": ("E4own", "rmse_inc_mm_rot"),
              "cfIncEFourOwn": ("E4own", "rmse_inc_mm"),
              "cfIncEFourOwnTrans": ("E4own", "rmse_inc_mm_trans"),
              "cfIncESixRot": ("E6", "rmse_inc_mm_rot"),
              "cfOpenEOne": ("E1", "rmse_open_deg"), "cfOpenEThreeB": ("E3b", "rmse_open_deg"),
              "cfOpenETwoA": ("E2a", "rmse_open_deg")}
    for key, (est, oc) in cohort.items():
        R.median_ci(key, P[oc][est].to_numpy(float), n_boot=N_BOOT,
                    note=f"{est} {oc}: participant medians over scored tasks")
    _chain(R, list(cohort), P, _tab(ctx, "camerafree_cohort", "cf_participant"),
           "camerafree_cohort:cf_participant")

    # closed-pose detector (plan H4.1 secondary outcome): per participant from cf_summary
    cs = _tab(ctx, "camerafree", "cf_summary")
    from recipes.emg_ml import median_ci as _median_ci_seed   # J32.2 study-seed diagnostics

    for key, col in (("cfDetPrecision", "det_precision"), ("cfDetSensitivity", "det_sensitivity")):
        _median_ci_seed(R, key, pd.to_numeric(cs[col], errors="coerce").to_numpy(float),
                        note=f"{col}: participants' values (camerafree:cf_summary)")

    # bounds: the pre-specified constants (plan H4), not a statistic
    R.value("cfIncBound", INC_BOUND_MM, note="plan H4 incisor bound")
    R.no_recompute("cfIncBound", "pre-specified bound (analysis plan H4: 2.0 mm incisor), a constant of "
                   "stats/cohort_camerafree.BOUNDS; value checked against the plan's number")
    R.value("cfOpenBound", OPEN_BOUND_DEG, note="plan H4 opening bound")
    R.no_recompute("cfOpenBound", "pre-specified bound (analysis plan H4: 1.2 deg opening), a constant "
                   "of stats/cohort_camerafree.BOUNDS; value checked against the plan's number")

    # ladder contrasts, Holm within the family
    fams = {"rotation": ("rmse_open_deg", (("E2a", "E1"), ("E2b", "E2a"), ("E3", "E2a"))),
            "translation": ("rmse_inc_mm", (("E4own", "E4gen"), ("E4gen", "E4hinge"),
                                            ("E5", "E4own"), ("E6", "E4own")))}
    res: dict[tuple[str, str], dict[str, Any]] = {}
    for fam, (oc, pairs) in fams.items():
        w = P[oc]
        out = [_contrast(w[a], w[b]) for a, b in pairs]
        ph = holm_sm([c["p"] for c in out])
        for (a, b), c, h in zip(pairs, out, ph):
            res[(fam, f"{a}-{b}")] = {**c, "p_holm": h}

    # drift family: own OLS slopes from cf_drift
    dr = _tab(ctx, "camerafree", "cf_drift")
    dr = pd.concat([dr, dr[dr["estimator"] == prim].assign(estimator="E3")], ignore_index=True)
    slopes = {}
    for est, clock, col in (("E3", "anchor", "t_since_anchor_s"), ("E2a", "ref", "t_since_ref_s")):
        g0 = dr[(dr["estimator"] == est) & np.isfinite(dr[col]) & np.isfinite(dr["err_open_deg"])]
        s = {}
        for pid, g in g0.groupby("pid"):
            x = g[col].to_numpy(float) / 60.0
            y = g["err_open_deg"].to_numpy(float)
            if len(g) >= 10 and np.ptp(x) > 0:
                xc = x - x.mean()
                s[pid] = abs(float(np.sum(xc * (y - y.mean())) / np.sum(xc * xc)))
        slopes[est] = pd.Series(s, dtype=float)
    c = _contrast(slopes["E3"], slopes["E2a"])
    res[("drift", "E3-E2a")] = {**c, "p_holm": holm_sm([c["p"]])[0]}
    # chain: own slopes against camerafree_cohort:cf_drift_slopes
    st = _tab(ctx, "camerafree_cohort", "cf_drift_slopes")
    worst = 0.0
    for est, clock in (("E3", "anchor"), ("E2a", "ref")):
        ss = st[(st.estimator == est) & (st.clock == clock)].set_index("pid")["slope_dpm"].abs()
        j = pd.concat([slopes[est].rename("a"), ss.rename("b")], axis=1)
        worst = max([worst] + [rel_diff(b, a) if np.isfinite(a) and np.isfinite(b) else math.inf
                               for a, b in zip(j["a"], j["b"])])
    for k in ("cfConDriftEThreeETwoA", "cfConDriftEThreeETwoAPHolm"):
        R._row(k, "chain", 0.0, worst, "PASS" if worst <= RTOL else "FAIL",
               "camerafree_cohort:cf_drift_slopes |slope|: max rel diff")

    for key, (fam, con) in {"cfConDriftEThreeETwoA": ("drift", "E3-E2a"),
                            "cfConRotEThreeETwoA": ("rotation", "E3-E2a"),
                            "cfConRotETwoAEOne": ("rotation", "E2a-E1"),
                            "cfConRotETwoBETwoA": ("rotation", "E2b-E2a"),
                            "cfConTransEFourGenEFourHinge": ("translation", "E4gen-E4hinge"),
                            "cfConTransEFourOwnEFourGen": ("translation", "E4own-E4gen")}.items():
        c = res[(fam, con)]
        R.value(key, c["hl"], note=f"{fam} {con}: HL of the paired differences")
        R.ci(key, c["lo"], c["hi"], kind="exact", note="exact HL CI (Walsh order statistics)")
        R.n(key, c["n"])
    for key, (fam, con) in {"cfConDriftEThreeETwoAPHolm": ("drift", "E3-E2a"),
                            "cfConRotEThreeETwoAPHolm": ("rotation", "E3-E2a"),
                            "cfConRotETwoAEOnePHolm": ("rotation", "E2a-E1"),
                            "cfConRotETwoBETwoAPHolm": ("rotation", "E2b-E2a"),
                            "cfConTransESixEFourOwnPHolm": ("translation", "E6-E4own")}.items():
        R.value(key, res[(fam, con)]["p_holm"],
                note=f"{fam} {con}: signed-rank p, Holm within the {fam} family")
    return P


def _oracle(ctx: Any, R: Any) -> None:
    dec = _tab(ctx, "camerafree", "cf_decomposition")
    x5c = _tab(ctx, "camerafree", "cf_task_model")
    tr = _tab(ctx, "camerafree", "cf_translation")
    rows = pd.concat([dec[dec["estimator"].isin(["X5b_model", "X5b_rotation"])],
                      x5c[x5c["estimator"] == "X5c"], tr[tr["estimator"] == "E4own"]],
                     ignore_index=True)
    P = {"rmse_inc_mm": _task_medians(rows, "rmse_inc_mm"),
         "rmse_inc_mm_rot": _task_medians(rows, "rmse_inc_mm", ("rotational",)),
         "rmse_inc_mm_trans": _task_medians(rows, "rmse_inc_mm", ("translational",))}
    keys = {"cfOracleModel": "X5b_model", "cfOracleRotation": "X5b_rotation",
            "cfOracleTask": "X5c"}
    for key, est in keys.items():
        R.median_ci(key, P["rmse_inc_mm"][est].to_numpy(float), n_boot=N_BOOT,
                    note=f"{est} rmse_inc_mm: participant medians over scored tasks")
    _chain(R, list(keys), P, _tab(ctx, "camerafree_cohort", "cf_oracle_participant"),
           "camerafree_cohort:cf_oracle_participant")
    fams = {"X5b": (("rmse_inc_mm_rot", "rmse_inc_mm_trans"), ("X5b_rotation", "X5b_model")),
            "X5c": (("rmse_inc_mm", "rmse_inc_mm_rot", "rmse_inc_mm_trans"), ("X5c", "E4own"))}
    res = {}
    for fam, (ocs, (a, b)) in fams.items():
        out = [_contrast(P[oc][a], P[oc][b]) for oc in ocs]
        ph = holm_sm([c["p"] for c in out])
        for oc, c, h in zip(ocs, out, ph):
            res[(fam, oc)] = {**c, "p_holm": h}
    c = res[("X5b", "rmse_inc_mm_rot")]
    R.value("cfOracleConRotModelRot", c["hl"], note="X5b_rotation - X5b_model, rot tasks: HL")
    R.ci("cfOracleConRotModelRot", c["lo"], c["hi"], kind="exact")
    R.n("cfOracleConRotModelRot", c["n"])
    R.value("cfOracleConRotModelRotPHolm", c["p_holm"], note="Holm within X5b (2 outcomes)")
    R.value("cfOracleConTaskOwnPHolm", res[("X5c", "rmse_inc_mm")]["p_holm"],
            note="X5c - E4own, rmse_inc_mm; Holm within X5c (3 outcomes)")


def _anchor_offsets(ctx: Any, R: Any, prim: str) -> None:
    """derived:cf_anchor_offsets from camerafree:cf_anchors (primary E3 rows): per participant
    the median over its anchors in the task of |opt_open_deg| and opt_inc_mm; cohort median,
    BCa, n."""
    a = _tab(ctx, "camerafree", "cf_anchors")
    a = a[a["estimator"] == prim]
    names = {"open_close": "OpenClose", "chewing": "Chewing",
             "protrusion_retrusion": "Protrusion", "left_right": "Laterotrusion"}
    for task, tn in names.items():
        g = a[a["task"] == task]
        for col, part, absval in (("opt_open_deg", "Open", True), ("opt_inc_mm", "Inc", False)):
            x = g[col].astype(float)
            x = x.abs() if absval else x
            v = x.groupby(g["pid"]).median().dropna()
            R.median_ci(f"cfAnchorOff{part}{tn}", v.to_numpy(float), n_boot=N_BOOT,
                        note=f"cf_anchors {prim} {task}: per-pid median of "
                             f"{'|' + col + '|' if absval else col}")


def _free_motion(ctx: Any, R: Any, prim: str) -> None:
    """derived:cf_free_motion: the free_motion task row's rmse_open_deg per participant
    (camerafree:cf_rotation), cohort median, BCa, n."""
    rot = _tab(ctx, "camerafree", "cf_rotation")
    fm = rot[rot["task"] == "free_motion"]
    for key, est in (("cfFreeOpenETwoA", "E2a"), ("cfFreeOpenEThree", prim)):
        v = fm[fm["estimator"] == est].set_index("pid")["rmse_open_deg"].astype(float)
        if v.index.duplicated().any():
            raise ValueError(f"free_motion: more than one row per participant for {est}")
        R.median_ci(key, v.to_numpy(float), n_boot=N_BOOT,
                    note=f"cf_rotation free_motion {est} rmse_open_deg")


def _heading(ctx: Any, R: Any, P: dict[str, pd.DataFrame]) -> None:
    """cfPsiIdent (count, recomputed from the stored head-tilt range) and
    derived:cf_heading_identifiable (E2b - E2a opening RMSE in the identifiable ones)."""
    s = _tab(ctx, "camerafree", "cf_summary")
    s = s[s["configured"].astype(bool)]
    ident_rule = (s["tilt_range_deg"].astype(float) >= PSI_MIN_TILT_DEG)
    R.value("cfPsiIdent", float(ident_rule.sum()),
            note=f"cf_summary.tilt_range_deg >= {PSI_MIN_TILT_DEG:g} deg (H4.8 rule)")
    R.n("cfPsiIdent", int(s["pid"].nunique()))
    agree = bool((ident_rule.to_numpy() == s["psi_b_identifiable"].astype(bool).to_numpy()).all())
    R._row("cfPsiIdent", "chain", 0.0, 0.0 if agree else 1.0, "PASS" if agree else "FAIL",
           "stored psi_b_identifiable equals tilt_range_deg >= 10 per participant")
    ident = set(s.loc[ident_rule.to_numpy(), "pid"])
    w = P["rmse_open_deg"]
    d = (w["E2b"] - w["E2a"]).dropna()
    d = d[d.index.isin(ident)].to_numpy(float)
    for key, v in (("cfPsiIdentDiffMedian", float(np.median(d))),
                   ("cfPsiIdentDiffMin", float(d.min())), ("cfPsiIdentDiffMax", float(d.max()))):
        R.value(key, v, note="E2b - E2a participant opening RMSE, identifiable heading")
        R.n(key, int(d.size))
    R.value("cfPsiIdentDiffUpN", int((d > 0).sum()),
            note="participants with an identifiable heading whose E2b opening RMSE exceeds E2a")


def _opening_rows(ctx: Any) -> pd.DataFrame:
    """Own derivation of the J35 cycle rows from the store (not the audit script's code): per
    valid open-close / chewing cycle the peak of each estimator's opening angle above its
    value at the cycle start on the camera-free grid, converted with the mean opening-model
    coefficients of all other participants."""
    cyc = _tab(ctx, "kinematics", "cycles")
    cyc = cyc[cyc["task"].isin(["open_close", "chewing"]) & cyc["ok"].astype(bool)]
    om = _tab(ctx, "kinematics", "opening_model").drop_duplicates("pid").set_index("pid")
    prim = _tab(ctx, "camerafree", "cf_summary").drop_duplicates("pid").set_index("pid")
    s1, s2, k = float(om["a1_mm_per_deg"].sum()), float(om["a2_mm_per_deg2"].sum()), len(om)
    rows = []
    for pid, g in cyc.groupby("pid"):
        if pid not in prim.index:
            continue
        a = ctx.arrays("camerafree", pid)
        t = np.asarray(a["t_s"], float) * 1e6
        inside = pid in om.index
        a1 = (s1 - (float(om.at[pid, "a1_mm_per_deg"]) if inside else 0.0)) / (k - inside)
        a2 = (s2 - (float(om.at[pid, "a2_mm_per_deg2"]) if inside else 0.0)) / (k - inside)
        src = {"E1": "E1", "E2a": "E2a", "E3": str(prim.at[pid, "primary_e3"])}
        for c in g.itertuples():
            i0 = int(np.searchsorted(t, c.t_start_us, side="left"))
            i1 = int(np.searchsorted(t, c.t_end_us, side="right"))
            if i1 - i0 < 10:
                continue
            for est, name in src.items():
                x = np.asarray(a[f"open_deg__{name}"][i0:i1], float)
                th = float(np.nanmax(x - x[0])) if np.isfinite(x - x[0]).any() else math.nan
                rows.append({"pid": pid, "task": c.task, "cycle": int(c.cycle),
                             "estimator": est, "opening_est_mm": a1 * th + a2 * th * th,
                             "opening_opt_mm": float(c.opening_mm)})
    return pd.DataFrame(rows)


def _opening_cycles(ctx: Any, R: Any) -> None:
    """derived:cf_opening_cycles (J35): the audit-file checks, the cycle rows derived
    again from the store, and the statistics written here (repeated-measures limits with the
    MOVER bound; contrasts to E1 of the participants' mean absolute errors)."""
    from biomech.results import audit as AU   # the verified audit-file reader (J33 B3)
    from recipes.emg_ml import SNAPSHOT, audit_checks
    from recipes.kin import _ba_rm, _mover_max_abs_loa

    stem = f"j35_cf_opening_{SNAPSHOT}"
    audit_checks(R, OPENING_KEYS, ctx.config, "j35_cf_opening.py", f"{stem}.json",
                 {f"{stem}.parquet": "sha256"})
    own = _opening_rows(ctx)
    stored = AU.read_parquet(ctx.config, f"{stem}.parquet")
    key = ["pid", "task", "cycle", "estimator"]
    j = own.merge(stored[key + ["opening_est_mm", "opening_opt_mm"]], on=key, how="outer",
                  suffixes=("", "_file"))
    same = (len(j) == len(own) == len(stored)
            and np.allclose(j["opening_est_mm"], j["opening_est_mm_file"], rtol=1e-9, atol=1e-9,
                            equal_nan=True)
            and np.allclose(j["opening_opt_mm"], j["opening_opt_mm_file"], rtol=1e-9, atol=1e-9))
    for kk in OPENING_KEYS:
        R._row(kk, "chain", 0.0, 0.0 if same else 1.0, "PASS" if same else "FAIL",
               f"{len(own)} cycle rows derived again from the store equal the audit file")

    def limits(task: str, est: str) -> tuple[float, float, float, int, int]:
        g = own[(own["task"] == task) & (own["estimator"] == est)]
        d = (g["opening_est_mm"] - g["opening_opt_mm"]).to_numpy(float)
        ok = np.isfinite(d)
        m, _, hi = _mover_max_abs_loa(d[ok], g["pid"].to_numpy()[ok])
        a = _ba_rm(d[ok], g["pid"].to_numpy()[ok])
        return m, hi, float(d[ok].mean()), int(a["k"]), int(ok.sum())

    for est, tag in (("E2a", "ETwoA"), ("E3", "EThree")):
        m, hi, bias, k, n = limits("open_close", est)
        R.value(f"cfOpeningLoa{tag}", m, note=f"|bias| + 1.96 s, {n} cycles")
        R.n(f"cfOpeningLoa{tag}", k)
        R.value(f"cfOpeningLoa{tag}Upper", hi, note="MOVER upper bound")
        R.value(f"cfOpeningBias{tag}", bias)
        mc, _, _, kc, _ = limits("chewing", est)
        R.value(f"cfOpeningChewLoa{tag}", mc)
        R.n(f"cfOpeningChewLoa{tag}", kc)
    R.value("cfOpeningCycles", limits("open_close", "E2a")[4])
    oc = own[own["task"] == "open_close"]
    mae = (oc.assign(ae=(oc["opening_est_mm"] - oc["opening_opt_mm"]).abs())
           .groupby(["pid", "estimator"])["ae"].mean().unstack())
    con = {est: _contrast(mae[est], mae["E1"]) for est in ("E2a", "E3")}
    ph = holm_sm([con["E2a"]["p"], con["E3"]["p"]])
    for (est, tag), p_h in zip((("E2a", "ETwoA"), ("E3", "EThree")), ph):
        c = con[est]
        R.value(f"cfOpeningCon{tag}EOne", c["hl"], note="mean |error| per participant, minus E1")
        R.ci(f"cfOpeningCon{tag}EOne", c["lo"], c["hi"], kind="exact")
        R.n(f"cfOpeningCon{tag}EOne", c["n"])
        R.value(f"cfOpeningCon{tag}EOnePHolm", p_h, note="Holm over the two contrasts")


def _lever(ctx: Any, R: Any, prim_cfg: str) -> None:
    """derived:cf_lever: per participant the closed-pose incisor-condyle distance (own norm of
    cf_summary incisor0 - condyle0), the angle that uses up the 2 mm bound and the median over
    the scored tasks of the primary step's per-axis rotation RMSE (cf_rotation); then
    median / q1 / q3 over participants (numpy linear percentiles as the declaration)."""
    s = _tab(ctx, "camerafree", "cf_summary")
    r = _tab(ctx, "camerafree", "cf_rotation")
    rows = []
    for _, row in s.iterrows():
        inc = np.array([row[f"incisor0_{x}_mm"] for x in "xyz"], float)
        con = np.array([row[f"condyle0_{x}_mm"] for x in "xyz"], float)
        ell = float(np.sqrt(np.sum((inc - con) ** 2)))
        prim = str(row.get("primary_e3") or prim_cfg) if "primary_e3" in s else prim_cfg
        d = r[(r["pid"] == row["pid"]) & (r["estimator"] == prim) & r["scored"].astype(bool)
              & (r["task"] != "scored")]
        rows.append({"lever": ell, "angle": math.degrees(INC_BOUND_MM / ell),
                     **{a: float(np.median(d[f"rmse_{a}_deg"].dropna())) for a in ("rx", "ry", "rz")}})
    L = pd.DataFrame(rows)
    n = int(len(L))
    for key, v in (("cfLever", np.median(L["lever"])),
                   ("cfLeverQone", np.percentile(L["lever"], 25)),
                   ("cfLeverQthree", np.percentile(L["lever"], 75)),
                   ("cfLeverBoundAngle", np.median(L["angle"])),
                   ("cfLeverRotX", np.median(L["rx"])), ("cfLeverRotY", np.median(L["ry"])),
                   ("cfLeverRotZ", np.median(L["rz"]))):
        R.value(key, float(v), note="cf_lever re-derived from cf_summary / cf_rotation")
        R.n(key, n)


def _dyncal(ctx: Any, R: Any) -> None:
    """derived:dyncal_participants from imu_dyncal:dyncal_transitions: per participant the
    median |residual| of the transitions after >= 2 s stillness and of the others; the
    participants with both; still - other: HL with exact CI, two-sided signed-rank p."""
    tr = _tab(ctx, "imu_dyncal", "dyncal_transitions")
    tr = tr.assign(r=tr["residual_deg"].astype(float).abs(),
                   still=tr["still_in_gap_s"].astype(float) >= STILL_MIN_S).dropna(subset=["r"])
    med = tr.groupby(["pid", "still"])["r"].median().unstack("still")
    both = med.dropna(subset=[True, False])
    d = (both[True] - both[False]).to_numpy(float)
    lo, hi = hl_exact_ci(d)
    R.value("dyncalPpHl", walsh_hl(d), note="HL of still - other")
    R.ci("dyncalPpHl", lo, hi, kind="exact")
    R.n("dyncalPpHl", int(d.size))
    R.value("dyncalPpN", float(len(both)), note="participants with both kinds of transition")
    R.value("dyncalPpP", _p_two_sided(d), note="two-sided signed-rank of still - other")
    R.value("dyncalPpStill", float(np.median(both[True])), note="median of participant medians")
    R.n("dyncalPpStill", int(len(both)))
    R.value("dyncalPpOther", float(np.median(both[False])), note="median of participant medians")
    R.n("dyncalPpOther", int(len(both)))
    # dyncalStillMin: the rule's threshold (a constant), checked against the stored cell
    tt = _tab(ctx, "imu_dyncal_cohort", "dyncal_transition_test")
    R.value("dyncalStillMin", STILL_MIN_S, note="J23 rule: >= 2 s of stillness")
    R.no_recompute("dyncalStillMin", "the stillness threshold of the J23 rule (constant "
                   "STILL_MIN_S = 2.0 s of imu/stage_dyncal.py), not a statistic; value "
                   f"checked against the plan's 2 s (stored cell {float(tt['still_min_s'].iloc[0]):g})")


def run(ctx: Any, R: Any) -> None:
    prim = str(_cfg(ctx, "camerafree").get("primary_e3") or "E3b")
    P = _cohort_and_contrasts(ctx, R, prim)
    _oracle(ctx, R)
    _anchor_offsets(ctx, R, prim)
    _free_motion(ctx, R, prim)
    _heading(ctx, R, P)
    _lever(ctx, R, prim)
    _dyncal(ctx, R)
    _opening_cycles(ctx, R)
