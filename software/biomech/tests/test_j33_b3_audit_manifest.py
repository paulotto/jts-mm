# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 B3: the audit manifest frozen with a snapshot and bundled, the one verified
reader of audit files, ``--out`` of the audit scripts, and the hardware / bench tables hashed
in ``numbers.json``."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from click.testing import CliRunner

from biomech.results import audit as AU

REPO = Path(__file__).resolve().parents[3]
SCRIPTS = REPO / "scripts" / "audit_recompute"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _store(root: Path, snap: str = "s1") -> tuple[Path, Path]:
    """A store with snapshot ``snap`` and its audit folder: a VD31-like result with its
    sidecar, a J34 ceiling file (named unlike its script), a check report and a file of
    another snapshot."""
    store = root / "out"
    sd = store / "snapshots" / snap
    sd.mkdir(parents=True)
    (sd / "snapshot.json").write_text(json.dumps({"name": snap, "study": "t", "runs": [],
                                                  "code_hash": "abc123"}))
    aud = store / "audit"
    aud.mkdir()
    f = aud / f"vd31_head_cluster_{snap}.parquet"
    pd.DataFrame({"pid": ["s10", "s11"], "v": [1.0, 2.0]}).to_parquet(f)
    (aud / f"vd31_head_cluster_{snap}.json").write_text(json.dumps(
        {"snapshot": snap, "git_sha": "deadbeef", "sha256": _sha(f)}))
    pd.DataFrame({"pid": ["s01"], "ceiling_ba": [0.5]}).to_parquet(
        aud / f"j34_shift_ceiling_{snap}.parquet")
    (aud / f"recompute_used_{snap}_sensors.csv").write_text("key,recompute\nx,PASS\n")
    pd.DataFrame({"v": [9.0]}).to_parquet(aud / "vd31_head_cluster_s2.parquet")
    return store, sd


def _cfg(store: Path, sd: Path) -> SimpleNamespace:
    """What the reader needs of a StudyConfig that reads snapshot ``sd``."""
    return SimpleNamespace(snapshot=sd.name, store_dir=sd, read_dir=sd, out_dir=store)


# -- manifest ----------------------------------------------------------------------------------
def test_manifest_lists_the_snapshot_audit_files_with_their_producers(tmp_path):
    store, sd = _store(tmp_path)
    AU.write(sd, code_hash="h1")
    doc = AU.load(sd)
    names = [e["name"] for e in doc["entries"]]
    assert names == ["j34_shift_ceiling_s1.parquet", "vd31_head_cluster_s1.json",
                     "vd31_head_cluster_s1.parquet"]      # no report, no other snapshot
    e = {x["name"]: x for x in doc["entries"]}
    assert e["vd31_head_cluster_s1.parquet"]["script"] == "vd31_head_cluster.py"
    assert e["vd31_head_cluster_s1.parquet"]["sidecar"] == "vd31_head_cluster_s1.json"
    assert e["vd31_head_cluster_s1.parquet"]["git_sha"] == "deadbeef"
    assert e["vd31_head_cluster_s1.parquet"]["script_sha256"] == \
        _sha(SCRIPTS / "vd31_head_cluster.py")
    assert e["j34_shift_ceiling_s1.parquet"]["script"] == "j34_label_shift.py"
    f = store / "audit" / "vd31_head_cluster_s1.parquet"
    assert e[f.name]["sha256"] == _sha(f) and e[f.name]["size"] == f.stat().st_size
    assert doc["snapshot"] == "s1" and doc["snapshot_code_hash"] == "abc123"
    assert doc["code_hash_at_build"] == "h1" and doc["created_utc"]
    assert doc["snapshot_json_sha256"] == _sha(sd / "snapshot.json")
    assert AU.check(sd) == []
    with pytest.raises(FileExistsError):
        AU.write(sd, code_hash="h1")
    AU.write(sd, code_hash="h2", overwrite=True)
    assert AU.load(sd)["code_hash_at_build"] == "h2"


def test_manifest_refuses_a_sidecar_that_matches_no_file(tmp_path):
    store, sd = _store(tmp_path)
    f = store / "audit" / "vd31_head_cluster_s1.parquet"
    pd.DataFrame({"pid": ["s10"], "v": [3.0]}).to_parquet(f)      # changed after its sidecar
    with pytest.raises(AU.AuditFileError, match="records sha256"):
        AU.write(sd, code_hash="h")
    assert not AU.manifest_path(sd).exists()


