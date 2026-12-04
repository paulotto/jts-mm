# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Geometry of the 3-D scenes that needs only numpy (runs inside Blender and in the venv).

* rigid transforms (4 x 4, ``T_a_from_b`` maps b coordinates to a), Kabsch fit;
* the anatomical frames exactly as ``biomech.frames.maxillary.maxillary_frame`` builds them
  (``tests/test_geometry.py`` checks that both agree);
* placements in the FreeCAD form ``[x, y, z, yaw, pitch, roll]`` (mm, degrees,
  ``R = Rz(yaw) Ry(pitch) Rx(roll)``), the form of ``seat_on_scan`` in ``parts.yaml``;
* STL reading and the tag seats and body frames of the printed arrays, ported from
  ``hardware/mechanical/tools/analyses.py`` (``planar_seats``, ``body_frame``, the
  calibration-tool tip) so that the scene draws the body frames of the analysis.
"""

from __future__ import annotations

import struct
from pathlib import Path

import numpy as np


# ---- rigid transforms ----------------------------------------------------------------------
def make_T(R: np.ndarray | None = None, t=(0.0, 0.0, 0.0)) -> np.ndarray:
    T = np.eye(4)
    if R is not None:
        T[:3, :3] = R
    T[:3, 3] = t
    return T


def inv(T: np.ndarray) -> np.ndarray:
    R, t = T[:3, :3], T[:3, 3]
    return make_T(R.T, -R.T @ t)


def apply(T: np.ndarray, p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, float)
    return p @ T[:3, :3].T + T[:3, 3]


def kabsch(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """The rigid ``T`` (4 x 4) that maps the points ``src`` onto ``dst`` in the least-squares
    sense (no scale)."""
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    cs, cd = src.mean(0), dst.mean(0)
    H = (src - cs).T @ (dst - cd)
    U, _, Vt = np.linalg.svd(H)
    D = np.diag([1.0, 1.0, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return make_T(R, cd - R @ cs)


def kabsch_weighted(src: np.ndarray, dst: np.ndarray, w) -> np.ndarray:
    """The rigid ``T`` that maps ``src`` onto ``dst`` with the least weighted sum of squared
    distances (weights ``w`` >= 0, no scale)."""
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    w = np.asarray(w, float) / np.sum(w)
    cs, cd = w @ src, w @ dst
    H = ((src - cs) * w[:, None]).T @ (dst - cd)
    U, _, Vt = np.linalg.svd(H)
    D = np.diag([1.0, 1.0, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return make_T(R, cd - R @ cs)


def rot_axis(axis, deg: float) -> np.ndarray:
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    th = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def placement_to_T(p) -> np.ndarray:
    """FreeCAD placement ``[x, y, z, yaw, pitch, roll]`` (mm, deg) -> 4 x 4."""
    x, y, z, yaw, pitch, roll = (float(v) for v in p)
    R = rot_axis((0, 0, 1), yaw) @ rot_axis((0, 1, 0), pitch) @ rot_axis((1, 0, 0), roll)
    return make_T(R, (x, y, z))


def T_to_placement(T: np.ndarray) -> list[float]:
    """4 x 4 -> ``[x, y, z, yaw, pitch, roll]`` (inverse of :func:`placement_to_T`)."""
    R = T[:3, :3]
    pitch = np.degrees(np.arcsin(-np.clip(R[2, 0], -1, 1)))
    yaw = np.degrees(np.arctan2(R[1, 0], R[0, 0]))
    roll = np.degrees(np.arctan2(R[2, 1], R[2, 2]))
    return [*map(float, T[:3, 3]), float(yaw), float(pitch), float(roll)]


# ---- anatomical frames (biomech.frames.maxillary) --------------------------------------------
def maxillary_frame(left, right, incisor) -> np.ndarray:
    """``T_body<-frame`` from three points in body coordinates, the construction of
    ``biomech.frames.maxillary.maxillary_frame``: origin at the incisor, y (left) from the right
    to the left molar, x (anterior) the part of (incisor - molar midpoint) orthogonal to y,
    z = x cross y (superior). The mandibular frame uses the same construction on the lower
    points (``biomech.validation.anatomy.anatomical_frames``)."""
    o = np.asarray(incisor, float)
    left, right = np.asarray(left, float), np.asarray(right, float)
    y = left - right
    y = y / np.linalg.norm(y)
    x0 = o - 0.5 * (left + right)
    x = x0 - (x0 @ y) * y
    x = x / np.linalg.norm(x)
    z = np.cross(x, y)
    return make_T(np.column_stack([x, y, z]), o)


# ---- STL and the printed arrays --------------------------------------------------------------
def read_stl(path: str | Path) -> tuple[np.ndarray, np.ndarray]:
    """Vertices (welded, float64) and triangles (int) of an STL file (binary or ASCII)."""
    data = Path(path).read_bytes()
    n = struct.unpack("<I", data[80:84])[0] if len(data) >= 84 else 0
    if len(data) == 84 + 50 * n:
        rec = np.frombuffer(data, dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)),
                                                  ("a", "<u2")]), count=n, offset=84)
        tri = rec["v"].reshape(-1, 3).astype(np.float64)
    else:
        txt = data.decode("latin-1").split()
        idx = [i for i, w in enumerate(txt) if w == "vertex"]
        tri = np.array([[float(txt[i + 1]), float(txt[i + 2]), float(txt[i + 3])] for i in idx])
    key = np.round(tri, 5)
    V, inv_ = np.unique(key, axis=0, return_inverse=True)
    return V, inv_.reshape(-1, 3)


def _facets(V, F, normal, tol=0.999):
    """Connected groups of coplanar faces whose normal is ``normal`` (the planar facets)."""
    n0 = np.asarray(normal, float)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    N = np.cross(b - a, c - a)
    area = 0.5 * np.linalg.norm(N, axis=1)
    N = N / np.maximum(2 * area, 1e-12)[:, None]
    sel = np.flatnonzero((N @ n0 > tol) & (area > 1e-9))
    off = np.round(a[sel] @ n0, 2)
    groups = []
    for lev in np.unique(off):
        fs = sel[off == lev]
        parent = {}

        def find(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for f in fs:
            r = [find(int(v)) for v in F[f]]
            for q in r[1:]:
                parent[find(q)] = find(r[0])
        comp = {}
        for f in fs:
            comp.setdefault(find(int(F[f][0])), []).append(f)
        groups += [(np.array(g), float(area[g].sum())) for g in comp.values()]
    return groups


def planar_seats(V, F, side_lo, side_hi, normal=(0, 0, 1)):
    """Upward planar facets with an about square in-plane box (side_lo..side_hi): the tag seats
    (``analyses.planar_seats``). Returns [(centre, side, area, angle_deg)], highest and largest
    first."""
    out = []
    for g, area in _facets(V, F, normal):
        pts = V[np.unique(F[g])][:, :2]
        best = None
        for ang in np.arange(0.0, 90.0, 0.1):
            r = np.radians(ang)
            rot = pts @ np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])
            ext = np.ptp(rot, 0)
            if best is None or ext.prod() < best[0]:
                c2 = rot.min(0) + ext / 2
                ctr = c2 @ np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]])
                best = (ext.prod(), ext, ctr, ang)
        _, ext, ctr, ang = best
        if side_lo <= ext.min() and ext.max() <= side_hi and ext.max() / ext.min() < 1.06:
            z = float(V[np.unique(F[g])][:, 2].mean())
            out.append((np.array([ctr[0], ctr[1], z]), float(ext.mean()), area, ang))
    out.sort(key=lambda s: (-round(s[0][2], 1), -s[2]))
    return out


def rect_seat(V, F, w, h, tol=0.6):
    """Upward planar facet with an axis-aligned w x h box (the IMU seat): centre, size."""
    for g, _ in _facets(V, F, (0, 0, 1)):
        pts = V[np.unique(F[g])]
        ext = np.ptp(pts[:, :2], 0)
        if np.max(np.abs(np.sort(ext) - np.sort([w, h]))) < tol:
            lo = pts.min(0)
            return np.array([lo[0] + ext[0] / 2, lo[1] + ext[1] / 2, pts[:, 2].mean()]), ext
    return None, None


def body_frame_from_seats(seats, axis_hint=None):
    """``analyses.body_frame``: origin at the midpoint of the two tag seats, x from the seat with
    the smaller CAD x to the other, z up (CAD +z); rows = body axes in CAD coordinates."""
    a, b = seats[0][0], seats[1][0]
    if a[0] > b[0]:
        a, b = b, a
    x = b - a
    x[2] = 0
    x /= np.linalg.norm(x)
    z = np.array([0.0, 0, 1])
    y = np.cross(z, x)
    if axis_hint is not None and y @ axis_hint > 0:
        x, y = -x, -y
    return (a + b) / 2, np.vstack([x, y, z])


def pointer_tip(V, F, mounts: list[np.ndarray], tip_body_mm, seat_side=(36, 44)) -> dict:
    """Body frame and tip of the calibration tool in its CAD frame, as the crosscheck of
    ``analyses.py`` computes them: tag seats, rod axis (the far end), body origin moved off the
    seat midpoint by the configured tag offset, tip = origin + R^T tip_body."""
    seats = planar_seats(V, F, *seat_side)[:2]
    mid = np.mean([s[0] for s in seats], 0)
    far = V[np.argmax(np.linalg.norm(V[:, :2] - mid[:2], axis=1))]
    u = far - mid
    u[2] = 0
    u /= np.linalg.norm(u)
    origin, R = body_frame_from_seats(seats, axis_hint=u)
    off_cfg = np.mean([np.asarray(t, float)[:3, 3] for t in mounts], 0)
    origin = origin - R.T @ off_cfg
    tip = origin + R.T @ np.asarray(tip_body_mm, float)
    return {"seats": [s[0] for s in seats], "origin": origin, "R": R, "tip": tip, "rod_dir": u}
