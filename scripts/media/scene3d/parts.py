# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""The printed JTS-MM parts in Blender: meshes in their CAD frame (mm), real ArUco tags, IMU
boards and the body frames of the analysis.

Body frames (``software/optical/etc/optical.yaml``, ``mounts_T_body_tag``): the head array (HP)
and the jaw array (MP) have their origin at the midpoint of the two tag seats; x runs along the
tag row towards the wearer's left, y up the tags, z out of the tag face. In the CAD frame of the
parts (the tags face +z, the wearer's up is CAD -y) this is the CAD frame turned by 180 deg
about z. The data confirm it (``T_max_hp`` and the jaw-array landmarks of the dataset: x left,
y up, z anterior). The pointer (CT) frame and its tip follow the crosscheck of
``hardware/mechanical/tools/analyses.py`` (:func:`geometry.pointer_tip`). Each tag lies in its
body frame as configured, so its image is upright when the body's y is up.

IMU frames: the BNO085 chip frame at the board, ``R_cad<-chip = R_cad<-body R_mount`` with
``R_mount = body<-chip`` of the dated mounting rule of the dataset study.
"""

from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix

from . import geometry as geo
from .assets import check_mesh
from .blender import assign, link, mesh_from_numpy

ROT_Z180 = np.diag([-1.0, -1.0, 1.0])
# the jaw array on the teeth attachment: its T-rail in the T-slot of the attachment (from the
# cross-sections of both parts: rail centre on the slot centre, flange on the slot floor, rail
# end at the closed end of the slot), mouth-marker CAD -> attachment CAD (mm)
JAW_ARRAY_ON_ATTACHMENT_MM = (151.0, -16.75, -60.5)
TAG_SEAT = {"head_marker": (36, 44), "mouth_marker": (28, 32), "calibration_tool": (36, 44)}
IMU_SEAT = {"head_marker": (28.0, 25.4), "mouth_marker": (23.9, 25.4)}
IMU_BOARD_MM = (20.0, 18.0, 2.4)        # breakout board on its seat
BODY = {"head_marker": "HP", "mouth_marker": "MP", "calibration_tool": "CT"}


def import_stl(name, path, mat, smooth_angle=0.6):
    V, F = geo.read_stl(check_mesh(path))
    o = mesh_from_numpy(name, V, F, mat)
    try:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=smooth_angle)
        o.select_set(False)
    except (AttributeError, RuntimeError):
        pass
    return o, V, F


def tag_plane(name, tid, size_mm, T_cad_tag, image_path, parent):
    """Square tag of ``size_mm`` with its image, in the tag frame (image up = tag +y), lifted
    0.05 mm off the seat."""
    h = size_mm / 2
    V = np.array([[-h, -h, 0.05], [h, -h, 0.05], [h, h, 0.05], [-h, h, 0.05]])
    V = geo.apply(T_cad_tag, V)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for lp, c in zip(me.polygons[0].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[lp].uv = c
    o = link(bpy.data.objects.new(name, me))
    m = bpy.data.materials.new(f"tag_{tid}")
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(image_path), check_existing=True)
    tex.interpolation = "Closest"
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.75
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    o.data.materials.append(m)
    o.parent = parent
    return o


def imu_board(name, centre, M, parent):
    """Orange breakout board with the black chip (CAD mm, the board lies on its seat facing +z)."""
    x, y, z = centre
    out = []
    for nm, size, loc, mat in ((f"{name}_board", IMU_BOARD_MM, (x, y, z + IMU_BOARD_MM[2] / 2), M["imu"]),
                               (f"{name}_chip", (5.2, 5.2, 1.1), (x + 2.0, y, z + IMU_BOARD_MM[2] + 0.55), M["chip"])):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
        c = bpy.context.active_object
        c.scale, c.name = size, nm
        bpy.ops.object.transform_apply(scale=True)
        bv = c.modifiers.new("bev", "BEVEL")
        bv.width, bv.segments = 0.4, 2
        assign(c, mat)
        c.parent = parent
        out.append(c)
    return out


def body_frame(part: str, V, F, inputs) -> dict:
    """``T_cad<-body`` (mm) and, for the pointer, the tip in CAD coordinates."""
    body = BODY[part]
    mounts = [np.array(inputs["bodies"][body]["mounts"][str(i)], float)
              for i in inputs["bodies"][body]["tag_ids"]]
    if part == "calibration_tool":
        r = geo.pointer_tip(V, F, mounts, inputs["ct_tip_body_mm"], TAG_SEAT[part])
        T = geo.make_T(r["R"].T, r["origin"])
        return {"T_cad_body": T, "tip_cad": r["tip"], "mounts": mounts}
    seats = geo.planar_seats(V, F, *TAG_SEAT[part])[:2]
    mid = np.mean([s[0] for s in seats], 0)
    return {"T_cad_body": geo.make_T(ROT_Z180, mid), "mounts": mounts}


def import_part(part: str, inputs, M, with_tags=True):
    """A part as a parent object in CAD millimetres (set its ``matrix_world`` with a 0.001 scale
    to place it), with its tags and IMU board. Returns the object and its frames (CAD mm)."""
    info = inputs["parts"][part]
    o, V, F = import_stl(part, info["stl"], M["part"])
    fr = {"V": V, "F": F}
    if part in BODY:
        fr.update(body_frame(part, V, F, inputs))
        if with_tags:
            body = BODY[part]
            for tid, Tm in zip(inputs["bodies"][body]["tag_ids"], fr["mounts"]):
                tag_plane(f"{part}_tag{tid}", tid, inputs["tag_size_mm"], fr["T_cad_body"] @ Tm,
                          inputs["tags"][str(tid)], o)
    if part in IMU_SEAT:
        c, _ = geo.rect_seat(V, F, *IMU_SEAT[part])
        imu_board(f"{part}_imu", c, M, o)
        slot = "head" if part == "head_marker" else "jaw"
        Rm = np.array(inputs["imu_mount"][slot], float)
        R_cad_chip = fr["T_cad_body"][:3, :3] @ Rm
        fr["T_cad_imu"] = geo.make_T(R_cad_chip, c + np.array([2.0, 0.0, IMU_BOARD_MM[2] + 1.1]))
    return o, fr


# steel dart point of the pointer (a dart tip in the rod end, as on the JTS pointer; the collar
# end sits against the rod end and needs no cap): (distance from the rod end, radius) in mm;
# the cone from the last row to the calibrated tip is added by dart_tip
DART_PROFILE_MM = ((0.0, 2.6), (0.6, 3.3), (1.4, 3.3), (1.6, 2.9), (5.0, 2.45), (8.5, 1.85),
                   (10.5, 1.75), (11.0, 1.35))


def dart_tip(name, V, F, tip_cad, mat, parent, segments=48):
    """The steel dart point of the pointer: a body of revolution from the centre of the rod end
    (the far end of the rod, :func:`geometry.pointer_tip`) to the pivot-calibrated tip
    ``tip_cad`` (CAD mm): a collar, a waisted body, then a cone to the point (profile
    ``DART_PROFILE_MM``, the cone length follows the calibrated tip). Returns the object and
    the length from the rod end to the tip (mm)."""
    V = np.asarray(V, float)
    tip = np.asarray(tip_cad, float)
    # rod end: the vertices within 3 mm of the rod's far end, as seen from the tip
    d0 = tip - V.mean(0)
    u = d0 / np.linalg.norm(d0)
    end = V[V @ u > (V @ u).max() - 3.0].mean(0)
    axis = tip - end
    L = float(np.linalg.norm(axis))
    axis /= L
    prof = list(DART_PROFILE_MM) + [(L - 0.05, 0.12), (L, 0.0)]     # cone to the point
    a = np.cross(axis, [0, 0, 1.0]) if abs(axis[2]) < 0.9 else np.cross(axis, [1.0, 0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(axis, a)
    verts, faces = [], []
    for s, r in prof:
        for k in range(segments):
            ph = 2 * np.pi * k / segments
            verts.append(end + axis * s + r * (np.cos(ph) * a + np.sin(ph) * b))
    n = len(prof)
    for i in range(n - 1):
        for k in range(segments):
            k1 = (k + 1) % segments
            faces.append((i * segments + k, i * segments + k1, (i + 1) * segments + k1, (i + 1) * segments + k))
    o = mesh_from_numpy(name, np.array(verts), [list(f) for f in faces], mat)
    try:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=0.9)
        o.select_set(False)
    except (AttributeError, RuntimeError):
        pass
    o.parent = parent
    return o, L


def mm_to_scene(T_scene_cad_m: np.ndarray) -> Matrix:
    """Object matrix for a mesh in mm placed by ``T_scene<-cad`` (rotation, translation in m)."""
    return Matrix([list(r) for r in T_scene_cad_m]) @ Matrix.Scale(0.001, 4)


def cad_to_scene(T_scene_cad_m, T_cad_x_mm) -> np.ndarray:
    """``T_scene<-x`` in metres from a CAD pose in mm."""
    T = np.array(T_cad_x_mm, float).copy()
    T[:3, 3] *= 0.001
    return np.asarray(T_scene_cad_m, float) @ T
