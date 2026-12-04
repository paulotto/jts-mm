# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 B7: every random seed of the analysis comes from the declared ``seeds:`` block of the
configuration (``StudyConfig.seed_of``; decision 2026-11-23); since the "one visible seed"
decision (change log D42, 2026-11-24, re-run r20) every key is ``study`` and draws its own stream from the
study seed (``config.key_seed``); a stage declares the keys it reads (``@stage(seeds=...)``)
and those values enter its cache key."""

from __future__ import annotations

import ast
import inspect
import textwrap
from pathlib import Path

import pandas as pd
import pytest
import yaml

from biomech import pipeline
from biomech.config import DEFAULTS_PATH, ConfigError, key_seed, load_config, resolve_seed
from biomech.pipeline import StageResult, stage

# F1-F10 and C1-C5 of j33_b7_seed_inventory.md: one visible seed (r20 on); until r19 / v17 the
# F keys held the literals listed in the yaml comment.
EXPECTED = {k: "study" for k in (
    "stereo_thin", "imu_calibration_fit", "label_kappa_windows", "sync_init_xy",
    "tip_hold_bootstrap", "sigma_ref_mc", "kinematics_align_init_xy", "fusion_align_init_xy",
    "fusion_calibrate", "camerafree_align_init_xy", "landmarks_bootstrap", "mounting_audit",
    "fusion_paired_ci", "camerafree_e1_fit")}
EXPECTED["assoc_fault_runs"] = ["study"] * 10


def _declared() -> dict:
    return yaml.safe_load(DEFAULTS_PATH.read_text(encoding="utf-8"))["seeds"]


def _seed_keys_read(fn) -> set[str]:
    """``seed_of("<key>")`` literals in a function's source."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(fn)))
    out = set()
    for node in ast.walk(tree):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr == "seed_of"):
            assert node.args and isinstance(node.args[0], ast.Constant), \
                f"{fn.__qualname__}: seed_of needs a literal key"
            out.add(node.args[0].value)
    return out


def test_declared_values_are_one_visible_seed():
    assert _declared() == EXPECTED


def test_key_streams_are_distinct_and_fixed():
    """Each key its own stream from the study seed; runs of a list key are spawned children;
    the values are fixed (a change would re-run every seeded stage)."""
    seeds = [key_seed(42, k) for k in EXPECTED if k != "assoc_fault_runs"]
    runs = resolve_seed(["study"] * 10, 42, "assoc_fault_runs")
    assert len(set(seeds + runs)) == len(seeds) + 10
    assert key_seed(42, "sigma_ref_mc") == key_seed(42, "sigma_ref_mc") != key_seed(43, "sigma_ref_mc")
    assert runs[3] == key_seed(42, "assoc_fault_runs", 3)
    assert all(0 <= s < 2 ** 32 for s in seeds + runs)


def test_every_stage_declares_exactly_the_seeds_it_reads_and_every_key_is_used():
    used: set[str] = set()
    for st in pipeline.registry().values():
        read = _seed_keys_read(st.func)
        assert read == set(st.seeds), (st.name, sorted(read), st.seeds)
        used |= read
    assert used == set(_declared()), sorted(set(_declared()) ^ used)


def test_seed_of_is_read_only_in_stage_functions():
    """No library function reads a seed from the configuration by itself: the stage passes it
    (so a direct call cannot pick up a hidden default either)."""
    stage_files = {Path(inspect.getsourcefile(st.func)).resolve()
                   for st in pipeline.registry().values()}
    stage_lines = {}
    for st in pipeline.registry().values():
        src, start = inspect.getsourcelines(st.func)
        stage_lines.setdefault(Path(inspect.getsourcefile(st.func)).resolve(), []).append(
            (start, start + len(src)))
    for root, f in pipeline.hashed_files():
        if f.suffix != ".py" or "seed_of(" not in f.read_text(encoding="utf-8"):
            continue
        assert f.resolve() in stage_files, f
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "seed_of"):
                assert any(a <= node.lineno < b for a, b in stage_lines[f.resolve()]), \
                    (f, node.lineno)


