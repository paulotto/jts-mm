#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Host side of the Blender scenes: the steps that need the repository venv (YAML, biomech,
OpenCV, Pillow). Blender runs this file with ``software/jtsmm/.venv/bin/python``.

    python scripts/media/scene3d/host.py prepare [--allow-stale] [--out FILE]
    python scripts/media/scene3d/host.py finish --raw DIR --out DIR
    python scripts/media/scene3d/host.py frames --frames DIR
    python scripts/media/scene3d/host.py fetch-assets

``prepare`` writes one JSON file with everything the scene reads: the part meshes of the dataset
study (``usage`` in ``hardware/mechanical/parts.yaml``), the seat of the teeth attachment
(``seat_on_scan``), the tag mounts and the pivot-calibrated tip (``software/optical/etc``), the
IMU mounting rotations of the dated rule (``experiments/dataset_study/imu_mounting_repeat_mean.json``),
the landmark positions (``scripts/media/fit_landmarks.yaml``), the storyboard
(``scripts/media/fit_storyboard.yaml``), the ArUco tag images (DICT_4X4_50, drawn by OpenCV) and
the measured jaw motion and the jaw-array tilt of the cohort (pinned paper store of the dataset
study, ``biomech.anim.source`` and the landmark table), and the signals of the motion window
(sEMG envelopes of the store, the rectified raw sEMG of the take's session file where it is
available, the opening angle from the optics and from the IMUs).

``finish`` turns the raw Blender renders into the review images (overlay drawn, metadata
stripped by ``media_common.save_clean_png``) and the contact sheet with one caption per
keyframe. ``frames`` composes every animation frame: the render on the left with its overlay
(caption, the few labels of the storyboard with thin leaders, the numbered landmark dots) and
the signal panels on the right with one time cursor, then encodes ``docs/media/fit.mp4``,
``fit.webp`` and ``fit_still.png`` (settings in the ``output`` block of the storyboard).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent.parent))
from scene3d.assets import BUILD, MECH, ROOT, check_mesh, fetch_head_assets  # noqa: E402

LANDMARKS = ROOT / "scripts" / "media" / "fit_landmarks.yaml"
STORYBOARD = ROOT / "scripts" / "media" / "fit_storyboard.yaml"
OPTICAL = ROOT / "software" / "optical" / "etc"
IMU_RULE = "imu_mounting_repeat_mean.json"           # dated mounting rule of the dataset study
INPUTS = BUILD / "fit_scene" / "inputs.json"
PARTS = ("teeth_attachment", "mouth_marker", "head_marker", "calibration_tool")
TAG_PX = 600


def _yaml(path: Path):
    import yaml
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _study():
    from media_common import study_dir
    sdir = study_dir("dataset")
    return sdir, str(_yaml(sdir / "study.yaml").get("study") or sdir.name)


def parts_of_study(study: str) -> dict:
    doc = _yaml(MECH / "parts.yaml")
    use = doc["usage"][study]
    out = {}
    for pid in PARTS:
        vid = use[pid]
        stl = check_mesh(MECH / doc["parts"][pid]["variants"][vid]["stl"])
        out[pid] = {"variant": vid, "stl": str(stl)}
    out["seat_on_scan"] = doc["parts"]["teeth_attachment"].get("seat_on_scan")
    out["scan"] = str(check_mesh(MECH / "scan" / "teeth_02.stl"))
    return out


def tag_images(ids, folder: Path) -> dict:
    """ArUco tags (DICT_4X4_50) with a one-module white margin, as printed."""
    import cv2
    from PIL import Image

    folder.mkdir(parents=True, exist_ok=True)
    d = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    out = {}
    for i in ids:
        img = cv2.aruco.generateImageMarker(d, int(i), TAG_PX)
        p = folder / f"tag_{i}.png"
        Image.fromarray(img).save(p)
        out[str(i)] = str(p)
    return out


def _context(sb: dict, allow_stale: bool):
    """Data context of the storyboard's paper set (pinned store), the pseudonym map and the
    study configuration of the store."""
    if allow_stale:
        os.environ["BIOMECH_ALLOW_STALE_SNAPSHOT"] = "1"
    from biomech import papers
    from biomech.config import load_config
    from biomech.io.context import DataContext

    sdir, _ = _study()
    pset = papers.load(sdir / sb["motion"].get("paper_set", "paper_dataset.yaml"))
    cfg = pset.store_config(load_config(str(sdir / "study.yaml")))
    ctx = DataContext(cfg)
    return ctx, ctx.pseudonyms(), cfg


def motion(sb: dict, ctx, pseud: dict) -> dict:
    """The jaw motion of the storyboard's take relative to its first pose, in the maxillary
    frame: R_d(t) = R(t) R(0)^T, t_d(t) = incisor(t) - R_d(t) incisor(0) (mm)."""
    from biomech.anim.source import load_clip

    m = sb["motion"]
    inv = {v: k for k, v in pseud.items()}
    clip = load_clip(ctx, inv[int(m["participant"])], m["phase"])
    k = clip.kin
    t = (np.asarray(k["t_us"], float) - float(k["t_us"][0])) * 1e-6
    th = np.asarray(k["theta_deg"], float)
    s0, s1 = m["search_s"]
    sel = np.flatnonzero((t >= s0) & (t <= s1) & np.isfinite(th))
    i0 = sel[np.argmin(th[sel])]
    win = (t >= t[i0]) & (t <= t[i0] + float(m["window_s"]))
    R = np.asarray(k["R"], float)[win]
    inc = np.asarray(k["incisor"], float)[win]
    ok = np.isfinite(inc).all(axis=1) & np.isfinite(R).all(axis=(1, 2))
    R, inc, tt, th = R[ok], inc[ok], t[win][ok] - t[i0], th[win][ok]
    Rd = R @ R[0].T
    td = inc - np.einsum("nij,j->ni", Rd, inc[0])
    info = (f"P{m['participant']} {m['phase']} {t[i0]:.2f}-{t[i0] + float(m['window_s']):.2f} s, "
            f"opening {np.nanmin(th):.1f} to {np.nanmax(th):.1f} deg, {len(tt)} poses, store "
            f"{clip.meta.get('variant')} / {clip.meta.get('snapshot')}")
    print("motion:", info)
    # the participant's eight landmarks in its maxillary frame (mm) at the first pose of the
    # window (the registration onto the model, fit_scene.register_take), and the measured
    # trajectories of the mandibular points (the excursions the scene reports against its own)
    tr = {n: np.asarray(k[n], float)[win][ok] for n in ("incisor", "left", "right", "tmj_left", "tmj_right")}
    mx = clip.maxilla or {}
    lm = {"max_point_1": mx.get("incisor"), "max_point_2": mx.get("left"), "max_point_3": mx.get("right"),
          "mand_point_1": tr["incisor"][0], "mand_point_2": tr["left"][0], "mand_point_3": tr["right"][0],
          "tmj_left": tr["tmj_left"][0], "tmj_right": tr["tmj_right"][0]}
    lm = {n: (None if v is None else np.asarray(v, float).round(3).tolist()) for n, v in lm.items()}
    return {"t_s": tt.tolist(), "R": Rd.tolist(), "t_mm": td.tolist(), "theta_deg": th.tolist(),
            "t0_us": float(k["t_us"][0]) + float(t[i0]) * 1e6, "info": info,
            "landmarks_mm": lm, "trajectories_mm": {n: v.round(3).tolist() for n, v in tr.items()}}


