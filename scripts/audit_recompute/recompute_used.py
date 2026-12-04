#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Independent check of every macro a manuscript uses (J32 A3).

For each key the manuscript uses (``paper_macros.inventory``), two checks:

* **transport**: the declaration (source, filter, aggregation, column, scale, format) is
  re-applied here in plain pandas to the frozen store and must reproduce the value, interval,
  n and text of the export's ``numbers.json`` (this checks the number resolver itself). Only
  for ``derived:`` sources is the frame taken from ``biomech.viz.derived`` (the transport
  check then covers filter, aggregation and format; the derived table itself is recomputed by
  a recipe).
* **recompute**: an independent re-derivation of the statistic from the stored
  per-participant values (``recipes/<family>.py``, the earlier ``recompute.py``), or
  NO-RECOMPUTE-NEEDED with its reason (``recompute_map.yaml``).

Status per key: PASS / PASS-MC (an independent bootstrap interval within 15 % of the stored
width) / PASS-SEED42 (J32.2: a listed seed-sensitive interval, reproduced exactly with
the study seed by an independent implementation) / NO-RECOMPUTE-NEEDED / FAIL / TODO (no recipe yet; not allowed for JNER and ICORR
at the end of J32). Output ``<store>/audit/recompute_used_<snapshot>_<paper>.csv`` (one row
per key) and ``..._detail.csv``; exit 1 on FAIL (``--strict``: also on TODO).

    software/jtsmm/.venv/bin/python scripts/audit_recompute/recompute_used.py --paper jner
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import math
import re
import sys
import traceback
import warnings
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

import _pins  # noqa: E402
from paper_macros import inventory  # noqa: E402
from recipes._common import ATOL, Recorder, rel_diff  # noqa: E402

PAPER_SET = {   # paper -> (study, numbers yaml, export folder, snapshot, variant)
    "jner": ("icorr2027", "experiments/dataset_study/numbers_dataset.yaml",
             "data/analysis/icorr2027/paper_dataset/journal", _pins.dataset_paper(), "reporting_population"),
    "icorr": ("icorr2027", "experiments/dataset_study/numbers_dataset.yaml",
              "data/analysis/icorr2027/paper_camerafree/conference", _pins.dataset_paper(), "reporting_population"),
    "sensors": ("jtsmm_validation", "experiments/jtsmm_validation/numbers_systems.yaml",
                "data/analysis/jtsmm_validation/paper_systems", _pins.systems(), None),
}
TRANSPORT_RTOL = 1e-9
_P_COL = re.compile(r"^p(?:_|$)")


# ---------------------------------------------------------------------------------------------
# contexts and declarations
# ---------------------------------------------------------------------------------------------
def make_ctx(study: str, snapshot: str, variant: str | None) -> Any:
    from biomech.config import load_config
    from biomech.io.context import DataContext
    from biomech.sensitivity import store_config

    cfg = store_config(load_config(_pins.study_yaml(study)), variant,
                       snapshot)
    return DataContext(cfg)


def snapshot_dir(study: str, snapshot: str, variant: str | None) -> Path:
    base = REPO / "data/analysis" / study
    return (base / "sensitivity" / variant / "snapshots" / snapshot if variant
            else base / "snapshots" / snapshot)


def declarations(numbers_yaml: Path) -> tuple[dict[str, dict], dict[str, dict]]:
    """Own declarations and cited ones (key -> declaration incl. the group's study and
    snapshot), read with plain yaml."""
    doc = yaml.safe_load(numbers_yaml.read_text(encoding="utf-8")) or {}
    own = {k: dict(v) for k, v in doc.items() if k != "cite"}
    cited: dict[str, dict] = {}
    for group, g in (doc.get("cite") or {}).items():
        reuse = {}
        if g.get("from"):
            reuse = yaml.safe_load((numbers_yaml.parent / g["from"]).read_text()) or {}
        for k, v in (g.get("numbers") or {}).items():
            d = dict(reuse[k]) if (v == "same" or (isinstance(v, dict) and v.get("same"))) \
                else dict(v)
            if isinstance(v, dict):
                d.update({kk: vv for kk, vv in v.items() if kk != "same"})
            # the study id of the cited study file (its folder may differ: J40.1 moved the
            # dataset study icorr2027 to experiments/dataset_study)
            sy = (numbers_yaml.parent / g["study"]).resolve()
            d["_study"] = str((yaml.safe_load(sy.read_text(encoding="utf-8")) or {}).get("study")
                              or sy.parent.name)
            d["_snapshot"] = g["snapshot"]
            d["_variant"] = g.get("variant")
            cited[k] = d
    return own, cited