def test_seed_of_resolves_and_fails_without_declaration(tmp_path):
    cfg = load_config(overrides={"paths.cohort": str(tmp_path / "c.yaml")})
    assert cfg.seed == 42
    assert cfg.seed_of("tip_hold_bootstrap") == key_seed(42, "tip_hold_bootstrap")
    assert cfg.seed_of("landmarks_bootstrap") == key_seed(42, "landmarks_bootstrap")
    assert cfg.seed_of("assoc_fault_runs") == [key_seed(42, "assoc_fault_runs", i) for i in range(10)]
    with pytest.raises(ConfigError, match="seeds.nope is not declared"):
        cfg.seed_of("nope")
    cfg.raw.pop("seeds")
    with pytest.raises(ConfigError, match="not declared"):
        cfg.seed_of("tip_hold_bootstrap")
    assert resolve_seed(["study", 3], 42, "k") == [key_seed(42, "k", 0), 3]
    for bad in (None, True, 1.5, "x", []):
        with pytest.raises(ConfigError):
            resolve_seed(bad, 42)


def test_study_file_may_set_a_seed_as_integer_or_study(tmp_path):
    over = {"seeds.landmarks_bootstrap": 5, "seeds.tip_hold_bootstrap": "study",
            "paths.cohort": str(tmp_path / "c.yaml")}
    cfg = load_config(overrides=over)
    assert cfg.seed_of("landmarks_bootstrap") == 5
    assert cfg.seed_of("tip_hold_bootstrap") == key_seed(42, "tip_hold_bootstrap")
    with pytest.raises(ConfigError, match="unknown config key"):
        load_config(overrides={"seeds.typo_seed": 1, "paths.cohort": str(tmp_path / "c.yaml")})
    with pytest.raises(ConfigError):
        load_config(overrides={"seeds.assoc_fault_runs": 3,
                               "paths.cohort": str(tmp_path / "c.yaml")})


@pytest.fixture
def seed_stages():
    pipeline.registry()
    saved = dict(pipeline._REGISTRY)
    calls: list[str] = []

    @stage("t_seeded", seeds=("sigma_ref_mc",))
    def seeded(ctx):
        calls.append(f"seeded:{ctx.pid}")
        return StageResult(tables={"x": pd.DataFrame({"s": [ctx.config.seed_of("sigma_ref_mc")]})})

    @stage("t_plain")
    def plain(ctx):
        calls.append(f"plain:{ctx.pid}")
        return StageResult(tables={"x": pd.DataFrame({"v": [1]})})

    @stage("t_down", depends=("t_seeded",))
    def down(ctx):
        calls.append(f"down:{ctx.pid}")
        return StageResult(tables={"y": ctx.upstream("t_seeded", "x")})

    yield calls
    pipeline._REGISTRY.clear()
    pipeline._REGISTRY.update(saved)


def test_a_changed_seed_reruns_only_the_stages_that_read_it(study, seed_stages, tmp_path):
    from biomech.cohort import load_cohort
    from biomech.results import ResultStore

    cfg = study()
    pipeline.run(cfg, ["t_seeded", "t_plain", "t_down"], ["s01"])
    assert sorted(seed_stages) == ["down:s01", "plain:s01", "seeded:s01"]
    path = Path(cfg.source)
    doc = yaml.safe_load(path.read_text())
    doc["seeds"] = {"sigma_ref_mc": 3}
    path.write_text(yaml.safe_dump(doc))
    cfg2 = load_config(path)
    coh = load_cohort(cfg2.cohort_path, cfg2.data_dir)
    k1, k2 = pipeline.KeyResolver(cfg, coh), pipeline.KeyResolver(cfg2, coh)
    assert k1.key("t_plain", "s01") == k2.key("t_plain", "s01")
    assert k1.key("t_seeded", "s01") != k2.key("t_seeded", "s01")
    seed_stages.clear()
    pipeline.run(cfg2, ["t_seeded", "t_plain", "t_down"], ["s01"])
    assert sorted(seed_stages) == ["down:s01", "seeded:s01"]
    got = ResultStore(cfg2.out_dir).read_table("t_down", "y", ["s01"])
    assert got["s"].tolist() == [3]
