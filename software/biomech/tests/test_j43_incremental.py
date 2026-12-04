# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J43 incremental re-runs: per-stage code fingerprints (J43.1), output digests
(J43.2) and early cutoff (J43.3: a unit whose upstream re-ran with identical output stays
current), in both schedulers."""

from __future__ import annotations

import types
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from biomech import pipeline
from biomech.config import load_config
from biomech.pipeline import StageResult, stage
from biomech.results.store import ResultStore, content_digest


# -- J43.2 digests ------------------------------------------------------------------------------
def test_digest_is_stable_order_free_and_content_sensitive(tmp_path):
    t = {"a": pd.DataFrame({"x": [1.0, 2.0], "s": ["u", "v"]}), "b": pd.DataFrame({"y": [3]})}
    arr = {"m": np.arange(6.0).reshape(2, 3), "n": np.array([1, 2], np.int32)}
    d = content_digest(t, arr)
    assert d == content_digest(dict(reversed(list(t.items()))), dict(reversed(list(arr.items()))))
    t2 = {**t, "a": t["a"].assign(x=[1.0, 2.5])}
    assert content_digest(t2, arr) != d
    assert content_digest(t, {**arr, "m": arr["m"].T.copy()}) != d       # shape matters
    assert content_digest(t, {"o": np.array([{"k": 1}], dtype=object)}) is None
    assert content_digest({"l": pd.DataFrame({"c": [[1, 2], [3]]})}, None)   # lists: as text
    st = ResultStore(tmp_path)
    st.write("s", "u1", "k", tables=t, arrays=arr)
    assert st.meta("s", "u1").digest == d
    st.write("s", "u2", "k", status="failed", error="x")
    assert st.meta("s", "u2").digest is None


# -- J43.1 fingerprints ---------------------------------------------------------------------------
MOD = '''
import json
from biomech.stats import core as C
HELP = 3
TABLE = {"k": HELP}


def helper(x):
    return C.describe(x) if TABLE else HELP


def unrelated():
    import math
    return math.pi


def stage_fn(ctx):
    from biomech.io import session as S
    return helper(1)


def dynamic(ctx):
    import importlib
    return importlib.import_module("json")
'''


def test_stage_sources_follow_references_only(tmp_path):
    f = tmp_path / "mod43.py"
    f.write_text(MOD)
    index = {"pkg43.mod43": f}

    def fake(name):
        fn = types.SimpleNamespace(__module__="pkg43.mod43", __name__=name)
        return types.SimpleNamespace(func=fn, group="dataset", name=name)
    segs, mods, attrs = pipeline._stage_sources(fake("stage_fn"), index)
    names = {s.split("\n", 1)[0] for s in segs}
    assert names == {"stage_fn", "helper", "TABLE", "HELP"}         # not unrelated, not json
    assert {"biomech.stats", "biomech.stats.core", "biomech.io.session"} <= mods
    assert "math" not in mods and "json" not in mods
    assert pipeline._stage_sources(fake("dynamic"), index) is None  # importlib: fallback
    assert pipeline._stage_sources(fake("missing"), index) is None


def test_real_stages_get_own_fingerprints():
    reg = pipeline.registry()
    hashes = {n: pipeline.stage_code_hash(st) for n, st in reg.items()}
    groups = {st.group for st in reg.values()}
    for g in groups:
        mine = {hashes[n] for n, st in reg.items() if st.group == g}
        n_stages = sum(st.group == g for st in reg.values())
        assert len(mine) > 1 or n_stages == 1, g    # not one hash for the whole group


def test_group_fallback_by_environment(monkeypatch):
    st = next(iter(pipeline.registry().values()))
    monkeypatch.setenv("BIOMECH_GROUP_CODE_HASH", "1")
    assert pipeline.stage_code_hash(st) == pipeline.code_hash(st.group)


# -- J43.3 early cutoff ---------------------------------------------------------------------------
@pytest.fixture
def cut_stages():
    pipeline.registry()
    saved = dict(pipeline._REGISTRY)
    calls: list[str] = []

    @stage("t43_const", seeds=("sigma_ref_mc",))
    def const(ctx):                    # reads the seed, output does not depend on it
        ctx.config.seed_of("sigma_ref_mc")
        calls.append(f"const:{ctx.pid}")
        return StageResult(tables={"x": pd.DataFrame({"v": [1]})})

    @stage("t43_var", seeds=("sigma_ref_mc",))
    def var(ctx):                      # output = the seed
        calls.append(f"var:{ctx.pid}")
        return StageResult(tables={"x": pd.DataFrame({"v": [ctx.config.seed_of("sigma_ref_mc")]})})

    @stage("t43_after_const", depends=("t43_const",))
    def after_const(ctx):
        calls.append(f"after_const:{ctx.pid}")
        return StageResult(tables={"y": ctx.upstream("t43_const", "x")})

    @stage("t43_after_var", depends=("t43_var",))
    def after_var(ctx):
        calls.append(f"after_var:{ctx.pid}")
        return StageResult(tables={"y": ctx.upstream("t43_var", "x")})

    yield calls
    pipeline._REGISTRY.clear()
    pipeline._REGISTRY.update(saved)


@pytest.mark.parametrize("scheduler", ["participant", "stage"])
def test_identical_upstream_output_keeps_the_downstream_current(study, cut_stages, scheduler):
    names = ["t43_const", "t43_var", "t43_after_const", "t43_after_var"]
    cfg = study()
    pipeline.run(cfg, names, ["s01"], scheduler=scheduler)
    assert sorted(cut_stages) == ["after_const:s01", "after_var:s01", "const:s01", "var:s01"]
    path = Path(cfg.source)
    doc = yaml.safe_load(path.read_text())
    doc["seeds"] = {"sigma_ref_mc": 5}
    path.write_text(yaml.safe_dump(doc))
    cfg2 = load_config(path)
    cut_stages.clear()
    summ = pipeline.run(cfg2, names, ["s01"], scheduler=scheduler)
    # both seeded stages re-run; only the one whose output changed passes it on
    assert sorted(cut_stages) == ["after_var:s01", "const:s01", "var:s01"]
    assert summ.statuses["t43_after_const"]["s01"] == "cached"
    got = ResultStore(cfg2.out_dir).read_table("t43_after_var", "y", ["s01"])
    assert got["v"].tolist() == [5]
    cut_stages.clear()                 # and nothing is left stale afterwards
    pipeline.run(cfg2, names, ["s01"], scheduler=scheduler)
    assert cut_stages == []


def test_forced_stage_runs_even_when_current(study, cut_stages):
    cfg = study()
    names = ["t43_const", "t43_after_const"]
    pipeline.run(cfg, names, ["s01"])
    cut_stages.clear()
    pipeline.run(cfg, names, ["s01"], force=["t43_after_const"])
    assert cut_stages == ["after_const:s01"]


def test_context_methods_map_to_their_modules():
    always, methods = pipeline._context_modules()
    assert "biomech.emg.prepare" in methods["emg_prep"]
    assert "biomech.io.session" in methods["session"]
    assert "biomech.emg.prepare" not in always       # only for stages that prepare EMG
