# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J32 A3 recipe ``emg_ml``: the JNER EMG, C2 timing and C3b decoding numbers (J32).

Re-derived here from the stored per-participant tables and arrays of the frozen store, without
``biomech.stats`` / ``biomech.viz`` (definitions read from ``stats/cohort_misc.py``,
``stats/cohort_emg.py``, ``labels/kappa.py``, ``ml/biomech_stages.py`` and the derived tables of
``viz/derived_dataset.py``; J22, J24, J28, J34):

* C2 leads (``stats_timing:timing_cohort``): per participant the median lead over its usable
  opener channel-cycles (pooled, >= ``min_cycles`` usable), cohort median with an own BCa
  interval; the shift null = median of the participants' ``timing:lead_null`` with enough
  usable pseudo channel-cycles;
* decoding (``ml_eval:summary`` / ``tests``): medians of the per-participant LOSO / blocked
  values with own BCa intervals; the permutation test from the stored null
  (p = (1 + #null >= obs) / (1 + N)); the J24 contrasts as one-sample Hodges-Lehmann of the
  paired differences with the exact signed-rank interval;
* label kappa (``labels_check:kappa``): median / range of the stored per-participant kappas,
  and the boundary-tolerant pooled kappa from an own implementation of the second labelling
  rule on the stored labels and kinematics;
* EMG: the Kadaba CMC of the opening-angle waveforms, the two confirmatory SPM tests rebuilt
  from the EMG profiles (spm1d inference, own Holm and cluster extent), the digastric MVC
  level per participant;
* J34 / J17 derived tables: gate flow and in-task-threshold leads from ``timing:onsets``;
  ``c2_baseline``, ``c2_null_period_desc`` and ``label_shift`` from their audit files after the
  J32 checks (sha256, snapshot, script unchanged since the recorded commit, re-run of the script
  into a scratch folder equal at rtol 1e-9), with independent checks where the inputs are
  stored (cycle periods, the label-shift ceiling by brute force over the shifts);
* robustness counts from the frozen sensitivity comparison files.

Re-runs: a copy of the audit script whose only change is its output folder runs into
``$J32_RERUN_DIR`` (default ``<tmp>/j32_a3_rerun``), cached per script content, pinned
snapshot and arguments; an audit file
in the store is never written.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from recipes._common import (bca_ci, hl_exact_ci, holm_sm, walsh_hl)  # noqa: F401

SCRIPTS = Path(__file__).resolve().parents[1]
REPO = SCRIPTS.parents[1]
RERUN_ROOT = Path(os.environ.get("J32_RERUN_DIR")
                  or Path(tempfile.gettempdir()) / "j32_a3_rerun")
OUT_LINE = 'out_dir = Path(cfg.out_dir) / "audit"'
# J33 B3: the audit scripts take ``--out DIR``; these are the only two lines that added it
# (``script_unchanged`` accepts a script that differs from its recorded commit by them alone).
OUT_ARG = ('    ap.add_argument("--out", type=Path, default=None,\n'
           '                    help="output folder (default: <store>/audit, read by the export '
           'and recompute)")\n')
OUT_LINE_B3 = 'out_dir = a.out or Path(cfg.out_dir) / "audit"'
# J40.1 (2026-12-01): the study folder experiments/icorr2027 moved to experiments/dataset_study
# (the study id and the store data/analysis/icorr2027 kept their name). A script that differs
# from its recorded commit only by this folder path is unchanged (path change, no logic).
MOVED_J40_1 = (('_pins.EXP / "dataset_study"', '_pins.EXP / "icorr2027"'),)
import _pins  # noqa: E402 -- the pinned snapshots (script directory on sys.path)

SNAPSHOT = _pins.dataset_paper()
RERUN_RTOL = 1e-9
OPENERS = ("digastric_l", "digastric_r")
CLOSERS = ("masseter_l", "masseter_r", "temporalis_l", "temporalis_r")

LEAD_KEYS = {"leadOpenFirst": ("open_close", "first"), "leadOpenDrive": ("open_close", "drive"),
             "leadChewFirst": ("chewing", "first"), "leadChewDrive": ("chewing", "drive")}
NULL_KEYS = {"leadOpenFirstNull": ("open_close", "first"),
             "leadOpenDriveNull": ("open_close", "drive")}
BA_KEYS = {"baLosoEmg": ("loso", "emg"), "baLosoEmgImu": ("loso", "emg_imu"),
           "baLosoImu": ("loso", "imu"), "baBlockedEmg": ("blocked", "emg"),
           "baBlockedEmgImu": ("blocked", "emg_imu"), "baBlockedImu": ("blocked", "imu")}
PERM_KEYS = ["decPermBa", "decPermN", "decPermNullMean", "decPermP"]
KAPPA_WINDOWS, KAPPA_WINDOW_S = 10, 2.0   # label check plan (the seed: seeds.label_kappa_windows)
SEED_KEYS = ["labelKappaMedianSeedMin", "labelKappaMedianSeedMax", "labelKappaSeedN"]
KAPPA_KEYS = ["labelKappaMedian", "labelKappaMin", "labelKappaMax", "labelKappaBoundary",
              "labelKappaNoRest"]
NULLDESC_KEYS = {  # key -> (task, metric, scale)
    "leadNullIntervalSdChew": ("chewing", "interval_sd_rel", 100.0),
    "leadNullIntervalSdOpen": ("open_close", "interval_sd_rel", 100.0),
    "leadNullJunctionChew": ("chewing", "junction_share", 100.0),
    "leadNullJunctionOpen": ("open_close", "junction_share", 100.0),
    "leadNullNearPeriodChew": ("chewing", "near_share", 100.0),
    "leadNullNearPeriodOpen": ("open_close", "near_share", 100.0),
    "leadNullPeriodChew": ("chewing", "period_s", 1.0),
    "leadNullPeriodOpen": ("open_close", "period_s", 1.0)}
TASKBASE_KEYS = ["leadTaskbaseChewingAboveN", "leadTaskbaseChewingMax", "leadTaskbaseMedianMax"]

KEYS: list[str] = [
    *LEAD_KEYS, *NULL_KEYS, *BA_KEYS, "faLosoEmgImu", "latLosoEmgImu", *PERM_KEYS,
    "fewShotHlHundred", "losoHlEmgImuVsImu", "losoHlEmgImuVsEmgNodigImu",
    *KAPPA_KEYS, *SEED_KEYS, "cmcWithin", "cmcBetween",
    "spmMasseterLrPHolm", "spmOpenersClosersPHolm", "spmOpenersClosersExtent",
    "emgMvcOverTaskDigastric", "dataCTwoActiveStart", "dataCTwoActiveStartShare",
    *TASKBASE_KEYS, "cTwoTaskbaseDbMedian", *NULLDESC_KEYS, "decPermCeilingMean",
    "robRuns", "robLeadChanged", "robLeadNullRuns", "robLeadNullExceeded", "robLeadNullMaxDiff"]


# ---------------------------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------------------------
def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _check(R: Any, keys: list[str], part: str, ok: bool, note: str) -> None:
    """One audit-file check row per key (FAIL makes the key FAIL)."""
    for k in keys:
        R._row(k, part, math.nan, math.nan, "PASS" if ok else "FAIL", note)


def _min_cycles(ctx: Any) -> int:
    return int((ctx.config.params("stats_timing") or {}).get("min_cycles", 3))


def median_ci(R: Any, key: str, values: np.ndarray, note: str = "") -> None:
    """``R.median_ci`` (own exact-bootstrap BCa, change log D40; on a store before D40 the
    PASS-MC rule of J32 where the exact interval does not reproduce the stored one). When an
    interval end fails, two diagnostic rows that do not change the status: the own Monte
    Carlo BCa code with the study seed (does it give the stored interval exactly, i.e. is the
    store a Monte Carlo one?) and the share of 200 other own seeds whose ends lie inside the
    band (Monte Carlo instability of the interval)."""
    n0 = len(R.rows)
    R.median_ci(key, values, note=note)
    if not any(r["status"] == "FAIL" and r["part"] in ("ci_lo", "ci_hi") for r in R.rows[n0:]):
        return
    x = np.asarray(values, float)
    x = x[np.isfinite(x)]
    ci = R.numbers[key]["ci"]
    lo, hi = bca_ci(x, np.median, seed=42)
    same = bool(np.isclose(lo, ci[0], rtol=1e-9) and np.isclose(hi, ci[1], rtol=1e-9))
    R._row(key, "ci_study_seed", math.nan, math.nan, "INFO",
           f"own BCa code with the study seed 42: [{lo:.6g}, {hi:.6g}] "
           f"{'equals' if same else 'differs from'} the stored [{ci[0]:.6g}, {ci[1]:.6g}]")
    band = 0.15 * abs(ci[1] - ci[0])
    inside = 0
    for s in range(1, 201):
        a, b = bca_ci(x, np.median, seed=s)
        inside += int(abs(a - ci[0]) <= band + 1e-9 and abs(b - ci[1]) <= band + 1e-9)
    R._row(key, "ci_seed_spread", math.nan, math.nan, "INFO",
           f"own seeds 1..200: {inside / 2:.0f} % with both ends inside the 15 % band "
           f"(n = {x.size}; the BCa ends of a median jump between order statistics)")


def _per_participant(on: pd.DataFrame, task: str, rule: str, detector: str, col: str,
                     min_cycles: int) -> pd.Series:
    """C2 pooled per-participant value (D15): median of ``col`` over the participant's usable
    opener channel-cycles; participants with fewer than ``min_cycles`` usable ones dropped."""
    o = on[(on.task == task) & (on.direction == "opening") & (on.detector == detector)
           & (on.rule == rule) & on.muscle.isin(OPENERS)]
    u = o[o.usable.astype(bool)]
    n_use = u.groupby("pid").size()
    per = u.groupby("pid")[col].median()
    return per[[p for p in per.index if n_use.get(p, 0) >= min_cycles]]


# ---------------------------------------------------------------------------------------------
# audit-file re-runs (J32: never into the store)
# ---------------------------------------------------------------------------------------------
def rerun(script: str, args: tuple[str, ...] = ()) -> Path:
    """Re-run ``scripts/audit_recompute/<script>`` into a scratch folder: the script itself
    with ``--out <scratch>`` (J33 B3), or for a script without that option a copy whose only
    change is the output folder (the line ``OUT_LINE``); the script directory on PYTHONPATH
    (for ``_pins``). Cached per script content, pinned snapshot and arguments (the scripts
    read the pinned snapshot, so a new pin needs a new run; 2026-11-24, r18a -> r19a)."""
    src = SCRIPTS / script
    key = hashlib.sha256("\0".join([_sha256(src), str(SNAPSHOT), *args]).encode()).hexdigest()
    d = RERUN_ROOT / f"{src.stem}_{key[:12]}"
    out = d / "out"
    if (d / "DONE").exists():
        return out
    d.mkdir(parents=True, exist_ok=True)
    code = src.read_text(encoding="utf-8")
    if OUT_ARG in code:
        cmd = [sys.executable, str(src), *args, "--out", str(out)]
    else:
        if code.count(OUT_LINE) != 1:
            raise RuntimeError(f"{script}: output line not found once")
        (d / src.name).write_text(code.replace(OUT_LINE, f"out_dir = Path({str(out)!r})"),
                                  encoding="utf-8")
        cmd = [sys.executable, str(d / src.name), *args]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(
        [str(SCRIPTS)] + ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else []))}
    r = subprocess.run(cmd, cwd=d, env=env, capture_output=True, text=True)
    (d / "log.txt").write_text(r.stdout + "\n--- stderr\n" + r.stderr)
    if r.returncode != 0:
        raise RuntimeError(f"re-run of {script} failed (log {d / 'log.txt'})")
    (d / "DONE").write_text(" ".join([script, *args]))
    return out