def test_check_catches_changed_missing_and_unlisted_files(tmp_path):
    store, sd = _store(tmp_path)
    AU.write(sd, code_hash="h")
    aud = store / "audit"
    (aud / "j34_shift_ceiling_s1.parquet").write_bytes(b"other bytes")
    (aud / "vd31_head_cluster_s1.json").unlink()
    (aud / "vd29_array_noise_s1.parquet").write_bytes(b"new")
    probs = AU.check(sd)
    assert any("changed since the freeze: audit/j34_shift_ceiling_s1.parquet" in p
               for p in probs)
    assert any("missing: audit/vd31_head_cluster_s1.json" in p for p in probs)
    assert any("not in the audit manifest: audit/vd29_array_noise_s1.parquet" in p
               for p in probs)
    (aud / "recompute_used_s1_jner.csv").write_text("x")          # reports never count
    assert not any("recompute_used" in p for p in AU.check(sd))


def test_check_without_manifest_and_for_another_freeze(tmp_path):
    store, sd = _store(tmp_path)
    assert AU.check(sd)[0].startswith("no audit manifest")
    AU.write(sd, code_hash="h")
    (sd / "snapshot.json").write_text(json.dumps({"name": "s1", "code_hash": "zzz"}))
    assert any("snapshot.json differs" in p for p in AU.check(sd))


def test_snapshot_token_and_producer():
    assert AU.belongs("c2_null_period_r19a_desc.parquet", "r19a")
    assert AU.belongs("imu_stamps_v17.parquet", "v17")
    assert not AU.belongs("imu_stamps_v17.parquet", "v1")
    assert not AU.belongs("units_v16_v17.csv", "v17")
    assert not AU.belongs("recompute_used_v17_sensors.csv", "v17")
    assert AU.producer("vd36_hinge_floor_scaled_v17.json") == "vd32_hinge_floor.py"
    assert AU.producer("vd29_array_noise_frames_v17.parquet") == "vd29_array_noise.py"
    assert AU.producer("j18_device_rest_r19a.parquet") == "j18_emg.py"
    assert AU.producer("nothing_known_v17.csv") is None


# -- reader ------------------------------------------------------------------------------------
def test_reader_verifies_against_the_manifest(tmp_path):
    store, sd = _store(tmp_path)
    AU.write(sd, code_hash="h")
    cfg = _cfg(store, sd)
    d = AU.read_parquet(cfg, "vd31_head_cluster_s1.parquet")
    assert list(d.v) == [1.0, 2.0]
    assert AU.read_json(sd, "vd31_head_cluster_s1.json")["git_sha"] == "deadbeef"
    assert AU.verified(cfg, "j34_shift_ceiling_s1.parquet") == \
        (store / "audit" / "j34_shift_ceiling_s1.parquet").resolve()
    with pytest.raises(AU.AuditFileError, match="not in the audit manifest"):
        AU.verified(cfg, "vd31_head_cluster_s2.parquet")
    pd.DataFrame({"pid": ["s10"], "v": [7.0]}).to_parquet(
        store / "audit" / "vd31_head_cluster_s1.parquet")
    with pytest.raises(AU.AuditFileError, match="sha256"):
        AU.read_parquet(cfg, "vd31_head_cluster_s1.parquet")
    (store / "audit" / "j34_shift_ceiling_s1.parquet").unlink()
    with pytest.raises(AU.AuditFileError, match="missing"):
        AU.verified(cfg, "j34_shift_ceiling_s1.parquet")


def test_reader_without_manifest_warns_once_or_refuses(tmp_path, monkeypatch, capsys):
    store, sd = _store(tmp_path)
    cfg = _cfg(store, sd)
    monkeypatch.delenv(AU.REQUIRE_ENV, raising=False)
    AU._WARNED.clear()
    assert AU.verified(cfg, "vd31_head_cluster_s1.parquet").is_file()
    AU.verified(cfg, "vd31_head_cluster_s1.json")
    assert capsys.readouterr().err.count("no audit manifest") == 1
    with pytest.raises(AU.AuditFileError):
        AU.verified(cfg, "vd31_head_cluster_s1.parquet", require=True)
    monkeypatch.setenv(AU.REQUIRE_ENV, "1")
    with pytest.raises(AU.AuditFileError):
        AU.verified(cfg, "vd31_head_cluster_s1.parquet")
    monkeypatch.delenv(AU.REQUIRE_ENV)
    live = SimpleNamespace(snapshot=None, store_dir=None, out_dir=store)
    assert AU.verified(live, "vd31_head_cluster_s2.parquet").parent == store / "audit"
    with pytest.raises(FileNotFoundError):
        AU.verified(cfg, "absent_s1.parquet")


