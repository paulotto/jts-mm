# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Seed robustness of the paper numbers (J33 B7; VD39 of the validation change log,
D41 of the dataset change log; definitions fixed there before this ran).

Every random seed of the analysis is declared in the configuration's ``seeds:`` block
(``biomech.yaml``) and read by the stages that declare it (``@stage(seeds=...)``). For each
declared seed key that feeds a paper number, this script repeats the computation with 20
seeds (the study seed 42 first, then 1..19; ``--seeds`` for another list) on the stored inputs
of a pinned snapshot and reports, per number the JNER, ICORR and Sensors manuscripts use, the
value at the declared seed, the range over the seeds and whether the printed value (or the
printed interval) changes. Descriptive, reported whatever the outcome.

How one (key, seed) run works, without touching the snapshot:

* the snapshot's configuration with ``seeds.<key>`` replaced (a list key such as
  ``assoc_fault_runs`` with n entries: seed s gives the run seeds s*n .. s*n + n - 1);
* an overlay store: reads fall through to the snapshot, the re-run units go to a scratch
  directory (``--work``, default a temporary directory outside the synced tree);
* only the stages that read the key run, on the stored upstream units; a downstream stage
  re-runs only when one of its upstream stages produced different content (stage-level early
  cutoff), so a seed that does not change a result costs one stage. The ML stages are never
  re-run (no declared seed reaches them; the ML equality gate covers them);
* the numbers are resolved with the papers' own declarations (``viz.numbers``) from the overlay;
  the numbers a paper cites from the other study are resolved on that study's runs.