def frames_equal(a: pd.DataFrame, b: pd.DataFrame, rtol: float = RERUN_RTOL) -> tuple[bool, str]:
    """Same columns (``git_sha`` aside: the re-run records today's HEAD), rows and values;
    numbers at ``rtol`` (NaN equal NaN), the rest exactly."""
    drop = ["git_sha"]
    a = a.drop(columns=drop, errors="ignore")
    b = b.drop(columns=drop, errors="ignore")
    if list(a.columns) != list(b.columns) or len(a) != len(b):
        return False, f"shape/columns differ: {a.shape} vs {b.shape}"
    keys = [c for c in a.columns if not pd.api.types.is_float_dtype(a[c])]
    if keys:
        a = a.sort_values(keys, kind="mergesort").reset_index(drop=True)
        b = b.sort_values(keys, kind="mergesort").reset_index(drop=True)
    worst = 0.0
    for c in a.columns:
        x, y = a[c], b[c]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y) \
                and not pd.api.types.is_bool_dtype(x):
            xf, yf = x.to_numpy(float), y.to_numpy(float)
            if not np.allclose(xf, yf, rtol=rtol, atol=1e-12, equal_nan=True):
                return False, f"column {c} differs"
            fin = np.isfinite(xf) & np.isfinite(yf)
            if fin.any():
                worst = max(worst, float(np.max(np.abs(xf[fin] - yf[fin])
                                                / np.maximum(np.abs(xf[fin]), 1e-300))))
        elif not x.astype(str).equals(y.astype(str)):
            return False, f"column {c} differs"
    return True, f"{len(a)} rows equal (largest rel diff {worst:.1e})"


