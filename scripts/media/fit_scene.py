# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Fit and landmark animation of the worn JTS-MM, built and rendered by Blender (Eevee).

    blender --background --factory-startup --python scripts/media/fit_scene.py -- \
        [--still NAME ...] [--contact-sheet] [--animation] [--prepare] [--allow-stale] \
        [--pick-landmarks] [--samples N] [--save-blend]

Steps: ``--prepare`` (or a missing ``build/media/fit_scene/inputs.json``) runs
``scene3d/host.py prepare`` with the repository venv (``$JTSMM_PY`` or
``software/jtsmm/.venv/bin/python``), which reads the parts manifest, the configuration, the
landmarks, the storyboard, the measured motion and the signals of the take. The scene is then
built here:

* head (semi-transparent skin, no eyeballs) and skull of the CC0 base-mesh bundle
  (``$JTSMM_HEAD_ASSETS``), the skull fitted into the head as in the Sensors graphical abstract;
  both arches of teeth from the one CC0 skull, so that their sizes match (the scan is not drawn);
* the masticatory muscles and the sEMG electrodes of the graphical abstract (``scene3d.emg``),
  seen through the skin; muscles and the skin follow the jaw (armature), electrodes move with
  the skin under them;
* the teeth attachment on the CC0 lower incisors: ``seat_on_scan`` (``parts.yaml``) carried
  over by the registration of the scan ``teeth_02.stl`` onto the CC0 lower teeth, turned about
  the lower incisal edge to the cohort median of the jaw-array tilt (``SEAT_TILT``), then moved
  (anterior, up) until the incisal hood rests on the incisal edges with its flanges down the
  labial and lingual faces (overlap within ``CLAMP_TOL_MM``, a clamping fit). The CC0 arch is
  larger than the scan's, so the molar arms of the PETG part are bent elastically (``_bend``:
  back, up and out at the clamps, nothing at the hood) until the crossbars of the molar clamps
  lie in the embrasures and hold the teeth within the same tolerance and the arc between stays
  out of the teeth; residuals in the report;
* the jaw array on its T-rail, the head array on the forehead (graphical-abstract placement),
  the pointer with its steel dart point at the pivot-calibrated tip;
* the eight landmarks (``fit_landmarks.yaml``), the maxillary and mandibular frames from them
  (``scene3d.geometry.maxillary_frame`` = ``biomech.frames.maxillary``), the body frames;
* the measured motion of the storyboard's take applied in the maxillary frame to the mandible
  group (mandible, lower teeth, attachment, jaw array, mandibular landmarks, condyle points).

``--still NAME`` renders one of STILLS into ``build/media/fit_scene/raw``; ``--contact-sheet``
renders the keyframes of the storyboard; both are then finished into ``docs/media/review/``.
``--animation`` renders every frame into ``build/media/fit_scene/frames`` and runs
``scene3d/host.py frames``, which draws the labels, the landmark numbers, the caption and the
signal panels and writes ``docs/media/fit.webp``, ``fit_still.png`` and ``fit.mp4``.
``--encode-only`` repeats only that last step. ``--pick-landmarks`` recomputes the landmark
positions from the model and rewrites ``scripts/media/fit_landmarks.yaml``. Every pose, colour
and camera is a named constant below; the timing and the labels are in
``scripts/media/fit_storyboard.yaml``.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scene3d import anatomy, emg, geometry as geo, parts as P3, recorder as REC  # noqa: E402
from scene3d import blender as B  # noqa: E402
from scene3d.assets import BUILD, ROOT  # noqa: E402

OUT = BUILD / "fit_scene"
RAW = OUT / "raw"
INPUTS = OUT / "inputs.json"
REVIEW = ROOT / "docs" / "media" / "review"
LANDMARK_YAML = HERE / "fit_landmarks.yaml"
VENV_PY = ROOT / "software" / "jtsmm" / ".venv" / "bin" / "python"
HEAD_CX = anatomy.HEAD_CX

# ---- colours (Okabe-Ito key of the papers, neutrals) --------------------------------------------
SKIN_COL = "#6A7178"            # clay grey of the graphical abstract (#5f656c), a step lighter
BONE_COL = "#B4BAC1"            # skull light grey
TOOTH_COL = "#EFE7D4"
PART_WHITE = "#F4F5F6"          # printed parts (white)
ATTACH_COL = "#9CC3E6"          # teeth attachment, light blue (decided 2026-12-01)
STEEL_COL = "#C9CED4"           # dart point, electrode snaps
SKIN_ALPHA = (0.30, 0.92)       # skin opacity facing the camera and at the silhouette
MUSCLE_COL = {"closer": B.PURPLE, "opener": B.VERMILLION}   # as the graphical abstract,
MUSCLE_MUTE = ("#B4BAC1", 0.5)   # mixed this far towards the bone grey: in the background
LIGHT_SCALE = 0.50
OUTLINE_COL, OUTLINE_PX = "#4E555D", 1.4   # contour of the printed parts (Freestyle), so that
                                           # white parts keep an edge on a white page
LM_COL = {"mandible": B.VERMILLION, "maxilla": B.BLUE, "condyle": B.PURPLE}
PATH_COL = B.BLUE               # lower-incisor path: optics (blue, as in the signal panels)

# ---- placements -----------------------------------------------------------------------------
DRL_SITE = "forehead"           # reference electrode as in the recordings (the GA: "mastoid")
NASION_Z = 0.760                # lowest point of the head marker (nose rest), graphical abstract
GAP = 0.0015                    # air between the head marker and the skin
SEAT_TILT = "cohort"            # tilt of attachment and jaw array below the mandibular occlusal
                                # axis: cohort median (17.5 deg, decided 2026-12-01), "participant"
                                # (P8, 5.8 deg) or "cad" (seat_on_scan carried over); values from
                                # the pinned store (host.py array_tilt), turned about the lower
                                # incisal edge
# the seat (2026-12-01, second round): the incisal hood rests on the incisal edges and clamps the
# incisors, the molar clamps hold the premolars; overlaps are depths of one part in the other
CLAMP_TOL_MM = 0.9              # overlap of a clamping part (hood, molar clamps) with the teeth
BAND_TOL_MM = 0.25              # the molar arc between them stays (almost) out of the teeth
HOOD_GAP_MM = -0.2              # aim: vertical gap incisal edge -> hood (negative: slight overlap)
# regions of the part, in the mandibular frame at the carried-over seat (mm): the hood over the
# incisors, the molar clamps at the arms' ends, the arc between
HOOD_REGION_MM = {"half_width": 12.0, "x_min": -10.0}
CLAMP_REGION_MM = {"half_width_min": 17.0}
BEND_RAMP_MM = (-10.0, -26.0)   # the arms bend from x = -10 (behind the canines) to x = -26
SEAT_SEARCH = {"anterior_mm": [-2, 6, 1.0], "up_mm": [-3, 4, 1.0], "min_step_mm": 0.125,
               # bend of the arms at the clamps (mm): back, up, out, each within its range; a
               # pattern search from no bend (first step, smallest step) for the least excess over
               # the tolerances plus BEND_COST per mm of bend
               "bend_mm": [[-3.0, 6.0], [-2.0, 6.0], [-3.0, 4.0]], "bend_step_mm": [1.0, 0.125]}
BEND_COST = 0.03                # per mm of bend, against 1 mm of excess overlap
SEAT_SAMPLES = 20000            # points sampled on the attachment's faces for the check
ATTACH_FROM_MM = (0.0, -14.0, 22.0)     # attachment start offset (attachment CAD: superior -y,
                                        # anterior +z)
ARRAY_FROM_MM = (0.0, -60.0, 0.0)       # jaw array start offset along the rail (attachment CAD)
HEAD_ARRAY_FROM = (0.0, -0.09, 0.02)    # head array start offset (scene, m: anterior, up)
POINTER_APPROACH = {                    # direction from the landmark to the pointer handle
    "mand_point_1": (-0.35, -1.0, 0.55),  # (scene: x left, -y anterior, z up)
    "mand_point_2": (-0.55, -1.0, 0.75),
    "mand_point_3": (-0.85, -1.0, 0.55),
    "max_point_1": (-0.35, -1.0, -0.45),
    "max_point_2": (-0.45, -1.0, -0.75),
    "max_point_3": (-0.85, -1.0, -0.55),
    "tmj_left": (0.35, 0.15, 0.92),      # from above: the rod seen from its side, the handle
    "tmj_right": (-0.30, -0.35, 0.89),   # above the head, tilted away from the caption (the
                                         # right side is filmed from the front right)
}
POINTER_LIFT = (0.025, 0.9)     # lift of the pointer between two points: m + share of their distance
POINTER_REST = (HEAD_CX - 0.16, -0.30, 0.62)    # tip position before the first point
POINTER_EXIT = (1.0, 0.45)      # after the last point the pointer leaves: s, m along its approach
LANDMARKS = {   # biomech.frames.landmarks in the recording order: number, name
    "mand_point_1": (1, "Lower incisor"), "mand_point_2": (2, "Lower left first molar"),
    "mand_point_3": (3, "Lower right first molar"), "max_point_1": (4, "Upper incisor"),
    "max_point_2": (5, "Upper left first molar"), "max_point_3": (6, "Upper right first molar"),
    "tmj_left": (7, "Left condyle"), "tmj_right": (8, "Right condyle")}
ORDER = list(LANDMARKS)
LM_JAW = {"mand_point_1": "mandible", "mand_point_2": "mandible", "mand_point_3": "mandible",
          "max_point_1": "maxilla", "max_point_2": "maxilla", "max_point_3": "maxilla",
          "tmj_left": "condyle", "tmj_right": "condyle"}
NUMBER_DIR = {"mandible": -110, "maxilla": 110, "condyle": 90}   # number beside its dot (deg)
LANDMARK_LABEL_DIR = {"mand_point_1": 175, "mand_point_2": 300, "mand_point_3": 225,
                      "max_point_1": 150, "max_point_2": 60, "max_point_3": 175,
                      "tmj_left": 60, "tmj_right": 120}
FRAME_LABEL = {"mandibular": ("Mandibular frame", "mand_point_1", 2, 320),
               "maxillary": ("Maxillary frame", "max_point_1", 5, 140)}   # anchor, after point k, dir
HEAD_CENTRE = (HEAD_CX, -0.03, 0.72)   # scene, for the far-side test of the anchors
DOT_R = 0.0013
FRAME_LEN = {"anat": 0.018, "body": 0.014, "imu": 0.009}

# ---- cameras: azimuth (deg, 0 = in front, positive = to the head's left), elevation (deg),
# distance (m), target (scene), lens (mm) ---------------------------------------------------------
CAMERAS = {
    "left34": (-62, 8, 0.85, (HEAD_CX, -0.03, 0.70), 55),
    "front34": (32, 8, 0.85, (HEAD_CX, -0.03, 0.70), 55),
    "teeth34": (30, 6, 0.44, (HEAD_CX + 0.010, -0.105, 0.700), 60),
    "worn34": (34, 10, 0.86, (HEAD_CX, -0.06, 0.725), 55),
    "marking34": (36, 6, 0.74, (HEAD_CX + 0.008, -0.07, 0.722), 55),
    "marking_l": (60, 8, 0.74, (HEAD_CX + 0.020, -0.06, 0.735), 55),
    "marking_r": (-58, 8, 0.74, (HEAD_CX - 0.020, -0.03, 0.735), 55),
    "side34r": (-56, 7, 0.80, (HEAD_CX - 0.006, -0.06, 0.715), 55),
    "seat_close": (30, 30, 0.20, (HEAD_CX + 0.0, -0.118, 0.684), 70),
    "seat_side": (90, 2, 0.30, (HEAD_CX + 0.0, -0.128, 0.668), 70),
    "seat_front": (0, 4, 0.22, (HEAD_CX, -0.118, 0.686), 70),
    "seat_top": (0, 75, 0.25, (HEAD_CX, -0.10, 0.686), 60),
    "tip_close": (30, 8, 0.16, (HEAD_CX, -0.150, 0.690), 70),
    "rig_wide": (-30, 18, 1.3, (HEAD_CX - 0.02, -0.40, 0.57), 45),
    "jaw34r": (-60, 6, 0.65, (HEAD_CX - 0.012, -0.072, 0.744), 55),
    "summary": (-36, 18, 1.3, (HEAD_CX - 0.02, -0.40, 0.57), 45),
    "condyle_side": (-90, 0, 0.22, (HEAD_CX - 0.055, -0.055, 0.735), 70),
    "muscles_side": (88, 4, 0.46, (HEAD_CX + 0.02, -0.075, 0.725), 55),
}
_SEAT_ONLY = {"labels": False, "skin": False, "frames": False, "skull": False, "mandible": True,
              "muscles": False, "electrodes": False, "arrays": False}
