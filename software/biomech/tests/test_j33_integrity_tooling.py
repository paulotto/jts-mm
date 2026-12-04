# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 integrity tooling: B1 export manifest (hashes of numbers, captions and
style; numbers.tex regenerated from numbers.json; paper-sync verifies first and records it;
`make verify` covers every target), B2 `check-paper --strict` (labels, hashes, pin, git
state), B4 the `recompute` area of check-outputs, B9 `make integrity`."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import shutil
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
from click.testing import CliRunner

from biomech import papers
from biomech.check import integrity as I
from biomech.check import outputs as O
from biomech.check import paper as CP
from biomech.viz import manifest as M
from biomech.viz import numbers as N
from biomech.viz import paper_sync as P

REPO = Path(__file__).resolve().parents[3]

def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def _numbers() -> list[N.Number]:
    return [N.Number("leadX", 12.345, "12.3", "\\milli\\second", ci=(10.0, 14.0),
                     ci_text=("10.0", "14.0"), n=13),
            N.Number("countY", 7.0, "7", n=7),
            N.Number("nameZ", "P3", "P3"),
            N.Number("undefW", float("nan"), N.UNDEFINED, ci=(float("nan"), 1.0),
                     ci_text=(N.UNDEFINED, "1.0"), n=2),
            N.Number("citedV", 3.5, "3.5", "\\degree", n=2,
                     cite={"study": "other", "snapshot": "v9", "label": "systems paper"})]

def _export(root: Path, *, dirty: bool = False, pinned: str = "r1",
            snapshot: str = "r1") -> Path:
    """A minimal paper export: one figure, one table, numbers, captions, style, manifest
    with the artifact hashes (as `biomech export` writes since B1)."""
    ex = root / "export"
    (ex / "figures" / "fig_a").mkdir(parents=True)
    (ex / "tables").mkdir()
    pdf, tex = b"%PDF-1.5 figure", b"\\begin{tabularx}{\\textwidth}{l}x\\end{tabularx}"
    (ex / "figures" / "fig_a" / "fig_a.pdf").write_bytes(pdf)
    (ex / "tables" / "tab_b.tex").write_bytes(tex)
    prov = {"study": "s", "snapshot": snapshot, "variant": None,
            "git": {"sha": "abc", "dirty": dirty, "dirty_paths": ["x.py"] if dirty else []},
            "exported_utc": "2026-11-20T10:00:00Z"}
    man = {"schema": 1, "provenance": prov,
           "meta": {"paper_file": str(root / "paper_x.yaml"), "target": "default",
                    "snapshot_pinned": pinned, "variant": None},
           "items": [{"label": "figA", "id": "fig_a", "kind": "figure", "part": "core",
                      "section": "A", "files": {"figures/fig_a/fig_a.pdf": _sha(pdf)}},
                     {"label": "tabB", "id": "tab_b", "kind": "table", "part": "core",
                      "section": "A", "files": {"tables/tab_b.tex": _sha(tex)}}]}
    (ex / "manifest.json").write_text(json.dumps(man))
    N.write(ex, _numbers(), prov)
    (ex / "captions.tex").write_text(
        "\\expandafter\\def\\csname jtsmmcap@figA\\endcsname{A figure.}\n"
        "\\expandafter\\def\\csname jtsmmcap@tabB\\endcsname{A table.}\n")
    (ex / "jtsmm-pgfstyle.tex").write_text("\\def\\jtsmmminus{-}\n")
    M.record_artifacts(ex)
    return ex

# -- B1 --------------------------------------------------------------------------------------
def test_artifacts_recorded_and_checked(tmp_path):
    ex = _export(tmp_path)
    man = M.read(ex)
    assert set(man["artifacts"]) == set(M.ARTIFACTS)
    assert I.verify_files(ex) == []
    (ex / "captions.tex").write_text("% edited\n")
    assert any("captions.tex changed after the export" in p for p in I.verify_files(ex))
    del man["artifacts"]                         # an export from before B1
    (ex / "manifest.json").write_text(json.dumps(man))
    assert any("records no hashes" in p for p in I.verify_artifacts(ex))

def test_artifact_written_after_the_export_is_caught(tmp_path):
    ex = _export(tmp_path)
    (ex / "numbers.json").unlink()
    (ex / "numbers.tex").unlink()
    M.record_artifacts(ex)
    N.write(ex, _numbers(), {"snapshot": "r1"})     # numbers written later, not recorded
    assert any("numbers.tex: not recorded" in p for p in I.verify_artifacts(ex))