def script_unchanged(script: str, sha: str) -> tuple[bool, str]:
    """``scripts/audit_recompute/<script>`` as at commit ``sha`` (the one its audit files
    record): ``git diff --quiet``, or equal once the two lines of the ``--out`` option (J33
    B3, :data:`OUT_ARG`, :data:`OUT_LINE_B3`) are taken out again and the study folder path
    of J40.1 (:data:`MOVED_J40_1`) is mapped back."""
    rel = f"scripts/audit_recompute/{script}"
    r = subprocess.run(["git", "diff", "--quiet", sha, "--", rel], cwd=REPO, capture_output=True)
    how = f"git diff --quiet {sha[:8]} -- {script}: exit {r.returncode}"
    if r.returncode == 0:
        return True, how
    old = subprocess.run(["git", "show", f"{sha}:{rel}"], cwd=REPO, capture_output=True,
                         text=True)
    now = (SCRIPTS / script).read_text(encoding="utf-8")
    moved = any(new in now for new, _ in MOVED_J40_1)
    for new, was in MOVED_J40_1:
        now = now.replace(new, was)
    if old.returncode != 0:
        return False, how
    if now == old.stdout and moved:
        return True, how + "; equal apart from the study folder path (J40.1)"
    if now.count(OUT_ARG) != 1 or now.count(OUT_LINE_B3) != 1:
        return False, how
    same = now.replace(OUT_ARG, "", 1).replace(OUT_LINE_B3, OUT_LINE, 1) == old.stdout
    note = "; equal apart from the --out option (J33 B3)" + (
        " and the study folder path (J40.1)" if moved else "")
    return same, how + (note if same else "")


def audit_checks(R: Any, keys: list[str], config: Any, script: str, meta_json: str,
                 files: dict[str, str], script_args: tuple[str, ...] = ()) -> None:
    """The four J32 checks of an audit-file-backed derived table. ``files``: parquet name ->
    the json field holding its recorded sha256. ``config``: the store the recompute reads;
    its audit files are opened through the verified reader (J33 B3: against the snapshot's
    audit manifest; raises on a mismatch)."""
    from biomech.results import audit as AU

    meta = AU.read_json(config, meta_json)
    for fname, field in files.items():
        f = AU.verified(config, fname)
        ok = _sha256(f) == meta.get(field)
        _check(R, keys, f"audit_sha:{fname}", ok,
               f"sha256 {_sha256(f)[:16]} {'==' if ok else '!='} recorded {str(meta.get(field))[:16]}")
        snap_col = pd.read_parquet(f, columns=None)
        col_ok = "snapshot" not in snap_col or set(snap_col["snapshot"].astype(str)) == {SNAPSHOT}
        _check(R, keys, f"audit_snapshot_col:{fname}", col_ok,
               "snapshot column " + (",".join(sorted(set(snap_col["snapshot"].astype(str))))
                                     if "snapshot" in snap_col else "absent"))
    _check(R, keys, "audit_snapshot", meta.get("snapshot") == SNAPSHOT,
           f"recorded snapshot {meta.get('snapshot')} (pin {SNAPSHOT})")
    sha = str(meta.get("git_sha"))
    ok, how = script_unchanged(script, sha)
    _check(R, keys, "audit_script_unchanged", ok, how)
    try:
        out = rerun(script, script_args)
        for fname in files:
            ok, how = frames_equal(AU.read_parquet(config, fname),
                                   pd.read_parquet(out / fname))
            _check(R, keys, f"audit_rerun:{fname}", ok,
                   f"scratch re-run {out} (copy of {script}, output folder replaced): {how}")
    except Exception as exc:  # noqa: BLE001
        _check(R, keys, "audit_rerun", False, f"{type(exc).__name__}: {exc}"[:200])


# ---------------------------------------------------------------------------------------------
# C2 timing
# ---------------------------------------------------------------------------------------------
def c2_leads(ctx: Any, R: Any) -> None:
    on = ctx.table("timing", "onsets")
    mc = _min_cycles(ctx)
    for key, (task, rule) in LEAD_KEYS.items():
        per = _per_participant(on, task, rule, "tkeo", "lead_ms", mc)
        median_ci(R, key, per.to_numpy(float), note="own pooled per-participant medians")
    ln = ctx.table("timing", "lead_null")
    for key, (task, rule) in NULL_KEYS.items():
        per = _per_participant(on, task, rule, "tkeo", "lead_ms", mc)
        g = ln[(ln.task == task) & (ln.direction == "opening") & (ln.detector == "tkeo")
               & (ln.rule == rule)].set_index("pid")
        v = np.array([float(g.at[p, "lead_null_ms"]) if p in g.index
                      and float(g.at[p, "n_null_usable"]) >= mc else np.nan for p in per.index])
        fin = v[np.isfinite(v)]
        R.value(key, float(np.median(fin)) if fin.size else math.nan,
                note="median of timing:lead_null over the participants with a lead")
        R.n(key, int(per.size))


def c2_gate_flow(ctx: Any, R: Any) -> None:
    """J34.1: opener channel-cycles (TKEO, first-onset rule, opening, both tasks), the first
    gate each fails: usable -> active at the window start -> burst below burst_min_db ->
    no onset -> masked. Counted: active at the window start."""
    on = ctx.table("timing", "onsets")
    o = on[(on.detector == "tkeo") & (on.direction == "opening") & on.muscle.isin(OPENERS)]
    f = o[o.rule == "first"]
    # the start gate of the first and drive rules is the same (drive_taskbase has none)
    fd = o[o.rule.isin(["first", "drive"])]
    act = fd.groupby(["pid", "task", "cycle", "muscle"]).active_at_start.nunique()
    usable = f.usable.astype(bool).to_numpy()
    active = f.active_at_start.astype(bool).to_numpy()
    k = int((~usable & active).sum())
    n = int(len(f))
    note = f"timing:onsets rule first, {n} channel-cycles; start gate equal in the first " \
           f"and drive rows: {bool((act <= 1).all())}"
    R.value("dataCTwoActiveStart", k, note=note)
    R.value("dataCTwoActiveStartShare", 100.0 * k / n, note=note)


