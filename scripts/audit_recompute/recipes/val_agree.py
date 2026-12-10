# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 recipes: marking and motion agreement numbers of the systems paper (IEEE Sensors).

* ``markPoint{Teeth,Condyle}*`` (VD4): RMS over the tooth / condyle landmarks of |e|, with
  |e| re-derived here from the stored error components in the Qualisys anatomical axes
  (``ref_landmarks:landmark_errors`` ``e_{anterior,left,superior}_mm``), not from ``e_mm``.
* ``markFrame{Max,Mand}*`` (VD4): angle between the Qualisys anatomical frame and the
  JTS-MM frame mapped into the Qualisys body. Rebuilt from lower-level stored values: the
  Qualisys tooth triangle in its own anatomical coordinates from the three stored
  within-body distances (``landmark_distances`` ``dist_qualisys_mm``; incisor at the
  origin, molars in the occlusal plane), the mapped JTS-MM teeth = Qualisys teeth + stored
  error vectors (same axes), the frame of the JTS-MM teeth by the maxillary construction
  written here, and its rotation angle. The JTS-MM tooth distances of the rebuilt triangle
  are checked against ``dist_jtsmm_mm`` (note).
* ``motionFrame{Max,Mand}*`` (VD3): the rotation angles of the leave-one-task-out frame
  offsets A (maxillary) and B (mandibular), median over the five folds. Each fold's A and
  B are re-derived from the per-frame arrays of its held-out task (``ref_kinematics``
  ``arrays.npz``), where the stored aligned JTS-MM pose is ``A M_S B``: A by Kabsch on the
  relative rotations (aligned vs own JTS-MM rotation vectors, both stored relative to a
  fixed rest pose), B after recovering the two rest rotations from the condyle
  trajectories (``tmj_*_{s,q}_mm`` with the condyle points in each system's mandibular
  frame from ``ref_tip:landmarks``). The recipe re-derives the applied transforms; it does
  not re-run the robust LOTO fit (noted).
* ``alignedIncisor{Offset,Scatter}*`` (VD31 d): from the per-frame aligned incisor
  difference (gated, movement tasks): per task the mean vector b_k and the bias-removed
  scatter sqrt(sum of the axis variances, ddof 1), pooled with the frame counts.
* ``margin{Amp,Excursion,Rotation,Condyle}Aligned*`` (VD13/EV6): the cycle features
  (amplitude, incisor excursion, rotation excursion, condyle excursion) re-computed from the aligned per-frame arrays over
  the stored cycle windows (``ref_agreement:cycles_aligned`` start/end/side), the
  JTS-MM - Qualisys differences in time order, the effective-n t interval (lag-1
  autocorrelation clipped to [0, 0.99]), the margin max(|lo|, |hi|), median over the tasks.
* ``margin{Amp,Rotation,Condyle}Fused*``, ``equiv{Aligned,Fused,Pairs}N*``,
  ``protAmpBias{Aligned,Fused}*`` (VD42, J42 fused ranges of motion): the same features with
  the stored F2 trajectories (``ref_fusion`` ``fused_F2__*_s_aligned_*``) in place of the
  aligned optics, over the stored windows of ``cycles_fused_aligned`` (checked equal to
  ``cycles_aligned``); a task-feature pair is equivalent when its own interval lies inside the
  application bound (2.0 mm / 1.2 deg), i.e. margin < bound; the protrusion bias is the
  mean of the own differences.
* ``rangeProt{BiasOpticalLow,Shrink,OpticalShare}*`` (J42 post hoc diagnostic): the protrusion
  cycles of ``cycles_aligned`` on the aligned optics, the F2 trajectories and Qualisys, each
  low-passed here (own zero-phase 2nd-order Butterworth at the declared cut-off, gaps
  bridged linearly for the filter only); the amplitude bias (mean over cycles) and the gains
  of the displacement from the cycle start (least squares through the origin).

None of ``biomech.validation.{landmarks,evaluate,agreement,registration,anatomy}``,
``biomech.frames.maxillary`` or ``vd31_head_cluster`` is imported.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

