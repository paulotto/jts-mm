# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J39.3 / D37: the stable mounting file of the dated rule.

Writes ``experiments/dataset_study/imu_mounting_repeat_mean.json``: per IMU slot the
chordal L2 mean of the hand-eye mounting rotations of the ten 29 Sep calibrations
(``calibration_repeatability/recordings_imu``), exactly as variant (b)/(c) of
``j41_mounting_impact.py``, plus the lever arms of the D28 session (20 Oct, ``handeye_levers``)
and the sha256 of every source file. The study file (camerafree) uses it for every take
recorded before 20 Oct and the D28 session itself for s14 (``mounting_by_pid``).

    software/jtsmm/.venv/bin/python scripts/audit_recompute/j39_repeat_mean_mounting.py
"""

from __future__ import annotations

import hashlib
import json

import numpy as np

import _pins  # noqa: E402 -- scripts/audit_recompute on sys.path when run
from j41_mounting_impact import D28, REPEATS, mean_rotation, stored_mounting  # noqa: E402

OUT = _pins.EXP / "dataset_study" / "imu_mounting_repeat_mean.json"


def sha(p) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    from biomech.imu.stage_camerafree import handeye_levers

    if len(REPEATS) != 10:
        raise SystemExit(f"expected the ten 29 Sep calibrations, found {len(REPEATS)}")
    rep = {s: mean_rotation([stored_mounting(p)[s] for p in REPEATS]) for s in ("mta", "cra")}
    levers = {s: np.asarray(v, float).tolist() for s, v in handeye_levers(D28).items()}
    doc = {
        "what": "dated IMU mounting rule (change log D37): chordal mean "
                "of the ten 29 Sep hand-eye calibrations; lever arms of the D28 session",
        "slots": {f"imu_{s}": {"accepted": True, "R_mount": rep[s].tolist()} for s in ("mta", "cra")},
        "lever_mm": levers,
        "sources": {"repeats": {p.parent.name: sha(p) for p in REPEATS},
                    "levers": {D28.parent.name: sha(D28)}},
    }
    OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print("written:", OUT)
    print("levers (mm):", levers)


if __name__ == "__main__":
    main()
