# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 B5 (parameters and provenance as numbers: ``const:``, ``prov:``), B6 (one rounding for
figures, tables and macros; figures against the prose) and the hand-typed number detector of
B2 (:func:`biomech.check.text.typed_numbers`)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest

from biomech.check import text as T
from biomech.check.figure_numbers import figure_number_issues
from biomech.viz import numbers as N
from biomech.viz import numfmt as F

class _Cfg:
    raw = {"stages": {"ref_budget": {"adequacy_ratio": 3.0}}}


class _Ctx:
    config = _Cfg()

    def table(self, stage, name):
        return pd.DataFrame()


# -- numfmt ---------------------------------------------------------------------------------------
def test_fmt_value_is_the_one_rounding():
    assert F.fmt_value(1.25, 1) == format(1.25, ".1f")
    assert F.fmt_value(-0.04, ".1f") == "0.0" and F.fmt_value(-0.06, 1) == "-0.1"
    assert F.fmt_value(float("nan"), 2) == "--" and F.fmt_value(None, 2, nan="–") == "–"
    assert F.fmt_value(2.5, "d") == "2" and F.fmt_value(3.5, "d") == "4"   # half to even
    assert F.fmt_value(14.26, ".2f") == "14.26" and F.fmt_value(0.5, "g") == "0.5"
    # the numbers resolver and the catalog rounding of the views go through it
    assert N._fmt(-0.0004, ".3f") == F.fmt_value(-0.0004, ".3f") == "0.000"
    from biomech.viz.views import vocab as V

    assert V.fmt("opening_mm", -0.001) == F.fmt_value(-0.001, V.catalog.get("opening_mm").decimals)


def test_parse_printed_reads_numbers_not_identifiers():
    got = F.parse_printed("r = 0.95, CMC −0.10, P3 IMX296 < 0.001, 1,234 frames, 3.4–3.6")
    vals = [(v, d) for v, d, _t in got]
    assert (0.95, 2) in vals and (-0.10, 2) in vals and (0.001, 3) in vals
    assert (1234.0, 0) in vals and (3.4, 1) in vals and (3.6, 1) in vals
    assert all(v not in (3.0, 296.0) for v, _d in vals)              # P3, IMX296


# -- const: and prov: -------------------------------------------------------------------------------
def test_const_numbers_read_code_constants():
    decl = {"boundAppMm": {"source": "const:biomech.validation.agreement:TOL.application.mm",
                           "fmt": ".1f", "unit": "\\milli\\metre"},
            "ciLevel": {"source": "const:biomech.validation.agreement:bias_t_interval.level",
                        "scale": 100, "fmt": ".0f", "unit": "\\percent"},
            "undefinedText": {"source": "const:biomech.viz.numbers:UNDEFINED"},
            "aggFirst": {"source": "const:biomech.viz.numbers:AGGS.0"}}
    got = {n.key: n for n in N._resolve_rows(_Ctx(), decl)}
    from biomech.validation.agreement import TOL

    assert got["boundAppMm"].value == TOL["application"]["mm"] and got["boundAppMm"].text == "2.0"
    assert got["boundAppMm"].source.startswith("const:") and got["boundAppMm"].n is None
    assert got["ciLevel"].text == "95"                      # a function's keyword default
    assert got["undefinedText"].value == "--" and got["aggFirst"].value == "median"
    for bad, msg in (("const:biomech.viz.numbers", "must be <module>"),
                     ("const:biomech.nope_module:X", "not importable"),
                     ("const:biomech.viz.numbers:NOPE", "has no"),
                     ("const:biomech.validation.agreement:TOL.nope", "no key"),
                     ("const:biomech.validation.agreement:TOL", "not a single value")):
        with pytest.raises(ValueError, match=msg):
            N._resolve_rows(_Ctx(), {"x": {"source": bad}})


def test_prov_numbers_read_the_export_provenance():
    prov = {"snapshot": "v16", "git": {"sha": "acc215748182f70c", "dirty": False},
            "versions_analysis": {"numpy": "2.5.1"}}
    decl = {"exportCommit": {"source": "prov:git.sha", "chars": 8},
            "snap": {"source": "prov:snapshot"},
            "numpyVersion": {"source": "prov:versions_analysis.numpy"}}
    got = {n.key: n for n in N.resolve(_Ctx(), decl, provenance=prov)}
    assert got["exportCommit"].text == "acc21574" and got["snap"].text == "v16"
    assert got["numpyVersion"].text == "2.5.1"
    assert N._tex(got["exportCommit"]) == ["\\newcommand{\\numExportCommit}{acc21574}"]
    with pytest.raises(ValueError, match="no key"):
        N.resolve(_Ctx(), {"x": {"source": "prov:git.nope"}}, provenance=prov)
    with pytest.raises(ValueError, match="cannot be cited"):
        N.resolve(_Ctx(), {"x": {"source": "prov:snapshot",
                                 "_cite": {"group": "g", "study": "s", "snapshot": "v1",
                                           "label": "l"}}},
                  open_ctx=lambda *a, **k: _Ctx(), provenance=prov)


