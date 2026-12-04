# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""The recorder of the 3-D scenes, ported from the builder of the Sensors graphical abstract
(``tools/ga3d/build_scene.py`` of the paper repository, ``hq_camera`` and ``pi5_with_hat``,
version of 2026-12-01): the JTS-MM HAT from its KiCad board (``hardware/jtsmm_hat``, glTF by
``kicad-cli pcb export glb``, made once into ``build/media/assets/``) on a simplified
Raspberry Pi 5, and the camera model of the graphical abstract (a 38-mm camera board with a
C/CS mount and a lens on an L-bracket, the board size of the Raspberry Pi global-shutter
camera of the recordings) on posts. Schematic where stated, the HAT is the real board."""

from __future__ import annotations

import subprocess

import bpy
import numpy as np
from mathutils import Vector

from .assets import BUILD, ROOT
from .blender import assign, link, look_rot, material, smooth

HAT_PCB = ROOT / "hardware" / "jtsmm_hat" / "jtsmm_hat.kicad_pcb"
HAT_GLB = BUILD / "assets" / "jtsmm_hat.glb"
FPC_X = (0.004, 0.019)          # Pi 5 camera connectors (recorder frame, x)


def materials() -> dict:
    """The materials of the recorder (graphical abstract)."""
    return {"pcb_cam": material("pcb_cam", "#1d5a3c", 0.45, coat=0.4),
            "pcb_pi": material("pcb_pi", "#1f6b45", 0.45, coat=0.4),
            "alu_black": material("alu_black", "#202327", 0.35, metal=0.6),
            "alu": material("alu", "#c4c9cf", 0.25, metal=1.0),
            "brass": material("brass", "#c8a96a", 0.3, metal=1.0),
            "lens_body": material("lens_body", "#17191c", 0.3, metal=0.3),
            "grip": material("grip", "#2c3035", 0.55), "glass": material("glass", "#0b1622", 0.05, metal=0.8),
            "accent": material("accent", "#0072B2", 0.4), "port": material("port", "#d3d7dc", 0.25, metal=0.9),
            "clip": material("rec_clip", "#25282c", 0.45), "base": material("base", "#e4e0d9", 0.7),
            "ribbon": material("ribbon", "#d98b2b", 0.5)}


def _empty(name, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = link(bpy.data.objects.new(name, None))
    e.location, e.rotation_euler = loc, rot
    return e


def box(name, size, loc, mat, bevel=0.003, parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new("bev", "BEVEL")
        b.width, b.segments = bevel, 3
    assign(o, mat)
    if parent:
        o.parent = parent
    return o


def cylinder(name, r, depth, loc, rot, mat, parent=None, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.active_object
    o.name = name
    assign(o, mat)
    smooth(o)
    bv = o.modifiers.new("bev", "BEVEL")
    bv.width, bv.segments, bv.limit_method = min(r, depth) * 0.12, 2, "ANGLE"
    if parent:
        o.parent = parent
    return o


def camera_unit(name, loc, target, M):
    """Camera board (38 mm) with a C/CS mount and a lens, looking along its local -z towards
    ``target`` (graphical abstract ``hq_camera``). Returns the root."""
    root = _empty(name, loc, look_rot(loc, target))
    box(f"{name}_board", (0.038, 0.038, 0.0016), (0, 0, 0.0), M["pcb_cam"], 0.0006, root)
    cylinder(f"{name}_mount", 0.0185, 0.010, (0, 0, -0.0058), (0, 0, 0), M["alu_black"], root)
    cylinder(f"{name}_ring", 0.0192, 0.0022, (0, 0, -0.0112), (0, 0, 0), M["alu"], root)
    cylinder(f"{name}_lens", 0.0150, 0.034, (0, 0, -0.0290), (0, 0, 0), M["lens_body"], root)
    for k, z in enumerate((-0.0195, -0.0375)):
        cylinder(f"{name}_grip{k}", 0.0158, 0.0065, (0, 0, z), (0, 0, 0), M["grip"], root, 64)
    cylinder(f"{name}_accent", 0.0153, 0.0016, (0, 0, -0.0447), (0, 0, 0), M["accent"], root)
    cylinder(f"{name}_glass", 0.0112, 0.0008, (0, 0, -0.0460), (0, 0, 0), M["glass"], root)
    return root


def hat_glb():
    """The HAT as glTF, exported from its KiCad board once (``kicad-cli`` 9 or newer)."""
    if not HAT_GLB.exists():
        HAT_GLB.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["kicad-cli", "pcb", "export", "glb", "-f", "-o", str(HAT_GLB), "--subst-models",
                        "--include-tracks", "--include-pads", "--include-zones", "--include-silkscreen",
                        "--include-soldermask", str(HAT_PCB)], check=True)
    return HAT_GLB


def pi5_with_hat(M, at, yaw):
    """Raspberry Pi 5 (simplified: board, USB and Ethernet blocks, cooler, standoffs) with the
    JTS-MM HAT from its KiCad board on top (graphical abstract ``pi5_with_hat``). Returns the
    root, the HAT size (m) and the HAT root."""
    root = _empty("recorder", at, (0, 0, yaw))
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(hat_glb()))
    hat = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in hat if o.type == "MESH"]
    V = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes])
    flat = [o for o in meshes if np.ptp(np.array([o.matrix_world @ v.co for v in o.data.vertices])[:, 2]) < 0.0025
            and len(o.data.vertices) > 50]
    Bv = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in flat]) if flat else V
    bx0, by0 = np.percentile(Bv[:, 0], 1), np.percentile(Bv[:, 1], 1)
    bx1, by1 = np.percentile(Bv[:, 0], 99), np.percentile(Bv[:, 1], 99)
    # KiCad exports the solder mask semi-transparent over a grey board body: opaque dark green
    for o in meshes:
        for m in o.data.materials:
            b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m and m.use_nodes else None
            if b is None:
                continue
            c = tuple(round(x, 2) for x in b.inputs["Base Color"].default_value[:3])
            if c in ((0.08, 0.2, 0.14), (0.5, 0.5, 0.5)):
                b.inputs["Base Color"].default_value = (0.018, 0.075, 0.040, 1.0)
                b.inputs["Alpha"].default_value = 1.0
                b.inputs["Roughness"].default_value = 0.35
    hat_root = _empty("jtsmm_hat")
    for o in hat:
        if o.parent is None or o.parent not in hat:
            o.parent = hat_root
    hat_root.parent = root
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
    hat_root.location = (-cx + 0.010, -cy, 0.0145)          # HAT top 12.5 mm above the Pi board
    pi = _empty("pi5")
    pi.parent = root
    box("pi5_board", (0.085, 0.056, 0.0014), (0.0, 0, 0.0), M["pcb_pi"], 0.002, pi)
    for k, y in enumerate((-0.0185, 0.0005)):
        box(f"pi5_usb{k}", (0.0175, 0.0145, 0.0155), (0.0352, y, 0.0085), M["port"], 0.0008, pi)
    box("pi5_eth", (0.0175, 0.016, 0.0135), (0.0352, 0.0185, 0.0075), M["port"], 0.0008, pi)
    box("pi5_cooler", (0.040, 0.040, 0.008), (-0.006, 0.0, 0.0055), M["alu_black"], 0.001, pi)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cylinder("standoff", 0.0024, 0.0125, (0.010 + sx * 0.029, sy * 0.0245, 0.0072), (0, 0, 0),
                     M["brass"], pi, 16)
    for k, x in enumerate(FPC_X):
        box(f"pi5_fpc{k}", (0.0205, 0.0045, 0.0026), (x, -0.0245, 0.0020), M["clip"], 0.0004, pi)
    return root, (bx1 - bx0, by1 - by0), hat_root


def rig(centre, baseline, aim, M=None, base_depth=0.10, base_t=0.012, cam_h=0.034):
    """Both cameras ``baseline`` apart (m, along x) on posts on one base, the Pi 5 with the HAT
    between them, everything looking at ``aim``; ``centre`` = middle of the base top. Returns
    the objects (for visibility and outlines) and label anchors (``recorder``, ``camera_l``,
    ``camera_r``: the lens fronts)."""
    M = M or materials()
    c = Vector(centre)
    aim = Vector(aim)
    before = set(bpy.data.objects)
    w = baseline + 0.09
    box("rig_base", (w, base_depth, base_t), c + Vector((0, 0.0, -base_t / 2)), M["base"], 0.005)
    anchors = {}
    for k, sx in (("l", 1), ("r", -1)):
        loc = c + Vector((sx * baseline / 2, 0.0, cam_h))
        cam = camera_unit(f"cam_{k}", loc, aim, M)
        bpy.context.view_layer.update()
        foot = c + Vector((sx * baseline / 2, 0.012, 0.0))
        cylinder(f"cam_{k}_foot", 0.012, 0.004, foot + Vector((0, 0, 0.002)), (0, 0, 0), M["alu_black"])
        top_ = cam.matrix_world @ Vector((0, 0, 0.012))
        cylinder(f"cam_{k}_post", 0.0035, top_.z - foot.z, Vector((foot.x, foot.y, (foot.z + top_.z) / 2)),
                 (0, 0, 0), M["alu_black"])
        anchors[f"camera_{k}"] = np.array(loc + (aim - loc).normalized() * 0.045)
    d = aim - c
    yaw = float(np.arctan2(d.y, d.x)) + np.pi          # the Pi's ports away from the head
    pi5_with_hat(M, c + Vector((0, 0, 0.0062)), yaw)
    bpy.context.view_layer.update()
    anchors["recorder"] = np.array(c + Vector((0, 0, 0.030)))
    objs = [o for o in bpy.data.objects if o not in before]
    return objs, anchors


def cable(name, pts, radius, mat, res=4):
    """A smooth cable (NURBS curve with a round bevel) through ``pts`` (world, m)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (float(q[0]), float(q[1]), float(q[2]), 1.0)
    sp.order_u = min(4, len(pts))
    sp.use_endpoint_u = True
    sp.resolution_u = 16
    o = link(bpy.data.objects.new(name, cu))
    cu.materials.append(mat)
    return o


def off_skin(pts, bvh, off, n=6, iters=4):
    """A polyline through ``pts`` densified (``n`` points per segment) and kept at least ``off``
    outside the surface ``bvh`` (nearest point, outward normal), smoothed in between."""
    P = []
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        P += [a + (b - a) * k / n for k in range(n)]
    P.append(np.asarray(pts[-1], float))
    P = np.array(P)

    def push(P):
        for i in range(1, len(P) - 1):
            loc, nrm, _, d = bvh.find_nearest(Vector(P[i]), 0.2)
            if loc is None:
                continue
            v = Vector(P[i]) - loc
            if v.dot(nrm) < off:
                P[i] = np.array(loc + nrm * off)
        return P
    P = push(P)
    for _ in range(iters):
        Q = P.copy()
        Q[1:-1] = 0.25 * P[:-2] + 0.5 * P[1:-1] + 0.25 * P[2:]
        P = push(Q)
    return P