def signals(sb: dict, ctx, pseud: dict, cfg, mot: dict) -> dict:
    """The signals of the motion window on the master clock (s from the window start): the sEMG
    envelopes of the store (uV; masked samples NaN) of the storyboard's muscles on its side, the
    rectified raw sEMG of the take's session file (largest |value| per bin of the viewer-filtered
    signal; None when the session file is not there), the opening angle from the optics (the
    kinematics of the motion) and from the IMUs (``theta_quat``)."""
    m, sg = sb["motion"], sb.get("signals", {})
    inv = {v: k for k, v in pseud.items()}
    pid, ph = inv[int(m["participant"])], m["phase"]
    t0, T = float(mot["t0_us"]), float(m["window_s"])

    def win(t_us):
        x = (np.asarray(t_us, float) - t0) * 1e-6
        return x, (x >= -0.05) & (x <= T + 0.05)
    sides = sg.get("sides", [sg.get("side", "r")])
    names = [f"{mu}_{sd}" for mu in sg.get("muscles", ("temporalis", "masseter", "digastric")) for sd in sides]
    e = ctx.arrays("emg", pid)
    stored = [str(n) for n in e["profile__names"]]
    x, w = win(e[f"{ph}__t_us"])
    env = np.asarray(e[f"{ph}__env_uv"], float)[w]
    if f"{ph}__masked" in e:
        env[np.asarray(e[f"{ph}__masked"], bool)[w]] = np.nan
    out = {"emg": {n: env[:, stored.index(n)].tolist() for n in names}, "emg_t_s": x[w].tolist()}
    i = ctx.arrays("imu", pid)
    x, w = win(i[f"{ph}__t_us"])
    out["imu_t_s"], out["imu_deg"] = x[w].tolist(), np.asarray(i[f"{ph}__theta_quat"], float)[w].tolist()
    out["opt_t_s"], out["opt_deg"] = mot["t_s"], mot["theta_deg"]
    out["raw"], out["raw_t_s"], out["raw_source"] = None, None, None
    try:
        from jtsmm.tools.visualize_session import load_emg
        sess = [s for s in sorted(Path(cfg.data_dir).glob(f"session_{pid}_*")) if "_mvc_" not in s.name]
        if len(sess) == 1 and (sess[0] / "session.h5").is_file():
            raw = load_emg(sess[0] / "session.h5")
            b = float(sg.get("raw_bin_s", 0.01))
            x = (np.asarray(raw.t_us, float) - t0) * 1e-6
            w = (x >= 0) & (x <= T)
            edges = np.arange(0.0, T + b / 2, b)
            k = np.clip(np.digitize(x[w], edges) - 1, 0, len(edges) - 2)
            out["raw_t_s"] = (edges[:-1] + b / 2).tolist()
            out["raw"] = {}
            for n in names:
                u = np.abs(np.asarray(raw.samples_uv, float)[w][:, raw.channel_names.index(n)])
                mx = np.full(len(edges) - 1, np.nan)
                np.fmax.at(mx, k, u)
                out["raw"][n] = mx.tolist()
            out["raw_source"] = (f"session file of the take, viewer filter, largest |value| per "
                                 f"{b * 1e3:.0f} ms")
    except (ImportError, OSError, ValueError, KeyError) as exc:
        print("raw sEMG not used:", exc)
    print("signals:", ", ".join(names), "raw" if out["raw"] else "no raw", f"{len(out['emg_t_s'])} env samples")
    return out


def array_tilt(sb: dict, ctx, pseud: dict) -> dict:
    """Tilt of the jaw array below the mandibular occlusal axis per participant (deg): the
    anterior axis x of the mandibular frame (``scene3d.geometry.maxillary_frame`` of the three
    marked lower landmarks in jaw-array coordinates) seen from the side of the array,
    atan2(x_y, x_z) (array y up, z out of the tag face). The scene seats the attachment with the
    value of the storyboard's participant (``fit_scene.SEAT_TILT``)."""
    from scene3d import geometry as geo

    lm = ctx.table("kinematics", "landmarks")
    names = ("mand_point_1", "mand_point_2", "mand_point_3")
    per = {}
    for pid, g in lm.groupby("pid"):
        g = g[g["body"] == "mp"].set_index("name")
        if not all(n in g.index for n in names):
            continue
        P = [g.loc[n, ["x", "y", "z"]].to_numpy(float) for n in names]
        x = geo.maxillary_frame(P[1], P[2], P[0])[:3, 0]
        per[int(pseud[pid])] = round(float(np.degrees(np.arctan2(x[1], x[2]))), 2)
    v = np.array(list(per.values()))
    part = int(sb["motion"]["participant"])
    out = {"participant": part, "participant_deg": per.get(part), "per_participant_deg": per,
           "cohort_median_deg": round(float(np.median(v)), 2),
           "cohort_iqr_deg": [round(float(q), 2) for q in np.percentile(v, [25, 75])]}
    print("array tilt:", json.dumps({k: out[k] for k in ("participant_deg", "cohort_median_deg")}))
    return out


def prepare(a) -> None:
    sb = _yaml(STORYBOARD)
    sdir, study = _study()
    parts = parts_of_study(study)
    opt = _yaml(OPTICAL / "optical.yaml")["markers"]
    bodies = {b: {"tag_ids": opt["rigid_bodies"][b]["tag_ids"],
                  "mounts": {str(i): opt["mounts_T_body_tag"][str(i)]
                             for i in opt["rigid_bodies"][b]["tag_ids"]}}
              for b in ("HP", "MP", "CT")}
    tip = json.loads((OPTICAL / "ct_tip_calibration.json").read_text())["tip_body_mm"]
    imu = json.loads((sdir / IMU_RULE).read_text())
    ids = [i for b in bodies.values() for i in b["tag_ids"]]
    out = {
        "study": study,
        "parts": parts,
        "bodies": bodies,
        "tag_size_mm": opt["detector"]["tag_size_mm"],
        "tags": tag_images(ids, INPUTS.parent / "tags"),
        "ct_tip_body_mm": tip,
        "imu_mount": {"head": imu["slots"]["imu_cra"]["R_mount"],
                      "jaw": imu["slots"]["imu_mta"]["R_mount"],
                      "lever_mm": imu.get("lever_mm"), "rule": imu.get("what")},
        "landmarks": _yaml(LANDMARKS) if LANDMARKS.is_file() else None,
        "storyboard": sb,
        "motion": None,
        "array_tilt": None,
        "signals": None,
    }
    if not a.no_motion:
        ctx, pseud, cfg = _context(sb, a.allow_stale)
        out["motion"] = motion(sb, ctx, pseud)
        out["array_tilt"] = array_tilt(sb, ctx, pseud)
        out["signals"] = signals(sb, ctx, pseud, cfg, out["motion"])
        ctx.close()
    path = Path(a.out) if a.out else INPUTS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    print(f"wrote {path}")


# ---- drawing: fonts, colours, sizes (px of the 1920 x 1080 canvas) ----------------------------
FONT_DIRS = ("/usr/share/fonts/opentype/inter", "/usr/share/fonts/truetype/inter",
             str(Path.home() / ".local/share/fonts"))
FONT_FILES = {"regular": "Inter-Regular", "medium": "Inter-Medium", "semibold": "Inter-SemiBold"}
MUTED = (110, 119, 129)         # #6E7781: text and leaders, legible on white and on GitHub's dark page
OKABE = {"blue": "#0072B2", "orange": "#E69F00", "vermillion": "#D55E00", "purple": "#CC79A7"}
MUSCLE_COL = {"temporalis": OKABE["purple"], "masseter": OKABE["purple"], "digastric": OKABE["vermillion"]}
LABEL_PX, TITLE_PX, BADGE_PX = 27, 31, 15
BADGE_R, BADGE_OFF = 10.5, 15.0     # numbered landmark dot: radius, distance from its point
LEADER_W, RING_R, LABEL_GAP = 1.6, 3.6, 7.0
LEADER_LEN = (36, 380)          # shortest and longest automatic leader
COVER_MAX = 0.06                # a caption or label over the render more opaque than this is a fault
CLEAR_ALPHA = 0.02              # a label sits where the render is this transparent (mean alpha):
                                # off the head, not on the see-through skin
DIR_TRIES = (0, 20, -20, 40, -40, 60, -60, 90, -90, 180)   # turns of a label's leader (deg) tried
                                # in this order when its own direction gives no clear place
CLEAR_SHARE = 0.8               # share of its frames in which a direction must give a clear place
WEBP_KMAX = 30                  # largest distance between key frames of fit.webp
MP4_BG = ((255, 255, 255), (241, 243, 245))   # fit.mp4: soft radial gradient, centre to corners
PF = {"head": 22, "sub": 17, "lane": 20, "small": 15.5}   # panel font sizes (pt at 100 dpi): legible at
                                                        # the README width (about 0.46 of the canvas)
PATH_W, PATH_DOT, PATH_TAIL = 4.5, 6.5, 48   # incisor path: line width, dot radius (px), tail (poses)
TITLE_FADE = (8, 44)           # the render fades out round the caption: margin, soft ramp (px)
K = 1.0                         # scale of every size below: canvas width / 1920 (set by _set_scale from
                                # the width of the rendered frames, fit_scene.py --width)
EDGE_FADE_PX = 110              # the 3-D view fades out over this width before the panels


def _set_scale(k: float) -> None:
    global K
    K = float(k)


