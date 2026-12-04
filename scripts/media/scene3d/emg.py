# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Masticatory muscles and sEMG electrodes of the 3-D scenes, ported from the builder of the
Sensors graphical abstract (``tools/ga3d/build_scene.py`` of the paper repository, version of
2026-11-25): the same landmarks, sizes and electrode placement, so that the README animation
and the graphical abstract show one geometry.

* Muscles on the fitted CC0 skull (``anatomy.skull_matrix``), both sides: temporalis (inferior
  temporal line to the coronoid process, deep to the zygomatic arch), masseter (lower border of
  the zygomatic arch to the lateral ramus and the angle, fibres down and back) and anterior
  digastric (digastric fossa to the hyoid). Origins and insertions were read from a side view of
  the fitted skull (``LM``, sizes in the comments). Schematic shapes, not anatomy data. Fibre
  stripes run along the fibres, the tendinous ends are paler.
* Each muscle carries the vertex groups ``head`` and ``jaw`` (origin on the cranium, insertion
  on the mandible, blended along the fibres), so that an armature with a fixed head bone and a
  jaw bone opens it with the mandible.
* sEMG: bipolar foam electrodes (two 10-mm discs, 20 mm apart, along the fibres) over the
  temporalis and the masseter on both sides and over both anterior digastrics, and the
  reference (DRL) electrode, drawn on the right mastoid as in the graphical abstract or on the
  forehead as in the recordings (``drl="forehead"``).
* ``refined=True`` (README fit animation, J40.2 fine-tuning of 2026-12-02; the graphical
  abstract keeps the default): temporalis and masseter as smooth bodies (:func:`muscle_body`)
  with rounded outlines, a bed bridged along the fibres and never under the bone, and jaw
  weights that follow the bones they lie on; the masseter from the lower border of the
  zygomatic arch to the angle of the mandible (``LM_REFINED``, read from a lateral map of the
  fitted skull), about 11 mm thick in the belly; its electrode pair over the belly.