Per key one extra ``gate`` run repeats the consumer stage with the declared value: it must
reproduce the stored units exactly (else the key's rows carry ``gate_ok = False``).

    software/jtsmm/.venv/bin/python scripts/audit_recompute/seed_robustness.py \\
        [--study validation dataset] [--keys sync_init_xy ...] [--seeds 42 1 2 ...] [-j 16]

Output per study: ``<store>/audit/seed_robustness_<snapshot>.parquet`` (one row per seed key x
seed x paper x number) and ``.json`` (settings, gates, per-number summary, sha256). Run it on
a strong machine after the re-run (r19 / r19a / v17); runtime about 50 CPU hours for the default
20 seeds and all ten keys (see ``--dry-run`` for the plan).
"""

from __future__ import annotations

import argparse
import copy
import dataclasses
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _pins  # noqa: E402 -- the pinned snapshots (script directory on sys.path)

STUDY_FILE = {"dataset": _pins.EXP / "dataset_study" / "study.yaml",
              "validation": _pins.EXP / "jtsmm_validation" / "study.yaml"}
# paper -> (paper set file, study of its own numbers)
PAPER_SETS = {"jner": (_pins.EXP / "dataset_study" / "paper_dataset.yaml", "dataset"),
              "icorr": (_pins.EXP / "dataset_study" / "paper_camerafree.yaml", "dataset"),
              "sensors": (_pins.EXP / "jtsmm_validation" / "paper_systems.yaml", "validation")}
DATASET_VARIANT = "reporting_population"          # the dataset papers' store (D35)
# The declared seeds that feed a used paper number (j33_b7_seed_inventory.md §3, F1-F10).
PAPER_KEYS = ("sync_init_xy", "tip_hold_bootstrap", "sigma_ref_mc", "kinematics_align_init_xy",
              "fusion_align_init_xy", "fusion_calibrate", "camerafree_align_init_xy",
              "assoc_fault_runs", "imu_calibration_fit", "label_kappa_windows")
DEFAULT_SEEDS = (42, *range(1, 20))               # the study seed first, then 1..19
NEVER_RERUN = ("ml_",)                            # stage-name prefixes kept as stored
SKIP_SOURCES = ("const", "prov", "config", "hw", "bench", "sensitivity")   # not seed-dependent
# derived tables that read this audit's own result file (labelKappa*Seed*, 2026-11-26): not
# re-derivable inside the audit (r20a stage 3: 252 errors "seed_robustness_r20a.parquet missing")
SELF_SOURCES = ("derived:seed_spread",)


def _skipped(d: dict[str, Any]) -> bool:
    src = str(d.get("source", ""))
    return src.split(":", 1)[0] in SKIP_SOURCES or src in SELF_SOURCES


# -- configuration ---------------------------------------------------------------------------
def base_config(study: str, snapshot: str):
    """The pinned snapshot's configuration (the dataset papers read the reporting-population
    store). A snapshot that is not current with the code raises unless
    ``BIOMECH_ALLOW_STALE_SNAPSHOT=1`` (``--allow-stale``)."""
    from biomech import sensitivity as S
    from biomech.config import load_config

    cfg = load_config(str(STUDY_FILE[study]))
    if study == "dataset":
        return S.store_config(cfg, DATASET_VARIANT, snapshot)
    return cfg.with_snapshot(snapshot)


def declared_seeds(cfg, inject_live: bool) -> dict[str, Any]:
    """The ``seeds:`` block the snapshot was computed with; a snapshot from before the block
    (r18 / v16) has none: ``inject_live`` takes the live declaration (smoke tests only)."""
    from biomech.config import load_config

    seeds = cfg.raw.get("seeds")
    if isinstance(seeds, dict):
        return copy.deepcopy(seeds)
    if not inject_live:
        raise SystemExit("the snapshot has no seeds: block (computed before J33 B7); use the "
                         "r19 / v17 snapshots, or --inject-live-seeds for a smoke test")
    return copy.deepcopy(load_config(None if cfg.source is None else str(cfg.source)).raw["seeds"])


def seed_value(declared: Any, s: int) -> Any:
    """The value of one audit seed ``s``: the seed itself, or for a list key with n entries the
    n run seeds s*n .. s*n + n - 1 (disjoint from the declared 0..n-1 for s >= 1)."""
    if isinstance(declared, list):
        n = len(declared)
        return [int(s) * n + i for i in range(n)]
    return int(s)


def with_seed(cfg, seeds: dict[str, Any], key: str, value: Any):
    raw = copy.deepcopy(cfg.raw)
    raw["seeds"] = {**seeds, key: value}
    return dataclasses.replace(cfg, raw=raw)


# -- stage graph -----------------------------------------------------------------------------
def consumers(key: str) -> list[str]:
    from biomech.pipeline import registry

    out = [n for n, st in registry().items() if key in st.seeds]
    if not out:
        raise SystemExit(f"no stage reads seeds.{key}")
    return out


def study_of(key: str) -> str:
    from biomech.pipeline import registry

    groups = {registry()[n].group for n in consumers(key)}
    if len(groups) != 1:
        raise SystemExit(f"seeds.{key} is read by stages of several groups: {groups}")
    return groups.pop()


def downstream(cons: list[str]) -> list[str]:
    """The consumers and every stage that depends on them, in run order, without the ML
    stages (:data:`NEVER_RERUN`)."""
    from biomech.pipeline import registry, resolve_order

    reg = registry()
    group = reg[cons[0]].group
    out = set(cons)
    grown = True
    while grown:
        grown = False
        for n, st in reg.items():
            if n not in out and st.group == group and set(st.depends) & out:
                out.add(n)
                grown = True
    keep = {n for n in out if not n.startswith(NEVER_RERUN)}
    return [n for n in resolve_order(None, (group,)) if n in keep]


# -- overlay store ---------------------------------------------------------------------------
def overlay_store(scratch: Path, base_root: Path):
    """A :class:`~biomech.results.ResultStore` that writes to ``scratch`` and reads a stage
    from ``scratch`` once it was re-run there (``rerun``), else from ``base_root``."""
    from biomech.results import ResultStore

    class OverlayStore(ResultStore):
        def __init__(self) -> None:
            super().__init__(scratch)
            self.base = ResultStore(base_root)
            self.rerun: set[str] = set()

        def _unit_dir(self, stage: str, unit: str) -> Path:
            if stage in self.rerun:
                return self.root / "cache" / stage / unit
            return self.base._unit_dir(stage, unit)

        def units(self, stage: str) -> list[str]:
            return super().units(stage) if stage in self.rerun else self.base.units(stage)

        def stages(self) -> list[str]:
            return sorted(set(self.base.stages()) | self.rerun)

        def write(self, stage: str, unit: str, key: str, **kw: Any) -> None:
            if stage not in self.rerun:
                raise RuntimeError(f"overlay: {stage} is not marked for re-run (would write "
                                   "into the snapshot)")
            super().write(stage, unit, key, **kw)

    return OverlayStore()


def _frames_equal(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    try:
        pd.testing.assert_frame_equal(a, b, check_exact=True)
        return True
    except AssertionError:
        return False


def _arrays_equal(a: dict[str, np.ndarray], b: dict[str, np.ndarray]) -> bool:
    if set(a) != set(b):
        return False
    for k in a:
        x, y = np.asarray(a[k]), np.asarray(b[k])
        if x.shape != y.shape or x.dtype != y.dtype:
            return False
        if not np.array_equal(x, y, equal_nan=x.dtype.kind in "fc"):
            return False
    return True


def unit_equal(store, stage: str, unit: str) -> bool:
    """Is the re-run unit identical in content to the stored one (status, every table and
    array)?"""
    m, b = store.meta(stage, unit), store.base.meta(stage, unit)
    if m is None or b is None or m.status != b.status or set(m.tables) != set(b.tables):
        return False
    for t in m.tables:
        new = pd.read_parquet(store.root / "cache" / stage / unit / f"{t}.parquet")
        old = pd.read_parquet(store.base._unit_dir(stage, unit) / f"{t}.parquet")
        if not _frames_equal(new, old):
            return False
    return _arrays_equal(store.read_arrays(stage, unit), store.base.read_arrays(stage, unit))


def _run_participant_unit(stage: str, cfg, cohort, pid: str, store, cache) -> None:
    from biomech.pipeline import ParticipantContext, get_stage

    ctx = ParticipantContext(config=cfg, cohort=cohort, params=cfg.params(stage), store=store,
                             participant=cohort.get(pid), cache=cache)
    t0 = time.perf_counter()
    try:
        res = get_stage(stage).func(ctx)
        store.write(stage, pid, "seed-audit", tables=res.tables, arrays=res.arrays,
                    elapsed_s=time.perf_counter() - t0, extra=res.extra)
    except Exception:
        store.write(stage, pid, "seed-audit", status="failed", error=traceback.format_exc(),
                    elapsed_s=time.perf_counter() - t0)


def _run_cohort_unit(stage: str, cfg, cohort, store) -> None:
    """The cohort unit with the participants and exclusions of the stored unit (its
    ``coverage`` table), written as :func:`biomech.pipeline._cohort_body` does."""
    from biomech import pipeline as P
    from biomech.results import COHORT_UNIT

    st = P.get_stage(stage)
    m = store.base.meta(stage, COHORT_UNIT)
    cov = (store.base.read_table(stage, "coverage", [COHORT_UNIT])
           if m is not None and "coverage" in m.tables else pd.DataFrame())
    if not cov.empty:
        avail = [str(p) for p in cov.loc[cov["used"].astype(bool), "pid"]]
        excluded = {str(r.pid): str(r.reason) for r in cov[~cov["used"].astype(bool)].itertuples()}
    else:
        excluded = dict((m.extra or {}).get("excluded") or {}) if m else {}
        avail = [p.pid for p in cohort.included() if p.pid not in excluded]
    ctx = P.CohortContext(config=cfg, cohort=cohort, params=cfg.params(stage), store=store,
                          participants=[cohort.get(p) for p in avail], excluded=excluded)
    t0 = time.perf_counter()
    try:
        res = st.func(ctx)
        cv = pd.DataFrame([{"pid": p, "used": True, "reason": P._partial_note(store, st, p)}
                           for p in avail]
                          + [{"pid": p, "used": False, "reason": r} for p, r in excluded.items()])
        store.write(stage, COHORT_UNIT, "seed-audit", tables={**res.tables, "coverage": cv},
                    arrays=res.arrays, elapsed_s=time.perf_counter() - t0,
                    extra={**(res.extra or {}), "excluded": excluded})
    except Exception:
        store.write(stage, COHORT_UNIT, "seed-audit", status="failed",
                    error=traceback.format_exc(), elapsed_s=time.perf_counter() - t0)


def rerun(cfg, key: str, scratch: Path, *, only_consumers: bool = False
          ) -> tuple[Any, list[str], list[str]]:
    """Re-run the stages that read ``seeds.<key>`` under ``cfg`` on the stored inputs of
    ``cfg.read_dir`` (early cutoff downstream). Returns (overlay store, stages re-run,
    stages whose content changed)."""
    from biomech.cohort import load_cohort
    from biomech.pipeline import UnitCache, get_stage

    cons = consumers(key)
    order = cons if only_consumers else downstream(cons)
    store = overlay_store(scratch, Path(cfg.read_dir))
    cohort = load_cohort(cfg.cohort_path, cfg.data_dir)
    caches: dict[str, Any] = {}
    ran, changed = [], []
    try:
        for name in order:
            st = get_stage(name)
            if name not in cons and not set(st.depends) & set(changed):
                continue
            units = store.base.units(name)
            store.rerun.add(name)
            ran.append(name)
            if st.scope == "cohort":
                _run_cohort_unit(name, cfg, cohort, store)
            else:
                for pid in units:
                    if pid not in caches:
                        caches[pid] = UnitCache(cohort, cohort.get(pid))
                    _run_participant_unit(name, cfg, cohort, pid, store, caches[pid])
            if set(store.units(name)) != set(units) or not all(
                    unit_equal(store, name, u) for u in units):
                changed.append(name)
    finally:
        for c in caches.values():
            c.close()
    return store, ran, changed


# -- numbers ---------------------------------------------------------------------------------
def _study_path(d: dict[str, Any], own_study: str) -> Path:
    """Study file whose store a number declaration reads (its `_cite`, else the paper's own)."""
    cite = d.get("_cite")
    return Path(cite["study"]).resolve() if cite else STUDY_FILE[own_study].resolve()


def paper_decls(study: str, papers: list[str]) -> dict[str, dict[str, dict[str, Any]]]:
    """paper -> {number key: declaration} of the numbers that read ``study``'s store: the
    paper's own numbers (when its study is ``study``) and those it cites from ``study``;
    restricted to the numbers the manuscript uses (``paper_macros.inventory``) when the
    manuscript folder is present, and to store sources (not ``const:`` / ``prov:`` / ..., not
    the tables of this audit's own result, :data:`SELF_SOURCES`)."""
    import yaml

    from biomech.viz import numbers as NU

    out: dict[str, dict[str, dict[str, Any]]] = {}
    target = STUDY_FILE[study].resolve()
    for paper in papers:
        pset, own_study = PAPER_SETS[paper]
        nf = pset.parent / str(yaml.safe_load(pset.read_text(encoding="utf-8"))["numbers"])
        decl = NU.load(nf)
        try:
            import paper_macros

            used = set(paper_macros.inventory(paper)["keys"])
        except Exception as exc:                     # noqa: BLE001 -- manuscript not here
            print(f"   {paper}: manuscript inventory unavailable ({exc}); all declared numbers",
                  file=sys.stderr)
            used = None
        sel: dict[str, dict[str, Any]] = {}
        for k, d in decl.items():
            if used is not None and k not in used:
                continue
            if d.get("mean_of"):
                # a mean belongs to the study of its operands (a mean of cited numbers carries
                # no `_cite` itself); operands from two studies cannot be resolved by either run
                where = {_study_path(decl[o], own_study) for o in d["mean_of"] if o in decl}
                if where != {target}:
                    if len(where) > 1:
                        raise SystemExit(f"{paper}: {k} averages numbers of two studies")
                    continue
            else:
                cite = d.get("_cite")
                mine = (Path(cite["study"]).resolve() == target) if cite else own_study == study
                if not mine:
                    continue
            if d.get("mean_of"):
                ops = {o: {kk: vv for kk, vv in decl[o].items() if kk != "_cite"}
                       for o in d["mean_of"] if o in decl}
                if any(_skipped(o) for o in ops.values()):
                    continue
                sel[k] = {**{kk: vv for kk, vv in d.items() if kk != "_cite"}, "_ops": ops}
                continue
            if _skipped(d):
                continue
            sel[k] = {kk: vv for kk, vv in d.items() if kk != "_cite"}
        out[paper] = sel
    return out


def resolve_numbers(cfg, store, decls: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """key -> {value, text, ci_lo, ci_hi, ci_text, n, error} read from ``store`` (None: the
    configuration's own store)."""
    from biomech.io.context import DataContext
    from biomech.viz import numbers as NU

    dc = DataContext(cfg)
    if store is not None:
        dc.store = store
    out: dict[str, dict[str, Any]] = {}
    memo: dict[str, Any] = {}
    plain = NU._derived

    def derived_once(ctx: Any, name: str) -> Any:
        """A derived table is computed once per store, not once per number."""
        if name not in memo:
            try:
                memo[name] = plain(ctx, name)
            except Exception as exc:                 # noqa: BLE001 -- re-raised per number
                memo[name] = exc
        if isinstance(memo[name], Exception):
            raise memo[name]
        return memo[name]

    NU._derived = derived_once
    try:
        for k, d in decls.items():
            sub = dict(d.get("_ops") or {})
            sub[k] = {kk: vv for kk, vv in d.items() if kk != "_ops"}
            try:
                n = {x.key: x for x in NU.resolve(dc, sub, provenance={})}[k]
                val = n.value if isinstance(n.value, str) else float(n.value)
                out[k] = {"value": None if isinstance(val, str) else val,
                          "value_text": val if isinstance(val, str) else None,
                          "text": str(n.text),
                          "ci_lo": n.ci[0] if n.ci else np.nan,
                          "ci_hi": n.ci[1] if n.ci else np.nan,
                          "ci_text": "" if not n.ci_text else f"[{n.ci_text[0]}, {n.ci_text[1]}]",
                          "n": n.n, "error": ""}
            except Exception as exc:                 # noqa: BLE001 -- reported per number
                out[k] = {"value": np.nan, "value_text": None, "text": "", "ci_lo": np.nan,
                          "ci_hi": np.nan, "ci_text": "", "n": None,
                          "error": f"{type(exc).__name__}: {exc}"[:300]}
    finally:
        NU._derived = plain
        dc.close()
    return out


def _source_stage(d: dict[str, Any]) -> str:
    return str(d.get("source", "")).split(":", 1)[0]


def affected(decls: dict[str, dict[str, Any]], ran: list[str]) -> dict[str, dict[str, Any]]:
    """The numbers that can differ after re-running ``ran``: a ``derived:`` table (it may read
    any stage) or a table of a re-run stage, directly or as an operand of a mean. The others
    read only stored units and keep their stored value."""
    def hit(d: dict[str, Any]) -> bool:
        return _source_stage(d) in ("derived", *ran)

    return {k: d for k, d in decls.items()
            if (any(hit(o) for o in d["_ops"].values()) if d.get("_ops") else hit(d))}


# -- one task --------------------------------------------------------------------------------
def task(args: dict[str, Any]) -> dict[str, Any]:
    """One (key, seed) run in a worker process: re-run, resolve, clean up."""
    from threadpoolctl import threadpool_limits

    t0 = time.perf_counter()
    cfg = base_config(args["study"], args["snapshot"])
    seeds = declared_seeds(cfg, args["inject_live_seeds"])
    vcfg = with_seed(cfg, seeds, args["key"], args["value"])
    scratch = Path(tempfile.mkdtemp(prefix=f"{args['key']}_{args['label']}_",
                                    dir=args["work"]))
    rows: dict[str, dict[str, dict[str, Any]]] = {}
    try:
        with threadpool_limits(limits=1):
            store, ran, changed = rerun(vcfg, args["key"], scratch,
                                        only_consumers=args["role"] == "gate")
            if changed and args["role"] != "gate":
                for paper, decls in args["decls"].items():
                    rows[paper] = resolve_numbers(vcfg, store, affected(decls, ran))
    finally:
        if not args["keep"]:
            shutil.rmtree(scratch, ignore_errors=True)
    return {"key": args["key"], "label": args["label"], "role": args["role"],
            "value": args["value"], "ran": ran, "changed": changed, "numbers": rows,
            "scratch": str(scratch) if args["keep"] else "",
            "seconds": time.perf_counter() - t0}


def _summary(df: pd.DataFrame) -> pd.DataFrame:
    s = df[df["role"] == "seed"]
    g = s.groupby(["seed_key", "paper", "number"], sort=False)
    out = g.agg(ref_text=("ref_text", "first"), ref_value=("ref_value", "first"),
                ref_ci_text=("ref_ci_text", "first"), min=("value", "min"),
                max=("value", "max"), n_seeds=("seed", "nunique"),
                n_errors=("error", lambda e: int((e != "").sum())),
                n_text_changed=("text_changed", "sum"),
                n_ci_text_changed=("ci_text_changed", "sum")).reset_index()
    out["printed_changes"] = (out["n_text_changed"] + out["n_ci_text_changed"]) > 0
    return out


def plan(keys: list[str], studies: list[str]) -> list[tuple[str, str]]:
    return [(k, study_of(k)) for k in keys if study_of(k) in studies]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--study", nargs="*", default=["validation", "dataset"],
                    choices=["validation", "dataset"])
    ap.add_argument("--keys", nargs="*", default=list(PAPER_KEYS),
                    help="declared seed keys (default: the ten that feed paper numbers)")
    ap.add_argument("--seeds", nargs="*", type=int, default=list(DEFAULT_SEEDS))
    ap.add_argument("--snapshot-systems", default=_pins.systems())
    ap.add_argument("--snapshot-dataset", default=_pins.dataset_paper())
    ap.add_argument("--papers", nargs="*", default=list(PAPER_SETS), choices=list(PAPER_SETS))
    ap.add_argument("-j", "--jobs", type=int, default=4, help="parallel (key, seed) runs")
    ap.add_argument("--work", default=None,
                    help="scratch directory (default: a temporary one; never under the synced "
                         "tree)")
    ap.add_argument("--no-gate", action="store_true", help="skip the per-key gate run")
    ap.add_argument("--keep", action="store_true", help="keep the scratch stores")
    ap.add_argument("--allow-stale", action="store_true",
                    help="read a snapshot that is not current with the code (smoke tests)")
    ap.add_argument("--inject-live-seeds", action="store_true",
                    help="snapshots before the seeds: block take the live declaration "
                         "(smoke tests)")
    ap.add_argument("--tag", default="", help="suffix of the output name (partial runs)")
    ap.add_argument("--out", type=Path, default=None,
                    help="output folder (default: <store>/audit, read by the export and recompute)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan and stop")
    a = ap.parse_args(argv)
    if a.allow_stale:
        os.environ["BIOMECH_ALLOW_STALE_SNAPSHOT"] = "1"
    import warnings

    warnings.filterwarnings("ignore")
    work = Path(a.work or tempfile.mkdtemp(prefix="seed_robustness_"))
    work.mkdir(parents=True, exist_ok=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True,
                         cwd=_pins.ROOT).stdout.strip()
    snaps = {"validation": a.snapshot_systems, "dataset": a.snapshot_dataset}
    todo = plan(a.keys, a.study)
    for key, study in todo:
        print(f"{key:28s} {study:10s} consumers {consumers(key)} -> {downstream(consumers(key))}")
    if a.dry_run:
        return 0
    from biomech.pipeline import code_hash

    failed = False
    for study in sorted({s for _, s in todo}):
        t0 = time.perf_counter()
        cfg = base_config(study, snaps[study])
        seeds = declared_seeds(cfg, a.inject_live_seeds)
        decls = paper_decls(study, a.papers)
        ref = {p: resolve_numbers(cfg, None, d) for p, d in decls.items()}
        tasks = []
        for key, st in todo:
            if st != study:
                continue
            if key not in seeds:
                raise SystemExit(f"seeds.{key} is not declared in {snaps[study]}")
            base = dict(study=study, snapshot=snaps[study], key=key, decls=decls,
                        work=str(work), keep=a.keep, inject_live_seeds=a.inject_live_seeds)
            if not a.no_gate:
                tasks.append({**base, "label": "gate", "role": "gate", "value": seeds[key]})
            for s in a.seeds:
                tasks.append({**base, "label": str(s), "role": "seed",
                              "value": seed_value(seeds[key], s)})
        print(f"{study}: {len(tasks)} runs on {snaps[study]}, -j {a.jobs}, scratch {work}")
        if a.jobs > 1:
            with ProcessPoolExecutor(max_workers=a.jobs, max_tasks_per_child=1) as ex:
                results = list(ex.map(task, tasks))
        else:
            results = [task(t) for t in tasks]
        gates = {r["key"]: not r["changed"] for r in results if r["role"] == "gate"}
        rows = []
        for r in results:
            for paper, decl in decls.items():
                got = r["numbers"].get(paper) or {}
                for k in decl:
                    rf = ref[paper][k]
                    v = got.get(k, rf)          # not affected by the re-run stages: as stored
                    rows.append({
                        "seed_key": r["key"], "role": r["role"], "seed": r["label"],
                        "seed_value": json.dumps(r["value"]), "paper": paper, "number": k,
                        "macro": "num" + k[:1].upper() + k[1:],
                        "recomputed": k in got, "value": v["value"],
                        "value_text": v["value_text"], "text": v["text"], "ci_lo": v["ci_lo"],
                        "ci_hi": v["ci_hi"], "ci_text": v["ci_text"], "n": v["n"],
                        "error": v["error"], "ref_value": rf["value"], "ref_text": rf["text"],
                        "ref_ci_text": rf["ci_text"], "ref_error": rf["error"],
                        "text_changed": (v["text"] != rf["text"]) and not v["error"],
                        "ci_text_changed": (v["ci_text"] != rf["ci_text"]) and not v["error"],
                        "stages_rerun": ",".join(r["ran"]),
                        "stages_changed": ",".join(r["changed"]),
                        "gate_ok": gates.get(r["key"]), "seconds": r["seconds"]})
        df = pd.DataFrame(rows)
        df["n"] = df["n"].astype("Int64")
        df["value"] = pd.to_numeric(df["value"], errors="coerce")
        df["ref_value"] = pd.to_numeric(df["ref_value"], errors="coerce")
        out_dir = a.out or Path(cfg.out_dir) / "audit"
        out_dir.mkdir(parents=True, exist_ok=True)
        f = out_dir / f"seed_robustness_{snaps[study]}{'_' + a.tag if a.tag else ''}.parquet"
        df.assign(snapshot=snaps[study], git_sha=sha).to_parquet(f, index=False)
        summ = _summary(df) if len(df) else pd.DataFrame()
        meta = {"study": study, "snapshot": snaps[study], "git_sha": sha,
                "code_hash": code_hash(), "keys": [k for k, s in todo if s == study],
                "seeds": a.seeds, "declared": {k: seeds[k] for k, s in todo if s == study},
                "papers": a.papers, "gates": gates, "allow_stale": a.allow_stale,
                "inject_live_seeds": a.inject_live_seeds,
                "runs": [{k: r[k] for k in ("key", "label", "role", "ran", "changed",
                                            "seconds")} for r in results],
                "summary": summ.to_dict(orient="records"),
                "wall_s": time.perf_counter() - t0,
                "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
        f.with_suffix(".json").write_text(json.dumps(meta, indent=1, default=str))
        bad = [k for k, ok in gates.items() if not ok]
        n_err = int((df["error"].fillna("") != "").sum()) if len(df) else 0
        failed = failed or bool(bad) or n_err > 0
        print(f"wrote {f}  ({len(df)} rows; gates failed: {bad or 'none'}; errors: {n_err})")
        if len(summ):
            ch = summ[summ["printed_changes"]]
            print(f"numbers whose printed value changes with the seed: {len(ch)} of {len(summ)}")
            with pd.option_context("display.width", 200, "display.max_rows", 200):
                print(ch[["seed_key", "paper", "number", "ref_text", "min", "max",
                          "n_text_changed"]].to_string(index=False))
    if not a.work and not a.keep:
        shutil.rmtree(work, ignore_errors=True)
    return 1 if failed else 0           # a failed gate or any number error fails the audit


if __name__ == "__main__":
    raise SystemExit(main())