KEYS = ["markFrameMaxPOne", "markFrameMaxPTwo", "markFrameMandPOne", "markFrameMandPTwo",
        "markPointTeethPOne", "markPointTeethPTwo", "markPointCondylePOne",
        "markPointCondylePTwo", "markToothDistPOne", "markToothDistPTwo",
        "motionFrameMaxPOne", "motionFrameMaxPTwo", "motionFrameMandPOne", "motionFrameMandPTwo",
        "alignedIncisorOffsetPOne", "alignedIncisorOffsetPTwo", "alignedIncisorScatterPOne",
        "alignedIncisorScatterPTwo",
        "marginAmpOwnPOne", "marginAmpOwnPTwo", "marginCondyleOwnPOne", "marginCondyleOwnPTwo",
        "marginAmpAlignedPOne", "marginAmpAlignedPTwo", "marginRotationAlignedPOne",
        "marginRotationAlignedPTwo", "marginCondyleAlignedPOne", "marginCondyleAlignedPTwo",
        "marginExcursionAlignedPOne", "marginExcursionAlignedPTwo",
        *[f"margin{f}Fused{p}" for f in ("Amp", "Rotation", "Condyle") for p in ("POne", "PTwo")],
        *[f"equiv{w}N{p}" for w in ("Aligned", "Fused", "Pairs") for p in ("POne", "PTwo")],
        *[f"protAmpBias{w}{p}" for w in ("Aligned", "Fused") for p in ("POne", "PTwo")],
        "marginRotationAlignedOpenClosePOne", "marginCondyleAlignedOpenClosePTwo",
        "rangeProtBiasOpticalSixPOne", "rangeProtBiasOpticalSixPTwo",
        *[f"rangeProt{w}{p}" for w in ("BiasOpticalLow", "Shrink", "OpticalShare")
          for p in ("POne", "PTwo")]]
BOUND = {"mm": 2.0, "deg": 1.2}     # application bound of the validation plan (VD13)

PARTS = {"POne": "s10", "PTwo": "s14"}
MOVEMENT = ("open_close", "protrusion_retrusion", "left_right", "chewing", "free_motion")
AXES = ("anterior", "left", "superior")
TEETH = {"hp": ("max_point_1", "max_point_2", "max_point_3"),
         "mp": ("mand_point_1", "mand_point_2", "mand_point_3")}
# cycle task/side -> (axis, sign) of the task signal (validation plan §5)
SIGNAL = {("open_close", ""): (2, -1.0), ("chewing", ""): (2, -1.0),
          ("protrusion_retrusion", ""): (0, 1.0), ("left_right", "left"): (1, 1.0),
          ("left_right", "right"): (1, -1.0)}


def _pid(R: Any, key: str, part: str) -> str:
    return ((R.numbers.get(key) or {}).get("filter") or {}).get("pid") or PARTS[part]


def _want(R: Any, prefix: str) -> bool:
    return any(f"{prefix}{p}" in R.numbers for p in PARTS)


def run(ctx: Any, R: Any) -> None:
    if _want(R, "markPointTeeth") or _want(R, "markPointCondyle") or \
            _want(R, "markFrameMax") or _want(R, "markFrameMand") or _want(R, "markToothDist"):
        _marking(ctx, R)
    if _want(R, "motionFrameMax") or _want(R, "motionFrameMand"):
        _motion(ctx, R)
    if _want(R, "alignedIncisorOffset") or _want(R, "alignedIncisorScatter"):
        _offset_scatter(ctx, R)
    if any(_want(R, f"margin{f}Aligned") for f in ("Amp", "Excursion", "Rotation", "Condyle")) \
            or any(_want(R, f"margin{f}Fused") for f in ("Amp", "Rotation", "Condyle")) \
            or any(_want(R, x) for x in ("equivAlignedN", "equivFusedN", "equivPairsN",
                                         "protAmpBiasAligned", "protAmpBiasFused")):
        _margins(ctx, R)
    if any(_want(R, f"rangeProt{w}") for w in ("BiasOpticalLow", "Shrink", "OpticalShare")):
        _range_shortening(ctx, R)