def c2_taskbase(ctx: Any, R: Any) -> None:
    """J34.3: in-task threshold rule (drive_taskbase), opening lead per detector x mechanical
    onset source (12 variants), cohort median per variant."""
    on = ctx.table("timing", "onsets")
    mc = _min_cycles(ctx)
    res = {}
    for task in ("open_close", "chewing"):
        meds = []
        for det in ("tkeo", "envelope", "hodges_bui"):
            for src in ("lead_ms", "lead_omega_ms", "lead_acc_ms", "lead_opt_ms"):
                per = _per_participant(on, task, "drive_taskbase", det, src, mc).dropna()
                if per.size:
                    meds.append(float(np.median(per.to_numpy(float))))
        res[task] = np.asarray(meds)
    note = "12 variants (3 detectors x 4 mechanical sources) from timing:onsets"
    R.value("leadTaskbaseMedianMax", float(res["open_close"].max()),
            note=f"{note}; n variants {res['open_close'].size}")
    R.value("leadTaskbaseChewingMax", float(res["chewing"].max()),
            note=f"{note}; n variants {res['chewing'].size}")
    R.value("leadTaskbaseChewingAboveN", int((res["chewing"] > 0).sum()), note=note)


def c2_baseline(ctx: Any, R: Any) -> None:
    keys = ["cTwoTaskbaseDbMedian"]
    from biomech.results import audit as AU

    audit_checks(R, keys, ctx.config, "j34_c2_baseline.py", f"j34_c2_baseline_{SNAPSHOT}.json",
                 {f"j34_c2_baseline_{SNAPSHOT}.parquet": "sha256"}, ("-j", "4"))
    d = AU.read_parquet(ctx.config, f"j34_c2_baseline_{SNAPSHOT}.parquet")
    per = d.groupby("pid").taskbase_db.median().dropna()
    R.value("cTwoTaskbaseDbMedian", float(np.median(per.to_numpy(float))),
            note="median over participants of the per-participant median taskbase_db")
    R.n("cTwoTaskbaseDbMedian", int(per.size))
    # the audit frame's channel-cycles are the stored opener channel-cycles (TKEO, first)
    on = ctx.table("timing", "onsets")
    o = on[(on.detector == "tkeo") & (on.rule == "first") & (on.direction == "opening")
           & on.muscle.isin(OPENERS)]
    m = d.merge(o[["pid", "task", "cycle", "muscle", "active_at_start"]],
                on=["pid", "task", "cycle", "muscle"], how="outer", indicator=True,
                suffixes=("", "_store"))
    ok = bool((m._merge == "both").all() and len(m) == len(o)
              and (m.active.astype(bool) == m.active_at_start_store.astype(bool)).all())
    _check(R, keys, "audit_vs_store", ok,
           f"audit rows = stored opener channel-cycles ({len(o)}), start gate equal")


def c2_null_desc(ctx: Any, R: Any) -> None:
    keys = list(NULLDESC_KEYS)
    from biomech.results import audit as AU

    stem = f"c2_null_period_{SNAPSHOT}"
    audit_checks(R, keys, ctx.config, "c2_null_period.py", f"{stem}.json",
                 {f"{stem}.parquet": "sha256", f"{stem}_desc.parquet": "sha256_desc"},
                 ("-j", "4"))
    d = AU.read_parquet(ctx.config, f"{stem}_desc.parquet")
    d = d[d.band == 0]
    # independent: period and interval spread from the stored kinematics cycles
    cyc = ctx.table("kinematics", "cycles")
    own: dict[tuple[str, str], dict[str, float]] = {}
    for (pid, task), g in cyc[cyc.ok.astype(bool)].groupby(["pid", "task"]):
        st = np.sort(g.t_start_us.to_numpy(float)) / 1e6
        iv = np.diff(st)
        if iv.size >= 2:
            own[(pid, task)] = {"period_s": float(np.median(iv)),
                                "interval_sd_rel": float(np.std(iv, ddof=1) / np.median(iv))
                                if iv.size > 2 else math.nan}
    for key, (task, metric, scale) in NULLDESC_KEYS.items():
        g = d[d.task == task]
        v = g[metric].to_numpy(float)
        v = v[np.isfinite(v)]
        audit_val = float(np.median(v)) if v.size else math.nan
        if metric in ("period_s", "interval_sd_rel"):
            # start-to-start intervals of the ok cycles (median; SD with ddof 1 over median)
            x = np.array([own.get((p, task), {}).get(metric, math.nan) for p in g.pid], float)
            per_ok = np.allclose(x, g[metric].to_numpy(float), rtol=1e-12, equal_nan=True)
            _check(R, [key], "own_vs_audit", per_ok,
                   "per-participant value from kinematics:cycles equals the audit frame")
            x = x[np.isfinite(x)]
            R.value(key, scale * float(np.median(x)),
                    note="own from kinematics:cycles (ok cycles, start-to-start intervals)")
            R.n(key, int(x.size))
        else:
            R.value(key, scale * audit_val, note="audit frame c2_null_period_desc, band 0")
            R.n(key, int(v.size))


# ---------------------------------------------------------------------------------------------
# decoding (C3b)
# ---------------------------------------------------------------------------------------------
def decoding(ctx: Any, R: Any) -> None:
    loso = ctx.table("ml_eval", "loso")
    blk = ctx.table("ml_eval", "blocked")
    for key, (proto, fs) in BA_KEYS.items():
        t = loso if proto == "loso" else blk
        v = t[(t.model == "svm") & (t.feature_set == fs)].balanced_accuracy.to_numpy(float)
        median_ci(R, key, v, note=f"ml_eval:{proto} per-participant balanced accuracy, SVM")
    s = loso[(loso.model == "svm") & (loso.feature_set == "emg_imu")]
    median_ci(R, "latLosoEmgImu", s.latency_ms_median.to_numpy(float),
                note="ml_eval:loso latency_ms_median per participant")
    median_ci(R, "faLosoEmgImu", s.fa_per_min.to_numpy(float),
                note="ml_eval:loso fa_per_min per participant")
    # permutation test (C3b): observed = cohort mean LOSO balanced accuracy, LDA, EMG + IMU
    obs_v = loso[(loso.model == "lda") & (loso.feature_set == "emg_imu")]
    obs = float(np.mean(obs_v.balanced_accuracy.to_numpy(float)))
    null = np.asarray(ctx.arrays("ml_eval", "_cohort")["permutation_null"], float)
    R.value("decPermBa", obs, note=f"mean of {len(obs_v)} participants")
    R.value("decPermN", int(null.size), note="ml_eval _cohort permutation_null")
    R.value("decPermNullMean", float(null.mean()))
    R.value("decPermP", float((1 + np.sum(null >= obs)) / (1 + null.size)),
            note="(1 + #null >= observed) / (1 + N)")
    # J24 contrasts: Hodges-Lehmann with exact CI of the paired differences
    w = loso[loso.model == "svm"].pivot(index="pid", columns="feature_set",
                                        values="balanced_accuracy")
    d = (w["emg_imu"] - w["imu"]).dropna().to_numpy(float)
    _hl(R, "losoHlEmgImuVsImu", d, "LOSO SVM emg_imu - imu")
    d = (w["emg_imu"] - w["emg_nodig_imu"]).dropna().to_numpy(float)
    _hl(R, "losoHlEmgImuVsEmgNodigImu", d, "LOSO SVM emg_imu - emg_nodig_imu")
    v = ctx.table("ml_eval", "variants")
    f = v[(v.variant == "few_shot") & (v.k == 100)]
    g = f.groupby(["pid", "feature_set"]).balanced_accuracy.mean().unstack()
    d = (g["emg_imu"] - g["imu"]).dropna().to_numpy(float)
    _hl(R, "fewShotHlHundred", d, "few-shot k = 100 SVM emg_imu - imu "
        f"(rows per pid and set: {int(f.groupby(['pid', 'feature_set']).size().max())})")


