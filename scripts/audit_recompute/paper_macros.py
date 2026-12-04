#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""The macros a manuscript uses (J32 A3): found by following ``\\input`` /
``\\include`` from its root files (not by scanning the folder), plus the macros inside the
captions and table bodies of the result items it includes.

    python paper_macros.py jner [--out used_macros_jner.json]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

PAPER_ROOT = Path(__import__("os").environ.get("JTSMM_PAPER_ROOT", "paper"))  # folder of the manuscripts
PAPERS: dict[str, tuple[Path, list[str]]] = {
    "jner": (PAPER_ROOT / "Springer/JNER/2026/6ae0b7349cf328e128286e13",
             ["jner_2026_jtsmm_data.tex", "additional_files/af1_supplementary_material.tex"]),
    "icorr": (PAPER_ROOT / "IEEE/ICORR/2027/6af576b41cd3735a37b309f6",
              ["icorr_2027_jtsmm_data.tex"]),
    "sensors": (PAPER_ROOT / "IEEE/Sensors_Journal/2026/6ab1222f0a4a877fcd0876ab",
                ["sensors_journal_2026_jtsmm.tex", "supplementary.tex"]),   # S6 prose since 2026-11-26
}
INPUT = re.compile(r"\\(?:input|include|subfile)\{([^}]+)\}")
MACRO = re.compile(r"\\(num[A-Z][A-Za-z]*)")
LABEL = re.compile(r"\\(?:resultfig|resulttable|resultcaption|afcap|figcaption|figsources)"
                   r"(?:\[[^\]]*\])?\{([A-Za-z]+)\}")
SUFFIX = ("Val", "CI", "N")


def _strip_comment(line: str) -> str:
    return re.sub(r"(?<!\\)%.*", "", line)


def _walk(root: Path, rel: str, seen: set, uses: dict, labels: dict, files: list) -> None:
    f = root / rel
    if f.suffix != ".tex" and not f.exists():
        f = f.with_suffix(".tex")
    if not f.exists() or f in seen:
        if not f.exists():
            print("   missing input:", rel, file=sys.stderr)
        return
    seen.add(f)
    files.append(str(f.relative_to(root)))
    for i, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
        line = _strip_comment(line)
        if any(c in line for c in ("\\newcommand", "\\renewcommand", "\\providecommand")):
            continue
        for m in MACRO.finditer(line):
            uses.setdefault(m.group(1), []).append(f"{f.relative_to(root)}:{i}")
        for m in LABEL.finditer(line):
            labels.setdefault(m.group(1), []).append(f"{f.relative_to(root)}:{i}")
        for m in INPUT.finditer(line):
            t = m.group(1)
            if "results/" in t and ("numbers" in t or "captions" in t or t.endswith("results")
                                    or t.endswith("results/results")):
                continue                    # generated definitions
            for base in (f.parent, root):
                cand = base / t
                if cand.exists() or cand.with_suffix(".tex").exists():
                    c = cand if cand.exists() else cand.with_suffix(".tex")
                    _walk(root, str(c.relative_to(root)), seen, uses, labels, files)
                    break
            else:
                if "#" not in t and "\\" not in t:
                    print("   unresolved input:", t, "in", f.name, file=sys.stderr)


def _base_key(macro: str, defined: dict) -> str | None:
    name = macro[3:]
    key = name[0].lower() + name[1:]
    if key in defined:
        return key
    for s in SUFFIX:
        if name.endswith(s):
            k = name[: -len(s)]
            k = k[0].lower() + k[1:]
            if k in defined:
                return k
    return None


def inventory(paper: str) -> dict[str, Any]:
    root, roots = PAPERS[paper]
    uses: dict = {}
    labels: dict = {}
    files: list = []
    seen: set = set()
    for r in roots:
        _walk(root, r, seen, uses, labels, files)
    nj = json.loads((root / "results/numbers.json").read_text())
    nums = dict(nj["numbers"])
    cited = nj.get("cited") or {}
    defined = {**{k: ("own", d) for k, d in nums.items()},
               **{k: ("cited", d) for k, d in cited.items() if isinstance(d, dict)}}
    caps = dict(re.findall(r"jtsmmcap@([A-Za-z]+)\\endcsname\{(.*)\}\s*$",
                           (root / "results/captions.tex").read_text(), re.M))
    for lab in labels:
        for m in MACRO.finditer(caps.get(lab, "")):
            uses.setdefault(m.group(1), []).append(f"caption:{lab}")
        t = root / "results/tables" / f"{lab}.tex"
        if t.exists():
            for m in MACRO.finditer(t.read_text()):
                uses.setdefault(m.group(1), []).append(f"table:{lab}")
    keys: dict = {}
    undefined: list = []
    for mac, where in sorted(uses.items()):
        k = _base_key(mac, defined)
        if k is None:
            undefined.append(mac)
            continue
        e = keys.setdefault(k, {"origin": defined[k][0], "source": defined[k][1].get("source"),
                                "macros": {}})
        e["macros"][mac] = where
    res = root / "results"
    missing = [lab for lab in labels if not ((res / "figures" / f"{lab}.pdf").exists()
                                             or (res / "tables" / f"{lab}.tex").exists()
                                             or lab in caps)]
    return {"paper": paper, "root": str(root), "files": files, "keys": keys,
            "labels": labels, "undefined": undefined, "labels_missing": missing}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paper", choices=sorted(PAPERS))
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    inv = inventory(a.paper)
    if a.out:
        a.out.write_text(json.dumps(inv, indent=1))
    print(f"{a.paper}: {len(inv['files'])} tex files, {len(inv['keys'])} keys, "
          f"{len(inv['labels'])} result labels; undefined {inv['undefined']}; "
          f"labels without a results file {inv['labels_missing']}")
    return 1 if inv["undefined"] or inv["labels_missing"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
