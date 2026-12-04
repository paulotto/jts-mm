# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Setup values of the systems paper (2026-11-30, J44).

* ``camDistZero*``: working distance of the jaw array from camera 0, the median over the
  valid frames of the take of the norm of the jaw-array position in the camera-0 frame (the
  optical world frame of JTS-MM), read here from ``optical/pose_mta`` of the take's
  ``session.h5`` (not from the derived table).
* ``benchDist{Near,Far}{Median,Min,Max}``: the distance of the JTS-MM two-camera ladder slots
  from camera 0, the norm of each stored slot mean (``ref_trueness:slots``), median, smallest
  and largest over the slots of both orientations per distance condition.
* ``faultCadenceOffWrongCamOne``: the largest share of camera-1 frames assigned to a wrong
  trigger over the replayed takes without the cadence step (``ref_assoc_cohort:baseline``).
"""

from __future__ import annotations

from typing import Any

import h5py
import numpy as np

PARTS = {"POne": "s10", "PTwo": "s14"}
KEYS = ([f"camDistZero{t}" for t in PARTS]
        + [f"benchDist{d}{s}" for d in ("Near", "Far") for s in ("Median", "Min", "Max")]
        + ["faultCadenceOffWrongCamOne"])


def run(ctx: Any, R: Any) -> None:
    for tag, pid in PARTS.items():
        with h5py.File(ctx.session_path(pid) / "session.h5", "r") as h:
            P = np.asarray(h["optical/pose_mta"][:], float)
        t = P[:, :3, 3]
        t = t[np.isfinite(t).all(axis=1)]
        R.value(f"camDistZero{tag}", float(np.median(np.sqrt((t ** 2).sum(axis=1)))))

    s = ctx.table("ref_trueness", "slots")
    s = s[s["system"] == "jtsmm"]
    for cond, tag in (("near", "Near"), ("far", "Far")):
        g = s[s["distance"] == cond]
        d = np.sqrt((g[["mean_x_mm", "mean_y_mm", "mean_z_mm"]].to_numpy(float) ** 2).sum(axis=1))
        d = d[np.isfinite(d)]
        R.value(f"benchDist{tag}Median", float(np.median(d)))
        R.value(f"benchDist{tag}Min", float(d.min()))
        R.value(f"benchDist{tag}Max", float(d.max()))

    b = ctx.table("ref_assoc_cohort", "baseline")
    b = b[b["fault"] == "cadence_off"]
    R.value("faultCadenceOffWrongCamOne",
            float((100.0 * b["cam1_wrong"].to_numpy(float) / b["cam1_n"].to_numpy(float)).max()))