def _hl(R: Any, key: str, d: np.ndarray, note: str) -> None:
    d = d[np.isfinite(d)]
    R.value(key, walsh_hl(d), note=note)
    lo, hi = hl_exact_ci(d)
    R.ci(key, lo, hi, kind="exact", note="ordered Walsh averages, exact signed-rank bound")
    R.n(key, int(d.size))


# ---------------------------------------------------------------------------------------------
# label kappa
# ---------------------------------------------------------------------------------------------
N_CLASSES = 7
CLS = {"REST": 0, "OPEN": 1, "CLOSE": 2, "PROTRUSION": 3, "RETRUSION": 4, "LEFT": 5, "RIGHT": 6}
THR = {"theta": 10.0, "x": 5.0, "y": 5.0, "speed": 8.0}   # fixed thresholds (labels/kappa.py)


def cohen_kappa(a: np.ndarray, b: np.ndarray) -> float:
    ok = (a >= 0) & (b >= 0)
    a, b = a[ok].astype(int), b[ok].astype(int)
    if a.size == 0:
        return math.nan
    m = np.bincount(a * N_CLASSES + b, minlength=N_CLASSES ** 2).reshape(N_CLASSES, N_CLASSES)
    m = m / m.sum()
    po = float(np.trace(m))
    pe = float(np.sum(m.sum(1) * m.sum(0)))
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def _interp_nan(x: np.ndarray) -> np.ndarray:
    x = np.array(x, float, copy=True)
    two = x if x.ndim == 2 else x[:, None]
    t = np.arange(two.shape[0])
    for j in range(two.shape[1]):
        ok = np.isfinite(two[:, j])
        if ok.sum() >= 2:
            two[~ok, j] = np.interp(t[~ok], t[ok], two[ok, j])
    return two if x.ndim == 2 else two[:, 0]


def _rate(x: np.ndarray, fs: float) -> np.ndarray:
    from scipy.signal import savgol_filter

    win = int(round(0.25 * fs)) | 1
    win = max(win, 5)
    if x.shape[0] <= win:
        return np.gradient(x, 1.0 / fs, axis=0)
    return savgol_filter(x, win, 2, deriv=1, delta=1.0 / fs, axis=0)


def second_rule(phase: str, t: np.ndarray, inc: np.ndarray, theta: np.ndarray) -> np.ndarray:
    fs = 1e6 / float(np.median(np.diff(t)))
    lab = np.zeros(len(t), int)                       # REST
    v = _rate(_interp_nan(inc), fs)
    if phase in ("open_close", "chewing"):
        w = _rate(_interp_nan(theta), fs)
        lab[w > THR["theta"]] = CLS["OPEN"]
        lab[w < -THR["theta"]] = CLS["CLOSE"]
    elif phase == "protrusion_retrusion":
        lab[v[:, 0] > THR["x"]] = CLS["PROTRUSION"]
        lab[v[:, 0] < -THR["x"]] = CLS["RETRUSION"]
    elif phase == "left_right":
        lab[v[:, 1] > THR["y"]] = CLS["LEFT"]
        lab[v[:, 1] < -THR["y"]] = CLS["RIGHT"]
    else:                                             # free motion and rest: dominant axis
        mov = np.sqrt((v ** 2).sum(1)) > THR["speed"]
        ax = np.abs(v).argmax(1)
        up = {0: CLS["PROTRUSION"], 1: CLS["LEFT"], 2: CLS["CLOSE"]}
        down = {0: CLS["RETRUSION"], 1: CLS["RIGHT"], 2: CLS["OPEN"]}
        for a in range(3):
            s = mov & (ax == a)
            lab[s & (v[:, a] > 0)] = up[a]
            lab[s & (v[:, a] < 0)] = down[a]
    # runs shorter than 0.10 s take the class of the run before them (left to right)
    n_min = max(1, int(round(0.10 * fs)))
    i = 0
    while i < lab.size:
        j = i + 1
        while j < lab.size and lab[j] == lab[i]:
            j += 1
        if i > 0 and j - i < n_min:
            lab[i:j] = lab[i - 1]
        i = j
    lab[~np.isfinite(inc).all(1)] = -1
    return lab


def near_edge(a: np.ndarray, b: np.ndarray, tol: int = 2) -> np.ndarray:
    e = np.zeros(a.size, bool)
    for s in (a, b):
        for i in np.flatnonzero(s[1:] != s[:-1]):     # change between frame i and i + 1
            e[max(i - tol, 0):min(i + tol + 2, a.size)] = True
    return e