def test_verify_compares_prov_numbers_with_the_written_provenance(tmp_path):
    decl = tmp_path / "numbers.yaml"
    decl.write_text("exportCommit: {source: 'prov:git.sha', chars: 8}\n"
                    "adequacy: {source: 'config:stages.ref_budget.adequacy_ratio'}\n"
                    "bound: {source: 'const:biomech.validation.agreement:TOL.metrology.mm',"
                    " fmt: '.1f'}\n")
    prov = {"snapshot": "v16", "git": {"sha": "0123456789abcdef"}}
    nums = N.resolve(_Ctx(), N.load(decl), provenance=prov)
    N.write(tmp_path / "out", nums, prov, decl)
    assert N.verify(tmp_path / "out", _Ctx()) == []     # git HEAD now is irrelevant
    doc = json.loads((tmp_path / "out" / "numbers.json").read_text())
    doc["numbers"]["exportCommit"]["text"] = "deadbeef"
    (tmp_path / "out" / "numbers.json").write_text(json.dumps(doc))
    assert any("exportCommit" in p for p in N.verify(tmp_path / "out", _Ctx()))


# -- hand-typed numbers -----------------------------------------------------------------------------
TEX = r"""\section{Methods}
\label{sec:m2}
We used 12 cameras at \SI{40}{Hz} and \numFoo\ trials (see \autoref{fig:a3}).
% a comment with 99 numbers
The bound was $\pm\SI{0.5}{mm}$ and $a=1$ at sinc$^3$, \cite{Smith2020, Lee99}.
\begin{equation}
  x = 2 y + 3
\end{equation}
The IMX296 and RQ2 at the 99.9th percentile; ISO~5725 applies.
\begin{tabular}{@{}P{0.06\columnwidth}l@{}}
  \resultfig[0.5\textwidth]{valX} & \SI{14.26}{\micro\second} \\
\end{tabular}
\begin{todolist}[Section 5]
  \item 1000 notes
\end{todolist}
"""


def test_typed_numbers_flags_prose_numbers_with_file_and_line(tmp_path):
    f = tmp_path / "content" / "m.tex"
    f.parent.mkdir()
    f.write_text(TEX)
    got = [i for i in T.typed_numbers([f]) if i.kind == "typed"]
    found = {(i.line, i.number) for i in got}
    assert found == {(3, "12"), (3, "40"), (5, "0.5"), (9, "99.9th"), (9, "5725"),
                     (11, "14.26")}
    assert str(got[0]).startswith(f"{f}:3: typed number '12'")


def test_typed_numbers_allow_list(tmp_path):
    f = tmp_path / "m.tex"
    f.write_text(TEX)
    allow = {"allow": [{"match": "ISO~5725", "why": "standard"},
                       {"match": r"the 99\.9th percentile", "why": "audit percentile"},
                       {"match": r"\\SI\{40\}\{Hz\}", "file": "other.tex", "why": "elsewhere"},
                       {"match": "never present", "why": "stale"}]}
    got = T.typed_numbers([f], allow)
    typed = {i.number for i in got if i.kind == "typed"}
    assert "5725" not in typed and "99.9th" not in typed and "40" in typed
    unused = [i for i in got if i.kind == "allow-unused"]
    assert {i.number for i in unused} == {r"\\SI\{40\}\{Hz\}", "never present"}
    with pytest.raises(ValueError, match="no 'match'"):
        T.load_typed_allow({"allow": [{"why": "x"}]})


def test_typed_allow_yaml_and_prose_files(tmp_path):
    (tmp_path / "content").mkdir()
    (tmp_path / "content" / "a.tex").write_text("Takes of 30 s.\n")
    (tmp_path / "content" / "v1").mkdir()
    (tmp_path / "content" / "v1" / "old.tex").write_text("Old 7.\n")
    allow = tmp_path / "typed_allow.yaml"
    allow.write_text("files: [content/*.tex]\nallow:\n  - {match: 'of 30 s', why: protocol}\n")
    files = T.manuscript_prose_files(tmp_path, allow)
    assert files == [tmp_path / "content" / "a.tex"]
    assert T.typed_numbers(files, allow) == []


def test_sensors_allow_list_is_valid():
    p = Path(__file__).resolve().parents[3] / "experiments" / "jtsmm_validation" / \
        "typed_allow.yaml"
    al = T.load_typed_allow(p)
    assert al["files"] == ["content/*.tex"] and all(e.get("why") for e in al["allow"])


