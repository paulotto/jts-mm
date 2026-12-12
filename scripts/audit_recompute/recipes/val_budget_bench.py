# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J33 Phase B recipes: error budget, array lever arms and noise shares, bench values of the
systems paper (IEEE Sensors), from the frozen validation store.

* ``budget*IncisorTasks*`` (VD22, V9): per movement task the observed JTS-MM vs Qualisys
  incisor error sigma_obs is re-derived from the per-frame ``ref_kinematics`` arrays
  (``incisor_s_mm - incisor_q_mm`` over the frames of the task's phase that are evaluated
  and not gated, finite incisor and rotation error; sqrt of the summed per-axis variances,
  ddof 1, i.e. the bias-removed RMS); sigma_ref is the stored per-segment row of
  ``ref_quality:sigma_ref`` (Monte Carlo of the Qualisys marker noise, not re-run). Then
  sigma_JTS = sqrt(sigma_obs^2 - sigma_ref^2) where sigma_ref < sigma_obs (else not
  resolvable), the reference share sigma_ref^2 / sigma_obs^2 capped at 1, medians over the
  five movement tasks (the JTS-MM part over the resolvable ones); ``budgetObs*`` /
  ``budgetRef*IncisorTasks*`` the medians of sigma_obs / sigma_ref over the same tasks,
  ``budget*IncisorRest*`` the same quantities of the rest segment.
* ``lever*`` (VD29): the vector from each array's tag-corner centroid (tag model read here
  from ``software/optical/etc/optical.yaml``) to the lower incisor (``mand_point_1``, the
  origin of F_mand) and to the mean of the two condyle points (``ref_tip:landmarks``, JTS-MM,
  MP body frame), in the array's body axes, per frame of the rest segment (stored poses
  ``optical/pose_cra`` / ``pose_mta`` of the take's ``session.h5``, rest frames = phase
  ``rest`` & evaluated & both poses valid from the ``ref_kinematics`` arrays), the
  component-wise median over the frames and its norm.