def kappas(ctx: Any, R: Any) -> None:
    k = ctx.table("labels_check", "kappa")
    pp = k[(k.variant == "fixed") & (k.scope == "all_phases") & (k.level == "participant")]
    v = pp.kappa.dropna().to_numpy(float)
    for key, fn in (("labelKappaMedian", np.median), ("labelKappaMin", np.min),
                    ("labelKappaMax", np.max)):
        R.value(key, float(fn(v)), note="stored per-participant kappas (fixed, all phases)")
        R.n(key, int(v.size))
    # boundary-tolerant pooled kappa: own second rule on the stored labels and kinematics
    # The sampled kappa redraws the windows of the label check: 10 windows of 2 s per
    # participant and phase (rest included, so the draws stay in step), one generator with the
    # snapshot's declared seed seeds.label_kappa_windows (J33 B7: 20261029 until r19a, a stream
    # of the study seed from r20a), participants in sorted order, phases sorted (labels/kappa.py).
    rng = np.random.default_rng(int(ctx.config.seed_of("label_kappa_windows")))
    A, B, E, SA, SB, used = [], [], [], [], [], set()
    for pid in ctx.pids():
        try:
            lab, kin = ctx.arrays("labels", pid), ctx.arrays("kinematics", pid)
        except Exception:  # noqa: BLE001 -- no labels for this participant
            continue
        for ph in sorted(x[:-len("__label")] for x in lab if x.endswith("__label")):
            t = np.asarray(lab[f"{ph}__t_us"], np.int64)
            if f"{ph}__incisor" not in kin or not np.array_equal(kin[f"{ph}__t_us"], t):
                continue
            fs = 1e6 / float(np.median(np.diff(t)))
            n_w = int(round(KAPPA_WINDOW_S * fs))
            starts = (np.array([0]) if t.size <= n_w
                      else rng.integers(0, t.size - n_w, KAPPA_WINDOWS))
            idx = np.unique(np.concatenate([np.arange(s0, min(s0 + n_w, t.size))
                                            for s0 in starts]))
            if ph == "rest":
                continue
            a = np.asarray(lab[f"{ph}__label"], int)
            b = second_rule(ph, t, np.asarray(kin[f"{ph}__incisor"], float),
                            np.asarray(kin[f"{ph}__theta_raw_deg"], float))
            A.append(a)
            B.append(b)
            E.append(near_edge(a, b))
            SA.append(a[idx])
            used.add(pid)
            SB.append(b[idx])
    A, B, E = np.concatenate(A), np.concatenate(B), np.concatenate(E)
    SA, SB = np.concatenate(SA), np.concatenate(SB)
    keep = ~E
    R.value("labelKappaNoRest", cohen_kappa(SA, SB),
            note=f"own second rule on the redrawn windows; "
                 f"{int(((SA >= 0) & (SB >= 0)).sum())} frames outside the rest phase")
    R.n("labelKappaNoRest", len(used), note="participants with labelled frames outside rest")
    R._row("labelKappaNoRest", "all_frames", math.nan, cohen_kappa(A, B), "INFO",
           "own second rule over ALL frames outside the rest phase (stored all-frames row 0.767)")
    R.value("labelKappaBoundary", cohen_kappa(A[keep], B[keep]),
            note=f"own second rule; {int(((A[keep] >= 0) & (B[keep] >= 0)).sum())} frames "
                 "(rest phase and +-2 frames of a transition left out)")


# ---------------------------------------------------------------------------------------------
# EMG: CMC, SPM, MVC level
# ---------------------------------------------------------------------------------------------
def kadaba_cmc(Y: np.ndarray) -> float:
    Y = np.asarray(Y, float)
    Y = Y[np.isfinite(Y).all(1)]
    m, T = Y.shape
    if m < 2:
        return math.nan
    within = np.sum((Y - Y.mean(0)) ** 2) / (T * (m - 1))
    total = np.sum((Y - Y.mean()) ** 2) / (m * T - 1)
    r2 = 1 - within / total if total > 0 else math.nan
    return math.sqrt(r2) if r2 >= 0 else math.nan


def emg(ctx: Any, R: Any) -> None:
    import spm1d

    refs = ctx.table("emg", "refs")
    prof: dict[str, dict[str, np.ndarray]] = {}
    for pid in ctx.pids():
        a = ctx.arrays("emg", pid)
        prof[pid] = {x[len("profile__"):]: a[x] for x in a if x.startswith("profile__")}
    shape_ok = {pid: set(refs[(refs.pid == pid) & refs.usable_shape.astype(bool)].muscle)
                for pid in prof}
    # CMC of the open-close opening-angle waveforms
    th = {p: np.asarray(v["open_close__theta_deg"], float) for p, v in prof.items()
          if "open_close__theta_deg" in v}
    within = [kadaba_cmc(P) for P in th.values()]
    R.value("cmcWithin", float(np.nanmedian(within)),
            note=f"median over {len(within)} participants of the CMC over their cycles")
    R.value("cmcBetween", kadaba_cmc(np.array([np.nanmean(P, 0) for P in th.values()])),
            note="CMC of the participants' mean waveforms")

    def idx(pr: dict[str, np.ndarray], m: str) -> int | None:
        names = [str(x) for x in pr.get("names", [])]
        return names.index(m) if m in names else None

    def peak(y: np.ndarray) -> np.ndarray:
        mx = np.nanmax(y)
        return y / mx if mx > 0 else y * np.nan

    YA1, YB1, YA2, YB2 = [], [], [], []
    for pid, pr in prof.items():
        P = pr.get("chewing__pct")
        il, ir = idx(pr, "masseter_l"), idx(pr, "masseter_r")
        if P is not None and il is not None and ir is not None \
                and {"masseter_l", "masseter_r"} <= shape_ok[pid]:
            YA1.append(np.nanmean(P[:, :, il], 0))
            YB1.append(np.nanmean(P[:, :, ir], 0))
        P = pr.get("open_close__pct")
        op = [i for m in OPENERS if m in shape_ok[pid] and (i := idx(pr, m)) is not None]
        cl = [i for m in CLOSERS if m in shape_ok[pid] and (i := idx(pr, m)) is not None]
        if P is not None and op and cl:
            YA2.append(peak(np.nanmean(np.nanmean(P[:, :, op], 2), 0)))
            YB2.append(peak(np.nanmean(np.nanmean(P[:, :, cl], 2), 0)))
    res = []
    for YA, YB in ((YA1, YB1), (YA2, YB2)):
        YA, YB = np.array(YA), np.array(YB)
        ok = np.isfinite(YA).all(1) & np.isfinite(YB).all(1)
        YA, YB = YA[ok], YB[ok]
        # own paired t field next to spm1d's (sanity of the inputs)
        dd = YA - YB
        t_own = dd.mean(0) / (dd.std(0, ddof=1) / math.sqrt(len(dd)))
        ti = spm1d.stats.ttest_paired(YA, YB).inference(0.05, two_tailed=True)
        cl = [(float(c.endpoints[0]), float(c.endpoints[1]), float(c.P)) for c in ti.clusters]
        res.append({"n": len(YA), "t_rel": float(np.max(np.abs(t_own - ti.z) / np.abs(t_own))),
                    "pmin": min([c[2] for c in cl], default=1.0), "clusters": cl,
                    "YA": YA, "YB": YB})
    ph = holm_sm([r["pmin"] for r in res])
    sp = ctx.table("stats_emg", "spm").set_index("test")
    for (key, r, p) in (("spmMasseterLrPHolm", res[0], ph[0]),
                        ("spmOpenersClosersPHolm", res[1], ph[1])):
        R.value(key, p, note=f"spm1d paired t (RFT) on inputs rebuilt from emg profiles, n "
                             f"{r['n']}; own t field vs spm1d: max rel diff {r['t_rel']:.1e}; "
                             "own Holm over the 2 tests")
    arr = ctx.arrays("stats_emg", "_cohort")
    for key, r, a, b in (("spmMasseterLrPHolm", res[0], "spm1__left", "spm1__right"),
                         ("spmOpenersClosersPHolm", res[1], "spm2__openers", "spm2__closers")):
        # float32 profiles: the mean over the closer channels depends on the summation order
        # at float32 precision, hence rtol 1e-6
        same = all(np.shape(arr[x]) == np.shape(y) and np.allclose(arr[x], y, rtol=1e-6,
                                                                    atol=0, equal_nan=True)
                   for x, y in ((a, r["YA"]), (b, r["YB"])))
        rel = max(float(np.nanmax(np.abs(arr[x] - y) / np.abs(arr[x])))
                  for x, y in ((a, r["YA"]), (b, r["YB"])))
        _check(R, [key], "inputs_vs_store", same,
               f"rebuilt subject-mean curves vs the stored {a} / {b}: max rel diff {rel:.1e} "
               "(float32)")
    ext = float(sum(round(b) - round(a) for a, b, _ in res[1]["clusters"]))
    R.value("spmOpenersClosersExtent", ext,
            note="sum of (end - start) of the clusters, endpoints rounded as stored: "
                 + ", ".join(f"{a:.2f}-{b:.2f}" for a, b, _ in res[1]["clusters"]))
    # stored n of both tests equals the rebuilt input
    for key, test, r in (("spmMasseterLrPHolm", "masseter_L_vs_R_chewing", res[0]),
                         ("spmOpenersClosersPHolm", "openers_vs_closers_open_close", res[1])):
        _check(R, [key], "n_vs_store", int(sp.at[test, "n"]) == r["n"],
               f"rebuilt n {r['n']}, stored n {sp.at[test, 'n']}")
    # MVC level over the largest task activity, digastric: per participant mean of L and R
    q = ctx.table("qc", "emg")
    g = q[q.muscle.isin(["digastric_l", "digastric_r"])]
    per = g.groupby("pid").mvc_over_task.mean().dropna()
    R.value("emgMvcOverTaskDigastric", float(np.median(per.to_numpy(float))),
            note="qc:emg, per participant mean of left and right, median")
    R.n("emgMvcOverTaskDigastric", int(per.size))


