# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""The bill of materials of one JTS-MM system (``hardware/bom/bom.yaml``).

The file is the single source of every cost value in the papers: the number macros read it as
``source: bom:groups`` (:func:`groups_frame`) and the supplement table is the view
``val_table_bom``. Prices are per piece in EUR including VAT, a number, a range ``[low, high]`` or
``null`` while still missing. A group's cost is the sum of qty x unit over its items; optional
items count only in the upper end of the range; a missing price leaves the group incomplete
(``n_missing`` > 0), never silently zero.

Pure (PyYAML + pathlib), read by views only: not part of the analysis code hash.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

BOM_REL = Path("hardware") / "bom" / "bom.yaml"
ITEM_KEYS = {"id", "item", "product", "qty", "unit", "optional", "note"}
GROUP_KEYS = {"id", "label", "items"}
META_KEYS = {"currency", "vat", "prices_date", "uncertainty_pct"}


def bom_path() -> Path:
    """``hardware/bom/bom.yaml`` of this checkout (this file is software/biomech/biomech/)."""
    return Path(__file__).resolve().parents[3] / BOM_REL


@dataclass(frozen=True)
class Item:
    id: str
    item: str
    product: str | None
    qty: float
    unit: tuple[float, float] | None          # (low, high) per piece; None: price missing
    optional: bool = False
    note: str = ""

    def line(self) -> tuple[float, float] | None:
        """qty x unit as (low, high); None while the price is missing."""
        if self.unit is None:
            return None
        return self.qty * self.unit[0], self.qty * self.unit[1]


@dataclass(frozen=True)
class Group:
    id: str
    label: str
    items: tuple[Item, ...]

    def cost(self) -> tuple[float, float]:
        """(low, high) over the priced items: optional items only in the high end."""
        lo = hi = 0.0
        for it in self.items:
            ln = it.line()
            if ln is None:
                continue
            if not it.optional:
                lo += ln[0]
            hi += ln[1]
        return lo, hi

    def missing(self) -> list[Item]:
        return [it for it in self.items if it.unit is None]


@dataclass(frozen=True)
class Bom:
    meta: dict[str, Any]
    groups: tuple[Group, ...] = field(default_factory=tuple)
    path: Path | None = None


def _price(v: Any, where: str) -> tuple[float, float] | None:
    if v is None:
        return None
    if isinstance(v, bool):
        raise ValueError(f"{where}: unit must be a number, [low, high] or null, not {v!r}")
    if isinstance(v, (int, float)):
        if v < 0:
            raise ValueError(f"{where}: negative price {v}")
        return float(v), float(v)
    if isinstance(v, list) and len(v) == 2 and all(
            isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
        lo, hi = float(v[0]), float(v[1])
        if lo < 0 or hi < lo:
            raise ValueError(f"{where}: price range must be 0 <= low <= high, got {v}")
        return lo, hi
    raise ValueError(f"{where}: unit must be a number, [low, high] or null, not {v!r}")


def parse(doc: Any, path: Path | None = None) -> Bom:
    """Validate the parsed YAML and return the bill of materials. Raises ValueError on any
    unknown key, missing field, duplicate id or malformed number, so a typo never reaches a
    paper as a wrong total."""
    if not isinstance(doc, dict) or set(doc) - {"meta", "groups"}:
        raise ValueError("bom.yaml: top level must hold only `meta` and `groups`")
    meta = doc.get("meta") or {}
    if set(meta) - META_KEYS or not META_KEYS <= set(meta):
        raise ValueError(f"bom.yaml meta: needs exactly {sorted(META_KEYS)}, got {sorted(meta)}")
    seen_g: set[str] = set()
    seen_i: set[str] = set()
    groups = []
    for g in doc.get("groups") or []:
        if not isinstance(g, dict) or set(g) != GROUP_KEYS:
            raise ValueError(f"bom.yaml group {g!r}: needs exactly {sorted(GROUP_KEYS)}")
        gid = str(g["id"])
        if gid in seen_g:
            raise ValueError(f"bom.yaml: group id {gid!r} twice")
        seen_g.add(gid)
        items = []
        for it in g["items"] or []:
            where = f"bom.yaml {gid}/{it.get('id') if isinstance(it, dict) else it!r}"
            if not isinstance(it, dict) or set(it) - ITEM_KEYS or not {"id", "item", "qty",
                                                                        "unit"} <= set(it):
                raise ValueError(f"{where}: needs id, item, qty, unit (and only "
                                 f"{sorted(ITEM_KEYS)}), got {sorted(it) if isinstance(it, dict) else it}")
            iid = str(it["id"])
            if iid in seen_i:
                raise ValueError(f"bom.yaml: item id {iid!r} twice")
            seen_i.add(iid)
            q = it["qty"]
            if isinstance(q, bool) or not isinstance(q, (int, float)) or q <= 0:
                raise ValueError(f"{where}: qty must be a positive number, got {q!r}")
            opt = it.get("optional", False)
            if not isinstance(opt, bool):
                raise ValueError(f"{where}: optional must be true or false, got {opt!r}")
            items.append(Item(iid, str(it["item"]), None if it.get("product") is None
                              else str(it["product"]), float(q), _price(it["unit"], where), opt,
                              str(it.get("note") or "")))
        if not items:
            raise ValueError(f"bom.yaml group {gid!r}: no items")
        groups.append(Group(gid, str(g["label"]), tuple(items)))
    if not groups:
        raise ValueError("bom.yaml: no groups")
    return Bom(dict(meta), tuple(groups), path)


def load(path: Path | str | None = None) -> Bom:
    p = Path(path) if path else bom_path()
    return parse(yaml.safe_load(p.read_text(encoding="utf-8")), p)


def groups_frame(bom: Bom | None = None) -> Any:
    """One row per group: group_id, label, cost_min, cost_max (EUR, unrounded), n_items,
    n_missing (items without a price), complete."""
    import pandas as pd

    b = bom or load()
    rows = []
    for g in b.groups:
        lo, hi = g.cost()
        rows.append({"group_id": g.id, "label": g.label, "cost_min": lo, "cost_max": hi,
                     "n_items": len(g.items), "n_missing": len(g.missing()),
                     "complete": not g.missing()})
    return pd.DataFrame(rows)


def items_frame(bom: Bom | None = None) -> Any:
    """One row per item: group_id, id, item, product, qty, unit_min, unit_max, line_min,
    line_max, optional (NaN prices while missing)."""
    import pandas as pd

    b = bom or load()
    nan = float("nan")
    rows = []
    for g in b.groups:
        for it in g.items:
            ln = it.line()
            rows.append({"group_id": g.id, "id": it.id, "item": it.item, "product": it.product,
                         "qty": it.qty, "unit_min": it.unit[0] if it.unit else nan,
                         "unit_max": it.unit[1] if it.unit else nan,
                         "line_min": ln[0] if ln else nan, "line_max": ln[1] if ln else nan,
                         "optional": it.optional})
    return pd.DataFrame(rows)


def table(name: str) -> Any:
    """``source: bom:<name>`` of the number macros: ``groups`` or ``items``."""
    if name == "groups":
        return groups_frame()
    if name == "items":
        return items_frame()
    raise ValueError(f"bom:{name}: unknown table (groups, items)")