# -- bundle and CLI ----------------------------------------------------------------------------
def test_bundle_holds_the_manifest_and_a_later_manifest_is_caught(tmp_path):
    pytest.importorskip("h5py")
    from biomech.results import bundle as BD

    store, sd = _store(tmp_path)
    BD.write(sd)
    assert BD.verify(BD.bundle_path(sd), against=sd) == []
    AU.write(sd, code_hash="h")                      # after the bundle: no longer equal
    assert "not in the bundle: audit_manifest.json" in BD.verify(BD.bundle_path(sd), against=sd)
    BD.write(sd, overwrite=True)
    assert BD.verify(BD.bundle_path(sd), against=sd) == []
    with BD.open_bundle(BD.bundle_path(sd), allow_unpinned=True) as b:
        assert b.file(AU.MANIFEST) == AU.manifest_path(sd).read_bytes()
        assert b.provenance["audit_manifest_sha256"] == _sha(AU.manifest_path(sd))


def _study(tmp_path: Path) -> Path:
    cfg = tmp_path / "study.yaml"
    cfg.write_text(json.dumps({"study": "t", "paths": {"data_dir": str(tmp_path),
                                                       "out_dir": str(tmp_path / "out"),
                                                       "cohort": "cohort.yaml"}}))
    (tmp_path / "cohort.yaml").write_text("participants: []\n")
    return cfg


def test_cli_writes_and_checks_the_manifest(tmp_path, monkeypatch):
    from biomech import cli, pipeline

    monkeypatch.setattr(pipeline, "code_hash", lambda *a, **k: "cli-hash")
    store, sd = _store(tmp_path)
    cfg = _study(tmp_path)
    r = CliRunner().invoke(cli.main, ["audit-manifest", "--config", str(cfg), "s1"])
    assert r.exit_code == 0, r.output
    assert "3 audit files of s1" in r.output
    assert AU.load(sd)["code_hash_at_build"] == "cli-hash"
    r = CliRunner().invoke(cli.main, ["audit-manifest", "--config", str(cfg), "s1", "--check"])
    assert r.exit_code == 0 and "0 problems" in r.output, r.output
    r = CliRunner().invoke(cli.main, ["audit-manifest", "--config", str(cfg), "s1"])
    assert r.exit_code != 0 and "exists" in r.output
    (store / "audit" / "j34_shift_ceiling_s1.parquet").write_bytes(b"x")
    r = CliRunner().invoke(cli.main, ["audit-manifest", "--config", str(cfg), "s1", "--check"])
    assert r.exit_code == 1 and "changed since the freeze" in r.output
    r = CliRunner().invoke(cli.main, ["audit-manifest", "--config", str(cfg), "nope"])
    assert r.exit_code != 0 and "no snapshot" in r.output


def test_integrity_area_reads_the_manifest(tmp_path, monkeypatch):
    from biomech import pipeline
    from biomech.check import outputs as O

    store, sd = _store(tmp_path)
    rep = O.Report("t")
    monkeypatch.setattr(pipeline, "code_hash", lambda *a, **k: "newer-code")
    O.check_audit_manifest(rep, "s1", None, sd)          # older snapshot: warning
    assert rep.items[-1].status == "warn" and "audit-manifest s1" in rep.items[-1].detail
    monkeypatch.setattr(pipeline, "code_hash", lambda *a, **k: "abc123")
    O.check_audit_manifest(rep, "s1", None, sd)          # frozen with the current code: fail
    assert rep.items[-1].status == "fail" and "audit-manifest s1" in rep.items[-1].detail
    AU.write(sd, code_hash="h")
    O.check_audit_manifest(rep, "s1", None, sd)
    assert rep.items[-1].status == "pass"
    (store / "audit" / "vd31_head_cluster_s1.json").write_text("{}")
    O.check_audit_manifest(rep, "s1", "reporting_population", sd)
    assert rep.items[-1].status == "fail" and "changed since the freeze" in rep.items[-1].detail


# -- scripts -----------------------------------------------------------------------------------
# Audit scripts whose stored files the recompute checks against their recorded commit
# (recipes.emg_ml.audit_checks: git diff, re-run into a scratch folder).
CHECKED = ("c2_null_period.py", "j34_c2_baseline.py", "j34_label_shift.py", "j35_cf_opening.py")
OUT_ASSIGN = re.compile(r'^\s*out_dir\s*=.*["\']audit["\']', re.M)


def _emg_ml():
    import sys

    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    from recipes import emg_ml

    return emg_ml


