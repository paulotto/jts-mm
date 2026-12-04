# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Per-unit comparison of two result stores (every stage, participant and cohort unit).

``biomech compare`` covers cohort tables only; this walks ``<old>/cache`` and ``<new>/cache``
and reports, per stage / table / column: tables or columns added or removed, and for numeric
columns the number of values compared, how many differ (|diff| > atol + rtol |old|) and the
largest difference. Rows are aligned on the text/bool columns (plus ``pid``); duplicate keys
are aligned by order within the key.

    python compare_units.py OLD_STORE NEW_STORE --out summary.csv [--detail detail.csv]
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd


def _keys(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns
            if df[c].dtype == object or str(df[c].dtype) in ("bool", "category", "string")]


def _align(a: pd.DataFrame, b: pd.DataFrame, keys: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    if not keys:
        n = min(len(a), len(b))
        m = pd.concat([a.iloc[:n].reset_index(drop=True),
                       b.iloc[:n].reset_index(drop=True).add_suffix("__new")], axis=1)
        return m, m
    a = a.copy(); b = b.copy()
    for d in (a, b):
        for k in keys:
            d[k] = d[k].astype(str)
        d["_occ"] = d.groupby(keys, sort=False).cumcount()
    m = a.merge(b, on=keys + ["_occ"], how="inner", suffixes=("", "__new"))
    return m, m


def compare(old: Path, new: Path, rtol: float, atol: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, detail = [], []
    oc, nc = old / "cache", new / "cache"
    stages = sorted({p.name for p in oc.iterdir() if p.is_dir()}
                    | {p.name for p in nc.iterdir() if p.is_dir()})
    for st in stages:
        units = sorted({p.name for p in (oc / st).glob("*") if p.is_dir()}
                       | {p.name for p in (nc / st).glob("*") if p.is_dir()})
        for u in units:
            fo = {p.stem: p for p in (oc / st / u).glob("*.parquet")}
            fn = {p.stem: p for p in (nc / st / u).glob("*.parquet")}
            for t in sorted(set(fo) | set(fn)):
                if t not in fn:
                    rows.append({"stage": st, "table": t, "unit": u, "column": "",
                                 "status": "table removed"}); continue
                if t not in fo:
                    rows.append({"stage": st, "table": t, "unit": u, "column": "",
                                 "status": "table added"}); continue
                a, b = pd.read_parquet(fo[t]), pd.read_parquet(fn[t])
                for c in sorted(set(a.columns) ^ set(b.columns)):
                    rows.append({"stage": st, "table": t, "unit": u, "column": c,
                                 "status": "column added" if c in b else "column removed"})
                common = [c for c in a.columns if c in b.columns]
                keys = [k for k in _keys(a[common]) if k in _keys(b[common])]
                m, _ = _align(a[common], b[common], keys)
                if len(a) != len(b):
                    rows.append({"stage": st, "table": t, "unit": u, "column": "",
                                 "status": f"rows {len(a)} -> {len(b)} ({len(m)} matched)"})
                for c in common:
                    if c in keys or c == "_occ":
                        continue
                    x = pd.to_numeric(m[c], errors="coerce").to_numpy(float)
                    y = pd.to_numeric(m[f"{c}__new"], errors="coerce").to_numpy(float)
                    both = np.isfinite(x) & np.isfinite(y)
                    nan_change = int(np.sum(np.isfinite(x) != np.isfinite(y)))
                    d = np.abs(x - y)
                    bad = both & (d > atol + rtol * np.abs(x))
                    n_bad = int(bad.sum()) + nan_change
                    rows.append({"stage": st, "table": t, "unit": u, "column": c,
                                 "status": "differs" if n_bad else "same",
                                 "n": int(both.sum()), "n_differ": n_bad,
                                 "nan_changed": nan_change,
                                 "max_abs_diff": float(np.nanmax(d[both])) if both.any() else np.nan})
                    for i in np.flatnonzero(bad)[:50]:
                        detail.append({"stage": st, "table": t, "unit": u, "column": c,
                                       "key": "|".join(f"{k}={m[k].iloc[i]}" for k in keys),
                                       "old": x[i], "new": y[i]})
    return pd.DataFrame(rows), pd.DataFrame(detail)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("old", type=Path)
    ap.add_argument("new", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--detail", type=Path)
    ap.add_argument("--rtol", type=float, default=1e-6)
    ap.add_argument("--atol", type=float, default=1e-9)
    a = ap.parse_args()
    s, d = compare(a.old, a.new, a.rtol, a.atol)
    s.to_csv(a.out, index=False)
    if a.detail is not None:
        d.to_csv(a.detail, index=False)
    g = s[s.status != "same"].groupby(["stage", "table", "status"]).size()
    print(g.to_string() if len(g) else "no differences")


if __name__ == "__main__":
    main()