STILLS = {  # name: (time s, camera, overrides)
    "still_seat": (10.9, "seat_close", _SEAT_ONLY),
    "still_seat_side": (10.9, "seat_side", _SEAT_ONLY),
    "still_seat_front": (10.9, "seat_front", {**_SEAT_ONLY, "arrays": True}),
    "still_seat_top": (10.9, "seat_top", _SEAT_ONLY),
    "still_tip": (12.4, "tip_close", {"labels": False}),
    "still_worn": (11.1, "worn34", {"all_frames": True}),
    "still_landmarks": (20.3, "marking34", {"pointer": False}),
    # side view of the right condyle without skin and muscles: closed, at the largest measured
    # opening (fossa check of register_take)
    "still_condyle_closed": (30.0, "condyle_side", {"labels": False, "skin": False, "muscles": False,
                                                    "electrodes": False, "frames": False, "arrays": False}),
    "still_condyle_open": ("peak", "condyle_side", {"labels": False, "skin": False, "muscles": False,
                                                    "electrodes": False, "frames": False, "arrays": False}),
    "still_muscles_open": ("peak", "muscles_side", {"labels": False, "skin": False}),
    "still_rig": (28.0, "rig_wide", {}),
}
REST_STEP_DEG, REST_MAX_DEG, REST_CLEAR_MM = 0.25, 10.0, 0.3
# the measured take on the model (register_take): the orientation of the participant's eight
# landmarks (its maxillary frame) fitted onto the model's by least squares, the two condyle
# points weighted this much more than the teeth, and the midpoint of its condyle points put on
# the model's, so that the measured T_maxilla<-mandible(t) moves the model's condyles as the
# participant's moved (and not about the incisor of a jaw of another size: the CC0 head is
# about a fifth larger than P8)
CONDYLE_WEIGHT = 6.0
CONDYLE_SAMPLE_MM = 9.0         # mandible vertices this close to a condylar head: fossa check
# cables (schematic): waypoints (y, z) of lateral rays on the skin (left side, mirrored), the
# under-jaw points (x offset, y) of rays from below, the chest point (x offset, z above the bust
# bottom) of a ray from the front; radii (m), sag of the free span to the HAT (m)
CABLE_PTS = {"behind_ear": (0.022, 0.752), "gather": (0.010, 0.655), "below_lobe": (-0.030, 0.660),
             "temple": (-0.080, 0.805), "neck": (0.000, 0.590),
             "under_jaw": ((0.040, -0.080), (0.055, -0.040)), "chest": (0.060, 0.030)}
CABLE_R = {"lead": 0.0008, "loom": 0.0026}
CABLE_SAG = 0.06
CABLE_COL = "#A7ADB4"           # one muted neutral
MOUTH_FLOOR_MM = (3.0, 13.0, 10.0)   # floor of the mouth: lingual of the tooth centres, below
                                     # them, and how far it reaches behind the last molars (mm)
MOUTH_FLOOR_COL = "#C7B9B6"          # muted tissue
FOSSA_ROOF_MAX = 0.005          # a ray leaving the bone further up than this went through a hole
# recorder: two cameras 437 mm apart as in the comparison sessions of the systems paper, on a
# board on the table below the face, the Pi 5 with the HAT between them; 0.52 m from the jaw
# array instead of the lab's 0.7 m (2026-12-02: closer, still a plausible arrangement)
RIG_BASELINE = 0.437
RIG_CAM_DIST = 0.52
RIG_DROP = 0.20


# ---- inputs -----------------------------------------------------------------------------------
def run_host(cmd: list[str]):
    py = os.environ.get("JTSMM_PY", str(VENV_PY))
    subprocess.run([py, str(HERE / "scene3d" / "host.py"), *cmd], check=True, cwd=str(ROOT))


def load_inputs(a) -> dict:
    if a.prepare or not INPUTS.is_file():
        run_host(["prepare"] + (["--allow-stale"] if a.allow_stale else [])
                 + (["--no-motion"] if a.pick_landmarks else []))
    return json.loads(INPUTS.read_text())


# ---- landmarks ----------------------------------------------------------------------------------
SCAN_MB_SEED_MM = {"left": (-132.95, 150.90), "right": (-86.57, 150.47)}   # occlusal view, 6th tooth


def scan_landmarks(Vs):
    """Lower incisor and first-molar mesiobuccal cusps on the scan (scan file mm: x to the
    wearer's right, y posterior, z inferior, so occlusal is -z)."""
    occl = np.array([0, 0, -1.0])
    mid = 0.5 * (SCAN_MB_SEED_MM["left"][0] + SCAN_MB_SEED_MM["right"][0])
    front = Vs[(np.abs(Vs[:, 0] - mid) < 0.75) & (Vs[:, 1] < Vs[:, 1].min() + 6)]
    inc = front[np.argmax(front @ occl)]
    out = {"mand_point_1": inc}
    for side, name in (("left", "mand_point_2"), ("right", "mand_point_3")):
        s = np.array(SCAN_MB_SEED_MM[side])
        nb = Vs[np.linalg.norm(Vs[:, :2] - s, axis=1) < 1.0]
        out[name] = nb[np.argmax(nb @ occl)]
    return out


def model_landmarks(sk):
    """Upper incisor and first-molar mesiobuccal cusps of the skull's teeth, and the lower ones
    with the same definition (registration anchors); scene coordinates."""
    out = {}
    for jaw, teeth, occl in (("max", sk["upper_teeth_v"], np.array([0, 0, -1.0])),
                             ("mand", sk["lower_teeth"], np.array([0, 0, 1.0]))):
        out[f"{jaw}_point_1"] = anatomy.incisal_point(teeth["left"][0], teeth["right"][0], occl)
        for side, sgn, k in (("left", 1, 2), ("right", -1, 3)):
            out[f"{jaw}_point_{k}"] = anatomy.mesiobuccal_cusp(
                teeth[side][5], occl, np.array([sgn, 0, 0.0]), np.array([0, -1.0, 0]))
    return out


def register(Vs, Fs, scan_lm, model, model_pts):
    """``T_scene<-scan`` (scan in m): frames of the three lower landmarks matched, then ICP of
    the anterior teeth (``anatomy.register_scan``)."""
    names = ("mand_point_1", "mand_point_2", "mand_point_3")
    a_s = np.array([scan_lm[n] for n in names]) * 1e-3
    a_m = np.array([model[n] for n in names])
    src = anatomy.anterior(anatomy.scan_crown(Vs, Fs) * 1e-3, a_s[0], anatomy.ANTERIOR_MM * 1e-3)
    dst = anatomy.anterior(model_pts, a_m[0], anatomy.ANTERIOR_MM * 1e-3 * 1.2)
    return anatomy.register_scan(src, a_s, a_m, dst)


def write_landmarks(lm, cond):
    M_inv = np.array(anatomy.skull_matrix().inverted())
    # REUSE-IgnoreStart
    lines = [
        "# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).",
        "# SPDX-FileCopyrightText: 2026 Paul-Otto Müller",
        "# SPDX-License-Identifier: MIT",
        # REUSE-IgnoreEnd
        "",
        "# Model positions of the eight landmarks of biomech.frames.landmarks (recording order) for",
        "# scripts/media/fit_scene.py. Written by `fit_scene.py --pick-landmarks`; edit by hand only to",
        "# move a point on purpose (the scene reads the values as they are).",
        "#",
        "# frames:",
        "#   skull: coordinates of 'Skull - Realistic' in the CC0 base-mesh bundle, m (both arches of",
        "#          teeth of the one CC0 skull, mouth closed)",
        "#   head:  scene coordinates = the bundle's head, m (x to the head's left, y posterior, z up)",
        "# how:",
        "#   incisors: midpoint of the two central incisors' most occlusal points;",
        "#   molars: tip of the mesiobuccal cusp of the first molar (the most buccal-mesial vertex",
        "#     within 1.5 mm of the crown's top);",
        "#   condyles: the skin straight lateral of the lateral pole of the skull's condylar head",
        "#     (skin-palpated in the recordings).",
        "",
        "landmarks:",
    ]
    for n in ORDER:
        if n.startswith(("mand", "max")):
            fr, p = "skull", geo.apply(M_inv, lm[n])
        else:
            fr, p = "head", cond[n]
        lines.append(f"  {n}: {{frame: {fr}, point: [{', '.join(f'{v:.5f}' for v in p)}]}}")
    LANDMARK_YAML.write_text("\n".join(lines) + "\n")
    print(f"wrote {LANDMARK_YAML}")


def _ramp(x, a, b):
    """0 at x >= a, 1 at x <= b (a > b), smooth between."""
    u = np.clip((a - np.asarray(x, float)) / (a - b), 0, 1)
    return u * u * (3 - 2 * u)