def test_numbers_tex_regenerated_from_json(tmp_path):
    N.write(tmp_path, _numbers(), {"snapshot": "r1"})
    assert I.verify_numbers_tex(tmp_path) == []
    t = (tmp_path / "numbers.tex").read_text().replace("{12.3}", "{12.4}")
    (tmp_path / "numbers.tex").write_text(t)
    probs = I.verify_numbers_tex(tmp_path)
    assert len(probs) == 1 and "differs from the file regenerated" in probs[0]
    (tmp_path / "numbers.tex").unlink()
    assert "numbers.tex missing" in I.verify_numbers_tex(tmp_path)[0]

def test_numbers_json_macro_name_checked(tmp_path):
    N.write(tmp_path, _numbers(), {"snapshot": "r1"})
    doc = json.loads((tmp_path / "numbers.json").read_text())
    doc["numbers"]["leadX"]["macro"] = "\\numLeadY"
    (tmp_path / "numbers.json").write_text(json.dumps(doc))
    assert any("records macro \\numLeadY" in p for p in I.verify_numbers_tex(tmp_path))

def test_sync_checks_artifacts_and_records_verify(tmp_path):
    ex = _export(tmp_path)
    dest = tmp_path / "ms" / "results"
    P.sync(ex, dest, verify={"status": "pass", "problems": [], "store": "primary store"})
    mf = json.loads((dest / "manifest.json").read_text())
    assert mf["verify"]["status"] == "pass"
    assert mf["verify"]["export_manifest_sha256"] == M.sha256(ex / "manifest.json")
    assert "verify-export before the sync: pass" in (dest / "README.md").read_text()
    (ex / "numbers.tex").write_text("% edited\n")
    with pytest.raises(ValueError, match="numbers.tex: differs from the export manifest"):
        P.sync(ex, tmp_path / "other")

def test_sync_without_verify_is_recorded_as_not_run(tmp_path):
    dest = tmp_path / "ms" / "results"
    P.sync(_export(tmp_path), dest)
    assert json.loads((dest / "manifest.json").read_text())["verify"]["status"] == "not run"

def test_paper_sync_cli_refuses_an_export_that_does_not_verify(tmp_path, monkeypatch):
    from biomech import cli

    ex = _export(tmp_path)
    monkeypatch.setattr(cli, "_verify_for_sync", lambda *a: {
        "status": "fail", "problems": ["fig_a: differs from the results now"], "store": "x"})
    r = CliRunner().invoke(cli.main, ["paper-sync", str(ex), "--to",
                                      str(tmp_path / "ms" / "results")])
    assert r.exit_code == 1 and not (tmp_path / "ms" / "results").exists()
    r = CliRunner().invoke(cli.main, ["paper-sync", str(ex), "--to",
                                      str(tmp_path / "ms" / "results"), "--no-verify"])
    assert r.exit_code == 0
    mf = json.loads((tmp_path / "ms" / "results" / "manifest.json").read_text())
    assert mf["verify"]["status"] == "skipped"

# study id -> folder under experiments/ (J40.1: the dataset study icorr2027 is dataset_study)
FOLDER = {"icorr2027": "dataset_study", "jtsmm_validation": "jtsmm_validation"}

def _study_targets() -> list[tuple[str, Path]]:
    out = []
    for study, folder in FOLDER.items():
        for ps in papers.study_paper_sets(REPO / "experiments" / folder / "study.yaml"):
            out += [(study, t.out_dir) for t in ps.targets.values()]
    return out

def _make_n(study: str, target: str) -> str:
    if shutil.which("make") is None:
        pytest.skip("make not installed")
    r = subprocess.run(["make", "-n", "--no-print-directory", "-C",
                        str(REPO / "experiments" / FOLDER[study]), target,
                        "BIOMECH=biomech"], capture_output=True, text=True, check=True)
    return r.stdout

def test_make_verify_covers_every_target():
    targets = _study_targets()
    assert len(targets) >= 3   # dataset journal, camera-free conference, systems (dataset conference dropped 2026-11-23)
    for study, out in targets:
        assert "verify-export" in _make_n(study, "verify")
        assert str(out) in _make_n(study, "verify"), (study, out)

# -- B2 --------------------------------------------------------------------------------------
def _manuscript(tmp_path: Path, body: str, **kw) -> Path:
    ex = _export(tmp_path, **kw)
    ms = tmp_path / "ms"
    P.sync(ex, ms / "results", verify={"status": "pass", "problems": []})
    (ms / "content").mkdir()
    (ms / "content" / "results.tex").write_text(body)
    (ms / "main.tex").write_text(
        "\\documentclass{article}\n\\input{results/results}\n"
        "% \\resultfig{commentedOut}\n"
        "\\newcommand{\\resultfig}[2][x]{\\includegraphics{results/figures/#2}}\n"
        "\\begin{document}\\input{content/results}\\end{document}\n")
    (ms / "old_draft.tex").write_text("\\resultfig{goneLabel}\n")     # not included
    return ms

