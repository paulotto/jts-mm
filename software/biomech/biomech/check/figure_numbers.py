# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Figures and tables against the prose (J32 A5, permanent as J33 B6).

The numbers printed in an export's figures (in-panel text, legend entries, titles, notes,
captions) and table cells are compared with the in-text numbers of the same export
(``numbers.json``). The figures, the tables and ``numbers.tex`` print through one rounding
(:func:`biomech.viz.numfmt.fmt_value`), so the same value at the same decimals must read the
same. Per export target:

Only items that read a macro's source table are compared with it (manifest ``sources``; a
mean of numbers: any operand's source). Numbers of other sources (``derived:``, ``hw:``,
``bench:``, parameters) have no item link and are not compared (``n_linked`` counts the
compared ones): ties such as 10.5 are common, and a number of an unrelated item on the tie of a
macro is no evidence.

An item that prints the macro's text has its counterpart; other numbers near it are other
values and are not reported. A printed number that is the exact text of another macro the item
reads is that macro's value and is not reported against a third macro either (2026-11-26: the
X3 figure prints the offline chance 67 % of ``xThreeChanceChewing``, 66.78, which lies on the
tie of the stream chance ``xFourChanceChewing``, 66.5 printed 66).

* **mismatch** (fails): a printed number with the decimals of a macro that is a valid rounding
  of the macro's value (within half a unit of the last digit) but differs from the macro's
  text -- the same number rounded two ways (a value on a rounding tie printed by another
  formatter);
* **near miss** (warns): the item prints no exact counterpart of the macro but a number with
  its decimals within one unit of the last digit of its value -- possibly the same quantity
  from another statistic or value; review it;
* **counterparts**: the macros whose text an item reading their source prints (informative).