"""

from __future__ import annotations

import math

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

from .anatomy import HEAD_CX
from .blender import assign, hexcol, link, material, smooth

# ---- muscles: (y, z) in head coordinates (m, y posterior, z up), left side; the lateral position
# comes from a ray onto the skull. Read from a side view of the fitted skull (graphical abstract,
# 2026-11-25).
LM = {
    # temporalis: origin along the inferior temporal line (frontal process of the zygomatic bone
    # to the supramastoid crest, about 140 mm of arc, 85 mm high above the arch), converging on
    # the coronoid process deep to the zygomatic arch; 5 mm thick above, 9 mm in the belly
    "temporalis_top": [(-0.121, 0.786), (-0.112, 0.815), (-0.090, 0.835), (-0.060, 0.842),
                       (-0.030, 0.836), (-0.004, 0.818), (0.012, 0.792), (0.016, 0.766)],
    "temporalis_low": [(-0.114, 0.752), (-0.106, 0.751), (-0.099, 0.750), (-0.092, 0.749),
                       (-0.086, 0.749), (-0.080, 0.750), (-0.075, 0.751), (-0.071, 0.752)],
    # masseter: lower border of the zygomatic arch (anterior two thirds) to the lateral ramus and
    # the angle; 55 to 65 mm long, 30 to 45 mm wide, 10 to 12 mm thick in the belly; the
    # superficial fibres run down and back
    "masseter_top": [(-0.124, 0.737), (-0.108, 0.739), (-0.090, 0.740), (-0.072, 0.740)],
    "masseter_low": [(-0.106, 0.674), (-0.092, 0.671), (-0.077, 0.672), (-0.061, 0.680)],
    # anterior digastric: digastric fossa of the mandible (beside the midline, inside the chin) to
    # the intermediate tendon at the hyoid; about 40 mm long, 8 to 10 mm wide (dx, y, z)
    "digastric": [(0.007, -0.137, 0.656), (0.010, -0.124, 0.652), (0.013, -0.110, 0.648),
                  (0.016, -0.098, 0.646)],
}
MUSCLE_T = {"temporalis": 0.008, "masseter": 0.010}
DIG_R = 0.0038
TENDON_COL = "#efe6e0"
# electrodes: muscle, (y, z) of the ray onto the skin, fibre direction (graphical abstract)
ELECTRODES = [("temporalis", (-0.100, 0.778), (0, 0, 1)), ("masseter", (-0.100, 0.703), (0, 0.18, 1))]
DRL_YZ = (-0.012, 0.706)        # reference electrode: right mastoid (forehead in the recordings)
# points on the skin over the muscle bellies (label anchors of the graphical abstract)
BELLY_YZ = {"temporalis": (-0.030, 0.812), "masseter": (-0.124, 0.724)}

# ---- refined shapes (refined=True). Masseter, superficial part: origin along the lower border
# of the zygomatic process of the maxilla and the anterior two thirds of the arch, insertion
# along the angle and the lower border of the ramus; fibres down and back. Rows (y, z) read
# from a lateral map of the fitted skull (lateral ray hits of cranium and mandible every 5 mm,
# 2026-12-02): arch lower border z 0.726 (front) to 0.744, inferior border of the mandible
# z 0.664 (front) to the angle at about (-0.058, 0.672) and up the posterior border.
LM_REFINED = {
    "masseter_top": [(-0.116, 0.726), (-0.106, 0.727), (-0.096, 0.731), (-0.086, 0.737),
                     (-0.076, 0.742), (-0.067, 0.744)],
    "masseter_low": [(-0.098, 0.665), (-0.088, 0.667), (-0.078, 0.668), (-0.068, 0.671),
                     (-0.060, 0.676), (-0.054, 0.685)],
}
# per muscle: belly thickness (m), air to the skin, least cover over the bone, the fibre range
# (v, 0 = origin) over which the jaw weight rises from 0 to 1 (the masseter lies on the ramus
# below the arch, the temporalis only reaches the coronoid at its lower end), where the belly
# is thickest along the fibres, and the exponent of the rounded outline (superellipse)
REFINED = {
    "masseter": {"thick": 0.011, "skin_gap": 0.0015, "cover": 0.0008, "jaw_w": (0.04, 0.34),
                 "belly_v": 0.45, "round_p": 3.2},
    "temporalis": {"thick": 0.008, "skin_gap": 0.0020, "cover": 0.0010, "jaw_w": (0.80, 1.0),
                   "belly_v": 0.62, "round_p": 4.0},
}
ELECTRODES_REFINED = [("temporalis", (-0.100, 0.778), (0, 0, 1)),
                      ("masseter", (-0.083, 0.703), (0, -0.25, 1))]
BELLY_YZ_REFINED = {"temporalis": (-0.030, 0.812), "masseter": (-0.081, 0.700)}
# reference electrode on the forehead (as in the recordings): above the left eyebrow, beside
# the vertical bar of the head array; (x offset from the midline, z) of a ray from the front
DRL_FOREHEAD_XZ = (0.040, 0.792)


def muscle_material(name, col, rough=0.45, toward=None, share=0.0):
    """Muscle with fibre stripes along v (UV) and a paler tendon where the point attribute
    ``tendon`` (0..1) rises. ``toward``/``share``: the colour mixed this far towards a neutral,
    so that the muscles stay in the background of a scene (0 = the colour as given)."""
    if toward and share:
        a, b = hexcol(col)[:3], hexcol(toward)[:3]
        lin = [x * (1 - share) + y * share for x, y in zip(a, b)]
        col = "#" + "".join(f"{round(255 * v ** (1 / 2.2)):02x}" for v in lin)
    m = material(name, col, rough, sss=0.1)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    uv = nt.nodes.new("ShaderNodeUVMap")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type, wave.bands_direction = "BANDS", "X"
    wave.inputs["Scale"].default_value = 9.0
    wave.inputs["Distortion"].default_value = 2.0
    wave.inputs["Detail"].default_value = 1.5
    nt.links.new(uv.outputs["UV"], wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = [c * 0.72 for c in hexcol(col)[:3]] + [1]
    ramp.color_ramp.elements[1].color = [min(1.0, c * 0.95) for c in hexcol(col)[:3]] + [1]
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    att = nt.nodes.new("ShaderNodeAttribute")
    att.attribute_name = "tendon"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["B"].default_value = hexcol(TENDON_COL)
    nt.links.new(att.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["A"])
    nt.links.new(mix.outputs["Result"], b.inputs["Base Color"])
    return m


def lateral_hit(bvh, y, z, side):
    """The point of a surface hit by a ray from the side (``side`` +1 = the head's left) at
    (y, z), and its outward normal."""
    o = Vector((HEAD_CX + side * 0.25, y, z))
    hit = bvh.ray_cast(o, Vector((-side, 0, 0)), 0.5)
    if hit[0] is None:
        return None, None
    n = hit[1] if hit[1].x * side > 0 else -hit[1]
    return hit[0], n


def _groups(o, w_jaw):
    """Vertex groups ``jaw`` (w) and ``head`` (1 - w) of a mesh object."""
    gj, gh = o.vertex_groups.new(name="jaw"), o.vertex_groups.new(name="head")
    for i, w in enumerate(w_jaw):
        if w > 1e-4:
            gj.add([i], float(w), "REPLACE")
        if w < 1 - 1e-4:
            gh.add([i], float(1 - w), "REPLACE")


def muscle_sheet(name, top, low, thick, bvh, side, mat, tendon_at, nu=16, nv=12, bridge=1, skin=None):
    """A muscle between the rows ``top`` (origin, cranium) and ``low`` (insertion, mandible),
    lying on the skull: the outer surface bulges to ``thick`` in the belly and thins out to the
    borders; UV v runs along the fibres; the attribute ``tendon`` rises towards ``tendon_at``
    ("top" or "low"); vertex group ``jaw`` = v (graphical abstract ``muscle_sheet``)."""
    top, low = np.array(top, float), np.array(low, float)

    def row(pts, n):
        t = np.linspace(0, 1, len(pts))
        u = np.linspace(0, 1, n)
        return np.stack([np.interp(u, t, pts[:, k]) for k in range(2)], 1)

    A, Bq = row(top, nu), row(low, nu)
    # the bed: lateral hits on the skull, bridged over holes and dips (sigmoid notch, the gap
    # between arch and ramus) by a running maximum of the lateral depth, then smoothed
    Y = np.array([[A[i, 0] * (1 - j / (nv - 1)) + Bq[i, 0] * j / (nv - 1) for i in range(nu)] for j in range(nv)])
    Z = np.array([[A[i, 1] * (1 - j / (nv - 1)) + Bq[i, 1] * j / (nv - 1) for i in range(nu)] for j in range(nv)])
    S = np.full((nv, nu), np.nan)
    for j in range(nv):
        for i in range(nu):
            p, _ = lateral_hit(bvh, Y[j, i], Z[j, i], side)
            if p is not None:
                S[j, i] = side * (p.x - HEAD_CX)
    S = np.where(np.isfinite(S), S, np.nanmax(S))

    def filt(a, f):
        q = np.pad(a, 1, mode="edge")
        st = np.stack([q[1 + dj:1 + dj + nv, 1 + di:1 + di + nu] for dj in (-1, 0, 1) for di in (-1, 0, 1)])
        return f(st, 0)
    for _ in range(bridge):
        S = filt(S, np.max)
    for _ in range(6):
        S = filt(S, np.mean)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    ten = bm.verts.layers.float.new("tendon")
    outer, inner, wj = [], [], []
    for j in range(nv):
        v = j / (nv - 1)
        ro, ri = [], []
        for i in range(nu):
            u = i / (nu - 1)
            p = Vector((HEAD_CX + side * S[j, i], Y[j, i], Z[j, i]))
            i0, i1, j0, j1 = max(i - 1, 0), min(i + 1, nu - 1), max(j - 1, 0), min(j + 1, nv - 1)
            ta = Vector((side * (S[j, i1] - S[j, i0]), Y[j, i1] - Y[j, i0], Z[j, i1] - Z[j, i0]))
            tb = Vector((side * (S[j1, i] - S[j0, i]), Y[j1, i] - Y[j0, i], Z[j1, i] - Z[j0, i]))
            n = ta.cross(tb).normalized()
            if n.x * side < 0:
                n = -n
            prof = (math.sin(math.pi * min(max(v, 0.02), 0.98)) ** 0.7) * (math.sin(math.pi * u) ** 0.8)
            t_ = 0.0008 + thick * prof
            if skin is not None:                  # never closer than 3 mm to the skin
                h_ = skin.ray_cast(p, n, 0.05)
                if h_[0] is not None:
                    t_ = max(0.0006, min(t_, h_[3] - 0.003))
            ro.append(bm.verts.new(p + n * t_))
            ri.append(bm.verts.new(p - n * 0.002))
            tv = (1 - v) if tendon_at == "top" else v
            for vv in (ro[-1], ri[-1]):
                vv[ten] = max(0.0, (tv - 0.86) / 0.14) ** 1.2
            wj += [v, v]
        outer.append(ro)
        inner.append(ri)
    faces = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            f = bm.faces.new((outer[j][i], outer[j][i + 1], outer[j + 1][i + 1], outer[j + 1][i]))
            faces.append((f, [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][i + 1], inner[j][i + 1]))
    for f, ij in faces:
        for lp, (i, j) in zip(f.loops, ij):
            lp[uvl].uv = (i / (nu - 1), j / (nv - 1))
    rim = ([(0, i) for i in range(nu)] + [(j, nu - 1) for j in range(1, nv)] +
           [(nv - 1, i) for i in range(nu - 2, -1, -1)] + [(j, 0) for j in range(nv - 2, 0, -1)])
    for k in range(len(rim)):
        (j0, i0), (j1, i1) = rim[k], rim[(k + 1) % len(rim)]
        try:
            bm.faces.new((outer[j0][i0], inner[j0][i0], inner[j1][i1], outer[j1][i1]))
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    _groups(o, wj)
    smooth(o)
    assign(o, mat)
    return o


def _squircle(a, b, p):
    """The square [-1, 1]^2 mapped onto the superellipse |a|^p + |b|^p <= 1 (rounded corners;
    the axes and the centre stay)."""
    m = np.maximum(np.abs(a), np.abs(b))
    n = (np.abs(a) ** p + np.abs(b) ** p) ** (1 / p)
    r = np.where(n > 0, m / np.where(n > 0, n, 1), 0.0)
    return a * r, b * r


def _upper_hull(x, y):
    """The upper concave hull of the points (x, y) (x ascending; NaN y left out), as a function
    evaluated by linear interpolation: a taut line over the dips."""
    ok = np.isfinite(y)
    xs, ys = x[ok], y[ok]
    if len(xs) < 2:
        return lambda q: np.full_like(np.asarray(q, float), ys[0] if len(ys) else np.nan)
    hull = []
    for p in zip(xs, ys):
        while len(hull) >= 2:
            (x1, y1), (x2, y2) = hull[-2], hull[-1]
            if (x2 - x1) * (p[1] - y1) - (y2 - y1) * (p[0] - x1) >= 0:   # not a right turn
                hull.pop()
            else:
                break
        hull.append(p)
    hx, hy = np.array(hull).T
    return lambda q: np.interp(q, hx, hy)


def muscle_body(name, top, low, bvh, side, mat, tendon_at, skin, thick, skin_gap, cover, jaw_w,
                belly_v=0.5, round_p=4.0, nu=28, nv=24):
    """A muscle as a smooth body between the rows ``top`` (origin) and ``low`` (insertion), (y, z)
    on the left side, mirrored by ``side``:

    * outline: the quadrilateral of the two rows with rounded corners (superellipse,
      ``round_p``); UV v runs along the fibres (origin 0, insertion 1);
    * bed: the lateral surface of the bones (``bvh``) bridged along each fibre by the upper
      hull of its depth profile (a taut muscle spans the dips), smoothed across the fibres and
      never less than ``cover`` outside the bone;
    * thickness: a lens across the fibres, thickest at ``belly_v`` along them, ``thick`` at the
      belly, at least ``skin_gap`` under the skin;
    * vertex groups ``jaw`` (smoothstep from ``jaw_w[0]`` to ``jaw_w[1]`` along the fibres) and
      ``head``, so that an armature (dual quaternion) moves it with the bones it lies on.
    """
    top, low = np.array(top, float), np.array(low, float)

    def row_at(pts, u):
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        s /= s[-1]
        return np.stack([np.interp(u, s, pts[:, k]) for k in range(2)], -1)

    def yz(u, v):
        return row_at(top, u) * (1 - v)[..., None] + row_at(low, u) * v[..., None]

    def depth(y, z):
        p, _ = lateral_hit(bvh, float(y), float(z), side)
        return np.nan if p is None else side * (p.x - HEAD_CX)

    # taut bed along the fibres: hull of the depth profile of ``nf`` fibres
    nf, ns = 48, 33
    uf, vs = np.linspace(0, 1, nf), np.linspace(0, 1, ns)
    hulls = []
    for u in uf:
        P = yz(np.full(ns, u), vs)
        d = np.array([depth(y, z) for y, z in P])
        hulls.append(_upper_hull(vs, d))
    A, Bv = np.meshgrid(np.linspace(-1, 1, nu), np.linspace(-1, 1, nv))
    a, b = _squircle(A, Bv, round_p)
    U, V = (a + 1) / 2, (b + 1) / 2
    P = yz(U.ravel(), V.ravel()).reshape(nv, nu, 2)
    raw = np.array([[depth(*P[j, i]) for i in range(nu)] for j in range(nv)])
    bed = np.zeros((nv, nu))
    for j in range(nv):
        for i in range(nu):
            k = float(np.clip(U[j, i] * (nf - 1), 0, nf - 1))
            k0 = min(int(k), nf - 2)
            w = k - k0
            bed[j, i] = (1 - w) * hulls[k0](V[j, i]) + w * hulls[k0 + 1](V[j, i])
    floor_ = np.where(np.isfinite(raw), raw + cover, -np.inf)
    bed = np.where(np.isfinite(bed), bed, np.nanmax(bed))
    bed = np.maximum(bed, floor_)
    for _ in range(4):                       # smooth across and along, keep above the bone
        q = np.pad(bed, 1, mode="edge")
        bed = (q[1:-1, 1:-1] * 2 + q[1:-1, :-2] + q[1:-1, 2:] + q[:-2, 1:-1] + q[2:, 1:-1]) / 6
        bed = np.maximum(bed, floor_)
    X = HEAD_CX + side * bed
    G = np.stack([X, P[..., 0], P[..., 1]], -1)                      # (nv, nu, 3)
    # normals of the bed (outward, +side x)
    gu = np.gradient(G, axis=1)
    gv = np.gradient(G, axis=0)
    N = np.cross(gu, gv)
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    N[N[..., 0] * side < 0] *= -1
    # lens across the fibres, belly along them
    gam = math.log(0.5) / math.log(belly_v)
    across = np.clip(1 - np.abs(2 * U - 1) ** 2.4, 0, 1) ** 0.7
    along = np.sin(math.pi * np.clip(V, 0, 1) ** gam) ** 0.85
    T = 0.0006 + thick * across * along
    for j in range(nv):
        for i in range(nu):
            h = skin.ray_cast(Vector(G[j, i]), Vector(N[j, i]), 0.05)
            if h[0] is not None:
                T[j, i] = max(0.0004, min(T[j, i], h[3] - skin_gap))
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    ten = bm.verts.layers.float.new("tendon")
    outer, inner, wj = [], [], []
    a0, a1 = jaw_w
    for j in range(nv):
        ro, ri = [], []
        for i in range(nu):
            ro.append(bm.verts.new(Vector(G[j, i] + N[j, i] * T[j, i])))
            ri.append(bm.verts.new(Vector(G[j, i] - N[j, i] * 0.0015)))
            v = V[j, i]
            tv = (1 - v) if tendon_at == "top" else v
            for vv in (ro[-1], ri[-1]):
                vv[ten] = max(0.0, (tv - 0.84) / 0.16) ** 1.2
            s = float(np.clip((v - a0) / max(a1 - a0, 1e-6), 0, 1))
            wj += [s * s * (3 - 2 * s)] * 2
        outer.append(ro)
        inner.append(ri)
    faces = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            f = bm.faces.new((outer[j][i], outer[j][i + 1], outer[j + 1][i + 1], outer[j + 1][i]))
            faces.append((f, [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][i + 1], inner[j][i + 1]))
    for f, ij in faces:
        for lp, (i, j) in zip(f.loops, ij):
            lp[uvl].uv = (float(U[j, i]), float(V[j, i]))
    rim = ([(0, i) for i in range(nu)] + [(j, nu - 1) for j in range(1, nv)] +
           [(nv - 1, i) for i in range(nu - 2, -1, -1)] + [(j, 0) for j in range(nv - 2, 0, -1)])
    for k in range(len(rim)):
        (j0, i0), (j1, i1) = rim[k], rim[(k + 1) % len(rim)]
        try:
            bm.faces.new((outer[j0][i0], inner[j0][i0], inner[j1][i1], outer[j1][i1]))
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    _groups(o, wj)
    smooth(o)
    assign(o, mat)
    o["thick_mm_max"] = float(T.max() * 1e3)
    return o


def tube_mesh(name, pts, radius, mat, w_jaw_ends=(1.0, 0.0), res=6):
    """A round muscle along ``pts`` (NURBS curve, converted to a mesh), with the vertex group
    ``jaw`` blended from ``w_jaw_ends[0]`` at the first point to ``w_jaw_ends[1]`` at the last."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = radius
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS")
    sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (q[0], q[1], q[2], 1.0)
    sp.order_u = min(4, len(pts))
    sp.use_endpoint_u = True
    sp.resolution_u = 12
    o = link(bpy.data.objects.new(name, cu))
    cu.materials.append(mat)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    m = link(bpy.data.objects.new(name, me))
    m.data.materials.clear()
    m.data.materials.append(mat)
    P = np.array([tuple(p) for p in pts], float)
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    V = np.array([v.co[:] for v in me.vertices])
    w = []
    for v in V:
        best, s_best = 1e9, 0.0
        for k in range(len(P) - 1):
            d = P[k + 1] - P[k]
            t = float(np.clip((v - P[k]) @ d / (d @ d), 0, 1))
            dist = np.linalg.norm(P[k] + t * d - v)
            if dist < best:
                best, s_best = dist, seg[k] + t * np.linalg.norm(d)
        s = s_best / seg[-1]
        w.append(w_jaw_ends[0] * (1 - s) + w_jaw_ends[1] * s)
    _groups(m, w)
    smooth(m)
    return m


def muscles(skull_bvh, skin_bvh, mats, refined=False) -> dict:
    """Temporalis, masseter and anterior digastric on both sides, keyed ``{muscle}_{l|r}``.
    ``mats``: ``closer`` (temporalis, masseter) and ``opener`` (digastric). ``refined``: the
    smooth bodies of :func:`muscle_body` (``LM_REFINED``, ``REFINED``) for temporalis and
    masseter, and the digastric kept 3 mm above the submental skin found from below."""
    out = {}
    for side, s in ((1, "l"), (-1, "r")):
        if refined:
            for key, top, low, tend in (("temporalis", LM["temporalis_top"], LM["temporalis_low"], "low"),
                                        ("masseter", LM_REFINED["masseter_top"], LM_REFINED["masseter_low"], "top")):
                c = REFINED[key]
                out[f"{key}_{s}"] = muscle_body(f"{key}_{s}", top, low, skull_bvh, side, mats["closer"], tend,
                                                skin_bvh, c["thick"], c["skin_gap"], c["cover"], c["jaw_w"],
                                                c["belly_v"], c["round_p"])
        else:
            out[f"temporalis_{s}"] = muscle_sheet(f"temporalis_{s}", LM["temporalis_top"], LM["temporalis_low"],
                                                  MUSCLE_T["temporalis"], skull_bvh, side, mats["closer"], "low",
                                                  skin=skin_bvh)
            out[f"masseter_{s}"] = muscle_sheet(f"masseter_{s}", LM["masseter_top"], LM["masseter_low"],
                                                MUSCLE_T["masseter"], skull_bvh, side, mats["closer"], "top",
                                                nu=12, nv=12, bridge=1, skin=skin_bvh)
        pts = []
        for dx, y, z in LM["digastric"]:          # at least 3 mm inside the submental skin
            q = Vector((HEAD_CX + side * dx, y, z))
            if refined:
                # the submental skin straight below (a ray from below: the graphical abstract's ray
                # from 3 cm above can stop on the lower lip and lift the muscle into the mouth)
                h_ = skin_bvh.ray_cast(q - Vector((0, 0, 0.10)), Vector((0, 0, 1)), 0.10)
            else:
                h_ = skin_bvh.ray_cast(q + Vector((0, 0, 0.03)), Vector((0, 0, -1)), 0.1)
            if h_[0] is not None:
                q.z = max(q.z, h_[0].z + DIG_R + 0.003)
            pts.append(q)
        # origin on the mandible (digastric fossa, first point), insertion at the hyoid (fixed)
        out[f"digastric_{s}"] = tube_mesh(f"digastric_{s}", pts, DIG_R, mats["opener"], (1.0, 0.0))
    return out


def _cylinder(name, r, depth, loc, mat, parent, verts=48):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, vertices=verts)
    c = bpy.context.active_object
    c.name = name
    assign(c, mat)
    smooth(c)
    c.parent = parent
    c.matrix_parent_inverse = Matrix.Identity(4)
    c.location = loc
    return c


