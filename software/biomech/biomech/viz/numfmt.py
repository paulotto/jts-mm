# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""One rounding for every printed number (J33 B6).

A value printed in a figure label, a table cell and an in-text macro (``numbers.tex``) must
read the same when it is the same number at the same decimals. :func:`fmt_value` is the one
place that turns a float into text: the numbers resolver (:mod:`biomech.viz.numbers`), the
catalog rounding of the views (:func:`biomech.viz.views.vocab.fmt`) and the table helpers of
the systems-paper views use it. Rules:

* ``spec`` is a Python format (``".1f"``, ``".0f"``, ``"d"``, ``"g"``) or an int (decimals);
* ``"d"`` rounds to the nearest integer first (``round``: half to even, as ``format``);
* float noise is removed before rounding (the value is rounded to 9 decimals first), so a tie
  reached by arithmetic (``100 * 0.665`` = 66.50000000000001) rounds like the tie it is
  (half to even: ``"66"``) on every path (2026-11-25: a table printed 67, the macro 66);
* a value that rounds to zero prints without a sign (``-0.04`` at one decimal -> ``"0.0"``);
* NaN prints as ``nan`` (``"--"`` by default; tables pass their own dash).

:func:`parse_printed` reads a printed number back (``"−1.5"``, ``"1,234"``, ``"< 0.001"``) with
its decimals, for the figure-against-prose check (:mod:`biomech.check.figure_numbers`).
"""

from __future__ import annotations

import math
import re
from typing import Any

UNDEFINED = "--"


def spec_of(decimals_or_spec: int | str) -> str:
    """A format spec from decimals (``1`` -> ``".1f"``) or a spec given as is."""
    if isinstance(decimals_or_spec, bool):
        raise TypeError("decimals must be an int or a format spec, not a bool")
    if isinstance(decimals_or_spec, int):
        return f".{max(0, decimals_or_spec)}f"
    return str(decimals_or_spec)


def fmt_value(v: Any, spec: int | str = ".2f", *, nan: str = UNDEFINED) -> str:
    """``v`` printed with ``spec`` (decimals or a format spec); see the module docstring."""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return nan
    if math.isnan(x):
        return nan
    s = spec_of(spec)
    if math.isfinite(x):
        x = round(x, 9)                     # float noise off: ties stay ties on every path
    t = format(int(round(x)), s) if s.endswith("d") else format(x, s)
    # a value that rounds to zero is printed without a sign ("-0.000" -> "0.000")
    return t[1:] if t.startswith("-") and not t.strip("-0.") else t


def decimals_of(text: str) -> int:
    """Decimals of a printed number (``"1.50"`` -> 2, ``"12"`` -> 0)."""
    t = str(text).strip()
    return len(t.split(".")[1]) if "." in t else 0


_PRINTED_RE = re.compile(r"(?<![\w.])([<>≤≥]\s*)?([-−–]?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?(?![\w])")


def parse_printed(text: str) -> list[tuple[float, int, str]]:
    """Every number printed in ``text``: (value, decimals, printed token). Thousands commas
    are read (``1,234``); a leading Unicode minus or en dash counts as a sign only directly
    before the digits; a comparator (``< 0.001``) keeps the number. Digits inside words
    (``P3``, ``IMX296``) are not numbers."""
    out = []
    for m in _PRINTED_RE.finditer(str(text)):
        sign = "-" if m.group(2) else ""
        whole = m.group(3).replace(",", "")
        frac = m.group(4) or ""
        try:
            val = float(sign + whole + frac)
        except ValueError:
            continue
        out.append((val, len(frac) - 1 if frac else 0, m.group(0).strip()))
    return out
