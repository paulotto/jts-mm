# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J32 A3 recipes: cohort demographics (recounted from the frozen cohort file) and the
validation numbers JNER cites (pooled RMS of the systems study, recomputed from its task
rows)."""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import yaml

KEYS = ["cohortN", "cohortFemale", "cohortMale", "cohortAgeMean", "cohortAgeSd",
        "cohortAgeMin", "cohortAgeMax",
        "ownIncisorPOne", "ownIncisorPTwo", "ownRotationPOne", "ownRotationPTwo",
        "alignedIncisorPOne", "alignedIncisorPTwo", "alignedRotationPOne",
        "alignedRotationPTwo"]

MOVEMENT = ("open_close", "protrusion_retrusion", "left_right", "chewing", "free_motion")
# key -> (table, column); the participant comes from the export entry's filter
POOLED = {"ownIncisorPOne": ("segments", "incisor_rms_mm"),
          "ownIncisorPTwo": ("segments", "incisor_rms_mm"),
          "ownRotationPOne": ("segments", "rot_rms_deg"),
          "ownRotationPTwo": ("segments", "rot_rms_deg"),
          "alignedIncisorPOne": ("segments_aligned", "incisor_rms_mm"),
          "alignedIncisorPTwo": ("segments_aligned", "incisor_rms_mm"),
          "alignedRotationPOne": ("segments_aligned", "rot_rms_deg"),
          "alignedRotationPTwo": ("segments_aligned", "rot_rms_deg")}


def run(ctx: Any, R: Any) -> None:
    if "cohortN" in R.numbers:
        _demographics(ctx, R)
    if any(k in R.numbers for k in POOLED):
        _pooled(ctx, R)


def _demographics(ctx: Any, R: Any) -> None:
    """From the snapshot's frozen cohort.yaml: the participants the store analysed (the
    adults of the reporting population), their sex and age; SD with ddof = 1."""
    doc = yaml.safe_load(open(ctx.config.cohort_path, encoding="utf-8"))
    people = doc.get("participants", doc) if isinstance(doc, dict) else doc
    rows = people if isinstance(people, list) else [dict(v, pid=k) for k, v in people.items()]
    pids = set(ctx.pids())
    sel = [r for r in rows if str(r.get("pid") or r.get("id")) in pids]
    ages = np.array([float(r["age"]) for r in sel])
    sex = [str(r["sex"]).lower() for r in sel]
    R.value("cohortN", len(sel))
    R.value("cohortFemale", sum(s == "f" for s in sex))
    R.value("cohortMale", sum(s == "m" for s in sex))
    R.value("cohortAgeMean", float(ages.mean()))
    R.value("cohortAgeSd", float(ages.std(ddof=1)))
    R.value("cohortAgeMin", float(ages.min()))
    R.value("cohortAgeMax", float(ages.max()))


def _pooled(ctx: Any, R: Any) -> None:
    """Movement tasks pooled: sqrt(sum n_i rms_i^2 / sum n_i) over the five movement
    segments of the same participant (and the gated rows where the number is gated)."""
    for key, (table, col) in POOLED.items():
        if key not in R.numbers:
            continue
        e = R.numbers[key]
        pid = (e.get("filter") or {}).get("pid")
        t = ctx.table("ref_kinematics", table)
        t = t[(t.pid == pid) & t.segment.isin(MOVEMENT)]
        if "gated" in (e.get("filter") or {}):
            t = t[t.gated == bool(e["filter"]["gated"])]
        t = t[np.isfinite(t[col]) & (t["n"] > 0)]
        v = math.sqrt(float((t["n"] * t[col] ** 2).sum() / t["n"].sum()))
        R.value(key, v, note=f"pooled from {len(t)} movement segments")