def electrode_pair(name, centre, normal, axis, mats, gel_mat, single=False):
    """A bipolar foam electrode (two 10-mm discs, 20 mm apart, along ``axis``) with gel, snaps
    and lead clips (or one disc, ``single``), as an empty with children at ``centre``."""
    n = Vector(normal).normalized()
    a = (Vector(axis) - n * Vector(axis).dot(n)).normalized()
    b = n.cross(a)
    R = Matrix((a, b, n)).transposed().to_4x4()
    root = link(bpy.data.objects.new(name, None))
    root.empty_display_size = 0.005
    for k, s in enumerate((0,) if single else (-1, 1)):
        _cylinder(f"{name}_foam{k}", 0.0105, 0.0012, (s * 0.010, 0, 0.0006), mats["foam"], root, 64)
        _cylinder(f"{name}_gel{k}", 0.0066, 0.0006, (s * 0.010, 0, 0.0014), gel_mat, root, 48)
        _cylinder(f"{name}_snap{k}", 0.0029, 0.0022, (s * 0.010, 0, 0.0026), mats["steel"], root, 32)
        _cylinder(f"{name}_clip{k}", 0.0040, 0.0036, (s * 0.010, 0, 0.0050), mats["clip"], root, 32)
    if not single:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.0006))
        w = bpy.context.active_object
        w.name = f"{name}_waist"
        w.scale = (0.012, 0.012, 0.0012)
        bpy.ops.object.transform_apply(scale=True)
        bv = w.modifiers.new("bev", "BEVEL")
        bv.width, bv.segments = 0.0004, 2
        assign(w, mats["foam"])
        w.parent = root
    root.matrix_world = Matrix.Translation(Vector(centre) + n * 0.0004) @ R
    return root