# ---------------------------------------------------------------------------------------------
# transport check (own re-implementation of select / aggregate / format)
# ---------------------------------------------------------------------------------------------
def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def _walk(node: Any, parts: list[str]) -> Any:
    """Own walk of a dotted path (dict key, also as int; list index; attribute; keyword default
    of a function), independent of ``biomech.viz.numbers._walk``."""
    import inspect

    for part in parts:
        if isinstance(node, dict):
            node = node[part] if part in node else node[int(part)]
        elif isinstance(node, (list, tuple)):
            node = node[int(part)]
        elif hasattr(node, part):
            node = getattr(node, part)
        elif callable(node):
            default = inspect.signature(node).parameters[part].default
            if default is inspect.Parameter.empty:
                raise KeyError(f"{part!r} has no default")
            node = default
        else:
            raise KeyError(part)
    return node


def frame(ctx: Any, source: str, snap_cfg: dict,
          provenance: dict | None = None) -> tuple[Any, str]:
    stage, table = source.split(":", 1)
    if stage == "const":
        mod, attr = table.split(":", 1)
        return _walk(importlib.import_module(mod), attr.split(".")), "code constant (import)"
    if stage == "prov":
        if provenance is None:
            raise ValueError("prov: source without the export's provenance")
        return _walk(provenance, table.split(".")), "provenance of numbers.json"
    if stage == "config":
        node: Any = snap_cfg
        for part in table.split("."):
            node = node[int(part)] if isinstance(node, list) else node[part]
        return node, "frozen config of the snapshot"
    if stage == "bom":
        # own re-sum of hardware/bom/bom.yaml (not biomech.hwbom): one row per group
        import yaml

        p = REPO / "hardware" / "bom" / "bom.yaml"
        rows = []
        for g in yaml.safe_load(p.read_text(encoding="utf-8"))["groups"]:
            lo = hi = 0.0
            miss = 0
            for it in g["items"]:
                u = it["unit"]
                if u is None:
                    miss += 1
                    continue
                a, b = (u, u) if not isinstance(u, list) else (u[0], u[1])
                if not it.get("optional", False):
                    lo += it["qty"] * a
                hi += it["qty"] * b
            rows.append({"group_id": g["id"], "cost_min": lo, "cost_max": hi, "n_missing": miss})
        if table != "groups":
            raise ValueError(f"bom:{table}: the transport re-sums only bom:groups")
        return pd.DataFrame(rows), f"{p.relative_to(REPO)} sha256 {_sha(p)}"
    if stage in ("hw", "bench"):
        p = REPO / "hardware" / ("mechanical" if stage == "hw" else "bench") / "tables" / \
            f"{table}.csv"
        return pd.read_csv(p), f"{p.relative_to(REPO)} sha256 {_sha(p)}"
    if stage == "sensitivity":
        from biomech.sensitivity import comparison_path

        p = comparison_path(ctx.config, table)
        df = pd.read_parquet(p)
        parts = df["key"].astype(str).str.split("|")
        keyed = pd.DataFrame([dict(x.split("=", 1) for x in row if "=" in x) for row in parts],
                             index=df.index)
        return pd.concat([df, keyed.add_prefix("@")], axis=1), f"{p.name} sha256 {_sha(p)}"
    if stage == "derived":
        from biomech.viz import derived   # transport only: the frame, not its recompute

        return derived.table(ctx, table), "derived frame (biomech.viz.derived)"
    return ctx.table(stage, table), "store table"