* ``craShare*Rest*`` (VD29 addendum 2): first-order variance of
  delta_p = dtheta_j x (p - o_j) + eps_j - dtheta_h x (p - o_h) - eps_h with independent
  per-body-axis rotation noise and 3-D centroid noise per array: Var_b = sigma_eps_b^2 +
  trace([r_b]x^T diag(sigma_theta_b^2) [r_b]x); CRA share = Var_CRA / (Var_CRA + Var_MTA).
  The rest-jitter noise per array is re-derived here from the stored poses (second difference
  of three consecutive valid rest frames with both gaps < 1.5 x the median frame period:
  rotation vector of the geodesic midpoint of the neighbours to the middle frame, centroid
  minus the neighbours' mean, RMS x sqrt(2/3)) and compared with the stored rows; the share
  uses the recomputed lever vectors and the recomputed noise; ``sigmaP*Rest*`` =
  sqrt(Var_CRA + Var_MTA) from the same terms.
* ``benchImpK*`` (B1): the channel scale k = sum(|Z| R) / sum(R^2) per channel from the
  captures table (repetitions a / b, 6 nA), smallest and largest over the six channels.
* ``benchPrecTriFarZ`` (VD28): the eval array's centroid per frame from the far 30-s take's
  triangulated tag corners (``markers_3d``, tags 35/41, only frames with all eight corners),
  linear trend per axis removed, SD (ddof 2) along z (camera axis).
* ``benchPrecPnpFarZ``: NO-RECOMPUTE (the single-camera PnP positions are not stored: they
  come from re-running the tracker on the images; the per-condition row is read only).
* ``benchScaleShare*``: per JTS-MM ladder condition from the stored per-slot static means
  (``ref_trueness:slots``): metric line p = c + s u (u from sum (s - mean s) p), residuals
  to it, slope of the projection on u against the nominal, scale residual
  (slope - 1)(s - mean s), share = 100 mean(scale resid^2) / mean(|resid|^2); min / max over
  the four conditions.
* ``ladderQualisys*Far``: as ``ladderJtsmm*`` in ``val.py`` for the Qualisys slots.

None of ``biomech.validation.budget``, ``.quality``, ``.evaluate``, ``.trueness``,
``scripts/audit_recompute/vd29_array_noise.py`` or ``scripts/bench/emg_impedance_bench.py``
is imported.
"""

from __future__ import annotations

import hashlib
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

KEYS = ["budgetJtsIncisorTasksPOne", "budgetJtsIncisorTasksPTwo",
        "budgetShareIncisorTasksPOne", "budgetShareIncisorTasksPTwo",
        "budgetObsIncisorTasksPOne", "budgetObsIncisorTasksPTwo",
        "budgetRefIncisorTasksPOne", "budgetRefIncisorTasksPTwo",
        "budgetRefIncisorRestPOne", "budgetJtsIncisorRestPOne",
        "budgetRefIncisorRestPTwo", "budgetJtsIncisorRestPTwo",
        "budgetObsIncisorRestPOne", "budgetObsIncisorRestPTwo",
        "sigmaPIncisorRestPOne", "sigmaPIncisorRestPTwo",
        "craShareIncisorRestPOne", "craShareIncisorRestPTwo",
        "craShareCondyleRestPOne", "craShareCondyleRestPTwo",
        "leverCraIncisorPOne", "leverCraCondylePOne", "leverMtaIncisorPOne",
        "leverMtaCondylePOne", "leverCraIncisorPTwo", "leverCraCondylePTwo",
        "leverMtaIncisorPTwo", "leverMtaCondylePTwo",
        "benchImpKMin", "benchImpKMax",
        "benchPrecPnpFarZ", "benchPrecTriFarZ", "benchScaleShareMin", "benchScaleShareMax",
        "ladderQualisysFrontalFar", "ladderQualisysLateralFar"]

REPO = Path(__file__).resolve().parents[3]
PART = {"s10": "POne", "s14": "PTwo"}
MOVEMENT_TASKS = ("open_close", "protrusion_retrusion", "left_right", "chewing", "free_motion")
OPTICAL_YAML = REPO / "software" / "optical" / "etc" / "optical.yaml"
ARRAYS = {"Cra": ("HP", "pose_cra"), "Mta": ("MP", "pose_mta")}   # macro name -> (body, h5)
GAP_TOL = 1.5
BENCH = REPO / "hardware" / "bench" / "tables"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def run(ctx: Any, R: Any) -> None:
    _budget(ctx, R)
    _arrays(ctx, R)
    _bench_k(R)
    _precision(ctx, R)
    _scale_share(ctx, R)
    _ladder_qualisys(ctx, R)


# -- error budget ---------------------------------------------------------------------------
def _budget(ctx: Any, R: Any) -> None:
    sref = ctx.table("ref_quality", "sigma_ref")
    for pid, part in PART.items():
        kj, ks = f"budgetJtsIncisorTasks{part}", f"budgetShareIncisorTasks{part}"
        ko, kr = f"budgetObsIncisorTasks{part}", f"budgetRefIncisorTasks{part}"
        krr, kjr = f"budgetRefIncisorRest{part}", f"budgetJtsIncisorRest{part}"
        kor = f"budgetObsIncisorRest{part}"
        if not any(k in R.numbers for k in (kj, ks, ko, kr, krr, kjr, kor)):
            continue
        a = ctx.arrays("ref_kinematics", pid)
        phase = np.asarray(a["phase"]).astype(str)
        keep = np.asarray(a["evaluated"], bool) & ~np.asarray(a["gate"], bool)
        e = np.asarray(a["incisor_s_mm"], float) - np.asarray(a["incisor_q_mm"], float)
        ok = np.isfinite(e).all(axis=1) & np.isfinite(np.asarray(a["err_rot_deg"], float))
        def seg(task: str) -> tuple[float, float, int]:
            m = (phase == task) & keep & ok
            obs = float(np.sqrt(np.sum(np.var(e[m], axis=0, ddof=1))))
            row = sref[(sref["pid"] == pid) & (sref["segment"] == task)]
            return obs, float(row["sigma_ref_incisor_mm"].iloc[0]), int(m.sum())

        jts, share, obs_l, ref_l, notes = [], [], [], [], []
        for task in MOVEMENT_TASKS:
            obs, ref, n = seg(task)
            obs_l.append(obs)
            ref_l.append(ref)
            jts.append(math.sqrt(obs ** 2 - ref ** 2) if ref < obs else math.nan)
            share.append(min(ref ** 2 / obs ** 2, 1.0))
            notes.append(f"{task} n={n} obs={obs:.4f} ref={ref:.4f}")
        note = f"{pid}: sigma_obs from ref_kinematics arrays, sigma_ref stored; " + "; ".join(notes)
        if kj in R.numbers:
            x = np.array(jts)
            x = x[np.isfinite(x)]
            R.value(kj, float(np.median(x)), note=f"{x.size} of 5 tasks resolvable; {note}")
            R.n(kj, 1, note="one participant (take)")
        if ks in R.numbers:
            R.value(ks, 100.0 * float(np.median(share)), note=note)  # percent (macro scale 100)
            R.n(ks, 1, note="one participant (take)")
        for k, vals in ((ko, obs_l), (kr, ref_l)):
            if k in R.numbers:
                R.value(k, float(np.median(vals)), note=note)
                R.n(k, 1, note="one participant (take)")
        if krr in R.numbers or kjr in R.numbers or kor in R.numbers:
            obs, ref, n = seg("rest")
            if kor in R.numbers:
                R.value(kor, obs, note=f"{pid} rest: n={n}, from the arrays")
            rnote = (f"{pid} rest: n={n} sigma_obs={obs:.4f} from the arrays, "
                     f"sigma_ref={ref:.4f} stored")
            if krr in R.numbers:
                R.value(krr, ref, note=rnote)
            if kjr in R.numbers:
                R.value(kjr, math.sqrt(obs ** 2 - ref ** 2) if ref < obs else math.nan,
                        note=rnote)


# -- lever arms and CRA share -------------------------------------------------------------------
def _tag_centroids() -> dict[str, np.ndarray]:
    """Centroid of all tag corners per rigid body (body frame, mm) from optical.yaml."""
    import yaml

    m = yaml.safe_load(OPTICAL_YAML.read_text())["markers"]
    half = 0.5 * float(m["detector"]["tag_size_mm"])
    sq = np.array([[-half, half, 0.0], [half, half, 0.0], [half, -half, 0.0],
                   [-half, -half, 0.0]])
    out = {}
    for body, (lo, hi) in m["id_ranges"].items():
        corners = []
        for tid, T in m["mounts_T_body_tag"].items():
            if lo <= int(tid) <= hi:
                T = np.asarray(T, float)
                corners.append(sq @ T[:3, :3].T + T[:3, 3])
        if corners:
            out[body] = np.concatenate(corners).mean(axis=0)
    return out


def _valid(T: np.ndarray) -> np.ndarray:
    return np.isfinite(T.reshape(len(T), -1)).all(axis=1)


def _rotvec(Rm: np.ndarray) -> np.ndarray:
    from scipy.spatial.transform import Rotation

    return Rotation.from_matrix(Rm).as_rotvec()


def _jitter(S: np.ndarray, c: np.ndarray, mask: np.ndarray, t_us: np.ndarray
            ) -> tuple[np.ndarray, float, int]:
    """Per-body-axis rotation jitter (deg) and 3-D centroid jitter (mm) of a stored pose
    series over ``mask`` from the second difference of three consecutive valid frames."""
    from scipy.spatial.transform import Rotation

    ok = _valid(S)
    dt = np.diff(t_us.astype(float))
    med = float(np.median(dt))
    i = np.arange(1, len(S) - 1)
    g = mask[i] & ok[i] & ok[i - 1] & ok[i + 1] & (dt[i - 1] < GAP_TOL * med) \
        & (dt[i] < GAP_TOL * med)
    i = i[g]
    Ra, Rb, Rt = S[i - 1, :3, :3], S[i + 1, :3, :3], S[i, :3, :3]
    # geodesic midpoint of the neighbours: Ra * exp(0.5 log(Ra^T Rb))
    rel = _rotvec(np.transpose(Ra, (0, 2, 1)) @ Rb)
    mid = Ra @ Rotation.from_rotvec(0.5 * rel).as_matrix()
    rv = _rotvec(np.transpose(mid, (0, 2, 1)) @ Rt)
    o = S[:, :3, :3] @ c + S[:, :3, 3]
    d = o[i] - 0.5 * (o[i - 1] + o[i + 1])
    f = math.sqrt(2.0 / 3.0)
    th = np.degrees(np.sqrt(np.mean(rv ** 2, axis=0))) * f
    eps = float(np.sqrt(np.mean(np.sum(d ** 2, axis=1)))) * f
    return th, eps, int(i.size)


def _skew(r: np.ndarray) -> np.ndarray:
    return np.array([[0.0, -r[2], r[1]], [r[2], 0.0, -r[0]], [-r[1], r[0], 0.0]])


def _var_point(theta_deg: np.ndarray, eps_mm: float, r: np.ndarray) -> float:
    """Var of dtheta x r + eps: dtheta x r = -[r]x dtheta, Cov = [r]x Sigma [r]x^T."""
    Sig = np.diag(np.radians(np.asarray(theta_deg, float)) ** 2)
    S = _skew(np.asarray(r, float))
    return float(eps_mm ** 2 + np.trace(S @ Sig @ S.T))


def _arrays(ctx: Any, R: Any) -> None:
    import h5py

    if not any(k.startswith(("lever", "craShare", "sigmaP")) for k in R.numbers):
        return
    cent = _tag_centroids()
    lm = ctx.table("ref_tip", "landmarks")
    from biomech.results import audit as AU   # the verified audit-file reader (J33 B3)

    store = AU.read_parquet(ctx.config, f"vd29_array_noise_{ctx.config.snapshot}.parquet")
    for pid, part in PART.items():
        a = ctx.arrays("ref_kinematics", pid)
        with h5py.File(ctx.session_path(pid) / "session.h5", "r") as h:
            poses = {b: np.asarray(h["optical"][ds][:], float) for b, ds in ARRAYS.values()}
            t_us = np.asarray(h["optical/t_master_us"][:], float)
        if len(t_us) != len(a["t_master_s"]):
            raise ValueError(f"{pid}: {len(t_us)} optical rows vs {len(a['t_master_s'])} arrays")
        rest = (np.asarray(a["phase"]).astype(str) == "rest") & np.asarray(a["evaluated"], bool)
        k = rest & _valid(poses["HP"]) & _valid(poses["MP"])
        L = lm[(lm["pid"] == pid) & (lm["system"] == "jtsmm") & (lm["variant"] == "-")] \
            .set_index("landmark")

        def pt(name: str) -> np.ndarray:
            r = L.loc[name]
            if str(r["body"]).lower() != "mp":
                raise ValueError(f"{pid}: {name} not in the MP body frame")
            return r[["x_mm", "y_mm", "z_mm"]].to_numpy(float)

        points = {"Incisor": pt("mand_point_1"),
                  "Condyle": 0.5 * (pt("tmj_left") + pt("tmj_right"))}
        Smp = poses["MP"][k]
        lever: dict[tuple[str, str], np.ndarray] = {}
        for name, (body, _) in ARRAYS.items():
            Sb = poses[body][k]
            o = Sb[:, :3, :3] @ cent[body] + Sb[:, :3, 3]
            for pname, p in points.items():
                pw = Smp[:, :3, :3] @ p + Smp[:, :3, 3]
                rb = np.einsum("fji,fj->fi", Sb[:, :3, :3], pw - o)   # R_b^T (p_w - o_b)
                lever[(name, pname)] = np.median(rb, axis=0)
                key = f"lever{name}{pname}{part}"
                if key in R.numbers:
                    R.value(key, float(np.linalg.norm(lever[(name, pname)])),
                            note=f"{pid}: {int(k.sum())} rest frames, centroid "
                                 f"{np.round(cent[body], 6).tolist()} (optical.yaml sha256 "
                                 f"{_sha(OPTICAL_YAML)})")
        # rest-jitter noise per array, recomputed and compared with the stored rows
        noise, cmp = {}, []
        for name, (body, _) in ARRAYS.items():
            th, eps, n = _jitter(poses[body], cent[body], rest, t_us)
            noise[name] = (th, eps)
            s = store[(store["pid"] == pid) & (store["array"] == name.upper())
                      & (store["variant"] == "rest_jitter")]
            st = np.array([float(s[(s.quantity == "sigma_theta") & (s.axis == ax)].value.iloc[0])
                           for ax in "xyz"])
            se = float(s[s.quantity == "sigma_eps"].value.iloc[0])
            dev = max(float(np.max(np.abs(th / st - 1))), abs(eps / se - 1))
            cmp.append(f"{name.upper()} n={n} max rel dev vs stored noise {dev:.1e}")
        for pname in ("Incisor", "Condyle"):
            v = {name: _var_point(noise[name][0], noise[name][1], lever[(name, pname)])
                 for name in ARRAYS}
            note = f"{pid}: noise and levers recomputed from the stored poses; " + "; ".join(cmp)
            key = f"craShare{pname}Rest{part}"
            if key in R.numbers:
                R.value(key, 100.0 * v["Cra"] / (v["Cra"] + v["Mta"]), note=note)  # percent (macro scale 100)
            key = f"sigmaP{pname}Rest{part}"
            if key in R.numbers:
                R.value(key, math.sqrt(v["Cra"] + v["Mta"]), note=note)


# -- bench ------------------------------------------------------------------------------------
def _bench_k(R: Any) -> None:
    if "benchImpKMin" not in R.numbers and "benchImpKMax" not in R.numbers:
        return
    p = BENCH / "emg_impedance_captures.csv"
    cap = pd.read_csv(p)
    cap = cap[(cap["current_na"] == 6) & cap["rep"].astype(str).isin(["a", "b"])]
    ks = []
    for _, g in cap.groupby("channel"):
        z, r = g["z_kohm"].to_numpy(float), g["r_true_kohm"].to_numpy(float)
        ok = np.isfinite(z) & np.isfinite(r)
        ks.append(float(np.sum(z[ok] * r[ok]) / np.sum(r[ok] ** 2)))
    note = (f"k = sum(|Z| R) / sum(R^2) per channel from {p.relative_to(REPO)} (sha256 "
            f"{_sha(p)}), reps a/b, 6 nA, {len(ks)} channels")
    if "benchImpKMin" in R.numbers:
        R.value("benchImpKMin", min(ks), note=note)
    if "benchImpKMax" in R.numbers:
        R.value("benchImpKMax", max(ks), note=note)


def _precision(ctx: Any, R: Any) -> None:
    import h5py

    if "benchPrecPnpFarZ" in R.numbers:
        R.no_recompute("benchPrecPnpFarZ",
                       "value stored per condition (ref_trueness:pnp_precision, distance far, "
                       "one row) and only read, no aggregation: the single-camera PnP "
                       "positions are not stored (they come from re-running the tracker on "
                       "the cam0 images), so the SD cannot be re-derived from stored "
                       "lower-level values")
    if "benchPrecTriFarZ" not in R.numbers:
        return
    folder = Path(ctx.config.data_dir) / "trueness_precision_jtsmm"
    leaves = sorted(q for q in folder.iterdir() if q.name.startswith("precision_")
                    and "_far_" in q.name and (q / "session.h5").is_file())
    if len(leaves) != 1:
        raise ValueError(f"{len(leaves)} far precision takes in {folder}")
    with h5py.File(leaves[0] / "session.h5", "r") as f:
        t = np.asarray(f["timestamps/t_master_us"][:], float) * 1e-6
        m = f["markers_3d"]
        fr = np.asarray(m["frame_row"][:], int)
        ids = np.asarray(m["marker_id"][:], int)
        pos = np.asarray(m["position_mm"][:], float)
    sel = np.isin(ids, (35, 41))
    df = pd.DataFrame(pos[sel], columns=list("xyz")).assign(fr=fr[sel])
    g = df.groupby("fr")
    full = g.size() == 8
    cen = g.mean()[full]
    tt = t[cen.index.to_numpy()]
    P = cen[list("xyz")].to_numpy(float)
    X = np.column_stack([np.ones_like(tt), tt - tt.mean()])
    beta = np.linalg.solve(X.T @ X, X.T @ P)
    res = P - X @ beta
    sd = np.sqrt(np.sum((res - res.mean(axis=0)) ** 2, axis=0) / (len(res) - 2))
    R.value("benchPrecTriFarZ", float(sd[2]),
            note=f"{leaves[0].name}: {len(res)} of {len(t)} frames with all 8 corners; "
                 "linear trend removed, SD ddof 2, z")


def _scale_share(ctx: Any, R: Any) -> None:
    if "benchScaleShareMin" not in R.numbers and "benchScaleShareMax" not in R.numbers:
        return
    slots = ctx.table("ref_trueness", "slots")
    shares, notes = [], []
    for ori in ("frontal", "lateral"):
        for dist in ("far", "near"):
            s = slots[(slots["system"] == "jtsmm") & (slots["orientation"] == ori)
                      & (slots["distance"] == dist) & (slots["n_static"] >= 2)]
            s = s.sort_values("nominal_mm")
            if len(s) < 2:
                continue
            nom = s["nominal_mm"].to_numpy(float)
            p = s[["mean_x_mm", "mean_y_mm", "mean_z_mm"]].to_numpy(float)
            ds = nom - nom.mean()
            u = p.T @ ds
            u = u / np.linalg.norm(u)
            c = p.mean(axis=0) - nom.mean() * u
            resid = p - (c + nom[:, None] * u)
            proj = (p - p.mean(axis=0)) @ u
            slope = float(np.sum(ds * (proj - proj.mean())) / np.sum(ds ** 2))
            sc = (slope - 1.0) * ds
            share = 100.0 * float(np.mean(sc ** 2)) / float(np.mean(np.sum(resid ** 2, axis=1)))
            shares.append(share)
            notes.append(f"{ori} {dist} {share:.3f} % ({len(s)} slots)")
    note = "; ".join(notes)
    for key, f in (("benchScaleShareMin", min), ("benchScaleShareMax", max)):
        if key in R.numbers:
            R.value(key, f(shares), note=note)
            R.n(key, len(shares), note="conditions (rows)")


def _ladder_qualisys(ctx: Any, R: Any) -> None:
    from scipy import stats

    slots = ctx.table("ref_trueness", "slots")
    for ori in ("Frontal", "Lateral"):
        key = f"ladderQualisys{ori}Far"
        if key not in R.numbers:
            continue
        s = slots[(slots["system"] == "qualisys") & (slots["orientation"] == ori.lower())
                  & (slots["distance"] == "far") & (slots["n_static"] >= 2)]
        s = s.sort_values("nominal_mm")
        p = s[["mean_x_mm", "mean_y_mm", "mean_z_mm"]].to_numpy(float)
        step = np.linalg.norm(np.diff(p, axis=0), axis=1) - np.diff(s["nominal_mm"]
                                                                   .to_numpy(float))
        m = float(step.mean())
        h = float(stats.t.ppf(0.975, step.size - 1) * step.std(ddof=1) / np.sqrt(step.size))
        R.value(key, m, note=f"{step.size} steps from {len(s)} slot static means")
        R.ci(key, m - h, m + h)
