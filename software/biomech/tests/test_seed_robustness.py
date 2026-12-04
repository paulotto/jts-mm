# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 B7 seed-robustness audit (scripts/audit_recompute/seed_robustness.py, VD39 / D41): the
overlay re-run never writes into the stored results, re-runs only the stages that read the
seed and (early cutoff) the downstream stages whose input content changed, the gate run with
the declared value reproduces the stored units, and the numbers resolve from the overlay."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

from biomech import pipeline
from biomech.pipeline import StageResult, stage

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "scripts" / "audit_recompute" / "seed_robustness.py"
KEY = "t_audit_seed"                  # a seed key of the test stages only

pytestmark = pytest.mark.skipif(not SCRIPT.is_file(),
                                reason="audit scripts not in this tree (public export)")


@pytest.fixture(scope="module")
def SR():
    sys.path.insert(0, str(SCRIPT.parent))
    spec = importlib.util.spec_from_file_location("seed_robustness", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def audit_stages():
    """t_src (reads the seed) -> t_mid (parity of it) -> t_coh (cohort sum); t_other apart."""
    pipeline.registry()
    saved = dict(pipeline._REGISTRY)
    calls: list[str] = []

    @stage("t_src", seeds=(KEY,))
    def src(ctx):
        calls.append(f"src:{ctx.pid}")
        return StageResult(tables={"x": pd.DataFrame({"v": [int(ctx.config.seed_of(KEY))]})})

    @stage("t_mid", depends=("t_src",))
    def mid(ctx):
        calls.append(f"mid:{ctx.pid}")
        return StageResult(tables={"y": pd.DataFrame({"w": ctx.upstream("t_src", "x")["v"] % 2})})

    @stage("t_coh", scope="cohort", depends=("t_mid",))
    def coh(ctx):
        calls.append("coh")
        return StageResult(tables={"sum": pd.DataFrame(
            {"total": [float(ctx.upstream("t_mid", "y")["w"].sum())]})})

    @stage("t_other")
    def other(ctx):
        calls.append(f"other:{ctx.pid}")
        return StageResult(tables={"z": pd.DataFrame({"u": [1]})})

    yield calls
    pipeline._REGISTRY.clear()
    pipeline._REGISTRY.update(saved)


def _files(root: Path) -> dict[str, tuple[int, int]]:
    return {str(p.relative_to(root)): (p.stat().st_mtime_ns, p.stat().st_size)
            for p in (root / "cache").rglob("*") if p.is_file()}


def test_overlay_rerun_cutoff_gate_and_numbers(SR, study, audit_stages, tmp_path):
    cfg = study()
    seeds = {**cfg.raw["seeds"], KEY: 0}
    base = SR.with_seed(cfg, seeds, KEY, 0)
    pipeline.run(base, ["t_coh", "t_other"])
    before = _files(Path(base.out_dir))
    assert SR.consumers(KEY) == ["t_src"]
    assert SR.downstream(["t_src"]) == ["t_src", "t_mid", "t_coh"]

    # gate: the declared value reproduces the stored units
    audit_stages.clear()
    _, ran, changed = SR.rerun(base, KEY, tmp_path / "gate", only_consumers=True)
    assert ran == ["t_src"] and changed == [] and audit_stages == ["src:s01", "src:s02"]

    # seed 2: t_src changes, its parity (t_mid) does not -> t_coh is not re-run
    audit_stages.clear()
    store, ran, changed = SR.rerun(SR.with_seed(cfg, seeds, KEY, 2), KEY, tmp_path / "s2")
    assert ran == ["t_src", "t_mid"] and changed == ["t_src"]
    assert "coh" not in audit_stages and not any(c.startswith("other") for c in audit_stages)
    assert store.read_table("t_src", "x")["v"].tolist() == [2, 2]
    assert store.read_table("t_other", "z")["u"].tolist() == [1, 1]        # from the base
    assert {"t_src", "t_mid", "t_other", "t_coh"} <= set(store.stages())

    # seed 3: the change propagates to the cohort stage; the numbers read the overlay
    v3 = SR.with_seed(cfg, seeds, KEY, 3)
    store, ran, changed = SR.rerun(v3, KEY, tmp_path / "s3")
    assert ran == ["t_src", "t_mid", "t_coh"] and changed == ran
    decl = {"tTotal": {"source": "t_coh:sum", "column": "total", "fmt": ".1f", "unit": ""}}
    new = SR.resolve_numbers(v3, store, decl)["tTotal"]
    old = SR.resolve_numbers(base, None, decl)["tTotal"]
    assert (old["value"], old["text"]) == (0.0, "0.0")
    assert (new["value"], new["text"], new["error"]) == (2.0, "2.0", "")
    cov = store.read_table("t_coh", "coverage")
    assert sorted(cov.loc[cov["used"], "pid"]) == ["s01", "s02"]

    assert _files(Path(base.out_dir)) == before          # the stored results are untouched
    with pytest.raises(RuntimeError, match="not marked for re-run"):
        store.write("t_other", "s01", "k", tables={"z": pd.DataFrame({"u": [2]})})


def test_seed_values_and_summary(SR):
    assert SR.seed_value(0, 42) == 42
    assert SR.seed_value(list(range(10)), 1) == list(range(10, 20))
    assert SR.seed_value(list(range(10)), 42)[0] == 420
    assert SR.DEFAULT_SEEDS[0] == 42 and len(SR.DEFAULT_SEEDS) == 20
    df = pd.DataFrame({"seed_key": "k", "role": ["seed"] * 3, "seed": ["42", "1", "2"],
                       "paper": "p", "number": "n", "ref_text": "1.0", "ref_value": 1.0,
                       "ref_ci_text": "", "value": [1.0, 1.04, 0.96], "error": "",
                       "text_changed": [False, False, True],
                       "ci_text_changed": [False, False, False]})
    s = SR._summary(df).iloc[0]
    assert (s["min"], s["max"], s["n_seeds"], s["n_text_changed"]) == (0.96, 1.04, 3, 1)
    assert bool(s["printed_changes"])


def test_paper_keys_are_declared_and_read_by_stages(SR):
    import yaml

    from biomech.config import DEFAULTS_PATH

    declared = yaml.safe_load(DEFAULTS_PATH.read_text(encoding="utf-8"))["seeds"]
    assert set(SR.PAPER_KEYS) <= set(declared)
    assert {SR.study_of(k) for k in SR.PAPER_KEYS} == {"validation", "dataset"}
    for k in SR.PAPER_KEYS:
        assert not any(s.startswith("ml_") for s in SR.downstream(SR.consumers(k)))


def test_only_numbers_of_rerun_stages_or_derived_tables_are_recomputed(SR):
    decls = {"a": {"source": "ref_sync:sync"}, "b": {"source": "ref_tip:landmarks"},
             "c": {"source": "derived:imu_lag"},
             "m": {"mean_of": ["a", "b"], "_ops": {"a": {"source": "ref_sync:sync"},
                                                   "b": {"source": "ref_tip:landmarks"}}}}
    assert set(SR.affected(decls, ["ref_tip"])) == {"b", "c", "m"}
    assert set(SR.affected(decls, [])) == {"c"}


def test_means_of_cited_numbers_belong_to_the_cited_study(SR, monkeypatch):
    """A mean of two cited numbers (JNER's `peakRatioOpenMean` of the systems-paper takes)
    carries no `_cite` itself: it is audited with the study of its operands, never with the
    paper's own study (where its sources do not exist, the 32 r19a errors of 2026-11-24)."""
    from biomech.viz import numbers as NU

    val = str(SR.STUDY_FILE["validation"].resolve())
    decl = {"own": {"source": "stats_kinematics:summary"},
            "p1": {"source": "ref_sampling:peak_ratio_open", "_cite": {"study": val}},
            "p2": {"source": "ref_sampling:peak_ratio_open", "_cite": {"study": val}},
            "mean": {"mean_of": ["p1", "p2"]}}
    monkeypatch.setattr(NU, "load", lambda _f: decl)
    monkeypatch.setitem(sys.modules, "paper_macros", None)      # no manuscript inventory
    ds = SR.paper_decls("dataset", ["jner"])["jner"]
    vs = SR.paper_decls("validation", ["jner"])["jner"]
    assert "mean" not in ds and "own" in ds
    assert {"p1", "p2", "mean"} <= set(vs) and "own" not in vs
    assert set(vs["mean"]["_ops"]) == {"p1", "p2"}


def test_numbers_derived_from_the_audit_itself_are_not_audited(SR, monkeypatch):
    """The seed-spread macros read this audit's own result file: inside the audit they cannot
    be re-derived (the 252 r20a errors of 2026-11-26), so they are not selected."""
    from biomech.viz import numbers as NU

    decl = {"own": {"source": "stats_kinematics:summary"},
            "spread": {"source": "derived:seed_spread", "column": "seed_min"},
            "other": {"source": "derived:imu_lag"}}
    monkeypatch.setattr(NU, "load", lambda _f: decl)
    monkeypatch.setitem(sys.modules, "paper_macros", None)
    ds = SR.paper_decls("dataset", ["jner"])["jner"]
    assert set(ds) == {"own", "other"}