def _filter(df: pd.DataFrame, filt: dict) -> pd.DataFrame:
    sel = df
    for c, v in (filt or {}).items():
        sel = sel[sel[c].isin(v)] if isinstance(v, list) else sel[sel[c] == v]
    return sel


def _fmt(v: float, fmt: str) -> str:
    if isinstance(v, float) and math.isnan(v):
        return "--"
    t = format(int(round(v)), fmt) if fmt.endswith("d") else format(float(v), fmt)
    if t.startswith("-") and not t.strip("-0."):
        t = t[1:]
    return t


def _text(col: str, v: float, fmt: str) -> str:
    t = _fmt(v, fmt)
    if _P_COL.match(col) and fmt.startswith(".") and fmt.endswith("f") and np.isfinite(v) \
            and v >= 0 and t.strip("0.") == "":
        dec = int(fmt[1:-1] or 0)
        if dec > 0:
            return "< " + format(10.0 ** -dec, f".{dec}f")
    return t


def transport(key: str, d: dict, entry: dict, ctx: Any, snap_cfg: dict,
              numbers: dict, provenance: dict | None = None) -> list[dict]:
    """Rows comparing the re-applied declaration with the export entry."""
    rows: list[dict] = []

    def add(part: str, exp: Any, got: Any, note: str = "") -> None:
        if isinstance(exp, str) or isinstance(got, str):
            st = "PASS" if str(exp) == str(got) else "FAIL"
            rows.append({"key": key, "part": part, "pipeline": exp, "recomputed": got,
                         "rel_diff": math.nan, "status": st, "module": "transport",
                         "note": note})
            return
        e, g = _num(exp), _num(got)
        ok = (not np.isfinite(e) and not np.isfinite(g)) or \
            (np.isfinite(e) and np.isfinite(g) and rel_diff(e, g) <= TRANSPORT_RTOL)
        rows.append({"key": key, "part": part, "pipeline": e, "recomputed": g,
                     "rel_diff": rel_diff(e, g), "status": "PASS" if ok else "FAIL",
                     "module": "transport", "note": note})

    if d.get("mean_of"):
        ops = [numbers[k]["value"] for k in d["mean_of"]]
        val = float(np.mean(ops))
        add("t_value", entry.get("value"), val, "mean_of " + ",".join(d["mean_of"]))
        fmt = str(d.get("fmt") or "")
        if fmt:
            add("t_text", entry.get("text"), _fmt(val, fmt))
        return rows
    df, how = frame(ctx, str(d["source"]), snap_cfg, provenance)
    if str(d["source"]).split(":", 1)[0] in ("config", "const", "prov"):
        # a single parameter value: text as is (``chars``), else number x scale, default
        # format ".0f" for whole numbers and "g" otherwise (B5 const:/prov: transport)
        if isinstance(df, (str, bool)):
            df = str(df)[: int(d["chars"])] if d.get("chars") is not None else str(df)
        val = float(df) * float(d.get("scale", 1.0)) if not isinstance(df, str) else df
        add("t_value", entry.get("value"), val, how)
        if not isinstance(val, str):
            fmt = str(d.get("fmt") or ("g" if not float(val).is_integer() else ".0f"))
            add("t_text", entry.get("text"), _fmt(val, fmt), how)
        return rows
    col = str(d["column"])
    filt = d.get("filter") or {}
    sel = _filter(df, filt)
    if d.get("agg"):
        x = pd.to_numeric(sel[col], errors="coerce")
        agg = str(d["agg"])
        if sel.empty and agg == "count" and d.get("allow_empty"):
            val = 0.0
        else:
            xs = x.dropna().astype(float)
            val = {"median": lambda: float(np.median(xs)), "mean": lambda: float(xs.mean()),
                   "sum": lambda: float(xs.sum()), "count": lambda: float(xs.size),
                   "max": lambda: float(xs.max()), "min": lambda: float(xs.min()),
                   "q1": lambda: float(np.percentile(xs, 25)),
                   "q3": lambda: float(np.percentile(xs, 75))}[agg]()
        n_rows = int(x.notna().sum())
        n_def = int(sel.loc[x.notna(), "pid"].nunique()) if "pid" in sel.columns else n_rows
        row = None
    else:
        if len(sel) != 1:
            add("t_value", entry.get("value"), math.nan,
                f"filter selects {len(sel)} rows ({how})")
            return rows
        row = sel.iloc[0]
        val = row[col]
        n_def = None
    if isinstance(val, str):
        add("t_value", entry.get("value"), val, how)
        return rows
    scale = float(d.get("scale", 1.0))
    val = float(val) * scale
    add("t_value", entry.get("value"), val, how)
    fmt = d.get("fmt")
    if fmt is None:
        from biomech import catalog
        fmt = f".{catalog.get(col).decimals}f"
    fmt = str(fmt)
    if fmt != "req":
        add("t_text", entry.get("text"), _text(col, val, fmt))
    if d.get("ci") and row is not None:
        lo, hi = (float(row[c]) * scale for c in d["ci"])
        ci = entry.get("ci") or [math.nan, math.nan]
        add("t_ci_lo", ci[0], lo)
        add("t_ci_hi", ci[1], hi)
    nd = d.get("n")
    if isinstance(nd, bool):
        n = None
    elif isinstance(nd, int):
        n = nd
    elif isinstance(nd, dict):
        n = int(sel[str(nd["distinct"])].nunique())
    elif nd and row is not None and nd in row.index and row[nd] == row[nd]:
        n = int(row[nd])
    elif not nd and d.get("agg"):
        n = n_def
    else:
        n = None
    if entry.get("n") is not None or n is not None:
        add("t_n", entry.get("n"), n)
    return rows