GOOD = ("\\resultfig[0.9\\linewidth]{figA} \\resultcaption{figA} \\resulttable{tabB} "
        "\\numLeadX\n")

def test_strict_passes_a_clean_synced_manuscript(tmp_path):
    ms = _manuscript(tmp_path, GOOD)
    r = CP.strict_problems(ms, [ms / "results"])
    assert r["problems"] == []
    assert [f.name for f in r["roots"]] == ["main.tex"]
    assert set(r["labels"]) == {"resultfig", "resultcaption", "resulttable"}

def test_strict_catches_unknown_labels(tmp_path):
    ms = _manuscript(tmp_path, GOOD + "\\resultfig{figZ} \\resulttable{tabZ} "
                                      "\\resultcaption{capZ}\n")
    probs = CP.strict_problems(ms, [ms / "results"])["problems"]
    assert len(probs) == 3 and all("no " in p for p in probs)
    assert any("figZ" in p for p in probs) and any("capZ" in p for p in probs)

def test_strict_catches_edited_and_stale_results(tmp_path):
    ms = _manuscript(tmp_path, GOOD)
    (ms / "results" / "figures" / "figA.pdf").write_bytes(b"edited")
    (ms / "results" / "tables" / "handmade.tex").write_text("x")
    probs = CP.strict_problems(ms, [ms / "results"])["problems"]
    assert any("figA.pdf: changed after the sync" in p for p in probs)
    assert any("figA.pdf: differs from the export manifest" in p for p in probs)
    assert any("handmade.tex: in the results folder but not in its manifest" in p
               for p in probs)

def test_strict_catches_a_re_export_after_the_sync(tmp_path):
    ms = _manuscript(tmp_path, GOOD)
    ex = tmp_path / "export"
    (ex / "figures" / "fig_a" / "fig_a.pdf").write_bytes(b"%PDF new")
    man = M.read(ex)
    man["items"][0]["files"]["figures/fig_a/fig_a.pdf"] = M.sha256(
        ex / "figures" / "fig_a" / "fig_a.pdf")
    (ex / "manifest.json").write_text(json.dumps(man))
    probs = CP.strict_problems(ms, [ms / "results"])["problems"]
    assert any("the export changed after the sync" in p for p in probs)
    assert any("figA.pdf: differs from the export manifest" in p for p in probs)

def test_strict_needs_a_passing_verify_a_clean_tree_and_the_pin(tmp_path):
    ms = _manuscript(tmp_path, GOOD, dirty=True, snapshot="r0", pinned="r1")
    m = json.loads((ms / "results" / "manifest.json").read_text())
    m["verify"]["status"] = "skipped"
    (ms / "results" / "manifest.json").write_text(json.dumps(m))
    probs = CP.strict_problems(ms, [ms / "results"])["problems"]
    assert any("uncommitted changes (x.py)" in p for p in probs)
    assert any("exported from snapshot r0, the paper set pinned r1" in p for p in probs)
    assert any("verify-export before the sync: skipped" in p for p in probs)

def test_strict_reads_the_paper_set_pin_now(tmp_path):
    (tmp_path / "paper_x.yaml").write_text("snapshot: r2\nout_dir: x\nitems: []\n")
    ms = _manuscript(tmp_path, GOOD)
    probs = CP.strict_problems(ms, [ms / "results"])["problems"]
    assert any("paper_x.yaml now pins r2, the export has r1" in p for p in probs)

def test_check_paper_cli_strict_exit_code(tmp_path):
    from biomech import cli

    ms = _manuscript(tmp_path, GOOD)
    args = ["check-paper", str(ms), "--export", str(ms / "results")]
    assert CliRunner().invoke(cli.main, args + ["--strict"]).exit_code == 0
    (ms / "content" / "results.tex").write_text(GOOD + "\\resultfig{figZ}\n")
    assert CliRunner().invoke(cli.main, args).exit_code == 0          # default: unchanged
    r = CliRunner().invoke(cli.main, args + ["--strict"])
    assert r.exit_code == 1 and "STRICT" in r.output