# -- small geometry, written here -------------------------------------------------------------
def _rotvec_to_mat(v: np.ndarray) -> np.ndarray:
    """Rodrigues: rotation matrices of rotation vectors (rad), (N, 3) -> (N, 3, 3)."""
    v = np.atleast_2d(np.asarray(v, float))
    th = np.linalg.norm(v, axis=1)
    k = np.where(th[:, None] > 0, v / np.where(th > 0, th, 1.0)[:, None], 0.0)
    K = np.zeros((len(v), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 2] = -k[:, 2], k[:, 1], -k[:, 0]
    K[:, 1, 0], K[:, 2, 0], K[:, 2, 1] = k[:, 2], -k[:, 1], k[:, 0]
    s, c = np.sin(th)[:, None, None], np.cos(th)[:, None, None]
    return np.eye(3)[None] + s * K + (1 - c) * np.einsum("nij,njk->nik", K, K)


def _mat_to_rotvec(Rm: np.ndarray) -> np.ndarray:
    """Inverse of :func:`_rotvec_to_mat` via the unit quaternion (stable near 0 and 180 deg)."""
    Rm = np.asarray(Rm, float).reshape(-1, 3, 3)
    tr = np.trace(Rm, axis1=1, axis2=2)
    out = np.empty((len(Rm), 3))
    for i, M in enumerate(Rm):
        w = math.sqrt(max(0.0, 1.0 + tr[i])) / 2.0
        if w > 1e-6:
            q = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) / (4 * w)
        else:                                   # near 180 deg: largest diagonal
            j = int(np.argmax(np.diag(M)))
            a, b = (j + 1) % 3, (j + 2) % 3
            s = math.sqrt(max(0.0, 1.0 + M[j, j] - M[a, a] - M[b, b])) * 2.0
            q = np.zeros(3)
            q[j] = s / 4.0
            q[a] = (M[a, j] + M[j, a]) / s
            q[b] = (M[b, j] + M[j, b]) / s
            w = (M[b, a] - M[a, b]) / s
        n = np.linalg.norm(q)
        out[i] = 0.0 if n == 0 else 2.0 * math.atan2(n, w) * q / n
    return out


def _angle_deg(Rm: np.ndarray) -> float:
    """Rotation angle of one rotation matrix (deg)."""
    return float(np.degrees(np.linalg.norm(_mat_to_rotvec(Rm)[0])))