def _num(x: Any) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return math.nan


# ---------------------------------------------------------------------------------------------
# recipes
# ---------------------------------------------------------------------------------------------
def recipe_modules() -> list[Any]:
    mods = []
    for p in sorted((HERE / "recipes").glob("*.py")):
        if p.stem.startswith("_"):
            continue
        mods.append(importlib.import_module(f"recipes.{p.stem}"))
    return mods


def run_recipes(ctx: Any, numbers: dict, keys: set[str], only: str | None) -> list[dict]:
    rows: list[dict] = []
    for m in recipe_modules():
        name = m.__name__.split(".")[-1]
        if only and name != only:
            continue
        mk = set(getattr(m, "KEYS", ()))
        if not (mk & keys):
            continue
        R = Recorder(numbers, name, snapshot=getattr(ctx.config, "snapshot", None))
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                m.run(ctx, R)
        except Exception as exc:  # noqa: BLE001 -- report, do not stop
            rows.append({"key": f"{name}.error", "part": "error", "pipeline": math.nan,
                         "recomputed": math.nan, "rel_diff": math.nan, "status": "FAIL",
                         "module": name,
                         "note": f"{type(exc).__name__}: {exc}"[:300]})
            traceback.print_exc()
        rows += [r for r in R.rows if r["key"] in keys]
    return rows


def legacy_rows(ctx: Any, numbers: dict, keys: set[str], study: str) -> list[dict]:
    """The earlier audit (recompute.py), its macro rows for the used keys."""
    import recompute as rc

    a = rc.Audit(numbers)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        (rc.run_dataset if study == "icorr2027" else rc.run_validation)(ctx, a)
    out = []
    for r in a.rows:
        if r["key"] in keys and r["status"] in ("PASS", "FAIL"):
            out.append({**r, "part": "value", "module": "recompute.py"})
    return out