# ---------------------------------------------------------------------------------------------
# J34.4c label-shift ceiling
# ---------------------------------------------------------------------------------------------
def label_shift(ctx: Any, R: Any) -> None:
    keys = ["decPermCeilingMean"]
    from biomech.results import audit as AU

    audit_checks(R, keys, ctx.config, "j34_label_shift.py", f"j34_label_shift_{SNAPSHOT}.json",
                 {f"j34_label_shift_{SNAPSHOT}.parquet": "sha256",
                  f"j34_shift_ceiling_{SNAPSHOT}.parquet": "ceiling_sha256"})
    c = AU.read_parquet(ctx.config, f"j34_shift_ceiling_{SNAPSHOT}.parquet")
    R.value("decPermCeilingMean", float(c.ceiling_ba.mean()),
            note="audit frame j34_shift_ceiling, mean over participants")
    R.n("decPermCeilingMean", int(len(c)))
    # independent: brute force over every shift of the restricted range on the pooled labels
    try:
        own = _ceiling_brute(ctx)
        m = c.set_index("pid").ceiling_ba
        ok = set(own) == set(m.index) and all(abs(own[p] - m[p]) <= 1e-9 * max(1, abs(m[p]))
                                              for p in m.index)
        _check(R, keys, "own_ceiling", ok,
               f"brute force over the shifts: mean {np.mean(list(own.values())):.12f}")
    except Exception as exc:  # noqa: BLE001
        _check(R, keys, "own_ceiling", False, f"{type(exc).__name__}: {exc}"[:200])