# -- B4: the recompute area of check-outputs -------------------------------------------------
def _csv(path: Path, rows: list[tuple[str, str, str]]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("key,origin,source,transport,recompute,how,macros\n"
                    + "".join(f"{k},own,x:y,{t},{r},m,num{k}\n" for k, t, r in rows))
    return path

def _fake_study(tmp_path, monkeypatch, exported_utc="2026-11-20T10:00:00Z"):
    out_dir = tmp_path / "paper_systems"
    out_dir.mkdir()
    (out_dir / "manifest.json").write_text(json.dumps(
        {"provenance": {"exported_utc": exported_utc}}))
    store = tmp_path / "store"
    ps = SimpleNamespace(
        name="paper_systems",
        targets={"default": papers.Target("default", "ieee", out_dir)},
        store_config=lambda cfg: SimpleNamespace(snapshot="v1",
                                                 read_dir=store / "snapshots" / "v1"))
    monkeypatch.setattr(papers, "study_paper_sets", lambda src: [ps])
    return store / "audit", SimpleNamespace(config=SimpleNamespace(source=None))

def _run(ctx) -> O.Item:
    rep = O.Report("t")
    O.check_recompute(rep, ctx)
    assert len(rep.items) == 1 and rep.items[0].area == "recompute"
    return rep.items[0]

def test_recompute_area_pass_fail_todo(tmp_path, monkeypatch):
    audit, ctx = _fake_study(tmp_path, monkeypatch)
    f = _csv(audit / "recompute_used_v1_sensors.csv",
             [("a", "PASS", "PASS"), ("b", "PASS", "PASS-MC"),
              ("c", "PASS", "NO-RECOMPUTE-NEEDED")])
    assert _run(ctx).status == "pass"
    _csv(f, [("a", "PASS", "PASS"), ("b", "PASS", "TODO")])
    it = _run(ctx)
    assert it.status == "fail" and "b" in it.detail
    _csv(f, [("a", "FAIL", "PASS")])
    assert _run(ctx).status == "fail"
    _csv(f, [("a", "PASS", "FAIL")])
    assert _run(ctx).status == "fail"

def test_recompute_area_missing_or_other_snapshot(tmp_path, monkeypatch):
    audit, ctx = _fake_study(tmp_path, monkeypatch)
    assert _run(ctx).status == "fail"
    _csv(audit / "recompute_used_v0_sensors.csv", [("a", "PASS", "PASS")])
    _csv(audit / "recompute_used_v1_sensors_detail.csv", [("a", "PASS", "PASS")])
    it = _run(ctx)
    assert it.status == "fail" and "only for v0" in it.detail

def test_recompute_area_warns_when_older_than_the_export(tmp_path, monkeypatch):
    audit, ctx = _fake_study(tmp_path, monkeypatch, exported_utc=time.strftime(
        "%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 3600)))
    f = _csv(audit / "recompute_used_v1_sensors.csv", [("a", "PASS", "PASS")])
    os.utime(f, (time.time() - 60, time.time() - 60))
    it = _run(ctx)
    assert it.status == "warn" and "older than the export" in it.detail

def test_recompute_papers_match_the_audit_script():
    """RECOMPUTE_PAPERS names the export folders recompute_used.py reads (PAPER_SET)."""
    src = (REPO / "scripts/audit_recompute/recompute_used.py")
    if not src.is_file():
        pytest.skip("audit scripts not in this tree (public export)")
    tree = ast.parse(src.read_text())
    node = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Assign)
                and any(getattr(t, "id", None) == "PAPER_SET" for t in n.targets))
    script = {k.value: (v.elts[0].value, v.elts[2].value)
              for k, v in zip(node.keys, node.values)}
    ours = {paper: (ps_name, tname) for ps_name, tg in O.RECOMPUTE_PAPERS.items()
            for tname, paper in tg.items()}
    assert set(ours) == set(script)
    for paper, (study, export) in script.items():
        ps_name, tname = ours[paper]
        ps = papers.load(REPO / "experiments" / FOLDER[study] / f"{ps_name}.yaml")
        assert ps.targets[tname].out_dir == (REPO / export).resolve(), paper

def test_recompute_used_exits_non_zero_on_fail():
    """recompute_used.py returns 1 on FAIL (and with --strict on TODO), and the script exit
    code is main()'s (B4)."""
    src = REPO / "scripts/audit_recompute/recompute_used.py"
    if not src.is_file():
        pytest.skip("audit scripts not in this tree (public export)")
    t = src.read_text()
    assert "return 1 if fail or (a.strict and todo) else 0" in t
    assert "raise SystemExit(main())" in t

# -- B9 --------------------------------------------------------------------------------------
@pytest.mark.parametrize("study,papers_", [("icorr2027", ("jner", "icorr")),
                                           ("jtsmm_validation", ("sensors",))])
def test_make_integrity_runs_every_step(study, papers_):
    out = _make_n(study, "integrity")
    lines = out.splitlines()
    assert any("verify-export" in ln for ln in lines)
    assert sum("check-paper" in ln and "--strict" in ln for ln in lines) == \
        (2 if study == "icorr2027" else 1)
    # public `make integrity` has none
    mk = (REPO / "experiments" / FOLDER[study] / "Makefile").read_text()
    if "integrity-recompute" in mk:
        for p in papers_:
            assert any("recompute_used.py" in ln and f"--paper {p}" in ln and "--strict" in ln
                       for ln in lines), p
    else:
        assert not any("recompute_used.py" in ln for ln in lines)
    assert "check-outputs" in lines[-1]