# ---------------------------------------------------------------------------------------------
def key_status(key: str, entry: dict, rows: list[dict], reason: str | None,
               seed_note: str | None = None) -> tuple[str, str, str]:
    t = [r for r in rows if r["module"] == "transport"]
    t_status = "FAIL" if any(r["status"] == "FAIL" for r in t) else ("PASS" if t else "MISSING")
    rc = [r for r in rows if r["module"] != "transport"]
    fails = [r for r in rc if r["status"] == "FAIL"]
    if fails:
        # J32.2: an interval end outside the 15 % band counts as PASS-SEED42 only for a key
        # listed as seed-sensitive, when every failing part is an interval end and the recipe
        # reproduced the stored interval exactly with the study seed
        seed_ok = any(r["part"] == "ci_study_seed" and "equals the stored" in str(r["note"])
                      for r in rc)
        if seed_note and seed_ok and all(r["part"] in ("ci_lo", "ci_hi") for r in fails):
            return t_status, "PASS-SEED42", seed_note
        return t_status, "FAIL", "; ".join(sorted({r["module"] for r in rc}))
    parts = {r["part"] for r in rc if r["status"] in ("PASS", "PASS-MC")}
    if reason and "value" not in parts:
        return t_status, "NO-RECOMPUTE-NEEDED", reason
    recipe_reason = "; ".join(str(r["note"]) for r in rc
                              if r["status"] == "NO-RECOMPUTE-NEEDED")
    if "value" not in parts:
        if recipe_reason:
            return t_status, "NO-RECOMPUTE-NEEDED", recipe_reason
        return t_status, "TODO", "no recipe for the value"
    missing = []
    if entry.get("ci") is not None and not {"ci_lo", "ci_hi"} <= parts:
        missing.append("ci")
    if entry.get("n") is not None and "n" not in parts and not any(
            r["module"] == "recompute.py" for r in rc):
        missing.append("n")
    mods = "; ".join(sorted({r["module"] for r in rc}))
    if missing:
        return t_status, "TODO", f"{mods}: not recomputed: {', '.join(missing)}"
    mc = any(r["status"] == "PASS-MC" for r in rc)
    return t_status, "PASS-MC" if mc else "PASS", mods


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--paper", required=True, choices=sorted(PAPER_SET))
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--only", default=None, help="run only this recipe module (development)")
    ap.add_argument("--no-legacy", action="store_true", help="skip recompute.py (faster)")
    ap.add_argument("--strict", action="store_true", help="exit 1 also on TODO")
    ap.add_argument("--summary", action="store_true",
                    help="print one line (keys, recompute FAIL / TODO, transport FAIL) only")
    a = ap.parse_args(argv)

    study, nyaml, export, snap, variant = PAPER_SET[a.paper]
    inv = inventory(a.paper)
    used = inv["keys"]
    doc = json.loads((REPO / export / "numbers.json").read_text())
    numbers = dict(doc["numbers"])
    cited_nums = dict(doc.get("cited") or {})
    own_decl, cited_decl = declarations(REPO / nyaml)
    rmap = yaml.safe_load((HERE / "recompute_map.yaml").read_text()) or {}
    reasons = {k: str(v) for k, v in (rmap.get("no_recompute") or {}).items()}
    seed_sensitive = {k: str(v) for k, v in (rmap.get("seed_sensitive") or {}).items()}

    ctx = make_ctx(study, snap, variant)
    snap_cfg = json.loads((snapshot_dir(study, snap, variant) / "snapshot.json").read_text())[
        "config"]
    rows: list[dict] = []
    own_keys = {k for k, e in used.items() if e["origin"] == "own"}
    cited_keys = {k for k, e in used.items() if e["origin"] == "cited"}
    for k in sorted(own_keys):
        try:
            rows += transport(k, own_decl[k], numbers[k], ctx, snap_cfg, numbers,
                               doc.get("provenance"))
        except Exception as exc:  # noqa: BLE001
            rows.append({"key": k, "part": "t_value", "pipeline": math.nan,
                         "recomputed": math.nan, "rel_diff": math.nan, "status": "FAIL",
                         "module": "transport", "note": f"{type(exc).__name__}: {exc}"[:200]})
    if not a.only:
        if not a.no_legacy:
            rows += legacy_rows(ctx, numbers, own_keys, study)
    rows += run_recipes(ctx, {**numbers}, own_keys, a.only)
    # cited numbers: transport and recompute against the cited study's snapshot
    if cited_keys:
        groups: dict[tuple, list[str]] = {}
        for k in cited_keys:
            d = cited_decl[k]
            groups.setdefault((d["_study"], d["_snapshot"], d["_variant"]), []).append(k)
        for (cs, csnap, cvar), ks in groups.items():
            cctx = make_ctx(cs, csnap, cvar)
            ccfg = json.loads((snapshot_dir(cs, csnap, cvar) / "snapshot.json").read_text())[
                "config"]
            for k in sorted(ks):
                try:
                    rows += transport(k, cited_decl[k], cited_nums[k], cctx, ccfg, cited_nums)
                except Exception as exc:  # noqa: BLE001
                    rows.append({"key": k, "part": "t_value", "pipeline": math.nan,
                                 "recomputed": math.nan, "rel_diff": math.nan,
                                 "status": "FAIL", "module": "transport",
                                 "note": f"{type(exc).__name__}: {exc}"[:200]})
            if not a.only and not a.no_legacy:
                rows += legacy_rows(cctx, cited_nums, set(ks), cs)
            rows += run_recipes(cctx, cited_nums, set(ks), a.only)

    det = pd.DataFrame(rows, columns=["key", "part", "pipeline", "recomputed", "rel_diff",
                                      "status", "module", "note"])
    out_rows = []
    for k in sorted(used):
        entry = numbers.get(k) or cited_nums.get(k) or {}
        kr = [r for r in rows if r["key"] == k]
        reason = reasons.get(k)
        src = str(used[k]["source"])
        kind = src.split(":", 1)[0]
        if reason is None and kind in ("const", "prov", "config"):
            # J33 B5: a code constant, a provenance value or a frozen config value is not a
            # statistic; the transport check imports / reads it independently of the resolver
            # (frame()), and that is the whole check
            what = {"const": "code constant", "prov": "export provenance",
                    "config": "frozen study configuration value"}[kind]
            reason = f"{what} {src.split(':', 1)[1]}; transport reads it independently"
        t_st, st, how = key_status(k, entry, kr, reason, seed_sensitive.get(k))
        out_rows.append({"key": k, "origin": used[k]["origin"], "source": used[k]["source"],
                         "transport": t_st, "recompute": st, "how": how,
                         "macros": ";".join(sorted(used[k]["macros"]))})
    keyed = pd.DataFrame(out_rows)
    store = snapshot_dir(study, snap, variant).parents[1]
    out = a.out or (store / "audit" / f"recompute_used_{snap}_{a.paper}.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    keyed.to_csv(out, index=False)
    det.to_csv(out.with_name(out.stem + "_detail.csv"), index=False, float_format="%.10g")
    tc = keyed.transport.value_counts().to_dict()
    rcnt = keyed.recompute.value_counts().to_dict()
    fail = (keyed.recompute == "FAIL").any() or (keyed.transport == "FAIL").any()
    todo = (keyed.recompute == "TODO").any()
    if a.summary:
        print(f"{a.paper}: {len(keyed)} macros; recompute FAIL {rcnt.get('FAIL', 0)}, "
              f"TODO {rcnt.get('TODO', 0)}; transport FAIL {tc.get('FAIL', 0)} "
              f"({out.name})")
        return 1 if fail or (a.strict and todo) else 0
    print(f"{out}: {len(keyed)} keys; transport {tc}; recompute {rcnt}")
    bad = keyed[(keyed.transport != "PASS") | (keyed.recompute == "FAIL")]
    if len(bad):
        with pd.option_context("display.width", 220, "display.max_colwidth", 80):
            print(bad[["key", "source", "transport", "recompute", "how"]].to_string(index=False))
        fails = det[det.status == "FAIL"]
        with pd.option_context("display.width", 220, "display.max_colwidth", 90):
            print(fails.head(60).to_string(index=False))
    return 1 if fail or (a.strict and todo) else 0


if __name__ == "__main__":
    raise SystemExit(main())