# -- figures against the prose ----------------------------------------------------------------------
def _export(tmp_path: Path, cells: list[str], caption: str = "") -> Path:
    out = tmp_path / "exp"
    (out / "tables").mkdir(parents=True)
    (out / "tables" / "t.json").write_text(json.dumps(
        {"kind": "table", "table": {"id": "t", "caption": caption, "notes": "",
                                    "columns": [{"key": "v", "header": "value"}],
                                    "rows": [{"v": c} for c in cells]}}))
    (out / "manifest.json").write_text(json.dumps(
        {"items": [{"label": "tabT", "kind": "table", "sources": ["st:tab"],
                    "caption": caption, "files": {"tables/t.json": "x"}}]}))
    nums = {"a": {"macro": "\\numA", "value": 0.125, "text": "0.12", "source": "st:tab"},
            "b": {"macro": "\\numB", "value": 3.31, "text": "3.3", "source": "st:tab"},
            "c": {"macro": "\\numC", "value": 7.25, "text": "7.2", "source": "other:tab"}}
    (out / "numbers.json").write_text(json.dumps({"numbers": nums}))
    return out


def test_figure_numbers_finds_rounding_mismatch_and_near_miss(tmp_path):
    r = figure_number_issues(_export(tmp_path, ["0.13", "3.4", "7.3"]))
    kinds = {(i.kind, i.macro, i.printed) for i in r["issues"]}
    assert ("mismatch", "\\numA", "0.13") in kinds         # 0.125 printed half-up
    assert ("near_miss", "\\numB", "3.4") in kinds
    assert not any(i.macro == "\\numC" for i in r["issues"])   # other source: not linked
    ok = figure_number_issues(_export(tmp_path / "ok", ["0.12", "3.3", "3.4"]))
    assert ok["issues"] == [] and set(ok["counterparts"]) == {"a", "b"}


def test_figure_numbers_printed_value_of_another_linked_macro_is_explained(tmp_path):
    """A number that is the exact text of another macro of the item is that macro's value, not
    a second rounding of a macro on a tie (X3 figure: offline chance 67 % next to the stream
    chance 66.5 printed 66)."""
    out = _export(tmp_path, ["67"])
    nums = {"stream": {"macro": "\\numStream", "value": 66.5, "text": "66", "source": "st:tab"},
            "offline": {"macro": "\\numOffline", "value": 66.78, "text": "67", "source": "st:tab"}}
    (out / "numbers.json").write_text(json.dumps({"numbers": nums}))
    r = figure_number_issues(out)
    assert r["issues"] == [] and r["counterparts"] == {"offline": ["tabT"]}
    nums["offline"]["source"] = "other:tab"             # not read by the item: still reported
    (out / "numbers.json").write_text(json.dumps({"numbers": nums}))
    kinds = {(i.kind, i.macro, i.printed) for i in figure_number_issues(out)["issues"]}
    assert kinds == {("mismatch", "\\numStream", "67")}


def test_check_outputs_area_figures_prose(tmp_path, monkeypatch):
    from biomech import papers
    from biomech.check import outputs as O

    out = _export(tmp_path, ["0.13"])
    ps = SimpleNamespace(name="paper_x", targets={"default": SimpleNamespace(out_dir=out)})
    monkeypatch.setattr(papers, "study_paper_sets", lambda src: [ps])
    rep = O.Report("s")
    O.check_figure_numbers(rep, SimpleNamespace(config=SimpleNamespace(source=None)))
    assert [(i.area, i.status) for i in rep.items] == [("figures-prose", "fail")]
    assert "rounded differently" in rep.items[0].detail


def test_typed_numbers_skip_the_preamble_of_a_root_file(tmp_path):
    f = tmp_path / "root.tex"
    f.write_text("\\documentclass[10pt]{article}\n\\newenvironment{x}[1]{}{}\n"
                 "\\begin{document}\nA gap of 9.5 s and \\colfill{9.5pt}.\n\\end{document}\n7\n")
    got = [(i.line, i.number) for i in T.typed_numbers([f]) if i.kind == "typed"]
    assert got == [(4, "9.5")]


def test_float_noise_at_a_tie_rounds_like_the_tie():
    """100 * 0.665 = 66.50000000000001: the tie rounds half to even on every path (a table
    printed 67 where the macro printed 66, figures-prose check of 2026-11-25)."""
    from biomech.viz.numfmt import fmt_value

    assert fmt_value(100 * 0.665, ".0f") == fmt_value(66.5, ".0f") == "66"
    assert fmt_value(0.125 * 10, ".1f") == fmt_value(1.25, ".1f")
    assert fmt_value(66.51, ".0f") == "67"