def _scaled_out(sb: dict, k: float) -> dict:
    """The output block of the storyboard with its pixel sizes (canvas, panel edge, inset box,
    credits) scaled by ``k``."""
    out = dict(sb.get("output", {}))
    out["canvas"] = [round(v * k) for v in out.get("canvas", [1920, 1080])]
    out["panel_x"] = round(int(out.get("panel_x", 1400)) * k)
    for key in ("inset_box", "credits_at"):
        if key in out:
            out[key] = [round(v * k) for v in out[key]]
    return out


def _scale_of(sb: dict, render_w: int) -> float:
    """The scale of the rendered frames against the storyboard's base size (``size``)."""
    return float(render_w) / float(sb.get("size", [1400, 1080])[0])


def _font_path(weight="medium"):
    for d in FONT_DIRS:
        for ext in (".otf", ".ttf"):
            p = Path(d) / (FONT_FILES[weight] + ext)
            if p.is_file():
                return p
    return None


def _font(px, weight="medium"):
    from PIL import ImageFont
    p = _font_path(weight)
    for name in ([str(p)] if p else []) + ["DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        try:
            return ImageFont.truetype(name, round(px))
        except OSError:
            continue
    return ImageFont.load_default()


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _unit(deg):
    r = np.radians(deg)
    return np.array([np.cos(r), -np.sin(r)])


# ---- labels -------------------------------------------------------------------------------------
def _dir_deg(lb, head):
    """The leader direction of a label (deg): its own, else away from the head centre."""
    if lb.get("dir") is not None:
        return float(lb["dir"])
    v = np.asarray(lb["at"], float) - np.asarray(head, float)
    return float(np.degrees(np.arctan2(-v[1], v[0]))) if np.linalg.norm(v) > 1 else 180.0


def _direction(lb, head):
    return _unit(_dir_deg(lb, head))


def _label_box(lb, head, L, font):
    """Leader end and text box (x0, y0, x1, y1) of a label with leader length ``L``."""
    from PIL import Image, ImageDraw
    u = _direction(lb, head)
    a = np.asarray(lb["at"], float)
    e = a + u * L
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    w = d.textlength(lb["text"], font=font)
    h = font.size * 1.15
    if u[0] >= -0.05:
        x0 = e[0] + LABEL_GAP * K
    else:
        x0 = e[0] - LABEL_GAP * K - w
    return e, (x0, e[1] - h / 2, x0 + w, e[1] + h / 2), u


def _clear_length(lb, head, alpha, font, bounds):
    """Shortest leader (LEADER_LEN, steps of 6 px) with which the text sits on transparent parts of
    the render and inside ``bounds`` (x0, y0, x1, y1), or None when there is none (the length
    given in the storyboard is taken as it is)."""
    if lb.get("len") is not None:
        return float(lb["len"]) * K
    H, W = alpha.shape
    for L in range(round(LEADER_LEN[0] * K), round(LEADER_LEN[1] * K) + 1, max(1, round(6 * K))):
        _, (x0, y0, x1, y1), _ = _label_box(lb, head, L, font)
        if x0 < bounds[0] or y0 < bounds[1] or x1 > bounds[2] or y1 > bounds[3]:
            continue
        sub = alpha[int(max(0, y0)):int(min(H, y1)), int(max(0, x0)):int(min(W, x1))]
        if sub.size == 0 or sub.mean() < CLEAR_ALPHA:
            return float(L)
    return None


def _placements(lb, head, alpha, font, bounds):
    """Per tried direction (DIR_TRIES) the clear leader length of a label in one frame."""
    d0 = _dir_deg(lb, head)
    return {t: _clear_length({**lb, "dir": d0 + t}, head, alpha, font, bounds) for t in DIR_TRIES}


def _choose(per_frame, dir0):
    """One placement (direction, length) of a label over its frames: the first tried direction
    that is clear in CLEAR_SHARE of them (the 80th percentile of its lengths), else the one that
    is clear most often."""
    best = None
    for t in DIR_TRIES:
        Ls = [p[t] for p in per_frame if p[t] is not None]
        share = len(Ls) / len(per_frame)
        L = float(np.percentile(Ls, 80)) if Ls else float(LEADER_LEN[1] * K)
        if share >= CLEAR_SHARE:
            return dir0 + t, L
        if best is None or share > best[0]:
            best = (share, dir0 + t, L)
    return best[1], best[2]


def _segments_cross(p, q, r, s) -> bool:
    if min(np.hypot(a[0] - b[0], a[1] - b[1]) for a in (p, q) for b in (r, s)) < 1.0:
        return False                                  # leaders of one label meet at its end
    def orient(a, b, c):
        return np.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))
    return (orient(p, q, r) != orient(p, q, s)) and (orient(r, s, p) != orient(r, s, q))


def _overlap(b, c, pad=2.0) -> bool:
    return not (b[2] + pad < c[0] or c[2] + pad < b[0] or b[3] + pad < c[1] or c[3] + pad < b[1])


def draw_overlay(im, ov, lengths, k=None):
    """Caption, labels (thin leader, text, no box) and the numbered landmark dots over the 3-D
    view (``im``: RGBA, the render at the canvas' left edge, in place). ``lengths``: leader length
    per label key. Returns the counts of the checks (overlapping texts, text on a dot, crossing
    leaders) of this frame."""
    from PIL import Image, ImageDraw
    k = K if k is None else k
    font = _font(LABEL_PX * k)
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    boxes, segs, dots, alphas = [], [], [], []
    for n in ov.get("numbers", []):
        c = np.asarray(n["at"], float) + _unit(n["dir"]) * BADGE_OFF * k
        dots.append((c[0] - BADGE_R * k, c[1] - BADGE_R * k, c[0] + BADGE_R * k, c[1] + BADGE_R * k))
    for lb in ov.get("labels", []):
        A = int(round(255 * lb["alpha"]))
        if A <= 0:
            continue
        dr, L = lengths.get(lb["key"], (_dir_deg(lb, ov["head"]), LEADER_LEN[0] * k))
        e, box, u = _label_box({**lb, "dir": dr}, ov["head"], L, font)
        a = np.asarray(lb["at"], float)
        col = MUTED + (A,)
        d.ellipse([a[0] - RING_R * k, a[1] - RING_R * k, a[0] + RING_R * k, a[1] + RING_R * k],
                  outline=col, width=max(1, round(LEADER_W * k)))
        s0 = a + u * RING_R * k
        d.line([tuple(s0), tuple(e)], fill=col, width=max(1, round(LEADER_W * k)))
        for b in lb.get("also", []):                    # one label, more leaders (from its end)
            b = np.asarray(b, float)
            v = (e - b) / max(np.linalg.norm(e - b), 1e-6)
            d.ellipse([b[0] - RING_R * k, b[1] - RING_R * k, b[0] + RING_R * k, b[1] + RING_R * k],
                      outline=col, width=max(1, round(LEADER_W * k)))
            d.line([tuple(b + v * RING_R * k), tuple(e)], fill=col, width=max(1, round(LEADER_W * k)))
            segs.append((tuple(b + v * RING_R * k), tuple(e)))
        d.text((box[0], (box[1] + box[3]) / 2), lb["text"], fill=col, font=font, anchor="lm")
        boxes.append(box)
        alphas.append(float(lb["alpha"]))
        segs.append((tuple(s0), tuple(e)))
    if ov.get("path"):
        draw_path(lay, ov["path"], k)
    bf = _font(BADGE_PX * k, "semibold")
    for n, b in zip(ov.get("numbers", []), dots):
        d.ellipse(b, fill=_rgb(n["col"]) + (255,), outline=(255, 255, 255, 235), width=max(1, round(1.2 * k)))
        d.text(((b[0] + b[2]) / 2, (b[1] + b[3]) / 2 + 0.5), str(n["num"]), fill=(255, 255, 255, 255),
               font=bf, anchor="mm")
    title_box = None
    if ov.get("title") and ov.get("title_alpha", 1) > 0:
        (tx, ty), title_box = _title_box(ov, im.size[1], k)
        d.text((tx, ty), ov["title"], fill=MUTED + (int(255 * ov["title_alpha"]),),
               font=_font(TITLE_PX * k, "semibold"))
    # checks against the render (before the overlay is drawn on it): mean opacity of the render
    # under the caption and under each label text
    A = np.asarray(im.getchannel("A"), np.float32) / 255

    def cover(b):
        x0, y0, x1, y1 = (int(round(v)) for v in b)
        sub = A[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]
        return float(sub.mean()) if sub.size else 0.0
    im.alpha_composite(lay)
    checks = {"text_overlaps": int(sum(_overlap(boxes[i], boxes[j]) for i in range(len(boxes))
                                   for j in range(i + 1, len(boxes)))),
              "text_on_dot": int(sum(_overlap(b, c) for b in boxes for c in dots)),
              "leader_crossings": int(sum(_segments_cross(*segs[i], *segs[j]) for i in range(len(segs))
                                          for j in range(i + 1, len(segs)))),
              "labels": len(boxes),
              "title_on_render": round(cover(title_box) * float(ov.get("title_alpha", 1)), 3) if title_box else 0.0,
              "label_on_render": round(max([cover(b) * a for b, a in zip(boxes, alphas)], default=0.0), 3),
              "title_on_label": int(sum(_overlap(title_box, b) for b in boxes)) if title_box else 0}
    return checks