def electrodes(skin_bvh, mats, refined=False, drl="mastoid") -> dict:
    """The electrodes of the graphical abstract, keyed ``{muscle}_{l|r}`` and ``drl``; each value
    is (root object, its centre on the skin). ``refined``: the masseter pair over the belly of
    the refined masseter (``ELECTRODES_REFINED``); ``drl``: the reference electrode on the
    right mastoid (graphical abstract) or on the forehead (``"forehead"``, as recorded)."""
    out = {}
    for side, s in ((1, "l"), (-1, "r")):
        for key, (y, z), ax in (ELECTRODES_REFINED if refined else ELECTRODES):
            o = Vector((HEAD_CX + side * 0.25, y, z))
            h = skin_bvh.ray_cast(o, Vector((-side, 0, 0)), 0.5)
            n = h[1] if h[1].x * side > 0 else -h[1]
            out[f"{key}_{s}"] = (electrode_pair(f"el_{key}_{s}", h[0], n, ax, mats, mats["closer"]), h[0])
        dx, y, z = LM["digastric"][1]
        o = Vector((HEAD_CX + side * (dx + 0.004), y + 0.012, z - 0.1))
        h = skin_bvh.ray_cast(o, Vector((0, 0, 1)), 0.3)
        n = h[1] if h[1].z < 0 else -h[1]
        out[f"digastric_{s}"] = (electrode_pair(f"el_digastric_{s}", h[0], n, (0, 1, 0.2), mats,
                                                mats["opener"]), h[0])
    if drl == "forehead":
        h = skin_bvh.ray_cast(Vector((HEAD_CX + DRL_FOREHEAD_XZ[0], -0.40, DRL_FOREHEAD_XZ[1])),
                              Vector((0, 1, 0)), 0.5)
        n = h[1] if h[1].y < 0 else -h[1]
    else:
        h = skin_bvh.ray_cast(Vector((HEAD_CX - 0.25, DRL_YZ[0], DRL_YZ[1])), Vector((1, 0, 0)), 0.5)
        n = h[1] if h[1].x < 0 else -h[1]
    out["drl"] = (electrode_pair("el_drl", h[0], n, (0, 0, 1), mats, mats["foam"], single=True), h[0])
    return out


def belly_points(skin_bvh, refined=False) -> dict:
    """Skin points over the temporalis and masseter bellies, ``{muscle}_{l|r}`` (label anchors)."""
    out = {}
    for side, s in ((1, "l"), (-1, "r")):
        for key, (y, z) in (BELLY_YZ_REFINED if refined else BELLY_YZ).items():
            h = skin_bvh.ray_cast(Vector((HEAD_CX + side * 0.25, y, z)), Vector((-side, 0, 0)), 0.5)
            if h[0] is not None:
                out[f"{key}_{s}"] = np.array(h[0])
    return out
