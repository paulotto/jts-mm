# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Small bought and hand-made parts of the build in Blender, as simple primitives: the BNO085
breakout (Adafruit 4754) with its pads, the soldered IMU cable stub, a cable tie, the brass
2BA dart thread and the steel dart point of the pointer, the hook-and-loop head strap.

Everything is built in millimetres in the local frame of its parent (a part in its CAD frame,
see :mod:`scene3d.parts`), so it follows the part when the part is placed with
:func:`scene3d.parts.mm_to_scene`. Ribbons (cable tie, strap) keep one topology and are re-shaped
per frame (:class:`Ribbon`), so a tie can be threaded and a strap pulled through its slot.
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from .blender import assign, link


def mesh_from_numpy(name, V, F, mat=None):
    """Mesh object from vertices (mm) and faces of mixed sizes (``blender.mesh_from_numpy`` needs
    faces of one size)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, v)) for v in np.asarray(V, float)], [], [tuple(int(i) for i in f) for f in F])
    me.validate()
    o = link(bpy.data.objects.new(name, me))
    if mat is not None:
        assign(o, mat)
    return o


# ---- primitives --------------------------------------------------------------------------------
def box(name, size, centre, mat, parent=None, bevel=0.0):
    """Axis-aligned box (mm) in the parent frame, optionally with bevelled edges."""
    sx, sy, sz = (float(s) / 2 for s in size)
    cx, cy, cz = (float(c) for c in centre)
    V = np.array([[cx + a * sx, cy + b * sy, cz + c * sz]
                  for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)])
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_from_numpy(name, V, F, mat)
    if bevel > 0:
        bv = o.modifiers.new("bev", "BEVEL")
        bv.width, bv.segments = bevel, 2
    o.parent = parent
    return o


def revolve(name, profile, mat, parent=None, segments=48, flats=None, smooth_angle=0.9):
    """Body of revolution about the local +z axis from a profile ``[(z, r), ...]`` (mm) that
    starts and ends on the axis (r = 0) or is left open. ``flats = (n, depth, z0, z1)`` cuts
    ``n`` shallow grip flats into the rows between z0 and z1 (makes a turn visible)."""
    verts, faces = [], []
    for z, r in profile:
        for k in range(segments):
            ph = 2 * math.pi * k / segments
            rr = r
            if flats and flats[2] <= z <= flats[3] and r > 0:
                n, depth = flats[0], flats[1]
                rr = r - depth * max(0.0, math.cos(n * ph)) ** 6
            verts.append((rr * math.cos(ph), rr * math.sin(ph), z))
    n = len(profile)
    for i in range(n - 1):
        for k in range(segments):
            k1 = (k + 1) % segments
            faces.append((i * segments + k, i * segments + k1, (i + 1) * segments + k1, (i + 1) * segments + k))
    o = mesh_from_numpy(name, np.array(verts), faces, mat)
    o.data.shade_smooth()
    try:
        o.data.set_sharp_from_angle(angle=smooth_angle)
    except (AttributeError, TypeError):
        pass
    o.parent = parent
    return o


def helix(name, r_helix, pitch, z0, z1, r_wire, mat, parent=None, per_turn=32, seg=8):
    """The flank of a thread as a helical tube about the local +z axis (mm)."""
    turns = (z1 - z0) / pitch
    m = max(int(turns * per_turn), 2)
    t = np.linspace(0, 1, m)
    ph = 2 * math.pi * turns * t
    C = np.column_stack([r_helix * np.cos(ph), r_helix * np.sin(ph), z0 + (z1 - z0) * t])
    o = mesh_from_numpy(name, *_tube_mesh(C, r_wire, seg), mat)
    o.data.shade_smooth()
    o.parent = parent
    return o


def _frames(C):
    """Tangents and a parallel-transported normal along the polyline ``C``."""
    T = np.gradient(C, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
    a = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
    N = [np.cross(T[0], a)]
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(C)):
        n = N[-1] - (N[-1] @ T[i]) * T[i]
        N.append(n / max(np.linalg.norm(n), 1e-12))
    N = np.array(N)
    return T, N, np.cross(T, N)


def _tube_mesh(C, r, seg=12, caps=True):
    C = np.asarray(C, float)
    T, N, Bn = _frames(C)
    rr = np.broadcast_to(np.asarray(r, float), (len(C),))
    V, F = [], []
    for i, c in enumerate(C):
        for k in range(seg):
            ph = 2 * math.pi * k / seg
            V.append(c + rr[i] * (math.cos(ph) * N[i] + math.sin(ph) * Bn[i]))
    for i in range(len(C) - 1):
        for k in range(seg):
            k1 = (k + 1) % seg
            F.append((i * seg + k, i * seg + k1, (i + 1) * seg + k1, (i + 1) * seg + k))
    if caps:
        F.append(tuple(range(seg - 1, -1, -1)))
        F.append(tuple((len(C) - 1) * seg + k for k in range(seg)))
    return np.array(V), F


def tube(name, pts, r, mat, parent=None, seg=12, n=None, smooth=True):
    """Round tube (mm) along a smooth curve through ``pts`` (centripetal Catmull-Rom, ``n``
    samples), capped at both ends."""
    C = spline(pts, n or max(16, 8 * len(pts)))
    o = mesh_from_numpy(name, *_tube_mesh(C, r, seg), mat)
    if smooth:
        o.data.shade_smooth()
    o.parent = parent
    return o


def spline(pts, n=64):
    """Centripetal Catmull-Rom curve through ``pts`` (k x 3), ``n`` samples."""
    P = np.asarray(pts, float)
    if len(P) < 3:
        return np.linspace(P[0], P[-1], n)
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    segs = len(P) - 3
    for i in range(segs):
        p0, p1, p2, p3 = P[i:i + 4]

        def tj(ti, a, b):
            return ti + max(np.linalg.norm(b - a), 1e-9) ** 0.5
        t0 = 0.0
        t1 = tj(t0, p0, p1)
        t2 = tj(t1, p1, p2)
        t3 = tj(t2, p2, p3)
        m = max(2, n // segs)
        for t in np.linspace(t1, t2, m, endpoint=(i == segs - 1)):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return np.array(out)


def fillet(pts, radius, closed=False, per_arc=6):
    """Polyline through ``pts`` with every corner rounded by ``radius`` (mm)."""
    P = [np.asarray(p, float) for p in pts]
    n = len(P)
    out = []
    for i in range(n):
        if not closed and i in (0, n - 1):
            out.append(P[i])
            continue
        a, p, b = P[i - 1], P[i], P[(i + 1) % n]
        d1, d2 = a - p, b - p
        l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2)
        d1, d2 = d1 / l1, d2 / l2
        th = math.acos(float(np.clip(d1 @ d2, -1, 1)))
        if th > math.pi - 1e-3:
            out.append(p)
            continue
        t = min(radius / math.tan(th / 2), 0.49 * l1, 0.49 * l2)
        r = t * math.tan(th / 2)
        bis = (d1 + d2) / np.linalg.norm(d1 + d2)
        c = p + bis * (r / math.sin(th / 2))
        s, e = p + d1 * t - c, p + d2 * t - c
        for u in np.linspace(0, 1, per_arc):
            v = (1 - u) * s + u * e            # slerp approximation on the arc
            out.append(c + v / np.linalg.norm(v) * r)
    if closed:
        out.append(out[0])
    return np.array(out)


def arclength(C):
    return np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])


# ---- ribbons (cable tie, strap) -------------------------------------------------------------------
class Ribbon:
    """A flat band of ``thick`` (mm) along the polyline ``path`` whose width lies along ``wdir``
    (one vector or one per path point). ``width`` is a number or a function of the arc length.
    :meth:`show` puts the band on the stretch ``[s0, s1]`` of the path (same topology every
    frame): a tie threaded through its holes, a strap pulled through a slot."""

    def __init__(self, name, path, wdir, width, thick, mat, parent=None, n=240):
        self.C = np.asarray(path, float)
        self.s = arclength(self.C)
        self.L = float(self.s[-1])
        W = np.broadcast_to(np.asarray(wdir, float), self.C.shape).copy()
        self.W = W
        self.width = width if callable(width) else (lambda s, w=float(width): w)
        self.t = float(thick)
        self.n = int(n)
        V, F = self._verts(0.0, self.L), self._faces()
        self.obj = mesh_from_numpy(name, V, F, mat)
        self.obj.parent = parent

    def _at(self, s):
        s = np.clip(s, 0, self.L)
        P = np.column_stack([np.interp(s, self.s, self.C[:, k]) for k in range(3)])
        W = np.column_stack([np.interp(s, self.s, self.W[:, k]) for k in range(3)])
        return P, W

    def _verts(self, s0, s1):
        s = np.linspace(s0, s1, self.n)
        P, W = self._at(s)
        T = np.gradient(P, axis=0)
        if s1 - s0 < 1e-6:
            T = np.gradient(self._at(np.linspace(s0, s0 + 0.5, self.n))[0], axis=0)
        T /= np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
        W = W - (W * T).sum(1)[:, None] * T
        W /= np.maximum(np.linalg.norm(W, axis=1), 1e-12)[:, None]
        N = np.cross(T, W)
        w = np.array([self.width(x) for x in s])[:, None] / 2
        h = self.t / 2
        return np.stack([P - W * w - N * h, P + W * w - N * h, P + W * w + N * h, P - W * w + N * h],
                        axis=1).reshape(-1, 3)

    def _faces(self):
        F = []
        for i in range(self.n - 1):
            a, b = 4 * i, 4 * (i + 1)
            for k in range(4):
                k1 = (k + 1) % 4
                F.append((a + k, a + k1, b + k1, b + k))
        F.append((3, 2, 1, 0))
        e = 4 * (self.n - 1)
        F.append((e, e + 1, e + 2, e + 3))
        return F

    def show(self, s0, s1):
        s0, s1 = float(np.clip(s0, 0, self.L)), float(np.clip(s1, 0, self.L))
        self.obj.hide_render = s1 - s0 < 0.05
        V = self._verts(s0, max(s1, s0 + 1e-3))
        self.obj.data.vertices.foreach_set("co", V.ravel())
        self.obj.data.update()


# ---- the BNO085 breakout ----------------------------------------------------------------------------
def breakout(name, cfg, M, parent=None):
    """Adafruit 4754 (BNO085) as a simple model in its own frame (mm): the board's lower face on
    z = 0, centred on the origin, a plated mounting hole in each corner, the STEMMA QT sockets on
    the edges at -y and +y, a column of pads along each edge at -x and +x. Returns the root
    object and the top centres of the pads of the +x column (x, y, z), in pad order."""
    L, W, T = cfg["size_mm"]
    root = link(bpy.data.objects.new(name, None))
    root.empty_display_size = 5
    root.parent = parent
    box(f"{name}_pcb", (L, W, T), (0, 0, T / 2), M["pcb"], root, bevel=0.25)
    ins, rh = float(cfg["hole_inset_mm"]), float(cfg["hole_mm"]) / 2
    for sx in (-1, 1):                                    # plated mounting holes in the corners
        for sy in (-1, 1):
            o = revolve(f"{name}_ring", [(T, rh), (T, rh + 0.9), (T + 0.05, rh + 0.9), (T + 0.05, rh)],
                        M["pad"], root, 28)
            o.location = (sx * (L / 2 - ins), sy * (W / 2 - ins), 0)
            o = revolve(f"{name}_hole", [(T + 0.01, 0.0), (T + 0.01, rh), (T + 0.02, rh), (T + 0.02, 0.0)],
                        M["hole"], root, 28)
            o.location = (sx * (L / 2 - ins), sy * (W / 2 - ins), 0)
    cx, cy = cfg.get("chip_at_mm", (0.0, 0.0))
    cl, cw, ch = cfg["chip_mm"]
    box(f"{name}_chip", (cl, cw, ch), (cx, cy, T + ch / 2), M["chip"], root, bevel=0.12)
    kl, kd, kh = cfg["connector_mm"]                    # STEMMA QT sockets on the -y and +y edges
    for sy in (-1, 1):
        box(f"{name}_qt", (kl, kd, kh), (0.0, sy * (W / 2 - kd / 2 - 0.2), T + kh / 2), M["connector"],
            root, bevel=0.2)
    n, pitch = int(cfg["pads"]), float(cfg["pad_pitch_mm"])
    px = L / 2 - float(cfg.get("pad_inset_mm", 1.6))
    pads = []
    for sx in (-1, 1):
        for i in range(n):
            y = (i - (n - 1) / 2) * pitch
            o = revolve(f"{name}_pad", [(T, 0.0), (T, 0.55), (T + 0.06, 0.85), (T + 0.08, 0.0)],
                        M["pad"], root, 20)
            o.location = (sx * px, y, 0)
            if sx > 0:
                pads.append(np.array([px, y, T + 0.08]))
    return root, pads


def cable_stub(name, pads, route, cfg, M, parent=None):
    """The IMU cable soldered to the pads (mm, in the board frame): six wires in the colours of
    the LiYCY pairs from their pads to the end of the jacket, a short black heat-shrink sleeve over
    the cut braid, then the grey jacket along ``route`` (from the jacket end outwards).
    ``wires``: the pad index of each wire, in the order of ``cfg['wire_colours']``."""
    root = link(bpy.data.objects.new(name, None))
    root.empty_display_size = 5
    root.parent = parent
    R = np.asarray(route, float)
    d0 = R[1] - R[0]
    d0 /= np.linalg.norm(d0)
    rj = cfg["diameter_mm"] / 2
    rw = cfg["wire_diameter_mm"] / 2
    a = np.cross(d0, [0, 0, 1.0])
    a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0])
    b = np.cross(d0, a)
    lift = float(cfg.get("wire_lift_mm", 2.5))
    for k, pi in enumerate(cfg["wires"]):
        p = np.asarray(pads[pi], float)
        ang = 2 * math.pi * k / len(cfg["wires"])
        q = R[0] + 0.45 * rj * (math.cos(ang) * a + math.sin(ang) * b) - d0 * 0.5
        ki = float(cfg.get("wire_inward", 0.6))          # the wire turns inwards after the lift
        inner = np.array([p[0] * ki, p[1], p[2] + lift + 0.6])
        via = [np.asarray(v, float) + np.array([p[0] * ki * 0.8, 0, 0]) for v in cfg.get("wire_via_mm", [])]
        pts = [p + np.array([0, 0, -0.05]), p + np.array([0, 0, lift]), inner] + via + [q - d0 * 4.0, q]
        tube(f"{name}_wire{k}", pts, rw, M["wire"][k], root, seg=8)
        revolve(f"{name}_solder{k}", [(0.0, 0.0), (0.0, 0.8), (0.5, 0.55), (0.9, 0.0)], M["solder"], root,
                16).location = tuple(p - np.array([0, 0, 0.05]))
    hs = float(cfg.get("heatshrink_mm", 6.0))
    jacket = spline(R, max(32, 10 * len(R)))
    s = arclength(jacket)
    k = int(np.searchsorted(s, hs))
    o = mesh_from_numpy(f"{name}_heatshrink", *_tube_mesh(jacket[:k + 1], rj * 1.08, 20), M["heatshrink"])
    o.data.shade_smooth()
    o.parent = root
    o = mesh_from_numpy(f"{name}_jacket", *_tube_mesh(jacket[max(k - 1, 0):], rj, 20), M["jacket"])
    o.data.shade_smooth()
    o.parent = root
    return root


def tie_head(name, centre, along, up, cfg, mat, parent=None):
    """The locking head of a cable tie: a small box at ``centre`` (mm), its length along
    ``along``, its height along ``up``."""
    ln, w, h = cfg["head_mm"]
    a = np.asarray(along, float) / np.linalg.norm(along)
    u = np.asarray(up, float) / np.linalg.norm(up)
    c = np.cross(u, a)
    R = np.column_stack([a, c, u])
    o = box(name, (ln, w, h), (0, 0, 0), mat, parent, bevel=0.3)
    o.matrix_parent_inverse.identity()
    from mathutils import Matrix
    M4 = np.eye(4)
    M4[:3, :3] = R
    M4[:3, 3] = centre
    o.matrix_basis = Matrix([list(r) for r in M4])
    return o


def cut_holes(obj, cutters):
    """Drill the boxes ``cutters`` [(size, centre), ...] (mm, in the frame of ``obj``'s mesh)
    out of ``obj`` (Boolean, exact solver), as the holes drilled by hand beside the IMU seats."""
    tmp = [box(f"{obj.name}_cut{i}", size, centre, None, parent=obj)
           for i, (size, centre) in enumerate(cutters)]
    bpy.context.view_layer.update()
    for c in tmp:
        m = obj.modifiers.new("drill", "BOOLEAN")
        m.operation, m.object = "DIFFERENCE", c
        if hasattr(m, "solver"):
            m.solver = "EXACT"
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=m.name)
    for c in tmp:
        bpy.data.objects.remove(c)