def test_audit_scripts_that_write_into_the_audit_folder_take_out():
    writers = [p for p in sorted(SCRIPTS.glob("*.py")) if OUT_ASSIGN.search(p.read_text())]
    assert len(writers) >= 18 and set(CHECKED) <= {p.name for p in writers}
    for p in writers:
        t = p.read_text()
        assert '"--out"' in t and "a.out or" in t, p.name
    E = _emg_ml()
    for s in CHECKED:          # the re-run passes --out; the unchanged check knows the lines
        t = (SCRIPTS / s).read_text()
        assert t.count(E.OUT_ARG) == 1 and t.count(E.OUT_LINE_B3) == 1, s


def test_script_unchanged_accepts_only_the_out_option(tmp_path, monkeypatch):
    """Against the commit the r18a audit files record (b2e6391b): the scripts differ from it
    by the two --out lines alone; any other change fails."""
    import subprocess

    sha = "b2e6391b7fad9d2de46086c48eb53c5a88ddecc9"
    if subprocess.run(["git", "cat-file", "-e", sha], cwd=REPO).returncode != 0:
        pytest.skip("commit not in this checkout")
    E = _emg_ml()
    for s in CHECKED:
        ok, how = E.script_unchanged(s, sha)
        assert ok, how
    fake = tmp_path / "scripts"
    fake.mkdir()
    t = (SCRIPTS / CHECKED[0]).read_text()
    (fake / CHECKED[0]).write_text(t.replace("--band", "--band2", 1))
    monkeypatch.setattr(E, "SCRIPTS", fake)
    assert E.script_unchanged(CHECKED[0], sha)[0] is False
    (fake / CHECKED[0]).write_text(t)
    assert E.script_unchanged(CHECKED[0], sha)[0] is True


def test_audit_files_are_opened_through_the_verified_reader():
    """No reader of an audit file builds ``.../"audit"/<file>`` and opens it directly."""
    raw = re.compile(r'read_(?:parquet|csv)\([^)]*["\']audit["\']|'
                     r'audit_dir\s*/\s*f?["\'][^"\']*\.(?:parquet|json)')
    files = (sorted((SCRIPTS / "recipes").glob("*.py")) + sorted(SCRIPTS.glob("*.py"))
             + sorted((REPO / "scripts" / "paper").glob("*.py"))
             + [REPO / "software/biomech/biomech/viz/derived_dataset.py",
                REPO / "software/biomech/biomech/viz/derived_systems.py"])
    bad = [f"{p.name}:{i}" for p in files for i, ln in enumerate(p.read_text().splitlines(), 1)
           if raw.search(ln)]
    assert bad == []
    for p in files[-2:]:
        t = p.read_text()
        assert t.count("pd.read_parquet(f)") == t.count("f = _verified(ctx, f)") + \
            t.count("f = AU.verified(ctx.config, f.name)"), p.name


# -- hardware / bench inputs in numbers.json ---------------------------------------------------
def test_numbers_record_and_check_the_hardware_and_bench_tables(tmp_path, monkeypatch):
    from biomech.viz import numbers as N

    hw = tmp_path / "hardware" / "mechanical" / "tables"
    be = tmp_path / "hardware" / "bench" / "tables"
    hw.mkdir(parents=True)
    be.mkdir(parents=True)
    (hw / "parts.csv").write_text("part,mass_g\na,1\n")
    (be / "noise.csv").write_text("ch,uv\n1,2\n")
    monkeypatch.setattr(N, "HW_TABLES", hw)
    monkeypatch.setattr(N, "BENCH_TABLES", be)
    nums = [N.Number("hwMass", 1.0, "1", source="hw:parts"),
            N.Number("benchNoise", 2.0, "2", source="bench:noise"),
            N.Number("other", 3.0, "3", source="ref_tip:landmarks"),
            N.Number("citedHw", 1.0, "1", source="hw:parts",
                     cite={"study": "x", "snapshot": "r1", "label": "other paper"})]
    inp = N.input_files(nums)
    assert inp == {"hardware/bench/tables/noise.csv": _sha(be / "noise.csv"),
                   "hardware/mechanical/tables/parts.csv": _sha(hw / "parts.csv")}
    jp, _ = N.write(tmp_path / "ex", nums, {"snapshot": "r1"})
    assert json.loads(jp.read_text())["inputs"] == inp
    assert N.input_problems(inp, N.input_files(nums)) == []
    (be / "noise.csv").write_text("ch,uv\n1,3\n")
    probs = N.input_problems(inp, N.input_files(nums))
    assert len(probs) == 1 and "noise.csv: changed since the export" in probs[0]
    probs = N.input_problems(inp, N.input_files(nums[:1]))
    assert any("noise.csv: recorded but no longer read" in p for p in probs)
    probs = N.input_problems({}, N.input_files(nums[:1]))
    assert any("parts.csv: read by the numbers but not recorded" in p for p in probs)