Axis tick labels are not read (axis values, not results); cited numbers are skipped (another
study's export). The manual review of the hand-made tables of a manuscript stays manual (A5).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

from biomech.viz.numfmt import decimals_of, fmt_value, parse_printed

# reader-facing text slots of a serialized spec (spec.json / table json); "ticklabels" excluded
TEXT_KEYS = ("title", "caption", "notes", "note", "label", "text", "header", "group")


@dataclass(frozen=True)
class FigureNumberIssue:
    kind: str            # "mismatch" | "near_miss"
    item: str            # paper label (or item id)
    macro: str           # \numX
    macro_text: str
    printed: str
    where: str           # the text it was printed in (shortened)

    def __str__(self) -> str:
        what = "rounded differently from" if self.kind == "mismatch" else "near"
        return (f"{self.item}: printed {self.printed!r} {what} {self.macro} = "
                f"{self.macro_text!r} (in: {self.where})")


def _strings(node: Any, key: str = "") -> Iterator[str]:
    """The reader-facing strings of a serialized spec node (``TEXT_KEYS``; table rows)."""
    if isinstance(node, dict):
        if "$array" in node or "$tuple" in node:
            if "$tuple" in node and key in TEXT_KEYS:
                for v in node["$tuple"]:
                    if isinstance(v, str):
                        yield v
            return
        for k, v in node.items():
            if k == "ticklabels" or k == "meta":
                continue
            if k == "rows" and isinstance(v, list):          # table cells
                for r in v:
                    if isinstance(r, dict):
                        for c in r.values():
                            if isinstance(c, (str, int, float)) and not isinstance(c, bool):
                                yield str(c)
                continue
            if k in TEXT_KEYS and isinstance(v, str):
                yield v
            elif k in TEXT_KEYS and isinstance(v, list):
                yield from (s for s in v if isinstance(s, str))
            else:
                yield from _strings(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from _strings(v, key)


def item_texts(out_dir: str | Path, item: dict[str, Any]) -> list[str]:
    """Every reader-facing string of one manifest item: its captions and the texts of its
    serialized spec (figure ``spec.json`` or table ``.json``), tick labels left out."""
    out_dir = Path(out_dir)
    texts = [str(item.get(k) or "") for k in ("caption", "caption_latex")]
    for rel in item.get("files") or {}:
        p = out_dir / rel
        if not (rel.endswith("/spec.json") or (rel.startswith("tables/")
                                               and rel.endswith(".json"))):
            continue
        if not p.is_file():
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        texts += list(_strings(d.get("figure") or d.get("table") or {}))
    return [t for t in texts if t]


def _numeric(entry: dict[str, Any]) -> float | None:
    v = entry.get("value")
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v) if math.isfinite(float(v)) else None


def _sources(entry: dict[str, Any], numbers: dict[str, dict[str, Any]]) -> set[str]:
    if entry.get("mean_of"):
        return {str(numbers[k].get("source")) for k in entry["mean_of"] if k in numbers}
    return {str(entry.get("source") or "")}


def figure_number_issues(out_dir: str | Path) -> dict[str, Any]:
    """The A5 cross-check of one export folder (``manifest.json`` + ``numbers.json``):
    ``issues`` (:class:`FigureNumberIssue`), ``counterparts`` (macro -> items that print
    it), ``n_numbers`` (numeric in-text numbers compared) and ``n_items``."""
    out_dir = Path(out_dir)
    man = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    numbers = (json.loads((out_dir / "numbers.json").read_text(encoding="utf-8"))
               .get("numbers") or {}) if (out_dir / "numbers.json").is_file() else {}
    macros = []
    for k, e in numbers.items():
        val = _numeric(e)
        text = str(e.get("text") or "")
        if val is None or not text or not text.lstrip("-").replace(".", "").isdigit():
            continue                                  # text values, "< 0.001", "--"
        macros.append((k, e, val, text, decimals_of(text), _sources(e, numbers)))
    issues: list[FigureNumberIssue] = []
    seen: set[tuple[str, str, str, str]] = set()
    counterparts: dict[str, list[str]] = {}
    for item in man.get("items") or []:
        label = str(item.get("label") or item.get("id"))
        srcs = set(item.get("sources") or [])
        printed: list[tuple[float, int, str, str]] = []
        for t in item_texts(out_dir, item):
            printed += [(v, d, tok, t) for v, d, tok in parse_printed(t)]
        if not printed:
            continue
        # printed numbers that are exactly the text of a macro this item reads: explained
        explained = {(tok, d) for v, d, tok, _t in printed for _k, _e, _v, text, dec, msrc in macros
                     if d == dec and msrc & srcs and fmt_value(v, dec) == text}
        for k, e, val, text, dec, msrc in macros:
            same_dec = [(v, tok, t) for v, d, tok, t in printed if d == dec]
            if not same_dec:
                continue
            exact = [tok for v, tok, t in same_dec if fmt_value(v, dec) == text]
            linked = bool(msrc & srcs)
            if exact and linked:
                counterparts.setdefault(k, []).append(label)
            if not linked or exact:            # the item prints the macro's text: other
                continue                        #   numbers near it are other values
            ulp = 10.0 ** -dec
            for v, tok, t in same_dec:
                if fmt_value(v, dec) == text or (tok, dec) in explained:
                    continue
                short = t if len(t) <= 80 else t[:77] + "..."
                if abs(v - val) <= 0.5 * ulp * (1 + 1e-9):
                    kind = "mismatch"
                elif abs(v - val) < ulp:
                    kind = "near_miss"
                else:
                    continue
                key = (kind, label, k, tok)
                if key not in seen:
                    seen.add(key)
                    issues.append(FigureNumberIssue(kind, label, e.get("macro", k), text, tok,
                                                    short))
    return {"issues": issues, "counterparts": counterparts, "n_numbers": len(macros),
            "n_linked": len({k for k, *_r in macros for it in man.get("items") or []
                             if _r[-1] & set(it.get("sources") or [])}),
            "n_items": len(man.get("items") or [])}