def _title_box(ov, H, k=None):
    """Where the caption goes (top left, or bottom left for a shot with ``title_pos: bottom``)
    and its text box."""
    from PIL import Image, ImageDraw
    k = K if k is None else k
    tf = _font(TITLE_PX * k, "semibold")
    y = 28 * k if ov.get("title_pos", "top") != "bottom" else H - 28 * k - TITLE_PX * k * 1.25
    xy = (34 * k, y)
    return xy, ImageDraw.Draw(Image.new("RGBA", (4, 4))).textbbox(xy, ov["title"], font=tf)


def draw_path(lay, path, k=None):
    """The lower-incisor path of the take on ``lay`` (RGBA, in place): while the take plays the
    traced part faint and a fading tail (PATH_TAIL poses) up to a dot at the current pose,
    afterwards the whole path; anti-aliased (drawn at twice the size)."""
    from PIL import Image, ImageDraw
    k = K if k is None else k
    P = np.asarray(path["pts"], float)
    j = int(path["k"])
    ss = 2
    x0, y0 = np.floor(P.min(0) - 20 * k).astype(int)
    x1, y1 = np.ceil(P.max(0) + 20 * k).astype(int)
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(lay.size[0], x1), min(lay.size[1], y1)
    if x1 <= x0 or y1 <= y0:
        return
    big = Image.new("RGBA", ((x1 - x0) * ss, (y1 - y0) * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    Q = (P - [x0, y0]) * ss
    col = _rgb(OKABE["blue"])
    w = max(2, round(PATH_W * k * ss))
    if path.get("done"):
        pts = [tuple(q) for q in Q]
        d.line(pts, fill=col + (230,), width=w, joint="curve")
    else:
        if j > 0:
            d.line([tuple(q) for q in Q[:j + 1]], fill=col + (70,), width=w, joint="curve")
        for i in range(max(1, j - PATH_TAIL), j + 1):
            a = 1 - (j - i) / PATH_TAIL
            d.line([tuple(Q[i - 1]), tuple(Q[i])], fill=col + (int(60 + 195 * a * a),), width=w)
            r = w / 2
            d.ellipse([Q[i][0] - r, Q[i][1] - r, Q[i][0] + r, Q[i][1] + r], fill=col + (int(60 + 195 * a * a),))
    c = Q[min(j, len(Q) - 1)] if not path.get("done") else Q[-1]
    r = PATH_DOT * k * ss
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=col + (255,), outline=(255, 255, 255, 235),
              width=max(1, round(1.5 * k * ss)))
    small = big.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS)
    lay.alpha_composite(small, (x0, y0))


# ---- signal panels --------------------------------------------------------------------------------
class Panels:
    """The signal column next to the 3-D view: sEMG of three muscles, one mirrored lane each (left
    side up, right side down, one scale per lane: 1.6 x the largest envelope of both sides; the
    rectified raw band clipped at the lane edge, the envelope on top, as the Sensors graphical
    abstract) and the opening angle (optics and IMUs) of the motion window, drawn once by
    matplotlib in two layers (text and scale bars; traces), then composed per frame with a time
    cursor: faded before the motion shot, the played part bright while it runs, all bright
    after it."""

    def __init__(self, sig: dict, sb: dict, size: tuple[int, int]):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
        for w in ("regular", "medium", "semibold"):
            p = _font_path(w)
            if p:
                font_manager.fontManager.addfont(str(p))
        fam = "Inter" if _font_path("regular") else "DejaVu Sans"
        W, H = size
        k = K
        self.k = k
        W, H = W / k, H / k                              # layout in base px (1920 canvas), drawn at dpi 100 k
        self.size, self.T = size, float(sb["motion"]["window_s"])
        sg = sb.get("signals", {})
        sides = list(sg.get("sides", [sg.get("side", "r")]))
        muscles = list(sg.get("muscles", ("temporalis", "masseter", "digastric")))
        self.alpha_faded = float(sg.get("faded_alpha", 0.35))
        mut = "#6E7781"
        fig = plt.figure(figsize=(W / 100, H / 100), dpi=100 * k)
        fig.patch.set_alpha(0)
        x0, x1 = 22, W - 96                              # trace area (px)
        # more space between two muscles than between the two sides of one (one lane each)
        top, lane_h, gap, ang_h = 170, 180, 42, 166
        static, traces = [], []
        self.lanes = []

        def ax_at(y, h):
            ax = fig.add_axes([x0 / W, 1 - (y + h) / H, (x1 - x0) / W, h / H])
            ax.set_axis_off()
            ax.set_xlim(0, self.T)
            ax.patch.set_alpha(0)
            return ax
        static.append(fig.text(x0 / W, 1 - 28 / H, f"Signals of P{sb['motion']['participant']}, one clock",
                               family=fam, weight="semibold", size=PF["head"], color=mut, va="top"))
        sub = ("sEMG" if len(sides) == 2 else
               f"sEMG of the {'left' if sides[0] == 'l' else 'right'} side")
        static.append(fig.text(x0 / W, 1 - 66 / H, sub + ": rectified raw and envelope",
                               family=fam, size=PF["sub"], color=mut, va="top"))
        if len(sides) == 2:                              # one key for all lanes
            static.append(fig.text(x0 / W, 1 - 96 / H, "left side ↑    right side ↓",
                                   family=fam, size=PF["sub"], color=mut, va="top", weight="medium"))
        t_e = np.asarray(sig["emg_t_s"], float)
        for i, mu in enumerate(muscles):
            col = MUSCLE_COL[mu]
            y = top + i * (lane_h + gap)
            ax = ax_at(y, lane_h)
            envs = {sd: np.asarray(sig["emg"][f"{mu}_{sd}"], float) for sd in sides}
            top_v = 1.6 * max(np.nanmax(e) for e in envs.values())
            two = len(sides) == 2
            ax.set_ylim(-top_v if two else 0, top_v)
            for sd in sides:
                sg_ = -1.0 if (two and sd == "r") else 1.0
                if sig.get("raw"):
                    tr, r = np.asarray(sig["raw_t_s"], float), np.asarray(sig["raw"][f"{mu}_{sd}"], float)
                    traces.append(ax.fill_between(tr, 0, sg_ * np.minimum(r, top_v), color=col, alpha=0.2, lw=0))
                traces.append(ax.plot(t_e, sg_ * envs[sd], color=col, lw=2.1, solid_capstyle="round")[0])
                self.lanes.append({"ax": ax, "t": t_e, "y": sg_ * envs[sd], "col": col})
            static.append(ax.axhline(0, color=mut, lw=0.8, alpha=0.55))
            static.append(ax.text(0, top_v * 1.0, mu.capitalize(), family=fam, weight="medium", size=PF["lane"],
                                  color=mut, va="bottom", ha="left"))
            bar = min([v for v in (5, 10, 20, 25, 50, 100, 200, 500) if v <= 0.45 * top_v] or [5], key=lambda v: -v)
            static.append(ax.plot([self.T * 1.03] * 2, [0, bar], color=mut, lw=1.6, clip_on=False,
                                  solid_capstyle="butt")[0])
            static.append(ax.text(self.T * 1.045, bar / 2, f"{bar:g} µV", family=fam, size=PF["small"], color=mut,
                                  va="center", ha="left", clip_on=False))
        y = top + len(muscles) * (lane_h + gap) + 8
        ax = ax_at(y, ang_h)
        to, yo = np.asarray(sig["opt_t_s"], float), np.asarray(sig["opt_deg"], float)
        ti, yi = np.asarray(sig["imu_t_s"], float), np.asarray(sig["imu_deg"], float)
        lo = np.nanmin(np.r_[yo, yi]) - 2
        hi = np.nanmax(np.r_[yo, yi]) + 2
        ax.set_ylim(lo, hi)
        traces.append(ax.plot(to, yo, color=OKABE["blue"], lw=2.4, solid_capstyle="round")[0])
        traces.append(ax.plot(ti, yi, color=OKABE["orange"], lw=2.1, dashes=(4, 2.5))[0])
        yl = hi + 0.02 * (hi - lo)
        static.append(ax.text(0, yl, "Opening angle", family=fam, weight="medium",
                              size=PF["lane"], color=mut, va="bottom", ha="left"))
        static.append(ax.text(self.T * 0.52, yl, "optics", family=fam, size=PF["sub"],
                              color=OKABE["blue"], va="bottom", ha="left", weight="medium"))
        static.append(ax.text(self.T * 0.72, yl, "IMUs", family=fam, size=PF["sub"],
                              color=OKABE["orange"], va="bottom", ha="left", weight="medium"))
        static.append(ax.plot([self.T * 1.03] * 2, [lo + 1, lo + 11], color=mut, lw=1.6, clip_on=False,
                              solid_capstyle="butt")[0])
        static.append(ax.text(self.T * 1.045, lo + 6, "10°", family=fam, size=PF["small"], color=mut,
                              va="center", ha="left", clip_on=False))
        self.lanes += [{"ax": ax, "t": to, "y": yo, "col": OKABE["blue"]},
                       {"ax": ax, "t": ti, "y": yi, "col": OKABE["orange"]}]
        yb = y + ang_h + 26
        axb = ax_at(yb, 10)
        axb.set_ylim(0, 1)
        static.append(axb.plot([0, 1], [0.5, 0.5], color=mut, lw=1.6, solid_capstyle="butt")[0])
        static.append(axb.text(1.08, 0.5, "1 s of the take",
                               family=fam, size=PF["small"], color=mut, va="center", ha="left"))
        self.y_top, self.y_bot = top - 6, y + ang_h + 4
        self.x0, self.x1 = x0, x1

        def grab():
            fig.canvas.draw()
            return np.asarray(fig.canvas.buffer_rgba()).copy()
        for a in traces:
            a.set_visible(False)
        self.static = grab()
        for a in traces:
            a.set_visible(True)
        for a in static:
            a.set_visible(False)
        self.traces = grab()
        for ln in self.lanes:
            ln["tf"] = ln["ax"].transData
        # the cursor runs through the trace areas only, not through the lane names
        axes = []
        for ln in self.lanes:
            if ln["ax"] not in axes:
                axes.append(ln["ax"])
        Hp = self.static.shape[0]                        # pixels
        self.cursor_spans = [(Hp - a.get_window_extent().y1, Hp - a.get_window_extent().y0) for a in axes]
        self.H = Hp
        self._fig = fig

    def x_of(self, t):
        return self.k * (self.x0 + (self.x1 - self.x0) * float(np.clip(t, 0, self.T)) / self.T)

    def compose(self, panel: dict, k: float = 1.0):
        """The panel image (RGBA, PIL) for one frame."""
        from PIL import Image, ImageDraw
        st = self.static.astype(np.float32)
        tr = self.traces.astype(np.float32)
        if panel is None:
            return None
        mode, t = panel["mode"], panel["t"]
        if mode == "faded":
            ramp = float(np.clip((panel.get("tt", -1.0) + 0.4) / 0.4, 0, 1))
            a = self.alpha_faded + (1 - self.alpha_faded) * ramp * ramp * (3 - 2 * ramp)
            out = st.copy()
            out[..., 3] *= a
            tt = tr.copy()
            tt[..., 3] *= a
            img = Image.fromarray(out.astype(np.uint8))
            img.alpha_composite(Image.fromarray(tt.astype(np.uint8)))
            return img
        img = Image.fromarray(self.static)
        if mode == "done":
            img.alpha_composite(Image.fromarray(self.traces))
            return img
        faint = tr.copy()
        faint[..., 3] *= 0.26
        img.alpha_composite(Image.fromarray(faint.astype(np.uint8)))
        xc = self.x_of(t)
        played = self.traces.copy()
        played[:, int(np.ceil(xc)):, 3] = 0
        img.alpha_composite(Image.fromarray(played))
        d = ImageDraw.Draw(img)
        for y0, y1 in self.cursor_spans:
            d.line([(xc, y0), (xc, y1)], fill=MUTED + (215,), width=max(1, round(2 * self.k)))
        for ln in self.lanes:
            y = np.interp(t, ln["t"], ln["y"])
            if not np.isfinite(y):
                continue
            px, py = ln["tf"].transform((t, y))
            py = self.H - py
            r = 4.6 * self.k
            d.ellipse([px - r, py - r, px + r, py + r], fill=_rgb(ln["col"]) + (255,),
                      outline=(255, 255, 255, 230), width=max(1, round(self.k)))
        return img