def _kabsch(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """Rotation R minimising sum |dst_i - R src_i|^2 (rows are vectors)."""
    H = src.T @ dst
    U, _, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    return Vt.T @ np.diag([1.0, 1.0, d]) @ U.T


def _proj_so3(M: np.ndarray) -> np.ndarray:
    U, _, Vt = np.linalg.svd(M)
    return U @ np.diag([1.0, 1.0, np.sign(np.linalg.det(U @ Vt))]) @ Vt


def _tooth_frame(incisor: np.ndarray, left: np.ndarray, right: np.ndarray
                 ) -> tuple[np.ndarray, np.ndarray]:
    """(R, origin) of the tooth frame: origin incisor, y = unit(left - right), x = the part of
    (incisor - molar midpoint) orthogonal to y, z = x cross y."""
    y = left - right
    y = y / np.linalg.norm(y)
    x = incisor - 0.5 * (left + right)
    x = x - (x @ y) * y
    x = x / np.linalg.norm(x)
    return np.column_stack([x, y, np.cross(x, y)]), np.asarray(incisor, float)


# -- (I) point marking ------------------------------------------------------------------------
def _marking(ctx: Any, R: Any) -> None:
    err = ctx.table("ref_landmarks", "landmark_errors")
    dist = ctx.table("ref_landmarks", "landmark_distances")
    for part in PARTS:
        pid = _pid(R, f"markPointTeeth{part}", part)
        e = err[err["pid"] == pid]
        comp = e[[f"e_{a}_mm" for a in AXES]].to_numpy(float)
        norm = np.sqrt(np.sum(comp ** 2, axis=1))
        for kind, name in (("tooth", "Teeth"), ("condyle", "Condyle")):
            key = f"markPoint{name}{part}"
            if key in R.numbers:
                m = (e["kind"] == kind).to_numpy()
                R.value(key, float(np.sqrt(np.mean(norm[m] ** 2))),
                        note=f"{pid}: RMS over {int(m.sum())} {kind} landmarks of |e| from "
                             f"the axis components")
        d = dist[dist["pid"] == pid]
        key = f"markToothDist{part}"
        if key in R.numbers:
            # distances between two tooth landmarks of the same body in each system, from the
            # two stored distances (not the stored difference); no registration involved
            diffs = []
            for pts in TEETH.values():
                for i, a in enumerate(pts):
                    for b in pts[i + 1:]:
                        r = d[((d["a"] == a) & (d["b"] == b)) | ((d["a"] == b) & (d["b"] == a))]
                        diffs.append(float(r["dist_jtsmm_mm"].iloc[0])
                                     - float(r["dist_qualisys_mm"].iloc[0]))
            R.value(key, float(np.sqrt(np.mean(np.square(diffs)))),
                    note=f"{pid}: RMS over {len(diffs)} within-body tooth pairs of "
                         f"dist_jtsmm - dist_qualisys")

        def dd(a: str, b: str, col: str) -> float:
            r = d[((d["a"] == a) & (d["b"] == b)) | ((d["a"] == b) & (d["b"] == a))]
            return float(r[col].iloc[0])

        for body, name in (("hp", "Max"), ("mp", "Mand")):
            key = f"markFrame{name}{part}"
            if key not in R.numbers:
                continue
            p1, p2, p3 = TEETH[body]        # incisor, left molar, right molar
            d12, d13, d23 = (dd(p1, p2, "dist_qualisys_mm"), dd(p1, p3, "dist_qualisys_mm"),
                             dd(p2, p3, "dist_qualisys_mm"))
            c = (d13 ** 2 - d12 ** 2) / (2.0 * d23)
            h = math.sqrt(d12 ** 2 - (d23 / 2.0 - c) ** 2)
            q = {p1: np.zeros(3), p2: np.array([-h, d23 / 2.0 - c, 0.0]),
                 p3: np.array([-h, -d23 / 2.0 - c, 0.0])}
            ev = {r.landmark: np.array([getattr(r, f"e_{a}_mm") for a in AXES])
                  for r in e.itertuples()}
            pm = {n: q[n] + ev[n] for n in q}
            Rq, _ = _tooth_frame(q[p1], q[p2], q[p3])         # identity by construction
            Rs, _ = _tooth_frame(pm[p1], pm[p2], pm[p3])
            ang = _angle_deg(Rq.T @ Rs)
            chk = max(abs(np.linalg.norm(pm[a] - pm[b]) - dd(a, b, "dist_jtsmm_mm"))
                      for a, b in ((p1, p2), (p1, p3), (p2, p3)))
            R.value(key, ang, note=f"{pid}: Qualisys tooth triangle from its distances + "
                                   f"stored error vectors; JTS-MM tooth distances reproduced "
                                   f"within {chk:.1e} mm")


# -- (II) frame offsets from the motion --------------------------------------------------------
def _cond_points(lm: Any, system: str, variant: str) -> dict[str, np.ndarray]:
    """Condyle points in the system's mandibular (tooth) frame, from the stored holds."""
    s = lm[(lm["system"] == system) & (lm["variant"] == variant)]
    P = {r.landmark: np.array([r.x_mm, r.y_mm, r.z_mm], float) for r in s.itertuples()}
    Rf, o = _tooth_frame(P["mand_point_1"], P["mand_point_2"], P["mand_point_3"])
    return {n: Rf.T @ (P[n] - o) for n in ("tmj_left", "tmj_right") if n in P}


def _rest_rotation(rv_deg: np.ndarray, inc: np.ndarray, tmj: dict[str, np.ndarray],
                   pts: dict[str, np.ndarray]) -> tuple[np.ndarray, float]:
    """Rest rotation R0 of a system whose rotations are stored as exp(r_i) R0: per condyle
    the body-fixed vector R0 p from tmj_i - inc_i = exp(r_i) R0 p (mean over the valid
    frames), then R0 by Kabsch of p onto R0 p (both condyles and their cross product).
    Returns (R0, largest per-frame scatter of R0 p in mm)."""
    src, dst, spread = [], [], 0.0
    E = _rotvec_to_mat(np.radians(rv_deg))
    for n, p in pts.items():
        v = tmj[n] - inc
        ok = np.isfinite(v).all(axis=1) & np.isfinite(rv_deg).all(axis=1)
        w = np.einsum("nji,nj->ni", E[ok], v[ok])       # exp(r_i)^T (tmj_i - inc_i)
        wm = w.mean(axis=0)
        spread = max(spread, float(np.abs(w - wm).max()))
        src.append(p)
        dst.append(wm)
    src.append(np.cross(src[0], src[1]))
    dst.append(np.cross(dst[0], dst[1]))
    return _kabsch(np.array(src), np.array(dst)), spread


def _motion(ctx: Any, R: Any) -> None:
    lm = ctx.table("ref_tip", "landmarks")
    for part in PARTS:
        pid = _pid(R, f"motionFrameMax{part}", part)
        a = ctx.arrays("ref_kinematics", pid)
        ph = np.asarray(a["phase"]).astype(str)
        rs, rq = np.asarray(a["rot_s_deg"], float), np.asarray(a["rot_q_deg"], float)
        ral = np.asarray(a["rot_s_aligned_deg"], float)
        inc_al = np.asarray(a["incisor_s_aligned_mm"], float)
        l_ = lm[lm["pid"] == pid]
        S0, sp_s = _rest_rotation(rs, np.asarray(a["incisor_s_mm"], float),
                                  {n: np.asarray(a[f"{n}_s_mm"], float)
                                   for n in ("tmj_left", "tmj_right")},
                                  _cond_points(l_, "jtsmm", "-"))
        Q0, sp_q = _rest_rotation(rq, np.asarray(a["incisor_q_mm"], float),
                                  {n: np.asarray(a[f"{n}_q_mm"], float)
                                   for n in ("tmj_left", "tmj_right")},
                                  _cond_points(l_, "qualisys", "primary"))
        angA, angB, worst = [], [], 0.0
        for task in MOVEMENT:
            k = (ph == task) & np.isfinite(inc_al).all(axis=1) & np.isfinite(ral).all(axis=1) \
                & np.isfinite(rs).all(axis=1)
            if k.sum() < 10:
                continue
            Es = _rotvec_to_mat(np.radians(rs[k]))       # R_S,i S0^T
            Ea = _rotvec_to_mat(np.radians(ral[k]))      # (A R_S,i B) Q0^T
            # A: Ea_i Ea_0^T = A (Es_i Es_0^T) A^T -> rotation vectors a_i = A b_i
            av = _mat_to_rotvec(np.einsum("nij,kj->nik", Ea, Ea[0]))
            bv = _mat_to_rotvec(np.einsum("nij,kj->nik", Es, Es[0]))
            A = _kabsch(bv, av)
            # B = (A R_S,i)^T R_al,i = S0^T Es_i^T A^T Ea_i Q0 (constant over the frames)
            Bi = np.einsum("ji,nkj,lk,nlm,mp->nip", S0, Es, A, Ea, Q0)
            B = _proj_so3(Bi.mean(axis=0))
            worst = max(worst, float(np.max([_angle_deg(B.T @ x) for x in Bi[:: 25]])),
                        float(np.max(np.linalg.norm(av - bv @ A.T, axis=1))))
            angA.append(_angle_deg(A))
            angB.append(_angle_deg(B))
        note = (f"{pid}: angles of the applied LOTO transforms re-derived from the held-out "
                f"frames of {len(angA)} folds, median; consistency <= {worst:.1e}; rest "
                f"rotations from the condyles (scatter {max(sp_s, sp_q):.1e} mm); the robust "
                f"LOTO fit itself is not re-run")
        for name, vals in (("Max", angA), ("Mand", angB)):
            key = f"motionFrame{name}{part}"
            if key in R.numbers:
                R.value(key, float(np.median(vals)), note=note)
                R.n(key, 1, note="one participant")


# -- offset / scatter of the pooled aligned incisor difference ---------------------------------
def _offset_scatter(ctx: Any, R: Any) -> None:
    for part in PARTS:
        pid = _pid(R, f"alignedIncisorOffset{part}", part)
        a = ctx.arrays("ref_kinematics", pid)
        ph = np.asarray(a["phase"]).astype(str)
        e = np.asarray(a["incisor_s_aligned_mm"], float) - np.asarray(a["incisor_q_mm"], float)
        ok = np.isfinite(e).all(axis=1) & np.isfinite(np.asarray(a["err_rot_aligned_deg"],
                                                                 float)) \
            & ~np.asarray(a["gate"], bool)
        n_k, b2, s2, counts = [], [], [], []
        for task in MOVEMENT:
            x = e[(ph == task) & ok]
            if len(x) < 3:
                continue
            n_k.append(len(x))
            b2.append(float(np.sum(x.mean(axis=0) ** 2)))
            s2.append(float(np.sum(x.var(axis=0, ddof=1))))
            counts.append(f"{task} {len(x)}")
        n = np.array(n_k, float)
        off = math.sqrt(float(np.sum(n * np.array(b2)) / n.sum()))
        sca = math.sqrt(float(np.sum(n * np.array(s2)) / n.sum()))
        note = f"{pid}: per-frame gated aligned incisor difference; frames " + ", ".join(counts)
        if f"alignedIncisorOffset{part}" in R.numbers:
            R.value(f"alignedIncisorOffset{part}", off, note=note)
        if f"alignedIncisorScatter{part}" in R.numbers:
            R.value(f"alignedIncisorScatter{part}", sca, note=note)


# -- equivalence margins of the cycle features -------------------------------------------------
def _features(a: dict[str, np.ndarray], i0: int, i1: int, ax: int, sign: float, s: str
              ) -> dict[str, float]:
    """Amplitude, incisor excursion, rotation excursion and condyle excursion of one cycle window, system ``s``
    ('s' aligned JTS-MM, 'q' Qualisys)."""
    sl = slice(i0, i1 + 1)
    inc = a["inc_" + s][sl]
    rot = a["rot_" + s][sl]
    sig = sign * inc[:, ax]
    tm = [np.linalg.norm(a[f"{n}_{s}"][sl] - a[f"{n}_{s}"][i0], axis=1).max()
          for n in ("tmj_left", "tmj_right") if f"{n}_{s}" in a]
    return {"amp_mm": float(sig.max() - sig[0]),
            "excursion_mm": float(np.linalg.norm(inc - inc[0], axis=1).max()),
            "rot_excursion_deg": float(np.linalg.norm(rot - rot[0], axis=1).max()),
            "tmj_excursion_mm": float(max(tm)) if tm else math.nan}


def _margin(d: np.ndarray) -> float:
    """max(|lo|, |hi|) of mean(d) +- t_{0.975, max(n_eff - 1, 1)} sd / sqrt(n_eff), n_eff from
    the lag-1 autocorrelation (time order) clipped to [0, 0.99]."""
    from scipy.stats import t as tdist

    n = d.size
    x = d - d.mean()
    den = float(np.sum(x * x))
    r = float(np.sum(x[1:] * x[:-1]) / den) if den > 0 else 0.0
    r = min(max(r, 0.0), 0.99)
    ne = n * (1 - r) / (1 + r)
    half = float(tdist.ppf(0.975, max(ne - 1.0, 1.0)) * d.std(ddof=1) / math.sqrt(ne))
    return max(abs(d.mean() - half), abs(d.mean() + half))


def _task_diffs(a: dict[str, np.ndarray], cyc: Any, feat: dict[str, str]
                ) -> tuple[dict[tuple[str, str], np.ndarray], float]:
    """Per (task, feature) the JTS-MM - Qualisys differences of the cycle features in time
    order, over the stored windows; and the largest deviation from the stored features."""
    rows, dev = [], 0.0
    for r in cyc.itertuples():
        ax, sign = SIGNAL[(r.task, r.side or "")]
        fs = _features(a, int(r.start), int(r.end), ax, sign, "s")
        fq = _features(a, int(r.start), int(r.end), ax, sign, "q")
        for f in feat.values():
            for sfx, v in (("s", fs[f]), ("q", fq[f])):
                st = float(getattr(r, f"{f}_{sfx}"))
                if np.isfinite(st) and np.isfinite(v):
                    dev = max(dev, abs(v - st))
        rows.append((r.task, int(r.start), fs, fq))
    out = {}
    for task in MOVEMENT:
        rr = sorted([x for x in rows if x[0] == task], key=lambda x: x[1])
        for f in feat.values():
            sv = np.array([x[2][f] for x in rr])
            qv = np.array([x[3][f] for x in rr])
            if np.isfinite(sv).sum() < 3 or np.isfinite(qv).sum() < 3:
                continue
            d = sv - qv
            d = d[np.isfinite(d)]
            if d.size >= 3:
                out[(task, f)] = d
    return out, dev


def _margins(ctx: Any, R: Any) -> None:
    cyc_all = ctx.table("ref_agreement", "cycles_aligned")
    cyc_fus = ctx.table("ref_agreement", "cycles_fused_aligned")
    feat = {"Amp": "amp_mm", "Excursion": "excursion_mm", "Rotation": "rot_excursion_deg", "Condyle": "tmj_excursion_mm"}
    for part in PARTS:
        pid = _pid(R, f"marginAmpAligned{part}", part)
        raw = ctx.arrays("ref_kinematics", pid)
        a = {"inc_s": np.asarray(raw["incisor_s_aligned_mm"], float),
             "inc_q": np.asarray(raw["incisor_q_mm"], float),
             "rot_s": np.asarray(raw["rot_s_aligned_deg"], float),
             "rot_q": np.asarray(raw["rot_q_aligned_deg"], float)}
        for n in ("tmj_left", "tmj_right"):
            if f"{n}_s_aligned_mm" in raw:
                a[f"{n}_s"] = np.asarray(raw[f"{n}_s_aligned_mm"], float)
                a[f"{n}_q"] = np.asarray(raw[f"{n}_q_mm"], float)
        cyc = cyc_all[cyc_all["pid"] == pid]
        diffs = {"Aligned": _task_diffs(a, cyc, feat)}
        # VD42: the stored F2 trajectories (aligned) in place of the optics, same windows
        fu = ctx.arrays("ref_fusion", pid)
        assert np.array_equal(np.asarray(fu["t_master_s"]), np.asarray(raw["t_master_s"])), \
            f"{pid}: ref_fusion and ref_kinematics frames differ"
        b = dict(a)
        b["inc_s"] = np.asarray(fu["fused_F2__incisor_s_aligned_mm"], float)
        b["rot_s"] = np.asarray(fu["fused_F2__rot_s_aligned_deg"], float)
        for n in ("tmj_left", "tmj_right"):
            if f"fused_F2__{n}_s_aligned_mm" in fu:
                b[f"{n}_s"] = np.asarray(fu[f"fused_F2__{n}_s_aligned_mm"], float)
        cf = cyc_fus[cyc_fus["pid"] == pid]
        same = (cyc[["task", "start", "end"]].reset_index(drop=True)
                .equals(cf[["task", "start", "end"]].reset_index(drop=True)))
        diffs["Fused"] = _task_diffs(b, cf, feat)
        # review round 4: the margins in each system's own frames (stored cycles of
        # ref_agreement:cycles on the own-frame arrays of ref_kinematics)
        if any(f"margin{name}Own{part}" in R.numbers for name in feat):
            o = {"inc_s": np.asarray(raw["incisor_s_mm"], float),
                 "inc_q": np.asarray(raw["incisor_q_mm"], float),
                 "rot_s": np.asarray(raw["rot_s_deg"], float),
                 "rot_q": np.asarray(raw["rot_q_deg"], float)}
            for n in ("tmj_left", "tmj_right"):
                if f"{n}_s_mm" in raw:
                    o[f"{n}_s"] = np.asarray(raw[f"{n}_s_mm"], float)
                    o[f"{n}_q"] = np.asarray(raw[f"{n}_q_mm"], float)
            co = ctx.table("ref_agreement", "cycles")
            diffs["Own"] = _task_diffs(o, co[co["pid"] == pid], feat)
        for w, (dd, dev) in diffs.items():
            src = {"Aligned": "aligned optics", "Own": "own-frame optics"}.get(
                w, "F2 trajectories (aligned)")
            for name, f in feat.items():
                key = f"margin{name}{w}{part}"
                if key not in R.numbers:
                    continue
                m_task = [_margin(d) for (task, ff), d in dd.items() if ff == f]
                R.value(key, float(np.median(m_task)),
                        note=f"{pid}: {len(m_task)} tasks; cycle features re-computed from the "
                             f"{src} (max |diff| to the stored features {dev:.1e}); "
                             f"windows equal to cycles_aligned: {same}")
                R.n(key, 1, note="one participant")
            if w == "Aligned":       # J44: the margin of one task (open-close)
                for name, f in feat.items():
                    key = f"margin{name}AlignedOpenClose{part}"
                    if key in R.numbers and ("open_close", f) in dd:
                        d1 = dd[("open_close", f)]
                        R.value(key, _margin(d1),
                                note=f"{pid}: open-close, {d1.size} cycles, features "
                                     f"re-computed from the {src}")
            eq = [_margin(d) < BOUND["deg" if f.endswith("_deg") else "mm"]
                  for (task, f), d in dd.items()]
            if f"equiv{w}N{part}" in R.numbers:
                R.value(f"equiv{w}N{part}", float(sum(eq)),
                        note=f"{pid}: own intervals inside the application bound, {len(eq)} pairs")
                R.n(f"equiv{w}N{part}", 1, note="one participant")
            if w == "Fused" and f"equivPairsN{part}" in R.numbers:
                n_opt = len(diffs["Aligned"][0])
                R.value(f"equivPairsN{part}", float(len(eq)) if len(eq) == n_opt else math.nan,
                        note=f"{pid}: pairs with a verdict, fused {len(eq)}, optics {n_opt}")
                R.n(f"equivPairsN{part}", 1, note="one participant")
            if f"protAmpBias{w}{part}" in R.numbers:
                d = dd[("protrusion_retrusion", "amp_mm")]
                R.value(f"protAmpBias{w}{part}", float(d.mean()),
                        note=f"{pid}: mean of {d.size} own protrusion-amplitude differences")


def _range_shortening(ctx: Any, R: Any) -> None:
    from scipy.signal import butter, filtfilt

    cyc_all = ctx.table("ref_agreement", "cycles_aligned")
    for part in PARTS:
        key0 = f"rangeProtShrink{part}"
        decl = R.numbers.get(key0) or R.numbers.get(f"rangeProtOpticalShare{part}") or {}
        flt = decl.get("filter") or {}
        pid = flt.get("pid") or PARTS[part]
        fc = 3.0 if flt.get("version", "lp3") == "lp3" else float(str(flt["version"])[2:])
        raw = ctx.arrays("ref_kinematics", pid)
        fu = ctx.arrays("ref_fusion", pid)
        t = np.asarray(raw["t_master_s"], float)
        fs = 1.0 / float(np.median(np.diff(t)))
        b, a = butter(2, fc / (fs / 2.0))

        def filt(x: np.ndarray) -> np.ndarray:
            x = np.asarray(x, float)
            y = np.full_like(x, np.nan)
            idx = np.arange(len(x))
            for j in range(3):
                ok = np.isfinite(x[:, j])
                y[:, j] = np.where(ok, filtfilt(b, a, np.interp(idx, idx[ok], x[ok, j])), np.nan)
            return y
        o = filt(raw["incisor_s_aligned_mm"])[:, 0]
        q = filt(raw["incisor_q_mm"])[:, 0]
        f = filt(fu["fused_F2__incisor_s_aligned_mm"])[:, 0]
        cyc = cyc_all[(cyc_all["pid"] == pid) & (cyc_all["task"] == "protrusion_retrusion")]
        amp_o, amp_q, do, dq, df = [], [], [], [], []
        for r in cyc.itertuples():
            i0, i1 = int(r.start), int(r.end)
            so, sq, sf = o[i0:i1 + 1] - o[i0], q[i0:i1 + 1] - q[i0], f[i0:i1 + 1] - f[i0]
            amp_o.append(np.nanmax(so))
            amp_q.append(np.nanmax(sq))
            do.append(so)
            dq.append(sq)
            df.append(sf)
        do, dq, df = np.concatenate(do), np.concatenate(dq), np.concatenate(df)
        m = np.isfinite(do) & np.isfinite(dq) & np.isfinite(df)
        g_fo = float(np.dot(df[m], do[m]) / np.dot(do[m], do[m]))
        g_oq = float(np.dot(do[m], dq[m]) / np.dot(dq[m], dq[m]))
        note = f"{pid}: {len(cyc)} protrusion cycles, {int(m.sum())} frames, own {fc:g}-Hz filter"
        if f"rangeProtBiasOpticalLow{part}" in R.numbers:
            R.value(f"rangeProtBiasOpticalLow{part}",
                    float(np.nanmean(np.asarray(amp_o) - np.asarray(amp_q))), note=note)
        if f"rangeProtBiasOpticalSix{part}" in R.numbers:   # J44: the dataset cut-off
            b, a = butter(2, 6.0 / (fs / 2.0))
            o6, q6 = filt(raw["incisor_s_aligned_mm"])[:, 0], filt(raw["incisor_q_mm"])[:, 0]
            d6 = [np.nanmax(o6[int(r.start):int(r.end) + 1] - o6[int(r.start)])
                  - np.nanmax(q6[int(r.start):int(r.end) + 1] - q6[int(r.start)])
                  for r in cyc.itertuples()]
            R.value(f"rangeProtBiasOpticalSix{part}", float(np.nanmean(d6)),
                    note=f"{pid}: {len(cyc)} protrusion cycles, own 6-Hz filter")
        if f"rangeProtShrink{part}" in R.numbers:
            R.value(f"rangeProtShrink{part}", 100.0 * (1.0 - g_fo), note=note)
        if f"rangeProtOpticalShare{part}" in R.numbers:
            R.value(f"rangeProtOpticalShare{part}", 100.0 * g_oq, note=note)

