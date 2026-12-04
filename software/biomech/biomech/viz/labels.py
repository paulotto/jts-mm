# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Reader labels of participants (presentation only: outside the analysis code hash).

``P3`` in the dataset studies; ``T1`` / ``T2`` in the system validation study, where the two
comparison participants are named by their comparison take (Sensors revision 2026-11-19), so
they are not read as the dataset paper's P1 / P2. A letter must not be a family of
``etc/codes.yaml``: the reader wording would rewrite it (``C1`` -> "pre-specified")."""

from __future__ import annotations

from typing import Any

# Pseudonym letter per study name (kept in a snapshot's configuration).
LABEL_PREFIX = {"jtsmm_validation": "T"}


def label_prefix(ctx: Any) -> str:
    """The letter before a pseudonym in ``ctx``'s study ("P" unless listed above)."""
    cfg = getattr(ctx, "config", None)
    raw = getattr(cfg, "raw", None) or {}
    return LABEL_PREFIX.get(str(raw.get("study") or ""), "P")