def _ceiling_brute(ctx: Any) -> dict[str, float]:
    """Per participant: expected balanced accuracy, over the shifts s in [n//4, 3n//4) of the
    circularly shifted labels y_s[t] = y[t - s], of the predictor that picks per window the
    class with the largest expected per-class recall contribution; classes = labels >= 0."""
    from types import SimpleNamespace

    from ml.biomech_stages import _pool   # the pooled windows ml_eval tests on (labels only)

    shim = SimpleNamespace(participants=[SimpleNamespace(pid=q) for q in ctx.pids()],
                           upstream=lambda s, t: ctx.table(s, t),
                           upstream_arrays=lambda s, q: ctx.arrays(s, q))
    ds = _pool(shim)
    out = {}
    for pid in np.unique(ds.pid):
        y = np.asarray(ds.y[ds.pid == pid], int)
        n = y.size
        K = int(ds.y.max()) + 1
        onehot = np.zeros((n, K))
        ok = y >= 0
        onehot[np.flatnonzero(ok), y[ok]] = 1.0
        acc = np.zeros((n, K))
        shifts = range(n // 4, 3 * n // 4)
        for s in shifts:
            acc += np.roll(onehot, s, axis=0)
        q = acc / len(shifts)
        nk = onehot.sum(0)
        present = nk > 0
        contrib = q[:, present] / nk[present]
        out[str(pid)] = float(contrib.max(1).sum() / present.sum())
    return out


# ---------------------------------------------------------------------------------------------
# robustness counts (sensitivity comparisons frozen with the snapshot)
# ---------------------------------------------------------------------------------------------
def robustness(ctx: Any, R: Any) -> None:
    read = Path(ctx.config.read_dir)
    sens = json.loads((read / "snapshot.json").read_text())["config"].get("sensitivity") or {}
    store = ctx.config.variant
    names = sorted(p.name for p in (read / "sensitivity").iterdir()
                   if (p / "comparison.parquet").is_file())
    runs = [n for n in names if (sens.get(n) or {}).get("base") == store]
    changed, detail = 0, []
    null_runs, null_pos, null_max = 0, 0, -math.inf
    for n in runs:
        c_all = pd.read_parquet(read / "sensitivity" / n / "comparison.parquet")
        # C2 against the shift null (final check 2026-11-16): per run and task/rule, the median
        # over participants of observed minus null lead (stats_timing:timing_null)
        q = c_all[(c_all.table == "timing_null") & (c_all.column == "lead_minus_null_ms")]
        if len(q):
            kq = [dict(x.split("=", 1) for x in str(k).split("|") if "=" in x) for k in q.key]
            null_runs += 1
            pos = False
            for task in ("open_close", "chewing"):
                for rule in ("first", "drive"):
                    v = np.array([float(x) for x, d in zip(q.variant, kq)
                                  if d.get("task") == task and d.get("direction") == "opening"
                                  and d.get("detector") == "tkeo" and d.get("rule") == rule],
                                 float)
                    if np.isfinite(v).any():
                        m = float(np.nanmedian(v))
                        null_max = max(null_max, m)
                        pos |= m > 0
            null_pos += int(pos)
        c = c_all[c_all.table == "timing_cohort"]
        kp = [dict(x.split("=", 1) for x in str(k).split("|") if "=" in x) for k in c.key]
        flips = []
        for task in ("open_close", "chewing"):
            for rule in ("first", "drive"):
                sel = [i for i, d in enumerate(kp) if d.get("task") == task
                       and d.get("direction") == "opening" and d.get("detector") == "tkeo"
                       and d.get("rule") == rule and d.get("metric") == "lead_ms"]
                rows = c.iloc[sel]

                def get(col: str, side: str) -> float:
                    r = rows[rows.column == col]
                    return float(r[side].iloc[0]) if len(r) else math.nan

                dec = []
                for side in ("primary", "variant"):
                    p = get("p_holm", side)
                    p = p if np.isfinite(p) else get("p", side)
                    dec.append(None if not np.isfinite(p) else p < 0.05)
                if dec[0] is not None and dec[1] is not None and dec[0] != dec[1]:
                    flips.append(f"{task}/{rule}")
        changed += bool(flips)
        detail.append(f"{n}:{'+'.join(flips) or '-'}")
    note = f"runs on {store} ({len(runs)}): " + "; ".join(detail)
    R.value("robRuns", len(runs), note=f"sensitivity comparisons with base {store}")
    R.value("robLeadChanged", changed, note=note[:900])
    R.value("robLeadNullRuns", null_runs, note="runs with timing_null values")
    R.value("robLeadNullExceeded", null_pos,
            note="runs with a cohort median of observed minus shift-null lead above zero")
    R.value("robLeadNullMaxDiff", null_max, note="largest of these medians (ms)")


def seed_spread(ctx: Any, R: Any) -> None:
    """Seed spread of the median label kappa (seed audit, change log D41): the audit file
    is read through the verified reader (manifest sha), its recorded sha256, snapshot and
    script commit are checked (no re-run: 20 seeds take about an hour); the min,
    max and number of seeds are taken from the seed rows on our own; independent cross-check:
    the audit's reference value equals the median of the stored per-participant kappas."""
    from biomech.results import audit as AU

    keys = list(SEED_KEYS)
    stem = f"seed_robustness_{SNAPSHOT}"
    meta = AU.read_json(ctx.config, f"{stem}.json")
    f = AU.verified(ctx.config, f"{stem}.parquet")
    ok = _sha256(f) == meta.get("sha256")
    _check(R, keys, "audit_sha", ok, f"sha256 {_sha256(f)[:16]} vs recorded {str(meta.get('sha256'))[:16]}")
    _check(R, keys, "audit_snapshot", meta.get("snapshot") == SNAPSHOT,
           f"recorded snapshot {meta.get('snapshot')} (pin {SNAPSHOT})")
    ok, how = script_unchanged("seed_robustness.py", str(meta.get("git_sha")))
    _check(R, keys, "audit_script_unchanged", ok, how)
    d = pd.read_parquet(f)
    d = d[(d.seed_key == "label_kappa_windows") & (d.paper == "jner") & (d.number == "labelKappaMedian")]
    s_ = d[(d.role == "seed") & (d.error.fillna("") == "")]
    v = s_.value.to_numpy(float)
    R.value("labelKappaMedianSeedMin", float(np.min(v)), note="min over the audit seeds")
    R.value("labelKappaMedianSeedMax", float(np.max(v)), note="max over the audit seeds")
    R.value("labelKappaSeedN", float(s_.seed.nunique()), note="seeds without an error")
    k = ctx.table("labels_check", "kappa")
    pp = k[(k.variant == "fixed") & (k.scope == "all_phases") & (k.level == "participant")]
    own = float(np.median(pp.kappa.dropna().to_numpy(float)))
    ref = d.ref_value.dropna().to_numpy(float)
    _check(R, keys, "audit_reference_vs_store", bool(ref.size) and np.allclose(ref, own, rtol=1e-12),
           f"audit reference {ref[:1]} vs stored median {own:.6f}")


# ---------------------------------------------------------------------------------------------
PARTS = [  # (part, its keys): an error in a part makes its keys FAIL, not the others
    (c2_leads, [*LEAD_KEYS, *NULL_KEYS]),
    (c2_gate_flow, ["dataCTwoActiveStart", "dataCTwoActiveStartShare"]),
    (c2_taskbase, TASKBASE_KEYS), (c2_baseline, ["cTwoTaskbaseDbMedian"]),
    (c2_null_desc, list(NULLDESC_KEYS)),
    (decoding, [*BA_KEYS, "faLosoEmgImu", "latLosoEmgImu", *PERM_KEYS, "fewShotHlHundred",
                "losoHlEmgImuVsImu", "losoHlEmgImuVsEmgNodigImu"]),
    (kappas, KAPPA_KEYS), (seed_spread, SEED_KEYS),
    (emg, ["cmcWithin", "cmcBetween", "spmMasseterLrPHolm", "spmOpenersClosersPHolm",
           "spmOpenersClosersExtent", "emgMvcOverTaskDigastric"]),
    (label_shift, ["decPermCeilingMean"]), (robustness, ["robRuns", "robLeadChanged", "robLeadNullRuns",
                                       "robLeadNullExceeded", "robLeadNullMaxDiff"])]
assert sorted(k for _, ks in PARTS for k in ks) == sorted(KEYS)


def run(ctx: Any, R: Any) -> None:
    for part, keys in PARTS:
        try:
            part(ctx, R)
        except Exception as exc:  # noqa: BLE001 -- one failing part must not hide the others
            import traceback

            traceback.print_exc()
            _check(R, keys, "error", False, f"{part.__name__}: {type(exc).__name__}: {exc}"[:300])