class Inset:
    """The data inset of the summary shot: the measured paths of the take in the sagittal plane
    of the participant's maxillary frame (x anterior to the right, z superior up), relative to
    the first pose. The lower incisor with a 5-mm bar, beside it the left and the right condyle
    point side by side on their own, larger scale with a 1-mm bar (their excursion is a few
    millimetres). Drawn once by matplotlib (transparent), faded in by the overlay."""

    def __init__(self, mot: dict, sb: dict, box):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.lines as mlines
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
        for w in ("regular", "medium", "semibold"):
            p = _font_path(w)
            if p:
                font_manager.fontManager.addfont(str(p))
        fam = "Inter" if _font_path("regular") else "DejaVu Sans"
        mut = "#6E7781"
        k = K
        x, y, Wp, Hp = (int(v) for v in box)
        self.at = (x, y)
        W, H = Wp / k, Hp / k                            # base px, drawn at dpi 100 k
        tr = {n: np.asarray(v, float) - np.asarray(v, float)[0] for n, v in mot["trajectories_mm"].items()}
        inc, cl, cr = tr["incisor"], tr["tmj_left"], tr["tmj_right"]
        fig = plt.figure(figsize=(W / 100, H / 100), dpi=100 * k)
        fig.patch.set_alpha(0)
        fig.text(0.0, 0.985, f"Measured paths of P{sb['motion']['participant']}, sagittal", family=fam,
                 weight="semibold", size=PF["sub"], color=mut, va="top")
        y0f, hf = 0.20, 0.54                              # plot area (figure shares)
        # the incisor on its own scale; the two condyle points side by side on one shared, larger
        # scale (their paths start at the same point and would lie on top of each other)
        plots = (("Lower incisor", inc, OKABE["blue"], 5.0, 0.02, 0.28, "inc"),
                 ("Left condyle", cl, OKABE["purple"], 1.0, 0.37, 0.28, "cond"),
                 ("Right condyle", cr, OKABE["purple"], 1.0, 0.70, 0.28, "cond"))
        aspect = (0.28 * W) / (hf * H)
        span = {}
        for _, arr, _, _, _, _, grp in plots:
            P = arr[:, [0, 2]]
            ext = np.nanmax(P, 0) - np.nanmin(P, 0)
            span[grp] = max(span.get(grp, 0.0), max(ext[1], ext[0] / aspect) * 1.18 + 1e-6)
        for name, arr, col, bar_mm, x0f, wf, grp in plots:
            ax = fig.add_axes([x0f, y0f, wf, hf])
            ax.set_axis_off()
            ax.patch.set_alpha(0)
            P = arr[:, [0, 2]]
            c = 0.5 * (np.nanmin(P, 0) + np.nanmax(P, 0))
            sz = span[grp]
            sx = sz * aspect
            ax.set_xlim(c[0] - sx / 2, c[0] + sx / 2)
            ax.set_ylim(c[1] - sz / 2, c[1] + sz / 2)
            ax.plot(arr[:, 0], arr[:, 2], color=col, lw=2.0, solid_capstyle="round", solid_joinstyle="round")
            ax.plot(arr[0, 0], arr[0, 2], "o", ms=4.5, color=col)
            fig.text(x0f, y0f + hf + 0.07, name, family=fam, weight="medium", size=PF["small"],
                     color=mut, va="center")
            L = wf * bar_mm / sx                          # the scale bar (figure share)
            fig.add_artist(mlines.Line2D([x0f, x0f + L], [0.12, 0.12], color=mut, lw=1.6,
                                         solid_capstyle="butt"))
            fig.text(x0f + L + 0.012, 0.12, f"{bar_mm:g} mm", family=fam, size=PF["small"] * 0.85,
                     color=mut, va="center")
        fig.text(0.02, 0.03, "anterior to the right, superior up", family=fam, size=PF["small"] * 0.85,
                 color=mut, ha="left", va="center")
        fig.canvas.draw()
        self.img = np.asarray(fig.canvas.buffer_rgba()).copy()
        plt.close(fig)

    def compose(self, cv, alpha):
        from PIL import Image
        a = self.img.astype(np.float32)
        a[..., 3] *= float(alpha)
        cv.alpha_composite(Image.fromarray(a.astype(np.uint8)), self.at)