# ---- scene ---------------------------------------------------------------------------------------
class FitScene:
    def __init__(self, inputs, samples=48, res=None):
        self.I = inputs
        self.sb = inputs["storyboard"]
        self.show = self.sb.get("show", {})
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.sc = bpy.context.scene
        B.eevee(self.sc, tuple(res or self.sb.get("size", (1400, 1080))), samples)
        B.world_bg(self.sc)
        self.cam = B.camera(self.sc)
        self.report = {}
        self._schedule()
        self.build()

    # -- build --
    def build(self):
        I = self.I
        M = {"skin": B.skin_material("skin", SKIN_COL, SKIN_ALPHA[0], SKIN_ALPHA[1]),
             "bone": B.material("bone", BONE_COL, 0.62), "tooth": B.material("tooth", TOOTH_COL, 0.35),
             "part": B.material("part", PART_WHITE, 0.42), "imu": B.material("imu", B.ORANGE, 0.4),
             "chip": B.material("chip", "#1B1D20", 0.35), "pointer": B.material("pointer", PART_WHITE, 0.42),
             "steel": B.material("steel", STEEL_COL, 0.22, metal=1.0),
             "foam": B.material("foam", "#FBFBF8", 0.85), "clip": B.material("clip", "#25282C", 0.45),
             "closer": emg.muscle_material("closer", MUSCLE_COL["closer"], toward=MUSCLE_MUTE[0], share=MUSCLE_MUTE[1]),
             "opener": emg.muscle_material("opener", MUSCLE_COL["opener"], toward=MUSCLE_MUTE[0], share=MUSCLE_MUTE[1])}
        self.M = M
        self.head, eyes = anatomy.import_head(M["skin"], M["skin"])
        self.report["head_mm"] = anatomy.head_size(self.head, eyes)
        for e in eyes:                                  # no eyeballs (2026-12-01)
            bpy.data.objects.remove(e)
        sk = anatomy.import_skull()
        self.sk = sk
        for k in ("cranium", "mandible"):
            B.assign(sk[k], M["bone"])
        for k in ("upper_teeth", "lower_teeth_obj"):
            B.assign(sk[k], M["tooth"])
        self.hbvh = B.bvh_of(self.head)
        # muscles on the closed skull (graphical abstract), electrodes on the closed skin
        sbvh = B.bvh_of_objects([sk["cranium"], sk["mandible"]])
        self.muscles = emg.muscles(sbvh, self.hbvh, M, refined=True)
        self.report["muscle_thickness_mm"] = {k: round(float(o.get("thick_mm_max", 0)), 1)
                                              for k, o in self.muscles.items() if "thick_mm_max" in o}
        self.el = emg.electrodes(self.hbvh, M, refined=True, drl=DRL_SITE)
        self.el0 = {k: o.matrix_world.copy() for k, (o, _) in self.el.items()}
        self.bellies = emg.belly_points(self.hbvh, refined=True)

        model = model_landmarks(sk)                      # closed mouth, scene
        self.model = model
        self.report["arch_mm_molar_width_depth"] = {
            jaw: [round(float(np.linalg.norm(model[f"{jaw}_point_2"] - model[f"{jaw}_point_3"])) * 1e3, 1),
                  round(float(np.linalg.norm(model[f"{jaw}_point_1"] - 0.5 * (
                      model[f"{jaw}_point_2"] + model[f"{jaw}_point_3"]))) * 1e3, 1)]
            for jaw in ("mand", "max")}

        # seat of the attachment: seat_on_scan carried over by the registration of the scan onto
        # the CC0 lower teeth (the scan is not drawn)
        Vs, Fs = geo.read_stl(I["parts"]["scan"])
        scan_lm = scan_landmarks(Vs)
        model_pts = np.concatenate([v for s in ("left", "right") for v in sk["lower_teeth"][s]])
        T_reg, stats = register(Vs, Fs, scan_lm, model, model_pts)
        self.report["registration"] = stats
        print("registration:", json.dumps(stats))
        T_sa = geo.placement_to_T(I["parts"]["seat_on_scan"])
        T_sa[:3, 3] *= 1e-3
        self.T_closed_att0 = T_reg @ T_sa                # attachment CAD (m) -> scene, closed
        self.att, self.fr_att = P3.import_part("teeth_attachment", I, {**M, "part": B.material(
            "attach", ATTACH_COL, 0.4)}, with_tags=False)
        self.jaw_arr, self.fr_mp = P3.import_part("mouth_marker", I, M)
        self.T_am = geo.make_T(None, np.array(P3.JAW_ARRAY_ON_ATTACHMENT_MM) * 1e-3)
        self.F_mand_closed = geo.maxillary_frame(model["mand_point_2"], model["mand_point_3"],
                                                 model["mand_point_1"])
        self._seat_setup()
        seat = self._seat(SEAT_TILT)
        self.report["seat"] = {**{k: x for k, x in seat.items() if k != "T"}, "used": SEAT_TILT,
                               "clamp_tol_mm": CLAMP_TOL_MM, "band_tol_mm": BAND_TOL_MM}
        print("seat:", json.dumps(self.report["seat"]))
        self._apply_bend(seat["arm_bend_mm_back_up_out"])
        # rest opening: the hood on the lower incisors keeps the teeth apart
        self._condylar_axis(model["mand_point_1"])
        self.rest_deg = self._rest_opening(seat["T"])
        R = B.to_numpy(B.rot_about(*self.cond_axis, self.rest_deg))
        self.R_rest = R
        for k in ("mandible", "lower_teeth_obj"):
            sk[k].data.transform(B.to_matrix(R))
        self.T_scene_att = R @ seat["T"]
        self.T_scene_mm = self.T_scene_att @ self.T_am
        self.report["rest_opening_deg"] = self.rest_deg

        # head array (graphical-abstract placement: nose rest on the nasal bridge, against the skin)
        self.hm, self.fr_hp = P3.import_part("head_marker", I, M)
        R_down = np.array([[-1.0, 0, 0], [0, 0, -1.0], [0, -1.0, 0]])  # CAD -> scene (turned 180 deg)
        V = self.fr_hp["V"] * 1e-3 @ R_down.T
        t = np.array([HEAD_CX - (V[:, 0].min() + V[:, 0].max()) / 2, -0.32 - V[:, 1].min(),
                      NASION_Z - V[:, 2].min()])
        W = V + t
        sel = (np.abs(W[:, 0] - HEAD_CX) < 0.06) & (W[:, 2] > NASION_Z + 0.025)
        best = min(h[3] for p in W[sel] for h in [self.hbvh.ray_cast(Vector(p), Vector((0, 1, 0)), 0.2)]
                   if h[0] is not None)
        t[1] += best - GAP
        self.T_scene_hm = geo.make_T(R_down, t)
        self.hm.matrix_world = P3.mm_to_scene(self.T_scene_hm)

        # pointer with its steel dart point
        self.ptr, self.fr_ct = P3.import_part("calibration_tool", I, {**M, "part": M["pointer"]})
        self.dart, dart_mm = P3.dart_tip("pointer_dart", self.fr_ct["V"], self.fr_ct["F"],
                                         self.fr_ct["tip_cad"], M["steel"], self.ptr)
        self.report["dart_point_mm"] = round(dart_mm, 1)

        # landmarks (scene, closed mouth)
        Msk = np.array(anatomy.skull_matrix())
        lmY = I["landmarks"]["landmarks"]
        self.lm = {}
        for n in ORDER:
            e = lmY[n]
            if e["frame"] not in ("skull", "head"):
                raise SystemExit(f"{n}: frame {e['frame']!r} is no longer used; run --pick-landmarks")
            p = np.array(e["point"], float)
            p = geo.apply(Msk, p) if e["frame"] == "skull" else p
            self.lm[n] = geo.apply(R, p) if LM_JAW[n] != "maxilla" else p
        self.F_max = geo.maxillary_frame(self.lm["max_point_2"], self.lm["max_point_3"], self.lm["max_point_1"])
        self.F_mand = geo.maxillary_frame(self.lm["mand_point_2"], self.lm["mand_point_3"], self.lm["mand_point_1"])
        self.report["frames"] = self._frame_report()

        # mandible group
        self.jaw = B.empty("jaw_group")
        for o in (sk["mandible"], sk["lower_teeth_obj"]):
            o.parent = self.jaw
        self._skin_rig()
        self._landmark_objects()
        self._frame_objects()
        self._motion()
        self._mouth_floor()
        self._rig()
        self._cables()
        B.soft_lights((HEAD_CX, -0.08, 0.71), HEAD_CX, LIGHT_SCALE)
        hv = B.world_verts(self.head)
        self.shadow = B.ground_shadow((HEAD_CX, -0.035, hv[:, 2].min() - 0.002), 0.17)
        k_px = self.sc.render.resolution_x / float(self.sb.get("size", (1400, 1080))[0])   # --width
        B.outlines(self.sc, [self.att, self.jaw_arr, self.hm, self.ptr], OUTLINE_COL, OUTLINE_PX * k_px)
        self.set_time(0.0)

    # -- timing --
    def _schedule(self):
        """Times of the landmark shot: per point the start of the move, the contact and the
        moment the pointer leaves."""
        sh = {s["id"]: s for s in self.sb["shots"]}
        L = self.sb["landmarks"]
        t = sh["landmarks"]["start"]
        self.sched = []
        for n in ORDER:
            mv = L.get("move_s_at", {}).get(n, L["move_s"])
            hd = L.get("hold_s_at", {}).get(n, L["hold_s"])
            self.sched.append({"n": n, "move": t, "contact": t + mv, "leave": t + mv + hd})
            t += mv + hd
        self.report["landmark_schedule"] = [{k: (round(v, 2) if isinstance(v, float) else v)
                                             for k, v in s.items()} for s in self.sched]

    # -- seat --
    def _tilt(self, T_closed_att) -> float:
        """Tilt of the jaw array below the mandibular occlusal axis (deg, as host.array_tilt)."""
        T_mp = P3.cad_to_scene(T_closed_att @ self.T_am, self.fr_mp["T_cad_body"])
        x = (geo.inv(T_mp) @ self.F_mand_closed)[:3, 0]
        return float(np.degrees(np.arctan2(x[1], x[2])))

    def _region_coords(self, P_cad_mm):
        """Coordinates (mm) in the mandibular frame at the carried-over seat: the frame in which
        the regions and the bend of the arms are defined (fixed to the part)."""
        return geo.apply(geo.inv(self.F_mand_closed) @ self.T_closed_att0, np.asarray(P_cad_mm) * 1e-3) * 1e3

    def _regions(self, L):
        hood = (np.abs(L[:, 1]) < HOOD_REGION_MM["half_width"]) & (L[:, 0] > HOOD_REGION_MM["x_min"])
        clamp = np.abs(L[:, 1]) >= CLAMP_REGION_MM["half_width_min"]
        return {"hood": hood, "clamp": clamp, "arc": ~hood & ~clamp}

    def _bend(self, P_cad_mm, bend):
        """Points of the part with both molar arms bent by ``bend`` = (back, up, out) mm at the
        clamps (the PETG arc bends: no change at the hood, a smooth ramp along the arms,
        BEND_RAMP_MM; symmetric)."""
        b = tuple(float(v) for v in (bend or (0, 0, 0)))
        if not any(b):
            return np.asarray(P_cad_mm, float).copy()
        L = self._region_coords(P_cad_mm)
        r = _ramp(L[:, 0], *BEND_RAMP_MM)
        L[:, 0] -= b[0] * r
        L[:, 2] += b[1] * r
        L[:, 1] += np.sign(L[:, 1]) * b[2] * r
        return geo.apply(geo.inv(self.T_closed_att0) @ self.F_mand_closed, L * 1e-3) * 1e3

    def _seat_setup(self):
        from mathutils.bvhtree import BVHTree
        self.att_V0 = self.fr_att["V"].copy()
        self.att_pts0 = B.surface_samples(self.att_V0, self.fr_att["F"], SEAT_SAMPLES)    # CAD mm
        self.att_reg = self._regions(self._region_coords(self.att_pts0))
        self.lt_V = B.world_verts(self.sk["lower_teeth_obj"])        # closed
        self.lt_bvh = B.bvh_of(self.sk["lower_teeth_obj"])
        Lt = geo.apply(geo.inv(self.F_mand_closed), self.lt_V) * 1e3
        self.lt_reg = self._regions(Lt)
        self._geom = {}

        def geom(s):
            s = tuple(float(v) for v in (s or (0, 0, 0)))
            if s not in self._geom:
                V = self._bend(self.att_V0, s)
                self._geom[s] = (V, self._bend(self.att_pts0, s),
                                 BVHTree.FromPolygons([tuple(v) for v in V], [tuple(f) for f in self.fr_att["F"]]))
            return self._geom[s]
        self.att_geom = geom

    def _depths(self, T, s=None) -> dict:
        """Per region the deepest attachment point inside the lower teeth and the deepest tooth
        vertex inside the attachment (mm), for ``T`` = attachment CAD (m) -> scene and the bend
        ``s`` of the arms. Inside = odd number of ray crossings (both meshes are closed); the
        attachment is sampled on its faces (it has few vertices)."""
        V, pts, bvh = self.att_geom(s)
        P = geo.apply(T, pts * 1e-3)
        lo, hi = self.lt_V.min(0) - 1e-3, self.lt_V.max(0) + 1e-3
        idx = np.flatnonzero(((P > lo) & (P < hi)).all(axis=1))
        d1 = np.zeros(len(P))
        for i in idx[B.inside(self.lt_bvh, P[idx], 1.0, 0.05)]:
            d1[i] = self.lt_bvh.find_nearest(Vector(P[i]))[3] * 1e3
        Q = geo.apply(geo.inv(T), self.lt_V) * 1e3                    # teeth in CAD mm
        lo, hi = V.min(0) - 1, V.max(0) + 1
        idx = np.flatnonzero(((Q > lo) & (Q < hi)).all(axis=1))
        d2 = np.zeros(len(Q))
        for i in idx[B.inside(bvh, Q[idx], 1e3, 200.0)]:
            d2[i] = bvh.find_nearest(Vector(Q[i]))[3]
        out = {}
        for r in ("hood", "arc", "clamp"):
            a, b = d1[self.att_reg[r]], d2[self.lt_reg[r]]
            out[r] = (float(a.max()) if len(a) else 0.0, float(b.max()) if len(b) else 0.0)
        return out

    def _hood_gap(self, T, s=None) -> float:
        """Vertical gap (mm, along the mandibular z) from the lower incisal point up to the hood's
        underside; negative when the hood reaches below the incisal edge (clamping overlap)."""
        _, _, bvh = self.att_geom(s)
        up = self.F_mand_closed[:3, 2]
        o = self.model["mand_point_1"] - up * 0.004
        Ti = geo.inv(T)
        h = bvh.ray_cast(Vector(geo.apply(Ti, o) * 1e3), Vector(Ti[:3, :3] @ up), 60.0)
        return float("nan") if h[0] is None else float(h[3] - 4.0)

    def _moved(self, T, q):
        """``T`` moved by q = (anterior, up) mm in the mandibular frame."""
        F = self.F_mand_closed
        return geo.make_T(None, (F[:3, 0] * q[0] + F[:3, 2] * q[1]) * 1e-3) @ T

    def _seat(self, variant) -> dict:
        """The attachment pose (closed mouth) and arm bend for a tilt variant: turned about the
        lower incisal edge to the target tilt; then (1) moved anterior and up (the tilt stays) so
        that the hood rests on the incisal edges (vertical gap HOOD_GAP_MM) with hood and arc
        within their tolerances; (2) the least bend of the molar arms (SEAT_SEARCH bend_*) with
        which the clamps hold the teeth within CLAMP_TOL_MM and the arc stays within
        BAND_TOL_MM (else the bend with the least excess). Cached by its inputs."""
        import hashlib
        inc = self.model["mand_point_1"]
        T0 = self.T_closed_att0

        def turned(deg):
            return B.to_numpy(B.rot_about(inc, T0[:3, 0], deg)) @ T0
        tilt0 = self._tilt(T0)
        at = self.I.get("array_tilt") or {}
        target = {"cad": None, "participant": at.get("participant_deg"),
                  "cohort": at.get("cohort_median_deg")}[variant]
        deg = 0.0
        if target is not None:
            slope = self._tilt(turned(1.0)) - tilt0
            deg = (target - tilt0) / slope
            for _ in range(3):
                deg += (target - self._tilt(turned(deg))) / slope
        T = turned(deg)
        key = hashlib.sha256(json.dumps(["v3", np.round(T, 9).tolist(), SEAT_SEARCH, CLAMP_TOL_MM,
                                         BAND_TOL_MM, HOOD_GAP_MM, HOOD_REGION_MM, CLAMP_REGION_MM,
                                         BEND_RAMP_MM, SEAT_SAMPLES, len(self.lt_V)]).encode()).hexdigest()[:16]
        cache = OUT / "seat_cache.json"
        memo = json.loads(cache.read_text()) if cache.is_file() else {}
        ss = SEAT_SEARCH
        if key in memo:
            q, s = memo[key]["q"], memo[key]["bend"]
        else:
            def cost(q):
                Tq = self._moved(T, q)
                d = self._depths(Tq)
                g = self._hood_gap(Tq)
                g = 10.0 if not np.isfinite(g) else g
                return (10 * max(0.0, max(d["hood"]) - CLAMP_TOL_MM)
                        + 10 * max(0.0, max(d["arc"]) - BAND_TOL_MM) + abs(g - HOOD_GAP_MM))
            grid = [(x, z) for x in np.arange(ss["anterior_mm"][0], ss["anterior_mm"][1] + 1e-9, ss["anterior_mm"][2])
                    for z in np.arange(ss["up_mm"][0], ss["up_mm"][1] + 1e-9, ss["up_mm"][2])]
            costs = [cost(g) for g in grid]
            q, c = np.array(grid[int(np.argmin(costs))], float), float(min(costs))
            step = np.array([ss["anterior_mm"][2], ss["up_mm"][2]]) / 2
            while step.max() >= ss["min_step_mm"]:
                moved = False
                for i in range(2):
                    for sg in (1, -1):
                        qq = q.copy()
                        qq[i] += sg * step[i]
                        cc = cost(qq)
                        if cc < c - 1e-4:
                            q, c, moved = qq, cc, True
                if not moved:
                    step = step / 2
            q = [round(float(v), 3) for v in q]
            Tq = self._moved(T, q)

            def bcost(b):
                d = self._depths(Tq, tuple(b))
                excess = (max(0.0, max(d["clamp"]) - CLAMP_TOL_MM) + max(0.0, max(d["arc"]) - BAND_TOL_MM)
                          + max(0.0, max(d["hood"]) - CLAMP_TOL_MM))
                return excess + BEND_COST * float(np.abs(b).sum())
            lim = np.array(ss["bend_mm"], float)
            b, c = np.zeros(3), bcost(np.zeros(3))
            step = float(ss["bend_step_mm"][0])
            while step >= ss["bend_step_mm"][1]:
                moved = False
                for i in range(3):
                    for sg in (1, -1):
                        bb = b.copy()
                        bb[i] = np.clip(bb[i] + sg * step, *lim[i])
                        cc = bcost(bb)
                        if cc < c - 1e-4:
                            b, c, moved = bb, cc, True
                if not moved:
                    step /= 2
            s = [round(float(v), 3) for v in b]
            memo[key] = {"q": q, "bend": s}
            OUT.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(memo, indent=1))
        Tq = self._moved(T, q)
        d = self._depths(Tq, s)
        return {"T": Tq, "target_tilt_deg": None if target is None else round(target, 2),
                "tilt_deg": round(self._tilt(Tq), 2), "turn_deg": round(deg, 2),
                "move_mm_anterior_up": q, "arm_bend_mm_back_up_out": s,
                "hood_gap_mm": round(self._hood_gap(Tq, s), 2),
                "overlap_mm": {r: {"part_in_teeth": round(v[0], 2), "teeth_in_part": round(v[1], 2)}
                               for r, v in d.items()}}

    def _apply_bend(self, s):
        """The bent arms on the drawn attachment and in the checks of the scene."""
        V = self._bend(self.att_V0, s)
        me = self.att.data
        me.vertices.foreach_set("co", V.astype(np.float64).ravel())
        me.update()
        self.fr_att["V"] = V

    def _frame_report(self):
        T_mp = P3.cad_to_scene(self.T_scene_mm, self.fr_mp["T_cad_body"])
        T_mp_mand = geo.inv(T_mp) @ self.F_mand
        x = T_mp_mand[:3, 0]
        inc_mp = geo.apply(geo.inv(T_mp), self.lm["mand_point_1"]) * 1e3
        return {"jaw_array_tilt_deg": round(float(np.degrees(np.arctan2(x[1], x[2]))), 1),
                "lower_incisor_in_jaw_array_mm": [round(float(v), 1) for v in inc_mp],
                "maxillary_frame_axes": np.round(self.F_max[:3, :3], 3).tolist(),
                "condyles_in_maxillary_mm": {n: [round(float(v), 1) for v in
                                                 geo.apply(geo.inv(self.F_max), self.lm[n]) * 1e3]
                                             for n in ("tmj_left", "tmj_right")}}

    def _condylar_axis(self, incisor):
        heads = anatomy.condylar_heads(B.world_verts(self.sk["mandible"]))
        self.cond_axis = (heads["left"]["centre"], heads["left"]["centre"] - heads["right"]["centre"])
        # sign: positive opening moves the incisor down
        Mo = B.rot_about(*self.cond_axis, 10)
        if (Mo @ Vector(incisor)).z > incisor[2]:
            self.cond_axis = (self.cond_axis[0], -self.cond_axis[1])

    def _rest_opening(self, T_closed_att):
        """Smallest opening about the condylar axis (REST_STEP_DEG steps) at which neither the
        attachment nor the lower crowns enter the upper teeth (REST_CLEAR_MM of air)."""
        ut = B.bvh_of(self.sk["upper_teeth"])
        Va = self.fr_att["V"][:: max(1, len(self.fr_att["V"]) // 3000)]
        pa = geo.apply(T_closed_att, Va * 1e-3)
        pts = np.vstack([pa, self.lt_V[:: max(1, len(self.lt_V) // 4000)]])
        for k in range(int(REST_MAX_DEG / REST_STEP_DEG) + 1):
            deg = k * REST_STEP_DEG
            R = B.rot_about(*self.cond_axis, deg)
            bad = 0
            for p in pts:
                q = R @ Vector(p)
                loc, nrm, _, d = ut.find_nearest(q, 0.01)
                if loc is not None and ((q - loc).dot(nrm) < 0 or d < REST_CLEAR_MM * 1e-3):
                    bad += 1
            if bad == 0:
                return deg
        return REST_MAX_DEG

    def _skin_rig(self):
        """Armature with a fixed head bone and a jaw bone; the skin and the muscles follow the jaw
        by weights; each electrode takes the jaw weight of the skin under it."""
        arm = bpy.data.armatures.new("rig")
        self.rig = B.link(bpy.data.objects.new("rig", arm))
        bpy.context.view_layer.objects.active = self.rig
        bpy.ops.object.mode_set(mode="EDIT")
        for name, h, t in (("head", (HEAD_CX, 0.0, 0.80), (HEAD_CX, 0.0, 0.85)),
                           ("jaw", (HEAD_CX, 0.0, 0.70), (HEAD_CX, -0.05, 0.70))):
            eb = arm.edit_bones.new(name)
            eb.head, eb.tail = h, t
        bpy.ops.object.mode_set(mode="OBJECT")
        stomion = 0.5 * (self.lm["mand_point_1"] + self.lm["max_point_1"]) + np.array([0, -0.012, 0])
        mand_v = B.world_verts(self.sk["mandible"])
        hv = B.world_verts(self.head)
        w = anatomy.jaw_weights(self.head, self.lm["tmj_left"], self.lm["tmj_right"], stomion,
                                neck_z=mand_v[:, 2].min() - 0.012)
        for o in [self.head, *self.muscles.values()]:
            md = o.modifiers.new("rig", "ARMATURE")
            md.object = self.rig
            if o is not self.head:
                md.use_deform_preserve_volume = True      # dual quaternions: no collapse
        self.el_w = {k: float(w[np.argmin(np.linalg.norm(hv - np.array(c), axis=1))])
                     for k, (_, c) in self.el.items()}
        self.belly_w = {k: float(w[np.argmin(np.linalg.norm(hv - p, axis=1))]) for k, p in self.bellies.items()}

    def _landmark_objects(self):
        self.dots = {}
        for n in ORDER:
            d = B.dot(f"lm_{n}", self.lm[n], DOT_R, LM_COL[LM_JAW[n]])
            if LM_JAW[n] != "maxilla":
                d.parent = self.jaw
            self.dots[n] = d

    def _body_frames(self):
        T_hp = P3.cad_to_scene(self.T_scene_hm, self.fr_hp["T_cad_body"])
        T_mp = P3.cad_to_scene(self.T_scene_mm, self.fr_mp["T_cad_body"])
        T_hi = P3.cad_to_scene(self.T_scene_hm, self.fr_hp["T_cad_imu"])
        T_ji = P3.cad_to_scene(self.T_scene_mm, self.fr_mp["T_cad_imu"])
        return {"head_array": T_hp, "jaw_array": T_mp, "head_imu": T_hi, "jaw_imu": T_ji}

    def _frame_objects(self):
        self.frames = {}
        for key, T, kind in (("maxillary", self.F_max, "anat"), ("mandibular", self.F_mand, "anat"),
                             *[(k, T, "imu" if "imu" in k else "body") for k, T in self._body_frames().items()]):
            self.frames[key] = B.triad(f"F_{key}", T, FRAME_LEN[kind], self.cam, None)
        for k in ("mandibular", "jaw_array", "jaw_imu"):
            self.frames[k].parent = self.jaw
        # the arrays' frames move with the arrays as they slide on (children of the parts)
        for k, part, T in (("head_array", self.hm, self.T_scene_hm), ("head_imu", self.hm, self.T_scene_hm)):
            mw = self.frames[k].matrix_world.copy()
            self.frames[k].parent = part
            self.frames[k].matrix_parent_inverse = P3.mm_to_scene(T).inverted()
            self.frames[k].matrix_world = mw
        # pointer tip frame: a child of the pointer object (CAD mm)
        Tt = self.fr_ct["T_cad_body"].copy()
        Tt[:3, 3] = self.fr_ct["tip_cad"]
        self.ptr.matrix_world = Matrix.Identity(4)
        tri = B.triad("F_pointer", P3.cad_to_scene(np.eye(4), Tt), FRAME_LEN["body"], self.cam, None)
        tri.matrix_world = Matrix.Scale(1000, 4) @ tri.matrix_world
        tri.parent = self.ptr
        self.frames["pointer"] = tri

    def register_take(self):
        """``T_scene<-participant maxillary frame`` (m): the rotation of the weighted least-squares
        rigid fit of the participant's eight landmarks at the first pose of the take (store, its
        maxillary frame, mm) onto the model's (scene, the mouth at its rest opening), the
        condyle points weighted CONDYLE_WEIGHT, and the translation that puts the midpoint of
        its two condyle points on the model's; residuals (and the arch sizes) in the report."""
        P = self.I["motion"]["landmarks_mm"]
        names = [n for n in ORDER if P.get(n) is not None]
        A = np.array([P[n] for n in names], float) * 1e-3
        Q = np.array([self.lm[n] for n in names])
        w = np.array([CONDYLE_WEIGHT if n.startswith("tmj") else 1.0 for n in names])
        S = geo.kabsch_weighted(A, Q, w)
        cp = 0.5 * (np.array(P["tmj_left"]) + np.array(P["tmj_right"])) * 1e-3
        cm = 0.5 * (self.lm["tmj_left"] + self.lm["tmj_right"])
        S[:3, 3] = cm - S[:3, :3] @ cp
        res = np.linalg.norm(geo.apply(S, A) - Q, axis=1) * 1e3
        sz = {"participant": float(np.linalg.norm(A[names.index("tmj_left")] - A[names.index("tmj_right")])),
              "model": float(np.linalg.norm(self.lm["tmj_left"] - self.lm["tmj_right"]))}
        self.report["take_registration"] = {
            "condyle_weight": CONDYLE_WEIGHT,
            "residual_mm": {n: round(float(r), 1) for n, r in zip(names, res)},
            "condyle_distance_mm": {k: round(v * 1e3, 1) for k, v in sz.items()},
            "rotation_deg": round(float(np.degrees(np.arccos(np.clip((np.trace(S[:3, :3] @ self.F_max[:3, :3].T)
                                                                     - 1) / 2, -1, 1)))), 1)}
        return S

    def _motion(self):
        """The measured take on the model: ``D(t) = S T(t) S^-1`` with ``T(t)`` the motion of the
        mandible relative to the first pose of the take (participant's maxillary frame) and
        ``S`` from :meth:`register_take`. The excursions of the condyle points and of the lower
        incisor, shown against measured, and the clearance of the condylar heads in the fossae
        go into the report."""
        m = self.I.get("motion")
        self.mot = None
        if not m:
            return
        t = np.array(m["t_s"])
        R = np.array(m["R"])
        td = np.array(m["t_mm"]) * 1e-3
        S = self.register_take() if m.get("landmarks_mm") else self.F_max
        self.S_take = S
        Si = geo.inv(S)
        D = np.array([S @ geo.make_T(Rk, tk) @ Si for Rk, tk in zip(R, td)])
        th = np.array(m["theta_deg"], float)
        self.mot = {"t": t, "D": D, "theta": th, "i_peak": int(np.nanargmax(th)),
                    "t_peak": float(t[int(np.nanargmax(th))])}
        self.path_pts = np.array([geo.apply(Dk, self.lm["mand_point_1"]) for Dk in D])
        self.path_peak = self.path_pts[int(np.argmin(self.path_pts[:, 2]))]
        self._first_opening()
        self.report["take_excursion_mm"] = self._excursions()
        self.report["condyle_fossa"] = self._fossa_check()

    def _excursions(self) -> dict:
        """Largest displacement from the first pose and the displacement at the largest opening
        (in the model's / the participant's maxillary frame: x anterior, y left, z superior), mm,
        shown (model landmarks moved by D) and measured (store trajectories)."""
        m = self.I["motion"]
        D, ip = self.mot["D"], self.mot["i_peak"]
        Rm = self.F_max[:3, :3]
        out = {}
        for n, key in (("mand_point_1", "incisor"), ("tmj_left", "tmj_left"), ("tmj_right", "tmj_right")):
            P = np.array([geo.apply(Dk, self.lm[n]) for Dk in D])
            d = P - P[0]
            meas = np.array(m["trajectories_mm"][key], float)
            dm = meas - meas[0]
            out[n] = {"shown_max": round(float(np.linalg.norm(d, axis=1).max() * 1e3), 1),
                      "measured_max": round(float(np.nanmax(np.linalg.norm(dm, axis=1))), 1),
                      "shown_at_peak_xyz": [round(float(v), 1) for v in Rm.T @ d[ip] * 1e3],
                      "measured_at_peak_xyz": [round(float(v), 1) for v in dm[ip]]}
        heads = anatomy.condylar_heads(B.world_verts(self.sk["mandible"]))   # rest opening, scene
        for side in ("left", "right"):
            c = heads[side]["centre"]
            P = np.array([geo.apply(Dk, c) for Dk in D]) - c
            out[f"condylar_head_{side}"] = {"shown_max": round(float(np.linalg.norm(P, axis=1).max() * 1e3), 1),
                                            "shown_at_peak_xyz": [round(float(v), 1) for v in Rm.T @ P[ip] * 1e3]}
        out["opening_deg_measured"] = [round(float(np.nanmin(self.mot["theta"])), 1),
                                       round(float(np.nanmax(self.mot["theta"])), 1)]
        return out

    def _fossa_check(self) -> dict:
        """Per condyle over the take: the gap from the top of the condylar head (mandible
        vertices within CONDYLE_SAMPLE_MM of its top, above its centre) up to the roof of the
        fossa or the articular eminence, along the superior axis of the maxillary frame. A ray
        that leaves through an upward face starts inside the bone: that point has entered the
        cranium (depth = its distance)."""
        cr = B.bvh_of(self.sk["cranium"])
        V = B.world_verts(self.sk["mandible"])
        heads = anatomy.condylar_heads(V)
        up = Vector(self.F_max[:3, 2])
        out = {}
        for side in ("left", "right"):
            h = heads[side]
            sel = (np.linalg.norm(V - h["top"], axis=1) < CONDYLE_SAMPLE_MM * 1e-3) & (V[:, 2] > h["centre"][2])
            pts = V[sel]
            gaps, depth = [], 0.0
            for Dk in self.mot["D"]:
                g = 1.0
                for p in geo.apply(Dk, pts):
                    loc, nrm, _, d = cr.ray_cast(Vector(p), up, 0.03)
                    if loc is None:
                        continue
                    if nrm.dot(up) > 0:
                        if d < FOSSA_ROOF_MAX:          # else a hole of the CC0 mesh, no roof
                            depth = max(depth, d)
                    else:
                        g = min(g, d)
                gaps.append(g)
            gaps = np.array(gaps) * 1e3
            out[side] = {"gap_mm_rest": round(float(gaps[0]), 2), "gap_mm_min": round(float(gaps.min()), 2),
                         "gap_mm_at_peak": round(float(gaps[self.mot["i_peak"]]), 2),
                         "max_depth_in_cranium_mm": round(depth * 1e3, 2), "points": int(len(pts))}
        return out

    def take_pose(self, tt) -> np.ndarray:
        """The world motion of the mandible at real time ``tt`` (s) of the take (rotations slerped,
        translations linear)."""
        tt = float(np.clip(tt, 0, self.mot["t"][-1]))
        i = int(np.clip(np.searchsorted(self.mot["t"], tt) - 1, 0, len(self.mot["t"]) - 2))
        w = (tt - self.mot["t"][i]) / (self.mot["t"][i + 1] - self.mot["t"][i])
        D0, D1 = self.mot["D"][i], self.mot["D"][i + 1]
        q = B.to_matrix(D0).to_quaternion().slerp(B.to_matrix(D1).to_quaternion(), w)
        return geo.make_T(np.array(q.to_matrix()), D0[:3, 3] * (1 - w) + D1[:3, 3] * w)

    def _mouth_floor(self):
        """The floor of the mouth (mylohyoid, schematic): an opaque surface inside the lower arch,
        MOUTH_FLOOR_MM below the lingual edge of the teeth, closed behind the last molars, moving
        with the mandible, so that the digastrics under it are not seen through the open
        mouth."""
        R = self.R_rest
        rim = []
        teeth = self.sk["lower_teeth"]
        cen = np.mean([v.mean(0) for s_ in ("left", "right") for v in teeth[s_]], axis=0)
        for s_, order in (("left", 1), ("right", -1)):
            seq = teeth[s_] if order == -1 else teeth[s_][::-1]
            for v in seq:
                c = v.mean(0)
                d = cen - c
                d[2] = 0
                d /= max(np.linalg.norm(d), 1e-9)
                rim.append(c + d * MOUTH_FLOOR_MM[0] * 1e-3 - np.array([0, 0, MOUTH_FLOOR_MM[1] * 1e-3]))
        # rim runs from the left last molar to the incisors to the right last molar: close it
        # behind (posterior = +y) along a shallow arc
        a, b = rim[-1], rim[0]
        for u in np.linspace(0.2, 0.8, 4):
            q = a * (1 - u) + b * u
            q = q + np.array([0, MOUTH_FLOOR_MM[2] * 1e-3 * math.sin(math.pi * u), 0])
            rim.append(q)
        rim = np.array(rim)
        c0 = rim.mean(0) - np.array([0, 0, 0.004])
        V = np.vstack([c0, rim])
        V = geo.apply(R, V)
        n = len(rim)
        F = [(0, 1 + i, 1 + (i + 1) % n) for i in range(n)]
        o = B.mesh_from_numpy("mouth_floor", V, F, B.material("mouth_floor", MOUTH_FLOOR_COL, 0.7))
        sub = o.modifiers.new("sub", "SUBSURF")
        sub.levels = sub.render_levels = 2
        B.smooth(o)
        o.parent = self.jaw
        self.floor = o

    def _rig(self):
        """The recorder in front of the face (RIG_*): base, both cameras aimed at the jaw array,
        the Pi 5 with the HAT between them."""
        J = geo.apply(P3.cad_to_scene(self.T_scene_mm, self.fr_mp["T_cad_body"]), np.zeros(3))
        h = math.sqrt(max(RIG_CAM_DIST ** 2 - (RIG_BASELINE / 2) ** 2 - RIG_DROP ** 2, 0.01))
        c = J + np.array([0.0, -h, -RIG_DROP - 0.034])
        self.rig_objs, self.rig_anchors = REC.rig(c, RIG_BASELINE, J)
        self.rig_objs.append(B.ground_shadow((c[0], c[1], c[2] - 0.0125), 0.36, 0.16))   # on the table
        self.rig_objs[-1].scale = (0.36, 0.12, 1.0)
        self.report["rig"] = {"baseline_m": RIG_BASELINE, "camera_to_jaw_array_m": [
            round(float(np.linalg.norm(self.rig_anchors[k] - J)), 3) for k in ("camera_l", "camera_r")]}

    def _cables(self):
        """Cables from the sEMG electrodes and both IMUs to the HAT (schematic, 2026-12-02):
        thin leads along the skin to a gathering point below and behind each ear (the jaw at
        rest), one loom per side down the side of the neck and over the chest to the HAT, one
        muted colour, faded in only in the recorder and summary shots (storyboard ``cables``).
        No cable crosses the face, the landmarks or the teeth attachment."""
        mat = B.material("cable", CABLE_COL, 0.62)
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        self.cable_alpha = mat.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
        hb, cx = self.hbvh, HEAD_CX

        def lat(y, z, side, out):
            p, n = emg.lateral_hit(hb, y, z, side)
            return np.array(p) + np.array(n) * out

        def below(x, y, out):
            # from inside the floor of the mouth down to the submental skin
            h = hb.ray_cast(Vector((x, y, 0.665)), Vector((0, 0, -1)), 0.2)
            return np.array(h[0]) - np.array([0, 0, out])

        J = self.R_rest
        hv = B.world_verts(self.head)
        zb = float(hv[:, 2].min())
        objs = []
        ends = {}
        for side, s_ in ((1, "l"), (-1, "r")):
            W = lat(*CABLE_PTS["behind_ear"], side, 0.008)
            G = lat(*CABLE_PTS["gather"], side, 0.010)
            M = lat(*CABLE_PTS["below_lobe"], side, 0.008)
            U1 = below(cx + side * CABLE_PTS["under_jaw"][0][0], CABLE_PTS["under_jaw"][0][1], 0.008)
            U2 = below(cx + side * CABLE_PTS["under_jaw"][1][0], CABLE_PTS["under_jaw"][1][1], 0.008)
            leads = []
            for key, via in (("temporalis", [W]), ("masseter", [M]), ("digastric", [U1, U2])):
                o, c = self.el[f"{key}_{s_}"]
                w = self.el_w[f"{key}_{s_}"]
                Mb = (1 - w) * np.eye(4) + w * J
                T = Mb @ np.array(self.el0[f"{key}_{s_}"])
                n = T[:3, 2]
                for k in (-1, 1):                            # one lead per disc of the pair
                    p0 = geo.apply(T, np.array([k * 0.010, 0, 0.0068]))
                    leads.append([p0, p0 + n * 0.008, *via, G])
            if side == 1:                                   # reference electrode (left forehead)
                T = np.array(self.el0["drl"])
                p0 = geo.apply(T, np.array([0, 0, 0.0068]))
                leads.append([p0, p0 + T[:3, 2] * 0.008, lat(*CABLE_PTS["temple"], 1, 0.008), W, G])
            else:                                           # head IMU along the bar, jaw IMU under the chin
                Hv = B.world_verts(self.hm)
                bar = Hv[Hv[:, 2] > NASION_Z + 0.03]
                tip = bar[np.argmin(bar[:, 0])]
                imu_h = geo.apply(P3.cad_to_scene(self.T_scene_hm, self.fr_hp["T_cad_imu"]), np.zeros(3))
                imu_j = geo.apply(P3.cad_to_scene(self.T_scene_mm, self.fr_mp["T_cad_imu"]), np.zeros(3))
                leads.append([imu_h, imu_h + np.array([0, -0.006, 0.006]), tip + np.array([0, -0.004, 0.006]),
                              lat(*CABLE_PTS["temple"], -1, 0.010), W, G])
                leads.append([imu_j, imu_j + np.array([0, 0, -0.012]),
                              below(cx - 0.02, CABLE_PTS["under_jaw"][0][1] - 0.02, 0.016), U1, U2, G])
            for k, L in enumerate(leads):
                P = REC.off_skin(L, hb, 0.004)
                P[0] = L[0]
                objs.append(REC.cable(f"lead_{s_}_{k}", P, CABLE_R["lead"], mat))
            # loom: down the side of the neck, over the chest, then to the HAT
            N = lat(*CABLE_PTS["neck"], side, 0.010)
            Cf = np.array(hb.ray_cast(Vector((cx + side * CABLE_PTS["chest"][0], -0.40, zb + CABLE_PTS["chest"][1])),
                                      Vector((0, 1, 0)), 0.5)[0]) + np.array([0, -0.012, 0])
            ends[s_] = (G, N, Cf)
        rec = np.asarray(self.rig_anchors["recorder"], float)
        to_head = np.array([HEAD_CX, -0.03, rec[2]]) - rec
        to_head /= np.linalg.norm(to_head)
        for k, (s_, (G, N, Cf)) in enumerate(sorted(ends.items())):
            H = rec + to_head * 0.034 + np.array([0.006 * (1 if s_ == "l" else -1), 0, 0.008])
            mid = 0.5 * (Cf + H) + np.array([0, 0, -CABLE_SAG])
            P = REC.off_skin([G, N, Cf], hb, 0.008)
            P = np.vstack([P, mid, H + to_head * 0.05 + np.array([0, 0, 0.01]), H])
            objs.append(REC.cable(f"loom_{s_}", P, CABLE_R["loom"], mat))
        self.cable_objs = objs
        self.report["cables"] = {"leads": len(objs) - 2, "looms": 2}

    def jaw_steps(self) -> dict:
        """The largest change of the mandible pose from one frame to the next (rotation, deg, and
        lower-incisor displacement, mm), inside the played take and outside it: outside, every
        change is an eased blend, so the jaw never jumps between shots."""
        fps = float(self.sb["fps"])
        end = max(s["start"] + s["duration"] for s in self.sb["shots"])
        m = {s["id"]: s for s in self.sb["shots"]}["motion"]
        live_end = m["start"] + (self.mot["t"][-1] if self.mot is not None else 0) / float(
            self.sb["motion"].get("playback", 1.0))
        inc = self.lm["mand_point_1"]
        prev, out = None, {"take": [0.0, 0.0], "outside": [0.0, 0.0]}
        for j in range(int(round(end * fps)) + 1):
            t = j / fps
            D = self.jaw_delta(t)
            if prev is not None:
                Rr = D[:3, :3] @ prev[:3, :3].T
                ang = float(np.degrees(np.arccos(np.clip((np.trace(Rr) - 1) / 2, -1, 1))))
                dp = float(np.linalg.norm(geo.apply(D, inc) - geo.apply(prev, inc)) * 1e3)
                k = "take" if m["start"] <= t <= live_end + 1 / fps else "outside"
                out[k] = [max(out[k][0], ang), max(out[k][1], dp)]
            prev = D
        return {k: {"max_deg_per_frame": round(v[0], 2), "max_incisor_mm_per_frame": round(v[1], 2)}
                for k, v in out.items()} | {"fps": fps}

    @staticmethod
    def window_alpha(t, windows) -> float:
        """Opacity at t of the storyboard windows [{t0, t1, fade}] (eased in and out)."""
        a = 0.0
        for w in windows:
            f = float(w.get("fade", 0.8))
            u = min((t - w["t0"]) / f, (w["t1"] - t) / f)
            a = max(a, B.smoothstep(u))
        return a

    # -- time --
    def shot_at(self, t):
        shots = self.sb["shots"]
        for s in shots:
            if t < s["start"] + s["duration"]:
                return s
        return shots[-1]

    def take_time(self, t) -> float | None:
        """Real time of the take (s) at story time ``t`` (the motion shot plays it at
        ``motion.playback`` of real time), or None before the motion shot."""
        m = {s["id"]: s for s in self.sb["shots"]}["motion"]
        if self.mot is None or t < m["start"]:
            return None
        return min((t - m["start"]) * float(self.sb["motion"].get("playback", 1.0)), float(self.mot["t"][-1]))

    def open_share(self, t) -> float:
        """How far the mouth is open for the marking (0..1): opens at the start of the landmark
        shot, closes on the way to the first condyle."""
        sh = {s["id"]: s for s in self.sb["shots"]}
        L, s = self.sb["landmarks"], sh["landmarks"]
        if not (s["start"] <= t < s["start"] + s["duration"]):
            return 0.0
        c = self.sched[ORDER.index("tmj_left")]
        u_open = B.smootherstep((t - s["start"]) / L["open_s"])
        u_close = B.smootherstep((t - c["move"]) / (c["contact"] - c["move"]))
        return u_open * (1 - u_close)

    def _first_opening(self):
        """The first opening of the take: from its first pose to the first maximum of the opening
        angle after it has passed half of the take's largest opening (the marking opens along
        it, by angle, so the jaw never runs through a cycle)."""
        th = self.mot["theta"]
        half = th[0] + 0.5 * (np.nanmax(th) - th[0])
        best, crossed = 0, False
        for k in range(len(th)):
            if th[k] > th[best]:
                best = k
            crossed = crossed or th[k] >= half
            if crossed and th[k] < th[best] - 3.0:
                break
        self.open_cm = np.maximum.accumulate(th[:best + 1])
        self.report["marking_opening_deg"] = [round(float(th[0]), 1), round(float(th[best]), 1)]

    def open_pose(self, u) -> np.ndarray:
        """The pose of the take on its first opening at the share ``u`` (0..1) of its opening
        angle (first sample at or above the angle, interpolated with the one before)."""
        cm, t = self.open_cm, self.mot["t"]
        target = cm[0] + float(np.clip(u, 0, 1)) * (cm[-1] - cm[0])
        k = int(np.searchsorted(cm, target))
        if k <= 0:
            return self.take_pose(t[0])
        k = min(k, len(cm) - 1)
        w = 0.0 if cm[k] == cm[k - 1] else (target - cm[k - 1]) / (cm[k] - cm[k - 1])
        return self.take_pose(t[k - 1] + float(np.clip(w, 0, 1)) * (t[k] - t[k - 1]))

    @staticmethod
    def _blend(D0, D1, u) -> np.ndarray:
        q = B.to_matrix(D0).to_quaternion().slerp(B.to_matrix(D1).to_quaternion(), u)
        return geo.make_T(np.array(q.to_matrix()), D0[:3, 3] * (1 - u) + D1[:3, 3] * u)

    def jaw_delta(self, t) -> np.ndarray:
        """World motion of the mandible group at time t: for the marking the take's first opening
        by angle (so the condyles move as measured; about the condylar axis by
        ``landmarks.open_deg`` without a take), in the motion shot the take, held after it, and
        in the summary eased back to the rest pose (``summary.jaw_close_s``). Every change is
        eased: the jaw never jumps between shots."""
        u = self.open_share(t)
        if u > 0:
            if self.mot is not None:
                return self.open_pose(u)
            return B.to_numpy(B.rot_about(*self.cond_axis, self.sb["landmarks"]["open_deg"] * u))
        tt = self.take_time(t)
        if tt is None:
            return np.eye(4)
        D = self.take_pose(tt)
        sm = {s["id"]: s for s in self.sb["shots"]}.get("summary")
        if sm is not None and t >= sm["start"]:
            w = B.smootherstep((t - sm["start"]) / float(self.sb.get("summary", {}).get("jaw_close_s", 2.0)))
            D = self._blend(D, np.eye(4), w)
        return D

    def _cam_row(self, key):
        az, el, dist, tgt, lens = CAMERAS[key["cam"]]
        return [az + key.get("daz", 0.0), el, dist, *tgt, lens]

    def camera_at(self, t):
        keys = self.sb["camera"]
        row = B.pchip([k["t"] for k in keys], [self._cam_row(k) for k in keys], t)
        return self.cam_pose(row[0], row[1], row[2], row[3:6], row[6])

    def cam_pose(self, az, el, dist, tgt, lens):
        a, e = math.radians(az), math.radians(el)
        d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        return np.asarray(tgt) + dist * d, np.asarray(tgt), lens

    def pointer_pose(self, n, tip_scene):
        """``T_scene<-pointer CAD`` with the tip on ``tip_scene``, the rod along the approach of
        ``n`` and the tags turned towards the camera."""
        a = np.array(POINTER_APPROACH[n], float)
        a /= np.linalg.norm(a)
        Tb = self.fr_ct["T_cad_body"]
        tip_b = geo.apply(geo.inv(Tb), self.fr_ct["tip_cad"])          # tip in the body frame, mm
        rod_b = tip_b / np.linalg.norm(tip_b)                          # body: origin -> tip
        cam = np.array(self.cam.location) - tip_scene
        zc = cam - (cam @ a) * a
        zc /= np.linalg.norm(zc)
        z0 = np.array([0, 0, 1.0]) - (rod_b @ [0, 0, 1.0]) * rod_b
        z0 /= np.linalg.norm(z0)
        Bb = np.column_stack([rod_b, z0, np.cross(rod_b, z0)])
        Bs = np.column_stack([-a, zc, np.cross(-a, zc)])
        R = Bs @ Bb.T
        T_scene_body = geo.make_T(R, tip_scene - R @ tip_b * 1e-3)
        Tbi = geo.inv(Tb)
        Tbi[:3, 3] *= 1e-3
        return T_scene_body @ Tbi                                       # scene <- CAD (m)

    def _lm_world(self, n, D):
        return geo.apply(D, self.lm[n]) if LM_JAW[n] != "maxilla" else self.lm[n]

    def _pointer_at(self, t, D):
        """Pointer pose (scene <- CAD m) at t, or None when it is not in the scene."""
        s = {x["id"]: x for x in self.sb["shots"]}["landmarks"]
        if t < s["start"]:
            return None
        last = self.sched[-1]
        if t >= last["leave"]:                                      # leaving along its approach
            u = (t - last["leave"]) / POINTER_EXIT[0]
            if u >= 1:
                return None
            a = np.array(POINTER_APPROACH[last["n"]], float)
            p = self._lm_world(last["n"], D) + a / np.linalg.norm(a) * POINTER_EXIT[1] * B.smootherstep(u)
            T = self.pointer_pose(last["n"], self._lm_world(last["n"], D))
            T[:3, 3] += p - self._lm_world(last["n"], D)
            return T
        k = next(i for i, x in enumerate(self.sched) if t < x["leave"])
        x = self.sched[k]
        n1 = x["n"]
        p1 = self._lm_world(n1, D)
        if t >= x["contact"]:
            return self.pointer_pose(n1, p1)
        u = B.smootherstep((t - x["move"]) / (x["contact"] - x["move"]))
        if k == 0:
            p0, n0 = np.array(POINTER_REST), n1
        else:
            n0 = self.sched[k - 1]["n"]
            p0 = self._lm_world(n0, D)
        T0, T1 = self.pointer_pose(n0, p0), self.pointer_pose(n1, p1)
        # away from the head between two points: along the blend of both approach directions,
        # by more the further apart they are (round the face, not through it)
        a0 = np.array(POINTER_APPROACH[n0], float)
        a1 = np.array(POINTER_APPROACH[n1], float)
        ab = (a0 / np.linalg.norm(a0)) * (1 - u) + (a1 / np.linalg.norm(a1)) * u
        lift = (math.sin(math.pi * u) * (POINTER_LIFT[0] + POINTER_LIFT[1] * float(np.linalg.norm(p1 - p0)))
                * ab / max(np.linalg.norm(ab), 1e-6))
        q = B.to_matrix(T0).to_quaternion().slerp(B.to_matrix(T1).to_quaternion(), u)
        return geo.make_T(np.array(q.to_matrix()), T0[:3, 3] * (1 - u) + T1[:3, 3] * u + lift)

    def set_time(self, t, overrides=None):
        ov = overrides or {}
        self.t = t
        self.ov = ov
        sh = {s["id"]: s for s in self.sb["shots"]}
        show = self.show
        # camera
        loc, tgt, lens = self.camera_at(t) if "camera" not in ov else self.cam_pose(
            CAMERAS[ov["camera"]][0], *CAMERAS[ov["camera"]][1:3], CAMERAS[ov["camera"]][3], CAMERAS[ov["camera"]][4])
        B.place_camera(self.cam, loc, tgt, lens)
        # mandible group: the measured or marking motion of the jaw (world)
        D = self.jaw_delta(t)
        self.D = D
        Dm = B.to_matrix(D)
        self.jaw.matrix_world = Dm
        pb = self.rig.pose.bones["jaw"]
        pb.matrix = Dm @ B.to_matrix(self.R_rest) @ self.rig.data.bones["jaw"].matrix_local
        self.J = D @ self.R_rest                                    # deformation of the jaw skin
        for k, (o, _) in self.el.items():                         # electrodes ride on the skin
            w = self.el_w[k]
            Mb = B.to_matrix((1 - w) * np.eye(4) + w * self.J)
            o.matrix_world = Mb @ self.el0[k]
            B.set_visible(o, show.get("electrodes", True) and ov.get("electrodes", True))
        for o in self.muscles.values():
            B.set_visible(o, show.get("muscles", True) and ov.get("muscles", True))
        # attachment and arrays (placed in the world, the jaw parts moved with D)
        a, r = sh["attach"], sh["arrays"]
        sl = self.sb.get("slides", {})
        fa, (j0, j1), (h0, h1) = sl.get("attach", 0.8), sl.get("jaw_array", (0.0, 0.55)), sl.get("head_array", (0.45, 1.0))
        u_att = B.smootherstep((t - a["start"]) / (fa * a["duration"]))
        off = np.array(ATTACH_FROM_MM) * (1 - u_att) * 1e-3
        self.att.matrix_world = P3.mm_to_scene(D @ self.T_scene_att @ geo.make_T(None, off))
        B.set_visible(self.att, t >= a["start"])
        u_ja = B.smootherstep((t - r["start"] - j0 * r["duration"]) / ((j1 - j0) * r["duration"]))
        u_ha = B.smootherstep((t - r["start"] - h0 * r["duration"]) / ((h1 - h0) * r["duration"]))
        offj = np.array(ARRAY_FROM_MM) * (1 - u_ja) * 1e-3
        self.jaw_arr.matrix_world = P3.mm_to_scene(D @ self.T_scene_mm @ geo.make_T(None, offj))
        B.set_visible(self.jaw_arr, t >= r["start"] and ov.get("arrays", True))
        offh = np.array(HEAD_ARRAY_FROM) * (1 - u_ha)
        self.hm.matrix_world = P3.mm_to_scene(geo.make_T(None, offh) @ self.T_scene_hm)
        B.set_visible(self.hm, t >= r["start"] + h0 * r["duration"] and ov.get("arrays", True))
        # pointer
        Tp = self._pointer_at(t, D)
        ptr_vis = Tp is not None and ov.get("pointer", True) is not False
        if Tp is not None:
            self.ptr.matrix_world = B.to_matrix(Tp) @ Matrix.Scale(0.001, 4)
        B.set_visible(self.ptr, ptr_vis)
        # landmarks: a dot stays from the contact of the pointer on
        k_done = max([i for i, x in enumerate(self.sched) if t >= x["contact"]], default=-1)
        if ov.get("all_frames"):
            k_done = 7
        self.k_done = k_done
        for i, n in enumerate(ORDER):
            B.set_visible(self.dots[n], i <= k_done)
        # frames
        fs = show.get("frames", {})
        vis = {"mandibular": k_done >= 2, "maxillary": k_done >= 5,
               "head_array": t >= r["start"] + h1 * r["duration"], "jaw_array": t >= r["start"] + j1 * r["duration"],
               "head_imu": t >= r["start"] + h1 * r["duration"], "jaw_imu": t >= r["start"] + j1 * r["duration"],
               "pointer": ptr_vis}
        if ov.get("all_frames"):
            vis.update({k: True for k in vis if k != "pointer"})
        for k, o in self.frames.items():
            v = vis[k] and fs.get(k, True) and ov.get("frames", True)
            if k in ("head_array", "head_imu", "jaw_array", "jaw_imu"):
                v = v and ov.get("arrays", True)
            B.set_visible(o, v)
        # skin, skull, path
        B.set_visible(self.head, ov.get("skin", True))
        B.set_visible(self.shadow, ov.get("skin", True))
        for k in ("cranium", "mandible", "upper_teeth"):
            B.set_visible(self.sk[k], show.get("skull", True) and ov.get(k, ov.get("skull", True)))
        B.set_visible(self.sk["lower_teeth_obj"], ov.get("teeth", True))
        # recorder: in the rig and summary shots only (off screen in the others)
        on = "rig" in sh and (sh["rig"]["start"] - 0.05 <= t < sh["motion"]["start"]
                              or ("summary" in sh and t >= sh["summary"]["start"]))
        for o in self.rig_objs:
            o.hide_render = o.hide_viewport = not (on and ov.get("rig", True))
        # no part outlines in the wide recorder view (thin there, and Freestyle would trace the
        # many parts of the HAT model: about 8 s per frame)
        self.sc.render.use_freestyle = not (on and ov.get("rig", True))
        # cables: faded in and out by the storyboard windows
        ca = self.window_alpha(t, self.sb.get("cables", []))
        self.cable_alpha.default_value = ca
        for o in self.cable_objs:
            o.hide_render = o.hide_viewport = not (ca > 0.01 and ov.get("rig", True))
        bpy.context.view_layer.update()

    def render(self, path: Path, t, overrides=None, res=None):
        if res:
            self.sc.render.resolution_x, self.sc.render.resolution_y = res
        self.set_time(t, overrides)
        self.sc.render.filepath = str(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.render.render(write_still=True)
        return self.overlay()

    # -- overlay data for scene3d/host.py --
    def anchors3d(self) -> dict:
        """World points the labels can point at (ANCHORS of the storyboard)."""
        J = self.J
        out = {}
        for k, p in self.bellies.items():
            w = self.belly_w[k]
            out[k] = geo.apply((1 - w) * np.eye(4) + w * J, p)
        for k, (o, _) in self.el.items():
            out[f"el_{k}"] = np.array(o.matrix_world.translation)
        Ma = np.array(self.att.matrix_world)
        hood = self.att_geom(self.report["seat"]["arm_bend_mm_back_up_out"])[1][self.att_reg["hood"]]
        out["attachment"] = geo.apply(Ma, hood.mean(0))
        for name, o, fr in (("jaw_array", self.jaw_arr, self.fr_mp), ("head_array", self.hm, self.fr_hp)):
            out[name] = geo.apply(np.array(o.matrix_world), fr["T_cad_body"][:3, 3])
            out[name.replace("array", "imu")] = geo.apply(np.array(o.matrix_world), fr["T_cad_imu"][:3, 3])
        Mp = np.array(self.ptr.matrix_world)
        out["pointer"] = geo.apply(Mp, self.fr_ct["T_cad_body"][:3, 3])
        out["pointer_tip"] = geo.apply(Mp, self.fr_ct["tip_cad"])
        for n in ORDER:
            out[n] = np.array(self.dots[n].matrix_world.translation)
        out["frame_mandibular"], out["frame_maxillary"] = out["mand_point_1"], out["max_point_1"]
        if self.mot is not None:
            out["incisor_path"] = self.path_peak
        out.update(self.rig_anchors)
        return out

    def far_side(self, p) -> bool:
        """A point on the side of the head away from the camera (seen through the head)."""
        c = np.array(HEAD_CENTRE)
        cam = np.array(self.cam.matrix_world.translation)
        return float((np.asarray(p) - c) @ ((cam - c) / np.linalg.norm(cam - c))) < 0

    def label_events(self) -> list[dict]:
        """The storyboard's labels and the added ones: each landmark name from the contact of the
        pointer, each anatomical frame right after the name of its third point."""
        ev = [dict(e) for e in self.sb.get("labels", [])]
        for x in self.sched:
            n = x["n"]
            ev.append({"text": LANDMARKS[n][1], "anchor": n, "t": x["contact"],
                       "d": self.sb.get("landmark_label_s", 0.9), "dir": LANDMARK_LABEL_DIR[n]})
        for key, (text, anchor, k, dr) in FRAME_LABEL.items():
            if self.show.get("frames", {}).get(key, True) and key in self.sb.get("frame_labels", FRAME_LABEL):
                # after the name of its third point has gone (they share the place)
                dl = self.sb.get("frame_label_delay_s", self.sb.get("landmark_label_s", 0.9) + 0.05)
                t0 = self.sched[k]["contact"] + float(dl.get(key, 1.0) if isinstance(dl, dict) else dl)
                ev.append({"text": text, "anchor": f"frame_{key}", "t": t0,
                           "d": self.sb.get("frame_label_s", 1.2), "dir": dr})
        return ev

    def overlay(self) -> dict:
        """What scene3d/host.py draws over this render: image positions (px of the render) of the
        anchors (with on-screen and far-side flags), the active labels with their opacity, the
        numbers of the marked landmarks, the caption and the state of the signal panels."""
        from bpy_extras.object_utils import world_to_camera_view
        sc, W, H = self.sc, self.sc.render.resolution_x, self.sc.render.resolution_y
        t, ov = self.t, self.ov

        def px(p):
            q = world_to_camera_view(sc, self.cam, Vector(p))
            return [round(q.x * W, 1), round((1 - q.y) * H, 1)], bool(q.z > 0 and 0.01 < q.x < 0.99 and 0.01 < q.y < 0.99)
        anchors = {}
        for k, p in self.anchors3d().items():
            xy, on = px(p)
            anchors[k] = [*xy, on, self.far_side(p)]
        hc, _ = px(HEAD_CENTRE)
        fade = self.sb.get("fade_s", 0.3)
        labels = []
        if ov.get("labels", True):
            for e in self.label_events():
                if e["t"] - 1e-6 <= t <= e["t"] + e["d"]:
                    a = min(1.0, (t - e["t"]) / fade, (e["t"] + e["d"] - t) / fade)
                    an = anchors.get(e["anchor"])
                    if an is None or not an[2] or an[3]:
                        continue                          # off screen or on the far side
                    also = [anchors[x][:2] for x in e.get("also", []) if x in anchors and anchors[x][2]]
                    labels.append({"text": e["text"], "anchor": e["anchor"], "at": an[:2],
                                   "alpha": round(max(0.0, a), 3), "dir": e.get("dir"),
                                   "len": e.get("len"), "key": f"{e['text']}@{e['t']:.2f}", "also": also})
        numbers = []
        if ov.get("labels", True) and self.shot_at(t).get("numbers", True):
            for i, n in enumerate(ORDER):
                an = anchors[n]
                if i <= self.k_done and an[2] and not an[3]:
                    numbers.append({"num": LANDMARKS[n][0], "at": an[:2], "col": LM_COL[LM_JAW[n]],
                                    "dir": NUMBER_DIR[LM_JAW[n]]})
        s = self.shot_at(t)
        shots = self.sb["shots"]
        i = shots.index(s)
        ta = 1.0
        if i > 0 and shots[i - 1].get("title") != s.get("title"):
            ta = min(ta, (t - s["start"]) / fade)
        if i + 1 < len(shots) and shots[i + 1].get("title") != s.get("title"):
            ta = min(ta, (s["start"] + s["duration"] - t) / fade)
        if i == 0:
            ta = min(ta, t / fade + 1.0)
        m = {x["id"]: x for x in shots}["motion"]
        T_end = self.mot["t"][-1] if self.mot is not None else 0.0
        tt = self.take_time(t)
        live_end = m["start"] + T_end / float(self.sb["motion"].get("playback", 1.0))
        panel = {"mode": "faded" if tt is None else ("live" if t <= live_end else "done"),
                 "t": float(tt or 0.0)}
        # the lower-incisor path of the take, drawn by host.py (a line with a fading tail): image
        # points of every pose and the index of the current one
        path = None
        if self.mot is not None and tt is not None and self.sb["motion"].get("path", True) and ov.get("labels", True):
            k = int(np.searchsorted(self.mot["t"], tt))
            path = {"pts": [px(p)[0] for p in self.path_pts], "k": min(k, len(self.path_pts) - 1),
                    "done": bool(t > live_end)}
        return {"size": [W, H], "head": hc, "anchors": anchors, "labels": labels, "numbers": numbers,
                "title": s.get("title", "") if ov.get("labels", True) else "",
                "title_pos": s.get("title_pos", "top"),
                "title_alpha": round(max(0.0, min(1.0, ta)), 3), "panel": panel if ov.get("labels", True) else None,
                "path": path,
                "inset": round(self.window_alpha(t, self.sb.get("inset", [])), 3) if ov.get("labels", True) else 0.0}


# ---- main ----------------------------------------------------------------------------------------
def parse():
    import argparse
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(prog="fit_scene.py")
    ap.add_argument("--still", nargs="*", default=[], help=f"one or more of {sorted(STILLS)} or 'all'")
    ap.add_argument("--contact-sheet", action="store_true")
    ap.add_argument("--sheet-times", type=float, nargs="*",
                    help="with --contact-sheet: these times instead of the storyboard's keyframes")
    ap.add_argument("--animation", action="store_true", help="render every frame and encode")
    ap.add_argument("--encode-only", action="store_true",
                    help="encode the frames of an earlier --animation run again (no rendering)")
    ap.add_argument("--from-frame", type=int, default=0, help="resume an animation render here")
    ap.add_argument("--to-frame", type=int, help="with --from-frame: render up to this frame only "
                    "(the other frames of an earlier run are kept)")
    ap.add_argument("--every", type=int, default=1, help="render every n-th frame (previews)")
    ap.add_argument("--labels-only", action="store_true",
                    help="with --animation: recompute the overlays of the rendered frames, no rendering")
    ap.add_argument("--prepare", action="store_true", help="rebuild the inputs (venv host step)")
    ap.add_argument("--allow-stale", action="store_true")
    ap.add_argument("--pick-landmarks", action="store_true")
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--width", type=int, help="width of the composed canvas (px, 16:9; default: "
                    "output.canvas of the storyboard, 1920). The render and every size of the overlay "
                    "and the panels scale with it; frames of an earlier run must have the same width")
    ap.add_argument("--mp4-width", type=int, help="width of fit.mp4 (default: output.mp4_widths)")
    ap.add_argument("--webp-width", type=int, help="width of fit.webp (default: output.webp_widths)")
    ap.add_argument("--still-width", type=int, help="width of fit_still.png (default: the canvas)")
    ap.add_argument("--save-blend", action="store_true")
    ap.add_argument("--review", default=str(REVIEW), help="folder of the review images")
    return ap.parse_args(argv)


def pick(inputs):
    """Recompute the landmark positions and rewrite fit_landmarks.yaml."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sk = anatomy.import_skull()
    head, _ = anatomy.import_head(B.material("s", SKIN_COL), B.material("e", SKIN_COL))
    hbvh = B.bvh_of(head)
    heads = anatomy.condylar_heads(B.world_verts(sk["mandible"]))
    cond = {"tmj_left": anatomy.skin_over(hbvh, heads["left"]["lateral"], 1),
            "tmj_right": anatomy.skin_over(hbvh, heads["right"]["lateral"], -1)}
    write_landmarks(model_landmarks(sk), cond)


def encode(a):
    extra = []
    for opt in ("mp4_width", "webp_width", "still_width"):
        if getattr(a, opt, None):
            extra += [f"--{opt.replace('_', '-')}", str(getattr(a, opt))]
    run_host(["frames", "--frames", str(OUT / "frames"), *extra])


def render_size(sb, width=None):
    """Render size of the 3-D view: the storyboard's ``size`` scaled by the canvas width."""
    base = sb.get("size", (1400, 1080))
    if not width:
        return tuple(base)
    k = float(width) / float(sb.get("output", {}).get("canvas", [1920, 1080])[0])
    return (round(base[0] * k), round(base[1] * k))


def main():
    a = parse()
    if a.encode_only:
        encode(a)
        return
    inputs = load_inputs(a)
    if a.pick_landmarks:
        pick(inputs)
        return
    if inputs.get("landmarks") is None:
        raise SystemExit("no landmarks: run with --pick-landmarks first")
    S = FitScene(inputs, a.samples, render_size(inputs["storyboard"], a.width))
    S.report["jaw_steps"] = S.jaw_steps()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(S.report, indent=1))
    print("REPORT", json.dumps(S.report))
    meta = {"stills": [], "sheet": [], "labels": {}}
    names = sorted(STILLS) if a.still == ["all"] else a.still
    for n in names:
        t, cam, ov = STILLS[n]
        if t == "peak":                                   # the largest opening of the take
            m = {x["id"]: x for x in S.sb["shots"]}["motion"]
            t = m["start"] + S.mot["t_peak"] / float(S.sb["motion"].get("playback", 1.0))
        meta["labels"][n] = S.render(RAW / f"{n}.png", t, {**ov, "camera": cam})
        meta["stills"].append(n)
    if a.contact_sheet:
        keys = ([{"t": t, "label": "review"} for t in a.sheet_times] if a.sheet_times
                else S.sb["contact_sheet"])
        for k, kf in enumerate(keys):
            f = f"sheet_{k:02d}"
            meta["labels"][f] = S.render(RAW / f"{f}.png", kf["t"])
            meta["sheet"].append({"file": f, "t": kf["t"], "label": kf["label"]})
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(OUT / "fit_scene.blend"))
    if a.animation:
        fps = S.sb["fps"]
        end = max(s["start"] + s["duration"] for s in S.sb["shots"])
        frames = OUT / "frames"
        frames.mkdir(parents=True, exist_ok=True)
        lab_file = frames / "labels.json"
        labels = json.loads(lab_file.read_text())["frames"] if (a.from_frame or a.labels_only) and lab_file.is_file() else {}
        n = int(round(end * fps))
        last = n if a.to_frame is None else min(n, a.to_frame + 1)
        for j in range(a.from_frame, last, a.every):
            if a.labels_only:
                S.set_time(j / fps)
                labels[f"f_{j:04d}"] = S.overlay()
                continue
            labels[f"f_{j:04d}"] = S.render(frames / f"f_{j:04d}.png", j / fps)
            if j % 30 == 0:
                lab_file.write_text(json.dumps({"fps": fps / a.every, "frames": labels}))
                print(f"frame {j} / {n}", flush=True)
        lab_file.write_text(json.dumps({"fps": fps / a.every, "frames": labels}))
        encode(a)
    if meta["stills"] or meta["sheet"]:
        (RAW / "renders.json").write_text(json.dumps(meta))
        run_host(["finish", "--raw", str(RAW), "--out", a.review])


if __name__ == "__main__":
    main()
