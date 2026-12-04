# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Geometry of the fit animation (scripts/media/fit_scene.py).

* ``scene3d.geometry.maxillary_frame`` builds the maxillary and mandibular frames exactly as
  ``biomech.frames.maxillary.maxillary_frame`` does: on random points and on the landmark set
  of the scene (``fit_landmarks.yaml``).
* The seat of the teeth attachment in the last scene build (``build/media/fit_scene/report.json``,
  skipped when the scene was not built): the incisal hood rests on the lower incisal edges (no
  floating gap above them, an overlap no deeper than the clamp tolerance), the clamping parts
  (hood, molar clamps) overlap the teeth by no more than the clamp tolerance (a clamping fit)
  and the arc between them by no more than its own, and the tilt is the target tilt.
* The measured take on the model (``fit_scene.register_take``, same report): the condyle points
  of the model move as the participant's moved (largest excursion and the displacement at the
  largest opening within CONDYLE_TOL_MM of the measured ones), the condylar heads never enter
  the cranium (fossa and eminence) and stay within FOSSA_GAP_MAX_MM below its roof, and the
  masseter is about 11 mm thick in the belly.
* The jaw never jumps between shots: outside the played take the mandible turns by no more than
  JAW_STEP_DEG per frame and the lower incisor moves by no more than JAW_STEP_MM per frame
  (eased blends; the take itself is as measured).

Run from the repository root: ``software/jtsmm/.venv/bin/python -m pytest scripts/media/tests``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

MEDIA = Path(__file__).resolve().parents[1]
ROOT = MEDIA.parents[1]
sys.path.insert(0, str(MEDIA))
from scene3d import geometry as geo  # noqa: E402

maxillary = pytest.importorskip("biomech.frames.maxillary")
yaml = pytest.importorskip("yaml")

REPORT = ROOT / "build" / "media" / "fit_scene" / "report.json"
CLAMP_TOL_MM = 0.9          # fit_scene.CLAMP_TOL_MM
BAND_TOL_MM = 0.25          # fit_scene.BAND_TOL_MM
GAP_MAX_MM = 0.3            # the hood may stand this far above the incisal edge (rounding, mesh)
CONDYLE_TOL_MM = 1.0        # shown against measured condyle excursion (the lateral offset of the
                            # larger CC0 condyles turns with the jaw)
DEPTH_TOL_MM = 0.3          # condylar head in the cranium (mesh contact)
FOSSA_GAP_MAX_MM = 4.0      # the condylar head stays in the fossa or on the eminence
MASSETER_MM = (10.0, 12.0)  # masseter belly thickness (about 11 mm)
JAW_STEP_DEG = 1.5          # per frame outside the take: an eased opening of 18 deg over 1.6 s at
JAW_STEP_MM = 2.5           # 24 fps is about 0.9 deg and 2 mm of the larger CC0 incisor per frame
                            # (the take itself: up to 2.5 deg and 4.3 mm per frame at 0.5x)


def test_frame_random_points():
    rng = np.random.default_rng(7)
    for _ in range(200):
        left, right, inc = rng.normal(size=(3, 3)) * 30
        np.testing.assert_allclose(geo.maxillary_frame(left, right, inc),
                                   maxillary.maxillary_frame(left, right, inc), atol=1e-12)


def test_frame_landmark_set():
    """Both frames from the scene's landmarks (one coordinate frame per jaw) agree, and they
    are right-handed with x anterior, y left, z up in the skull coordinates."""
    lm = yaml.safe_load((MEDIA / "fit_landmarks.yaml").read_text())["landmarks"]
    for jaw in ("mand", "max"):
        pts = [lm[f"{jaw}_point_{k}"] for k in (1, 2, 3)]
        assert {p["frame"] for p in pts} == {"skull"}
        inc, left, right = (np.array(p["point"], float) for p in pts)
        T = geo.maxillary_frame(left, right, inc)
        np.testing.assert_allclose(T, maxillary.maxillary_frame(left, right, inc), atol=1e-12)
        R = T[:3, :3]
        np.testing.assert_allclose(R.T @ R, np.eye(3), atol=1e-12)
        assert np.linalg.det(R) > 0
        # skull coordinates of the bundle: x to the skull's left, y posterior, z up
        assert R[1, 0] < -0.9 and R[0, 1] > 0.9 and R[2, 2] > 0.9


@pytest.mark.skipif(not REPORT.is_file(), reason="scene not built (fit_scene.py)")
def test_seat_rests_and_clamps():
    rep = json.loads(REPORT.read_text())
    seat = rep["seat"]
    assert seat["clamp_tol_mm"] == CLAMP_TOL_MM and seat["band_tol_mm"] == BAND_TOL_MM
    # the hood rests on the incisal edges: no floating gap, an overlap within the clamp tolerance
    assert -CLAMP_TOL_MM <= seat["hood_gap_mm"] <= GAP_MAX_MM
    ov = seat["overlap_mm"]
    for region, tol in (("hood", CLAMP_TOL_MM), ("clamp", CLAMP_TOL_MM), ("arc", BAND_TOL_MM)):
        assert ov[region]["part_in_teeth"] <= tol + 1e-9, region
        assert ov[region]["teeth_in_part"] <= tol + 1e-9, region
    if seat["target_tilt_deg"] is not None:
        assert abs(seat["tilt_deg"] - seat["target_tilt_deg"]) < 0.05


@pytest.mark.skipif(not REPORT.is_file(), reason="scene not built (fit_scene.py)")
def test_take_moves_the_condyles_as_measured():
    rep = json.loads(REPORT.read_text())
    if "take_excursion_mm" not in rep:
        pytest.skip("scene built without the measured take")
    ex = rep["take_excursion_mm"]
    for n in ("tmj_left", "tmj_right"):
        e = ex[n]
        assert abs(e["shown_max"] - e["measured_max"]) <= CONDYLE_TOL_MM, n
        np.testing.assert_allclose(e["shown_at_peak_xyz"], e["measured_at_peak_xyz"], atol=CONDYLE_TOL_MM)
    for side, f in rep["condyle_fossa"].items():
        assert f["max_depth_in_cranium_mm"] <= DEPTH_TOL_MM, side
        assert f["gap_mm_min"] >= 0 and f["gap_mm_rest"] <= FOSSA_GAP_MAX_MM, side
    # the take's rotation is the participant's: the registration only orients it
    assert rep["take_registration"]["condyle_weight"] > 1


@pytest.mark.skipif(not REPORT.is_file(), reason="scene not built (fit_scene.py)")
def test_masseter_thickness():
    rep = json.loads(REPORT.read_text())
    th = rep.get("muscle_thickness_mm")
    if not th:
        pytest.skip("scene built without the refined muscles")
    for k in ("masseter_l", "masseter_r"):
        assert MASSETER_MM[0] <= th[k] <= MASSETER_MM[1], k


@pytest.mark.skipif(not REPORT.is_file(), reason="scene not built (fit_scene.py)")
def test_jaw_never_jumps():
    rep = json.loads(REPORT.read_text())
    if "jaw_steps" not in rep:
        pytest.skip("scene built before the jaw check")
    out = rep["jaw_steps"]["outside"]
    assert out["max_deg_per_frame"] <= JAW_STEP_DEG
    assert out["max_incisor_mm_per_frame"] <= JAW_STEP_MM