# ---- logos and credits (2026-12-02: as in the ICORR video) -----------------------------------------
LOGO_ENV = "JTSMM_LOGOS"        # the logo SVGs (TU Darmstadt, SIM), os.pathsep-separated, kept outside
                                # the repository; without them there are no logos (noted in the log)
LOGO_DIR = BUILD / "fit_scene" / "logos"
LOGO_SMALL_H, LOGO_CARD_H, LOGO_CREDITS_H = 48, 120, 64   # logo heights (px of the canvas)
LOGO_PAD, LOGO_ALPHA = 7, 0.92  # plate padding and opacity (a white plate: legible on dark pages)
_LOGO_MEM: dict = {}


def _logo_files() -> list[Path]:
    env = os.environ.get(LOGO_ENV, "")
    files = [Path(p) for p in env.split(os.pathsep) if p]
    if not files:
        print(f"no logos: set {LOGO_ENV} to the TU Darmstadt and SIM logo SVGs ({os.pathsep}-separated)")
    return [f for f in files if f.is_file()]


def _logo(svg: Path, h: int):
    """One logo rasterized by Inkscape at height ``h`` (px), cached in build/."""
    from PIL import Image
    import subprocess
    png = LOGO_DIR / f"{svg.stem}_h{h}.png"
    if png not in _LOGO_MEM:
        if not png.is_file():
            LOGO_DIR.mkdir(parents=True, exist_ok=True)
            subprocess.run(["inkscape", "--export-type=png", f"--export-height={h}", f"--export-filename={png}",
                            str(svg)], check=True, capture_output=True)
        _LOGO_MEM[png] = Image.open(png).convert("RGBA")
    return _LOGO_MEM[png]


def logo_plate(h: int, files=None):
    """Both logos side by side on a white rounded plate (``h`` = logo height), or None."""
    from PIL import Image, ImageDraw
    files = _logo_files() if files is None else files
    if not files:
        return None
    key = ("plate", h, tuple(map(str, files)))
    if key in _LOGO_MEM:
        return _LOGO_MEM[key]
    ims = [_logo(f, h) for f in files]
    pad = round(LOGO_PAD * h / LOGO_SMALL_H)
    W = sum(i.size[0] for i in ims) + pad * (len(ims) + 1)
    H = h + 2 * pad
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle([0, 0, W - 1, H - 1], radius=round(pad * 1.2),
                                            fill=(255, 255, 255, round(255 * LOGO_ALPHA)))
    x = pad
    for im in ims:
        plate.alpha_composite(im, (x, pad))
        x += im.size[0] + pad
    _LOGO_MEM[key] = plate
    return plate


def _faded(im, a):
    if a >= 0.999:
        return im
    arr = np.asarray(im, np.float32).copy()
    arr[..., 3] *= float(a)
    from PIL import Image
    return Image.fromarray(arr.astype(np.uint8))


def window_alpha(t, windows) -> float:
    a = 0.0
    for w in windows or []:
        f = float(w.get("fade", 0.8))
        u = float(np.clip(min((t - w["t0"]) / f, (w["t1"] - t) / f), 0, 1))
        a = max(a, u * u * (3 - 2 * u))
    return a


def draw_credits(cv, card: dict, alpha: float, box):
    """Authors, affiliation and both logos at ``box`` = (x, y) (top left, px of the canvas)."""
    from PIL import Image, ImageDraw
    if alpha <= 0:
        return
    lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x, y = box
    k = K
    col = MUTED + (round(255 * alpha),)
    d.text((x, y), card["authors"], font=_font(23 * k, "semibold"), fill=col)
    for j, line in enumerate(card["affiliation"]):
        d.text((x, y + (34 + 24 * j) * k), line, font=_font(18 * k), fill=col)
    plate = logo_plate(round(LOGO_CREDITS_H * k))
    if plate is not None:
        lay.alpha_composite(_faded(plate, alpha), (x, round(y + (50 + 24 * len(card["affiliation"])) * k)))
    cv.alpha_composite(lay)


def title_card(size, card: dict):
    """The title card (transparent): title, authors, affiliation, both logos, centred on the 3-D
    view and the panel column together."""
    from PIL import Image, ImageDraw
    W, H = size
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ink = MUTED + (255,)
    k = K
    y = H * 0.30
    for j, line in enumerate(card["title"]):
        d.text((W / 2, y + 66 * j * k), line, font=_font(54 * k, "semibold"), fill=ink, anchor="mm")
    y += (66 * len(card["title"]) + 40) * k
    d.text((W / 2, y), card["authors"], font=_font(32 * k, "medium"), fill=ink, anchor="mm")
    for j, line in enumerate(card["affiliation"]):
        d.text((W / 2, y + (46 + 32 * j) * k), line, font=_font(24 * k), fill=ink, anchor="mm")
    plate = logo_plate(round(LOGO_CARD_H * k))
    if plate is not None:
        im.alpha_composite(plate, (round(W / 2 - plate.size[0] / 2), round(y + (60 + 32 * len(card["affiliation"])) * k)))
    return im


# ---- composition ------------------------------------------------------------------------------------
def corner_plate_at(plate, W, H):
    """Where the small logo plate sits: the bottom right corner of the canvas."""
    return (W - plate.size[0] - round(14 * K), H - plate.size[1] - round(12 * K))


def _canvas_of(render, ov, panels, out_cfg, lengths, k=None, t=None, sb=None):
    """One canvas frame (RGBA): the render with its overlay on the left, the panels on the right."""
    from PIL import Image
    k = K if k is None else k
    W, H = out_cfg.get("canvas", [1920, 1080])
    cv = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    r = np.asarray(render, np.float32).copy()
    x = np.arange(r.shape[1], dtype=np.float32)
    u = np.clip((r.shape[1] - x) / (EDGE_FADE_PX * k), 0, 1)
    r[..., 3] *= (u * u * (3 - 2 * u))[None, :]     # no hard cut where a close view meets the panels
    if ov and ov.get("title") and ov.get("title_pos") == "bottom":
        # a close view with the caption at the bottom: the render fades out softly round it
        # (the other shots are framed with clear air under the caption)
        x0, y0, x1, y1 = _title_box(ov, r.shape[0], k)[1]
        y = np.arange(r.shape[0], dtype=np.float32)
        m_, ramp = TITLE_FADE[0] * k, TITLE_FADE[1] * k
        dx = np.maximum(np.maximum(x0 - m_ - x, x - x1 - m_), 0)
        dy = np.maximum(np.maximum(y0 - m_ - y, y - y1 - m_), 0)
        f = np.clip(np.hypot(dx[None, :], dy[:, None]) / ramp, 0, 1)
        f = f * f * (3 - 2 * f)
        ta = float(ov.get("title_alpha", 1.0))
        r[..., 3] *= f * ta + (1 - ta)
    cv.alpha_composite(Image.fromarray(r.astype(np.uint8), "RGBA"), (0, 0))
    checks = draw_overlay(cv, ov, lengths, k) if ov else {}
    if panels is not None and ov and ov.get("panel") is not None:
        p = dict(ov["panel"])
        pim = panels.compose(p)
        cv.alpha_composite(pim, (int(out_cfg.get("panel_x", 1400)), 0))
    if ov and ov.get("inset", 0) > 0 and _INSET.get("obj") is not None:
        b = out_cfg["inset_box"]
        A = np.asarray(cv.getchannel("A"), np.float32)[b[1]:b[1] + b[3], b[0]:b[0] + b[2]] / 255
        checks["inset_on_render"] = round(float(A.mean()) * float(ov["inset"]), 3)
        _INSET["obj"].compose(cv, ov["inset"])
    a_cred = 0.0
    if sb is not None and t is not None and sb.get("title_card"):
        a_cred = window_alpha(t, sb.get("credits"))
        if a_cred > 0:
            draw_credits(cv, sb["title_card"], a_cred, out_cfg["credits_at"])
    plate = logo_plate(round(LOGO_SMALL_H * k))
    if plate is not None and a_cred < 0.999:      # small logos on every frame, bottom right; faded
        cv.alpha_composite(_faded(plate, 1 - a_cred), corner_plate_at(plate, W, H))   # out while the
    return cv, checks                             # credits show them


_INSET: dict = {}


