# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Head and skull of the Blender Studio "Human Base Meshes" bundle v1.4.1 (CC0) and the teeth.

* The head is used as it is in the bundle; its coordinates are the scene frame (metres, x to the
  left of the head, y posterior, z up).
* The skull is fitted into the head as in the Sensors graphical abstract (constants from its
  ``probe.py``: mid-sagittal planes, chin level, scale 1.035).
* The skull mesh holds the cranium, the mandible and 28 teeth as loose parts. They are split into
  objects: cranium, mandible, upper teeth and lower teeth (both arches of the one CC0 model, so
  that their sizes match). The scan ``hardware/mechanical/scan/teeth_02.stl`` is not drawn; it
  is registered to the lower teeth (:func:`register_scan`) only to carry the seat of the teeth
  attachment (``seat_on_scan``) over to them.
* Tooth landmarks use one definition on the model teeth and on the scan
  (:func:`incisal_point`, :func:`mesiobuccal_cusp`).
"""

from __future__ import annotations

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

from . import geometry as geo
from .assets import HEAD_OBJECTS, SKULL_OBJECT, head_bundle
from .blender import assign, link, smooth, world_verts

# ---- fit of the skull into the head (Sensors graphical abstract, tools/ga3d/probe.py) --------
HEAD_CX = 1.7857               # head mid-sagittal x
SKULL_CX, SKULL_MINZ = 2.3373, 0.2323
SKULL_S = 1.035                # vertex-menton 0.2145 -> 0.222 (head 0.234 minus soft tissue)
SKULL_T = (HEAD_CX, -0.0015, 0.651)
CROWN_MM = 6.0                 # scan vertices within this of the occlusal surface take part in ICP
ICP_TRIM_MM = 2.5              # pairs further apart are left out of an ICP step
ICP_STEPS = 40
ANTERIOR_MM = 14.0            # ICP uses the scan and model teeth within this of the incisor


def skull_matrix() -> Matrix:
    """Bundle skull coordinates -> scene (the graphical-abstract fit)."""
    return (Matrix.Translation(SKULL_T) @ Matrix.Scale(SKULL_S, 4)
            @ Matrix.Translation((-SKULL_CX, 0, -SKULL_MINZ)))


def append_objects(names):
    with bpy.data.libraries.load(str(head_bundle()), link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in names]
    for o in dst.objects:
        link(o)
    return {o.name: o for o in dst.objects}


def bake_modifiers(o, levels=2):
    for md in o.modifiers:
        if md.type == "MULTIRES":
            md.levels = md.render_levels = md.sculpt_levels = min(levels, md.total_levels)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear()
    o.data = me


def import_head(skin_mat, eye_mat, levels=2):
    objs = append_objects(list(HEAD_OBJECTS))
    head = objs[HEAD_OBJECTS[0]]
    bake_modifiers(head, levels)
    smooth(head)
    assign(head, skin_mat)
    for n, o in objs.items():
        if n != HEAD_OBJECTS[0]:
            assign(o, eye_mat)
    return head, [o for n, o in objs.items() if n != HEAD_OBJECTS[0]]


def import_skull(levels=1):
    """The fitted skull split into ``cranium``, ``mandible``, ``upper_teeth`` and
    ``lower_teeth_obj`` (one object per arch), the vertex arrays of the single teeth
    (``lower_teeth``, ``upper_teeth_v``: per side from the midline, central incisor .. second
    molar, scene coordinates) and the fit matrix."""
    sk = append_objects([SKULL_OBJECT])[SKULL_OBJECT]
    for c in list(sk.children):
        bpy.data.objects.remove(c)
    bake_modifiers(sk, levels)
    sk.data.transform(sk.matrix_world)
    sk.matrix_world = Matrix.Identity(4)
    M = skull_matrix()
    sk.data.transform(M)
    bpy.context.view_layer.objects.active = sk
    for o in bpy.context.selected_objects:
        o.select_set(False)
    sk.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.separate(type="LOOSE")
    bpy.ops.object.mode_set(mode="OBJECT")
    pieces = [o for o in bpy.context.selected_objects]
    pieces.sort(key=lambda o: -len(o.data.vertices))
    cranium, mandible = pieces[0], pieces[1]
    if world_verts(mandible)[:, 2].mean() > world_verts(cranium)[:, 2].mean():
        cranium, mandible = mandible, cranium
    cranium.name, mandible.name = "cranium", "mandible"
    teeth = [o for o in pieces[2:] if len(o.data.vertices) > 20]
    for o in pieces[2:]:
        if o not in teeth:
            bpy.data.objects.remove(o)
    zc = np.array([world_verts(o)[:, 2].mean() for o in teeth])
    cut = 0.5 * (np.sort(zc)[len(zc) // 2 - 1] + np.sort(zc)[len(zc) // 2])
    upper = [o for o, z in zip(teeth, zc) if z > cut]
    lower = [o for o, z in zip(teeth, zc) if z <= cut]
    lower_v = order_teeth([world_verts(o) for o in lower])
    upper_v = order_teeth([world_verts(o) for o in upper])
    arch = {}
    for name, objs in (("upper_teeth", upper), ("lower_teeth_obj", lower)):
        bpy.ops.object.select_all(action="DESELECT")
        for o in objs:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.join()
        arch[name] = bpy.context.active_object
        arch[name].name = name.replace("_obj", "")
    for o in (cranium, mandible, *arch.values()):
        smooth(o)
    return {"cranium": cranium, "mandible": mandible, **arch,
            "lower_teeth": lower_v, "upper_teeth_v": upper_v, "matrix": M}


def order_teeth(vs):
    """{'left': [...], 'right': [...]} per side, from the midline backwards (scene x > HEAD_CX is
    the left of the head)."""
    out = {}
    for side, sgn in (("left", 1), ("right", -1)):
        s = [v for v in vs if sgn * (v[:, 0].mean() - HEAD_CX) > 0]
        # along the arch: by angle round a point behind the incisors
        c = np.array([HEAD_CX, np.mean([v[:, 1].mean() for v in vs]) + 0.02])
        s.sort(key=lambda v: np.arctan2(sgn * (v[:, 0].mean() - c[0]), -(v[:, 1].mean() - c[1])))
        out[side] = s
    return out


# ---- tooth landmarks, one definition for the model and the scan ------------------------------
def incisal_point(central_a, central_b, occlusal):
    """Incisal edge at the midline: the midpoint of the two central incisors' most occlusal
    points (``occlusal``: unit vector from the roots towards the biting surface)."""
    oc = np.asarray(occlusal, float)
    a = central_a[np.argmax(central_a @ oc)]
    b = central_b[np.argmax(central_b @ oc)]
    return 0.5 * (a + b)


def mesiobuccal_cusp(V, occlusal, buccal, mesial, band=0.0015):
    """Tip of the mesiobuccal cusp of a molar: among the vertices within ``band`` (scene units)
    of the most occlusal one, the one furthest in the buccal plus mesial direction."""
    oc, bu, me = (np.asarray(x, float) for x in (occlusal, buccal, mesial))
    h = V @ oc
    top = V[h > h.max() - band]
    return top[np.argmax(top @ (bu + me))]


def scan_crown(V, F, band_mm=CROWN_MM):
    """Scan vertices within ``band_mm`` of the occlusal surface (scan file frame: occlusal is
    -z), used for the registration; the base of the stone model stays out."""
    return V[V[:, 2] < V[:, 2].min() + band_mm]


# ---- registration of the scan to the model's lower teeth ----------------------------------------
def register_scan(scan_pts_m, anchors_scan_m, anchors_model, model_pts, steps=ICP_STEPS,
                  trim=ICP_TRIM_MM * 1e-3):
    """Rigid ``T_scene<-scan`` (scan in metres). The model's dentition is about a fifth larger
    than the scan (first molars 56 against 46 mm apart), so the three anchors (lower incisor,
    left and right first molar) cannot all coincide: their frames are matched instead (the
    mandibular-frame construction on both: incisor on incisor, midline on midline, occlusal
    plane on occlusal plane), then point-to-point ICP refines the fit of the anterior teeth
    (``scan_pts_m`` and ``model_pts`` should hold the incisors and canines). Returns T and
    the residuals (mm)."""
    Fs = geo.maxillary_frame(anchors_scan_m[1], anchors_scan_m[2], anchors_scan_m[0])
    Fm = geo.maxillary_frame(anchors_model[1], anchors_model[2], anchors_model[0])
    T = Fm @ geo.inv(Fs)
    anc0 = np.linalg.norm(geo.apply(T, anchors_scan_m) - anchors_model, axis=1) * 1e3
    kd = KDTree(len(model_pts))
    for i, p in enumerate(model_pts):
        kd.insert(Vector(p), i)
    kd.balance()
    src = scan_pts_m[:: max(1, len(scan_pts_m) // 6000)]
    for _ in range(steps):
        P = geo.apply(T, src)
        q = np.array([tuple(kd.find(Vector(p))[0]) for p in P])
        d = np.linalg.norm(q - P, axis=1)
        keep = d < trim
        if keep.sum() < 50:
            break
        T = geo.kabsch(P[keep], q[keep]) @ T
    P = geo.apply(T, src)
    d = np.array([kd.find(Vector(p))[2] for p in P]) * 1e3
    def size(a):
        return [round(float(np.linalg.norm(a[1] - a[2])) * 1e3, 1),
                round(float(np.linalg.norm(a[0] - 0.5 * (a[1] + a[2]))) * 1e3, 1)]
    stats = {"icp_rms_mm": round(float(np.sqrt(np.mean(d[d < trim * 1e3] ** 2))), 2),
             "icp_median_mm": round(float(np.median(d)), 2),
             "icp_p95_mm": round(float(np.percentile(d, 95)), 2),
             "icp_inlier_share": round(float(np.mean(d < trim * 1e3)), 3), "icp_points": int(len(d)),
             "anchor_residual_mm_frame_match": [round(float(x), 2) for x in anc0],
             "anchor_residual_mm_after_icp": [round(float(x), 2) for x in np.linalg.norm(
                 geo.apply(T, anchors_scan_m) - anchors_model, axis=1) * 1e3],
             "arch_mm_scan_molar_width_depth": size(anchors_scan_m),
             "arch_mm_model_molar_width_depth": size(anchors_model)}
    return T, stats


def anterior(points, incisor, radius):
    """Points within ``radius`` of the incisor point (the anterior teeth)."""
    return points[np.linalg.norm(points - incisor, axis=1) < radius]


def condylar_heads(mandible_v):
    """Lateral pole of each condylar head of the mandible (scene): per side the top of the
    posterior ramus, then the most lateral vertex within 6 mm of it."""
    out = {}
    ymid = np.median(mandible_v[:, 1])
    for side, sgn in (("left", 1), ("right", -1)):
        s = mandible_v[(sgn * (mandible_v[:, 0] - HEAD_CX) > 0.02) & (mandible_v[:, 1] > ymid)]
        top = s[np.argmax(s[:, 2])]
        near = s[np.linalg.norm(s - top, axis=1) < 0.006]
        out[side] = {"top": top, "centre": near.mean(0),
                     "lateral": near[np.argmax(sgn * (near[:, 0] - HEAD_CX))]}
    return out


def head_size(head, eyes) -> dict:
    """Head breadth and length (mm) of the skin: breadth = the widest horizontal slice above the
    ears (slices from 30 mm above the eye centres up), length = the longest mid-sagittal extent
    (within 5 mm of the midline) above the eye centres (glabella to the back of the head)."""
    V = world_verts(head)
    z_eye = float(np.mean([world_verts(e)[:, 2].mean() for e in eyes]))
    widths = []
    for z in np.arange(z_eye + 0.03, V[:, 2].max(), 0.002):
        s = V[np.abs(V[:, 2] - z) < 0.001]
        if len(s) > 10:
            widths.append(s[:, 0].max() - s[:, 0].min())
    mid = V[(np.abs(V[:, 0] - HEAD_CX) < 0.005) & (V[:, 2] > z_eye)]
    return {"breadth_mm": round(float(max(widths)) * 1e3, 1),
            "length_mm": round(float(mid[:, 1].max() - mid[:, 1].min()) * 1e3, 1)}


def skin_over(bvh_skin, p, sgn):
    """The skin point straight lateral of ``p`` (ray from outside towards the midline)."""
    o = Vector((HEAD_CX + sgn * 0.25, p[1], p[2]))
    hit = bvh_skin.ray_cast(o, Vector((-sgn, 0, 0)), 0.5)
    return np.array(hit[0]) if hit[0] is not None else None


def jaw_weights(head, condyle_l, condyle_r, stomion, band=0.012, neck_z=None):
    """Vertex group "jaw" of the skin: 1 below the plane through both condyles and the mouth
    slit, 0 above it, a soft band of ``band`` (m) between; in front of the condyles only and
    fading out below the chin (``neck_z``)."""
    V = world_verts(head)
    a, b, c = (np.asarray(x, float) for x in (condyle_l, condyle_r, stomion))
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n)
    if n[2] > 0:
        n = -n                                   # n points down (into the jaw side)
    s = (V - a) @ n
    w = np.clip(0.5 + s / band, 0, 1)
    w = w * w * (3 - 2 * w)
    ycond = 0.5 * (a[1] + b[1])
    w *= np.clip((ycond + 0.004 - V[:, 1]) / 0.012, 0, 1)          # in front of the joints
    if neck_z is not None:
        w *= np.clip((V[:, 2] - neck_z) / 0.02, 0, 1)
    vg = head.vertex_groups.new(name="jaw")
    for i in np.flatnonzero(w > 1e-3):
        vg.add([int(i)], float(w[i]), "REPLACE")
    vh = head.vertex_groups.new(name="head")
    for i in np.flatnonzero(w < 1 - 1e-3):
        vh.add([int(i)], float(1 - w[i]), "REPLACE")
    return w
