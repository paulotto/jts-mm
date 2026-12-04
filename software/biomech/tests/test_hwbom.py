# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""The bill of materials loader (hardware/bom/bom.yaml, biomech.hwbom)."""

import math

import pytest

from biomech import hwbom

META = {"currency": "EUR", "vat": "VAT included", "prices_date": "2026", "uncertainty_pct": 20}


def _doc(items, **meta):
    return {"meta": {**META, **meta}, "groups": [{"id": "g", "label": "G", "items": items}]}


def test_sums_ranges_optional_and_missing():
    b = hwbom.parse(_doc([
        {"id": "a", "item": "A", "qty": 2, "unit": 10},
        {"id": "b", "item": "B", "qty": 1, "unit": [5, 9]},
        {"id": "c", "item": "C", "qty": 1, "unit": 25, "optional": True},
        {"id": "d", "item": "D", "qty": 3, "unit": None}]))
    g = b.groups[0]
    assert g.cost() == (25.0, 54.0)          # 20 + 5 ; 20 + 9 + 25
    assert [it.id for it in g.missing()] == ["d"]
    f = hwbom.groups_frame(b)
    assert f.loc[0, "n_missing"] == 1 and not f.loc[0, "complete"]
    it = hwbom.items_frame(b)
    assert math.isnan(it.loc[it.id == "d", "line_min"].iloc[0])


@pytest.mark.parametrize("bad", [
    {"id": "a", "item": "A", "qty": 0, "unit": 1},              # qty not positive
    {"id": "a", "item": "A", "qty": 1, "unit": -1},             # negative price
    {"id": "a", "item": "A", "qty": 1, "unit": [9, 5]},         # range reversed
    {"id": "a", "item": "A", "qty": 1, "unit": "12"},           # price as text
    {"id": "a", "item": "A", "qty": 1, "unit": 1, "optional": "yes"},
    {"id": "a", "item": "A", "qty": 1, "unit": 1, "shielded)": None},   # unquoted comma in YAML
    {"id": "a", "item": "A", "qty": 1},                         # no unit key at all
])
def test_rejects_malformed_items(bad):
    with pytest.raises(ValueError):
        hwbom.parse(_doc([bad]))


def test_rejects_duplicates_and_meta():
    item = {"id": "a", "item": "A", "qty": 1, "unit": 1}
    with pytest.raises(ValueError):
        hwbom.parse(_doc([item, dict(item)]))
    with pytest.raises(ValueError):
        hwbom.parse({"meta": {"currency": "EUR"}, "groups": _doc([item])["groups"]})


def test_repository_file_is_valid():
    b = hwbom.load()
    f = hwbom.groups_frame(b)
    assert len(f) == len(b.groups) > 0
    assert (f.cost_min <= f.cost_max).all()