def _leader_lengths(names, ent, fdir, out_cfg):
    """One placement (leader direction, length) per label (its key), clear of the render over the
    frames in which it shows (``_choose``), so that it does not change while it is on."""
    from PIL import Image
    per, dir0 = {}, {}
    font = _font(LABEL_PX * K)
    m_ = round(12 * K)
    bounds = (m_, m_, int(out_cfg.get("panel_x", 1400)) - m_, out_cfg.get("canvas", [1920, 1080])[1] - m_)
    for n in names:
        labs = ent[n].get("labels", [])
        if not labs:
            continue
        with Image.open(fdir / f"{n}.png") as im:
            alpha = np.asarray(im.getchannel("A"), np.float32) / 255
        for lb in labs:
            per.setdefault(lb["key"], []).append(_placements(lb, ent[n]["head"], alpha, font, bounds))
            dir0.setdefault(lb["key"], _dir_deg(lb, ent[n]["head"]))
    return {k: _choose(v, dir0[k]) for k, v in per.items()}


def _check_copies(im, folder: Path, name: str):
    """Light and dark check copies (white and GitHub's dark page) for the reviewer."""
    from PIL import Image
    from media_common import save_clean_png
    for bg, tag in (((255, 255, 255, 255), "light"), ((13, 17, 23, 255), "dark")):
        base = Image.new("RGBA", im.size, bg)
        base.alpha_composite(im)
        save_clean_png(base.convert("RGB").resize((im.size[0] // 2, im.size[1] // 2)),
                       folder / f"{name}_{tag}.png")


def _mp4_background(size):
    """The soft light background of fit.mp4 (radial gradient)."""
    from PIL import Image
    W, H = size
    y, x = np.mgrid[0:H, 0:W]
    r = np.hypot((x - W * 0.40) / (0.75 * W), (y - H * 0.48) / (0.75 * H))
    u = np.clip(r, 0, 1)[..., None] ** 1.6
    c0, c1 = np.array(MP4_BG[0], float), np.array(MP4_BG[1], float)
    rgb = (c0 * (1 - u) + c1 * u).astype(np.uint8)
    return Image.fromarray(np.dstack([rgb, np.full((H, W), 255, np.uint8)]), "RGBA")


def _panels_or_none(sb, out=None):
    if not INPUTS.is_file():
        return None
    out = out or _scaled_out(sb, K)
    mot = json.loads(INPUTS.read_text()).get("motion")
    if mot and mot.get("trajectories_mm") and "inset_box" in out:
        _INSET["obj"] = Inset(mot, sb, out["inset_box"])
    sig = json.loads(INPUTS.read_text()).get("signals")
    if not sig:
        return None
    W, H = out.get("canvas", [1920, 1080])
    return Panels(sig, sb, (W - int(out.get("panel_x", 1400)), H))


def finish(a) -> None:
    """Strip metadata from the raw renders, draw the overlays (stills with labels on the full
    canvas with the panels), compose the contact sheet."""
    from PIL import Image, ImageDraw
    from media_common import check_no_metadata, report, save_clean_png

    raw, dst = Path(a.raw), Path(a.out)
    meta = json.loads((raw / "renders.json").read_text())
    ovs = meta.get("labels", {})
    sb = _yaml(STORYBOARD)
    first = next(iter(meta.get("stills", []) + [k["file"] for k in meta.get("sheet", [])]), None)
    if first is not None:
        with Image.open(raw / f"{first}.png") as im0:
            _set_scale(_scale_of(sb, im0.size[0]))
    out_cfg = _scaled_out(sb, K)
    panels = _panels_or_none(sb, out_cfg)

    def made(name):
        im = Image.open(raw / f"{name}.png").convert("RGBA")
        ov = ovs.get(name)
        if not ov or ov.get("panel") is None or im.size[1] != out_cfg.get("canvas", [1920, 1080])[1]:
            return im
        alpha = np.asarray(im.getchannel("A"), np.float32) / 255
        m_ = round(12 * K)
        bounds = (m_, m_, int(out_cfg.get("panel_x", 1400)) - m_, im.size[1] - m_)
        lengths = {lb["key"]: _choose([_placements(lb, ov["head"], alpha, _font(LABEL_PX * K), bounds)],
                                      _dir_deg(lb, ov["head"])) for lb in ov["labels"]}
        cv, _ = _canvas_of(im, ov, panels, out_cfg, lengths)
        return cv
    for name in meta.get("stills", []):
        im = made(name)
        save_clean_png(im, dst / f"{name}.png")
        check_no_metadata(dst / f"{name}.png")
        report(dst / f"{name}.png")
        _check_copies(im, raw / "check", name)
    keys = meta.get("sheet", [])
    if keys:
        ims = [made(k["file"]) for k in keys]
        ims = [im.resize((im.size[0] // 2, im.size[1] // 2)) for im in ims]
        w, h = ims[0].size
        cols = 3
        rows = (len(ims) + cols - 1) // cols
        cap = 44
        sheet = Image.new("RGBA", (cols * w, rows * (h + cap)), (255, 255, 255, 255))
        d = ImageDraw.Draw(sheet)
        font = _font(22)
        for n, (im, k) in enumerate(zip(ims, keys)):
            x, y = (n % cols) * w, (n // cols) * (h + cap)
            sheet.alpha_composite(im, (x, y + cap))
            d.text((x + 14, y + 10), f"{k['t']:.1f} s  {k['label']}", fill=(31, 35, 40), font=font)
            d.rectangle([x, y, x + w - 1, y + h + cap - 1], outline=(216, 220, 224))
        save_clean_png(sheet.convert("RGB"), dst / "contact_sheet.png")
        check_no_metadata(dst / "contact_sheet.png")
        report(dst / "contact_sheet.png")


def save_webp(frames, path: Path, fps: float, quality: int, alpha_quality: int = 100,
              hold_last_s: float = 0.0) -> None:
    """Animated WebP (lossy, lossy alpha, looping, no metadata); the encoder settings of
    ``media_common.save_webp`` take about 5 s per frame at this size, these about 0.05 s, and
    the alpha channel, lossless there, is most of the size of a moving transparent scene."""
    frames = [f.copy() for f in frames]
    for f in frames:
        f.info = {}
    dur = [round(1000 / fps)] * len(frames)
    dur[-1] += round(1000 * hold_last_s)
    path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(path, "WEBP", save_all=True, append_images=frames[1:], duration=dur, loop=0,
                   lossless=False, quality=quality, alpha_quality=alpha_quality, method=4,
                   kmax=WEBP_KMAX, minimize_size=False,
                   allow_mixed=False, exif=b"", xmp=b"", icc_profile=None)


def frames(a) -> None:
    """Compose every animation frame (render, overlay, panels), then ``docs/media/fit.mp4`` (light
    background, H.264, ``mp4_width``), ``docs/media/fit.webp`` (transparent, every n-th frame,
    ``webp_width``) and ``docs/media/fit_still.png`` (poster frame), each within its size limit,
    with light and dark check copies."""
    import subprocess
    from PIL import Image
    from media_common import MB, MEDIA, check_no_metadata, need, report, save_clean_png

    fdir = Path(a.frames)
    doc = json.loads((fdir / "labels.json").read_text())
    fps, ent = doc["fps"], doc["frames"]
    names = sorted(ent)
    idx = {n: int(n.split("_")[1]) for n in names}
    sb = _yaml(STORYBOARD)
    with Image.open(fdir / f"{names[0]}.png") as im0:
        _set_scale(_scale_of(sb, im0.size[0]))
    out_cfg = _scaled_out(sb, K)
    if getattr(a, "mp4_width", None):
        out_cfg["mp4_widths"] = [int(a.mp4_width)]
    if getattr(a, "webp_width", None):
        out_cfg["webp_widths"] = [int(a.webp_width)]
    print(f"canvas {out_cfg['canvas'][0]} x {out_cfg['canvas'][1]} px (scale {K:.3f})")
    panels = _panels_or_none(sb, out_cfg)
    lengths = _leader_lengths(names, ent, fdir, out_cfg)
    W, H = out_cfg.get("canvas", [1920, 1080])
    build = fdir.parent
    comp = build / "composed"
    comp.mkdir(exist_ok=True)
    checks = {}
    for n in names:
        ov = ent[n]
        if ov.get("panel") is not None:
            m = {s["id"]: s for s in sb["shots"]}["motion"]
            ov["panel"]["tt"] = idx[n] / fps - m["start"]
        with Image.open(fdir / f"{n}.png") as r:
            cv, ck = _canvas_of(r.convert("RGBA"), ov, panels, out_cfg, lengths, t=idx[n] / fps, sb=sb)
        cv.save(comp / f"{n}.png", compress_level=1)
        checks[n] = ck
    bad = {n: c for n, c in checks.items() if c.get("text_overlaps") or c.get("text_on_dot") or c.get("leader_crossings")
           or c.get("title_on_label") or c.get("title_on_render", 0) > COVER_MAX or c.get("label_on_render", 0) > COVER_MAX
           or c.get("inset_on_render", 0) > COVER_MAX}
    most = max((c.get("labels", 0) for c in checks.values()), default=0)
    print(f"{len(names)} frames at {fps:g} fps; at most {most} labels at once; frames with overlapping "
          f"texts, a text on a dot, crossing leaders or a text over the render: {len(bad)}"
          + (f" (first {sorted(bad)[:6]})" if bad else ""))

    # the title card before the first frame: held, then cross-faded into it (title_card)
    tc = sb.get("title_card")
    intro = []
    if tc:
        card = title_card((W, H), tc)
        plate = logo_plate(round(LOGO_SMALL_H * K))
        with Image.open(comp / f"{names[0]}.png") as c0:
            first = c0.convert("RGBA")
        n_hold, n_fade = round(float(tc["hold_s"]) * fps), round(float(tc["fade_s"]) * fps)
        for j in range(n_hold + n_fade):
            u = float(np.clip((j - n_hold + 1) / (n_fade + 1), 0, 1))
            u = u * u * (3 - 2 * u)
            f = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            f.alpha_composite(_faded(card, 1 - u))
            f.alpha_composite(_faded(first, u))
            if plate is not None and u < 1:
                f.alpha_composite(_faded(plate, 1 - u), corner_plate_at(plate, W, H))
            p_ = comp / f"intro_{j:04d}.png"
            f.save(p_, compress_level=1)
            intro.append(p_)
        print(f"title card: {len(intro)} frames")

    ffmpeg = need("ffmpeg")
    bg = _mp4_background((W, H))
    mp4 = MEDIA / "fit.mp4"
    limit = float(out_cfg.get("mp4_limit_mb", 4)) * MB
    mp4_widths = [int(w) for w in out_cfg.get("mp4_widths", [out_cfg.get("mp4_width", 1280)])]
    crf0, crf_max = int(out_cfg.get("mp4_crf", 24)), int(out_cfg.get("mp4_crf_max", 30))
    preset = str(out_cfg.get("mp4_preset", "slow"))
    # the largest width first, the quality (crf) lowered in steps down to crf_max, then the next width
    steps = [(w, c) for w in mp4_widths for c in range(crf0, crf_max + 1, 2)]
    for mw, crf in steps:
        mh = round(H * mw / W / 2) * 2
        proc = subprocess.Popen([ffmpeg, "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                 "-s", f"{mw}x{mh}", "-r", f"{fps:g}", "-i", "-", "-c:v", "libx264",
                                 "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p",
                                 "-movflags", "+faststart", "-map_metadata", "-1", str(mp4)],
                                stdin=subprocess.PIPE)
        for p_ in intro + [comp / f"{n}.png" for n in names]:
            with Image.open(p_) as c:
                f = bg.copy()
                f.alpha_composite(c)
            fr = f.convert("RGB")
            if fr.size != (mw, mh):
                fr = fr.resize((mw, mh), Image.Resampling.LANCZOS)
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise SystemExit("ffmpeg failed")
        if mp4.stat().st_size <= limit:
            break
        print(f"fit.mp4 at {mw} px, crf {crf}: {mp4.stat().st_size / MB:.2f} MB, above the limit")
    print(f"fit.mp4 {mw} px, crf {crf}, preset {preset}")
    report(mp4, int(limit))

    every = (max(1, round(fps / float(out_cfg["webp_fps"]))) if "webp_fps" in out_cfg
             else max(1, round(out_cfg.get("webp_every", 2) * (fps / 30))))
    widths = [int(w) for w in out_cfg.get("webp_widths", [out_cfg.get("webp_width", 960)])]
    still_j = round(float(out_cfg.get("still_t", 21.0)) * fps)
    webp, still, chk = [], None, {}
    check_at = {round(t * fps) for t in out_cfg.get("check_t", [])}
    for i, n in enumerate(names):
        if i % every and idx[n] not in check_at and not (still is None and idx[n] >= still_j):
            continue
        with Image.open(comp / f"{n}.png") as c:
            im = c.convert("RGBA")
        if i % every == 0:
            webp.append(n)
        if still is None and idx[n] >= still_j:
            still = im.copy()
        if idx[n] in check_at:
            chk[n] = im.copy()
    wlimit = float(out_cfg.get("webp_limit_mb", 6)) * MB
    out = MEDIA / "fit.webp"
    q0 = int(out_cfg.get("webp_quality", 80))
    # the width first (README size), then the quality, until the file is within the limit
    steps = [(w, q0) for w in widths] + [(widths[-1], q) for q in (64, 56, 48) if q < q0]
    for ww, q in steps:
        wh = round(H * ww / W)
        small = []
        for p_ in intro[::every] + [comp / f"{n}.png" for n in webp]:
            with Image.open(p_) as c:
                small.append(c.convert("RGBA").resize((ww, wh), Image.Resampling.LANCZOS))
        save_webp(small, out, fps / every, q, int(out_cfg.get("webp_alpha_quality", 100)),
                  float(out_cfg.get("webp_hold_last_s", 0)))
        if out.stat().st_size <= wlimit:
            break
        print(f"fit.webp at {ww} px, quality {q}: {out.stat().st_size / MB:.2f} MB, above the limit")
    webp = small
    print(f"fit.webp {ww} px, {fps / every:g} fps, quality {q}, alpha quality {out_cfg.get('webp_alpha_quality', 100)}")
    report(out, int(wlimit))
    sw = int(getattr(a, "still_width", None) or out_cfg.get("still_width") or W)
    st = still.resize((sw, round(H * sw / W)), Image.Resampling.LANCZOS)
    save_clean_png(st, MEDIA / "fit_still.png")
    check_no_metadata(MEDIA / "fit_still.png")
    report(MEDIA / "fit_still.png")
    cdir = build / "check"
    cdir.mkdir(exist_ok=True)
    _check_copies(st, cdir, "fit_still")
    for n, im in chk.items():
        _check_copies(im, cdir, n)
    if intro:
        with Image.open(intro[0]) as c:
            _check_copies(c.convert("RGBA"), cdir, "title_card")
    for tag, bgc in (("light", (255, 255, 255, 255)), ("dark", (13, 17, 23, 255))):
        sel = webp[:: max(1, len(webp) // 12)][:12]
        w2, h2 = sel[0].size
        sheet = Image.new("RGBA", (3 * w2, 4 * h2), bgc)
        for m_, f in enumerate(sel):
            sheet.alpha_composite(f, ((m_ % 3) * w2, (m_ // 3) * h2))
        save_clean_png(sheet.convert("RGB"), cdir / f"webp_frames_{tag}.png")
    (build / "frames_report.json").write_text(json.dumps(
        {"frames": len(names), "fps": fps, "max_labels_at_once": most,
         "frames_with_label_problems": {n: checks[n] for n in sorted(bad)},
         "webp_frames": len(webp), "webp_bytes": out.stat().st_size, "webp_width": ww, "webp_quality": q,
         "webp_fps": fps / every, "mp4_bytes": mp4.stat().st_size, "mp4_width": mw,
         "mp4_crf": crf, "canvas": [W, H], "still_width": sw}, indent=1))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("prepare")
    p.add_argument("--allow-stale", action="store_true",
                   help="read the pinned snapshot although the analysis code changed since its "
                   "freeze (values are read, never recomputed)")
    p.add_argument("--no-motion", action="store_true", help="skip the store (picking only)")
    p.add_argument("--out")
    f = sp.add_parser("finish")
    f.add_argument("--raw", required=True)
    f.add_argument("--out", required=True)
    g = sp.add_parser("frames")
    g.add_argument("--frames", required=True, help="folder of the rendered frames and labels.json")
    g.add_argument("--mp4-width", type=int, help="width of fit.mp4 (px; default: output.mp4_widths)")
    g.add_argument("--webp-width", type=int, help="width of fit.webp (px; default: output.webp_widths)")
    g.add_argument("--still-width", type=int, help="width of fit_still.png (px; default: the canvas)")
    sp.add_parser("fetch-assets")
    a = ap.parse_args()
    if a.cmd == "prepare":
        prepare(a)
    elif a.cmd == "finish":
        finish(a)
    elif a.cmd == "frames":
        frames(a)
    else:
        fetch_head_assets()


if __name__ == "__main__":
    main()
