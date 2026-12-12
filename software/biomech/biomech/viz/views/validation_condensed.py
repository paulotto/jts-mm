# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Condensed systems-paper figures (IEEE Sensors, about eight main figures; 2026-11-05).

Each view composes panels of existing views into one figure for the paper; the originals stay
unchanged (supporting / supplement items and gallery forms):

* ``val_marking_combined`` -- the point-marking result in one figure: per-landmark distance
  error (``val_marking_accuracy`` (d)), its error budget (``val_budget`` (a)) and the frame
  errors from the marks vs from motion (``val_marking_frames``);
* ``val_motion_agreement`` -- the motion agreement in one figure: per-frame disagreement in
  own vs aligned frames (``val_kin_error_ecdf``), the motion error budget (``val_budget`` (b))
  and the cycle-feature biases against the bounds (``val_kin_agreement``);
* ``val_sync_combined`` -- the clock link in one figure: phase lane and calibration-tool
  visibility with its edges (``val_sync_overview`` (a)), the CT speed of both systems in the
  start window (``val_sync_windows``) and the residual lag over the take (``val_sync_lag``).

Tables that replace hand-built tables of the draft:

* ``val_table_integrity`` -- recording integrity per comparison take, from what the store keeps
  (dropped camera frames, frame-to-trigger assignment drift, valid poses of both systems);
* ``val_table_emg_bench`` -- the sEMG front end on the bench per channel (B1 impedance scale,
  B2 shorted-input noise; ``hardware/bench/tables``, read like the ``bench:`` numbers);
* ``val_table_fitness`` -- fitness for purpose in one table: the dataset's hinge models on both
  systems, the camera-free opening and the dataset's sampling chain, per participant + mean.
"""

from __future__ import annotations

import dataclasses
from typing import Any

import numpy as np

import pandas as pd

from biomech.viz.caption import CaptionSpec, attach
from biomech.viz.spec import Column, FigureSpec, Panel, TableSpec
from biomech.viz.views import vocab as V
from biomech.viz.views.registry import ViewRequest, register
from biomech.viz.views.validation import _empty, _pid, _table, _who, n_text

G = {"group": "validation", "domain": "validation"}


def _cap(spec: Any) -> dict[str, Any]:
    """The caption parts of a built view (``attach`` keeps them in ``meta["caption"]``)."""
    return dict((getattr(spec, "meta", None) or {}).get("caption") or {})


def _letter(panels: list[Panel]) -> None:
    """(a), (b), ... in order, over whatever letter or title the source view gave."""
    for i, p in enumerate(panels):
        _, t = p.heading()
        p.title, p.tag = f"({chr(97 + i)}) {t}", ""


def _panel(spec: Any, start: str) -> Panel | None:
    """The panel of ``spec`` whose title (without its letter) starts with ``start``."""
    for p in getattr(spec, "panels", []):
        if p.heading()[1].startswith(start):
            return p
    return None


def _rows_from(dst: Panel | None, src: Panel | None) -> None:
    """Give ``dst`` the row labels of ``src`` (the source views share them across a row)."""
    if dst is not None and src is not None and src.y.ticklabels:
        dst.y.ticks, dst.y.ticklabels = list(src.y.ticks), list(src.y.ticklabels)


def _keys_from(dst: Panel | None, src: Panel | None) -> None:
    """Legend-only copies of ``src``'s legend entries on ``dst`` (its legend below)."""
    from biomech.viz.spec import Series

    if dst is None or src is None:
        return
    have = {s.label for s in dst.legend_entries()}         # never a key twice
    dst.series += [Series(s.kind, x=np.array([np.nan]), y=np.array([np.nan]), role=s.role,
                          style=dict(s.style), label=s.label) for s in src.legend_entries()
                   if s.label not in have]
    dst.legend = "below"


def _sources(*specs: Any) -> list[str]:
    return sorted({s for sp in specs for s in (getattr(sp, "sources", None) or [])})


@register("val_marking_combined", "dashboard", "Point marking in one figure", **G)
def marking_combined(req: ViewRequest) -> FigureSpec:
    """Point marking for the paper: (a) distance error per landmark with the reference noise,
    (b) its error budget per participant, (c, d) the frame errors from the marked points next
    to those estimated from motion."""
    from biomech.viz.views.validation import marking_accuracy, marking_frames
    from biomech.viz.views.validation_part_i import val_budget

    fid, title = "val_marking_combined", "Point marking: accuracy, budget and frames"
    acc, frm = marking_accuracy(req), marking_frames(req)
    bud = val_budget(req)
    a = _panel(acc, "|e|")
    b = _panel(bud, "Point marking")
    c, d = _panel(frm, "Frame angle"), _panel(frm, "Frame origin")
    _rows_from(a, _panel(acc, "Anterior"))           # (d) of the source shares (a)'s rows
    _rows_from(d, c)
    if a is not None:
        a.title = "Landmark distance"            # |e| was not defined in the figure
    if b is not None:
        b.title = "Error budget of the points"
    panels = [p for p in (a, b, c, d) if p is not None]
    if not panels:
        return _empty(fid, title, "no point-marking results")
    if a is not None:
        a.height = 1.0
    if b is not None:
        b.height = 1.0
    for p in (c, d):
        if p is not None:
            p.height = 0.5
    _letter(panels)
    spec = FigureSpec(fid, title, panels, rows=2, cols=2, width="text", height_in=2.3,
                      sources=_sources(acc, frm, bud))
    ca, cf, cb = _cap(acc), _cap(frm), _cap(bud)
    marks = [("black markers with whiskers (a)", "distance between the JTS-MM and the Qualisys "
                                                 "landmark with its 95 % CI"),
             ("grey markers (a)", "σ_Q of the Qualisys landmark (marker noise and tip SE)"),
             ("wide bar / narrow bar / black marker (b)", "observed difference / JTS-MM part / "
                                                          "Qualisys part "
                                                          "(σ_obs² = σ_JTS² + σ_Q²)"),
             ("black / grey markers (c, d)", "frame difference from the marked points (with its 95 % "
                                             "CI) / the constant frame offset estimated from "
                                             "motion"),
             ("circle / square", "T1 / T2")]
    return attach(spec, CaptionSpec(
        "point marking of JTS-MM against Qualisys: (a) distance of each JTS-MM landmark from "
        "the Qualisys landmark after the motion-based body registration (rows: L1–L3 / U1–U3 "
        "lower / upper incisor, left and right molar; TMJ L / R the condyles, '(head)' marked "
        "on the head piece); (b) the error budget of the teeth and condyle points; (c) rotation "
        "and (d) origin distance of the anatomical frames built from the marks, next to the "
        "frame offset found independently from the motion data; the differences along the "
        "anatomical axes are in the supplementary marking figure",
        marks, ca.get("n") or cf.get("n") or "",
        statistic="; ".join(x for x in (ca.get("statistic"), cb.get("statistic"),
                                          cf.get("statistic")) if x),
        evidence=ca.get("evidence") or cf.get("evidence") or "",
        notes=list(dict.fromkeys((ca.get("notes") or []) + (cf.get("notes") or [])))))


MOTION_FORMS = ("full", "features")


@register("val_motion_agreement", "dashboard", "Motion agreement in one figure",
          choices={"form": MOTION_FORMS}, form="full", **G)
def motion_agreement(req: ViewRequest) -> FigureSpec:
    """Motion agreement for the paper: (a, b) per-frame disagreement in own vs aligned frames,
    (c) the motion error budget, (d–f) cycle-feature biases against the application bounds.
    Form ``features`` (Sensors supplement, 2026-12-11): the cycle-feature biases alone, as
    (a–c), since the other panels are in the main text and the budget figure."""
    from biomech.viz.views.validation import kin_agreement
    from biomech.viz.views.validation_gallery import kin_error_ecdf
    from biomech.viz.views.validation_part_i import val_budget

    fid, title = "val_motion_agreement", "Motion agreement: frames, budget and cycle features"
    features = req.options.get("form", "full") == "features"
    # the sources in their default forms (this view's own form is not theirs)
    sub = dataclasses.replace(req, options={k: v for k, v in req.options.items()
                                            if k != "form"})
    ec, bud, ag = kin_error_ecdf(sub), val_budget(sub), kin_agreement(sub)
    mb = _panel(bud, "Motion: incisor")
    _keys_from(mb, _panel(bud, "Point marking"))     # the budget legend sits on its (a)
    if mb is not None:
        mb.title = "Error budget, motion"             # one line at a third of the width
    top = [] if features else \
        [p for p in (_panel(ec, "Incisor"), _panel(ec, "Rotation"), mb) if p is not None]
    low = list(getattr(ag, "panels", []))[:3]
    panels = top + low
    if not panels:
        return _empty(fid, title, "no motion-agreement results")
    for p in top:
        p.height = 1.0
    for p in low:
        p.height = 0.9
        p.legend = "none"
    if features:                                 # the tasks by their full names (2026-12-11)
        full = {V.phase_label(t, short=True): V.phase_label(t) for t in V.TASKS}
        for p in low:
            if p.y.ticklabels:
                p.y.ticklabels = [" ".join(full.get(w, w) for w in str(t).split(" "))
                                  for t in p.y.ticklabels]
        # the same rows in every panel: named once, under (a), so the panels keep their width
        if len(low) > 1 and all(p.y.ticklabels == low[0].y.ticklabels
                                and p.y.ticks == low[0].y.ticks for p in low[1:]):
            for p in low[1:]:
                p.y.ticklabels = [""] * len(p.y.ticklabels or [])
    _letter(panels)
    spec = FigureSpec(fid, title, panels, rows=int(np.ceil(len(panels) / 3)), cols=3,
                      width="text", height_in=1.55, sources=_sources(ec, bud, ag))
    ce, cg, cb = _cap(ec), _cap(ag), _cap(bud)
    marks = [("steps (a, b)", "share of frames at or below a disagreement; color: frame form "
                              "(orange own frames, green frames aligned); line style: "
                              "participant (solid T1, dashed T2)"),
             ("wide bar / narrow bar / black marker (c)", "observed difference / JTS-MM part / "
                                                          "Qualisys part, at rest and in the "
                                                          "tasks"),
             ("markers with whiskers (d–f)", "bias JTS-MM − Qualisys with its 95 % CI, frames "
                                             "aligned; rows: participant, task and number of "
                                             "cycles; arrow with value: a CI end beyond the "
                                             "axis"),
             ("dashed lines", "application bound (2 mm, 1.2°)"),
             ("circle / square", "T1 / T2")]
    if features:
        return attach(spec, CaptionSpec(
            "bias of the cycle features cycle amplitude, incisor excursion and rotation "
            "excursion of JTS-MM against Qualisys in the movement tasks, frames aligned",
            [("markers with whiskers (a–c)", "bias JTS-MM − Qualisys with its 95 % CI; rows: "
                                             "participant, task and number of cycles; arrow "
                                             "with value: a CI end beyond the axis"),
             marks[3], marks[4]],
            cg.get("n") or "", statistic=cg.get("statistic") or "",
            evidence=cg.get("evidence") or "", notes=list(cg.get("notes") or [])))
    return attach(spec, CaptionSpec(
        "agreement of the jaw-in-head motion of JTS-MM and Qualisys in the movement tasks: "
        "(a, b) per-frame incisor and rotation disagreement, each system in its own anatomical "
        "frames and after the constant frame alignment (leave-one-task-out); (c) the error "
        "budget of the incisor and condyle motion split into the Qualisys and the JTS-MM part "
        "(the rotation budget is given in the Supplementary Material); (d–f) bias of the cycle "
        "features task "
        "amplitude, incisor excursion and rotation excursion, frames aligned",
        marks, ce.get("n") or cg.get("n") or "",
        statistic="; ".join(x for x in (cg.get("statistic"), cb.get("statistic")) if x),
        evidence=cg.get("evidence") or ce.get("evidence") or "",
        notes=list(dict.fromkeys((cg.get("notes") or []) + (ce.get("notes") or [])))))


SYNC_FORMS = ("both_lag", "one_take", "no_lag")


def _break_gaps(s: Any, factor: float = 4.0) -> Any:
    """A line series with NaN at every gap longer than ``factor`` times the median sample
    interval, so the line is not drawn straight across the frames where the body was not
    visible (Sensors supplement, 2026-12-11)."""
    x = np.asarray(s.x, float)
    y = np.asarray(s.y, float)
    if x.size < 3:
        return s
    dt = np.diff(x)
    med = float(np.median(dt[dt > 0])) if np.any(dt > 0) else 0.0
    cut = np.flatnonzero(dt > factor * med) if med > 0 else np.array([], int)
    if not cut.size:
        return s
    xs = np.insert(x, cut + 1, np.nan)
    ys = np.insert(y, cut + 1, np.nan)
    return dataclasses.replace(s, x=xs, y=ys)


@register("val_sync_combined", "dashboard", "Clock link in one figure", params=("pid",),
          choices={"form": SYNC_FORMS}, form="both_lag", **G)
def sync_combined(req: ViewRequest) -> FigureSpec:
    """The clock link for the paper: phase lane and CT visibility with its edges, the CT
    angular speed of both systems in the start window after the clock fit (the example take
    ``pid``), and the residual lag of sliding windows over the take -- form ``both_lag``
    (default, 2026-11-05): of both takes on one axis (marker shape = participant), since the
    takes differ in the pre-specified clock checks; ``one_take``: of the example take only;
    ``no_lag`` (Sensors supplement, 2026-12-11): without the residual lag, which the main-text
    time-base figure (``val_timebase`` (d)) shows, and with a time axis under (a)."""
    from biomech.viz.views import registry as R
    from biomech.viz.views.validation import sync_lag, sync_overview, sync_windows

    fid, title = "val_sync_combined", "Two systems on one clock"
    ctx = req.ctx
    pid = _pid(req)
    if pid is None:
        return _empty(fid, title, "no participants")
    form = req.options.get("form", "both_lag")
    ov, wn, lg = sync_overview(req), sync_windows(req), sync_lag(req)
    lane = next((p for p in ov.panels if not p.heading()[1] and not p.title), None)
    vis = _panel(ov, "CT visible")
    om = next((p for p in wn.panels if p.y.label == "|ω|"), None)
    rl = None if form == "no_lag" else \
        next((p for p in lg.panels if p.title.startswith("(a)")), None)
    if vis is None and om is None and rl is None:
        return _empty(fid, title, f"no sync results for {_who(ctx, pid)}")
    if vis is not None:
        vis.title, vis.height = "Pointer visible, with the detected edges", 0.75
        if form == "no_lag":                      # its own time axis (the lane's has no label)
            vis.x.label, vis.x.unit = "Time in take", "\\second"
    if om is not None:
        om.title, om.legend, om.height = "Pointer speed in the start window", "below", 0.6
        om.sharex = None
        if form == "no_lag":                      # Sensors supplement, 2026-12-11
            om.x.label = "Time from the window start"
            om.series = [_break_gaps(s) if s.kind == "line" else s for s in om.series]
    if form == "no_lag" and lane is not None:
        from biomech.viz.views import blocks as B
        from biomech.viz.views.validation import _arrays, _spans, _sync_spans

        k = _arrays(ctx, "ref_kinematics", pid)
        if k:                                     # the tasks by their full names (2026-12-11)
            new = B.phase_lane(_spans(k), extra=_sync_spans(k), full_tasks=True)
            lane.series = new.series
        # no tick marks on the lane (an empty tick list draws pgfplots' default ticks): one
        # tick below the lane's range, unlabeled
        lane.y = dataclasses.replace(lane.y, lim=(0.0, 1.0), ticks=[-1.0], ticklabels=[""])
    others = [q for q in sorted(ctx.pids()) if q != pid] if form == "both_lag" else []
    if rl is not None:
        rl.title, rl.legend, rl.height = "Residual lag over the take", "below", 0.6
        if others:
            # the angular-speed lag (black in the one-take form) in the take's colour, the
            # pose lag grey; marker shape = participant as everywhere (X1)
            def take(series: list, j: int, who: str) -> list:
                out = []
                for s in series:
                    if s.kind not in ("errorbar", "scatter"):
                        continue
                    role = f"participant:{j}" if s.role == "accent" else s.role
                    out.append(dataclasses.replace(
                        s, role=role, label=f"{s.label}, {who}" if s.label else None))
                return out

            keep = [s for s in rl.series if s.kind not in ("errorbar", "scatter")]
            rl.series = take(rl.series, 0, _who(ctx, pid)) + keep
            for j, q in enumerate(others, start=1):
                lq = R.build("val_sync_lag", R.request(ctx, "val_sync_lag", pid=q))
                src = next((p for p in lq.panels if p.title.startswith("(a)")), None)
                rl.series += take(src.series if src is not None else [], j, _who(ctx, q))
            rl.title = "Residual lag over the take, both takes"
    lettered = [p for p in (vis, om, rl) if p is not None]
    _letter(lettered)
    panels = ([lane] if lane is not None else []) + lettered
    spec = FigureSpec(fid, title, panels, rows=len(panels), cols=1, width="text",
                      height_in=1.35, sources=_sources(ov, wn, lg),
                      perspective=f"{_who(ctx, pid)}, comparison take", meta={"pid": pid})
    both = bool(others) and rl is not None
    ex = _who(ctx, pid)
    rest = ", ".join(_who(ctx, q) for q in others)
    co = _cap(ov)
    marks = [("lane", "recorded phases, sync windows outlined; L1–L3 / U1–U3: lower / upper "
                      "landmark holds, TMJ L / R: condyle holds"),
             ("thick bars (a)", "calibration tool (CT) visible in JTS-MM (blue, top) and "
                                "Qualisys (black, bottom) on the master clock"),
             ("up / down triangles (a)", "rising / falling visibility edges (rises drawn "
                                         "above falls)"),
             ("lines (b)", "CT angular speed of both systems after the clock fit (solid "
                           "JTS-MM, dashed Qualisys)"),
             ("markers with whiskers (c)", "lag of sliding 15-s windows minus the fitted affine "
                                           "clock (± SE), "
                                           + (f"from the angular speed vermillion circles {ex}, "
                                              f"sky-blue squares {rest}; grey from the registered "
                                              "poses (circle / square by take)" if both else
                                              "black from the angular speed, grey from the "
                                              "registered poses") + "; flat = the clock model "
                                           "holds"),
             ("dashed horizontal line (c)", "the fitted clock (zero residual lag)")]
    if rl is None:                               # form no_lag: no (c)
        marks = marks[:4]
    return attach(spec, CaptionSpec(
        "how JTS-MM and Qualisys share one clock without a hardware sync line: the calibration "
        "tool is waved in view of both systems at the start and the end of the take, and an "
        "affine clock (offset and drift) is fitted to its motion; the edge-matched coarse "
        "initialization is in the supplementary sync figure"
        + (f". (a, b) show the example take {ex}; the raw sync signals of {rest} are in the "
           f"supplement; (c) shows both takes" if both else ""),
        marks, (f"(a, b) {ex}; (c) {ex} and {rest}, comparison takes" if both
                else f"{_who(ctx, pid)}, comparison take"),
        statistic="raw signals of one take, no summary" + (
            "; lag per 15-s window with its standard error" if rl is not None else ""),
        evidence=co.get("evidence") or "", notes=co.get("notes") or []))


# -- Sensors revision (2026-11-19): one figure per research question ----------------------------
MOVEMENT_TASKS = ("open_close", "protrusion_retrusion", "left_right", "chewing", "free_motion")


def _lag_lanes(req: ViewRequest) -> Panel | None:
    """The residual lag of both comparison takes in one panel, one lane per take (2026-12-07;
    both takes on one axis overprinted at a quarter of the text width): the lag of sliding
    windows (``ref_sync:sliding_lag``) from the angular speed in the take's colour and from
    the registered poses in grey, with its standard error, the movement tasks of the take
    (``ref_sync:heldout``) shaded, the example take on top. The lanes share the time axis
    (seconds from the take's first window) and the scale. The second lane is drawn below the
    first by a constant offset, and both carry the same tick labels."""
    from biomech.viz.spec import Axis, Series
    from biomech.viz.views.validation import MSEC, SEC, pmark

    ctx = req.ctx
    pid = _pid(req)
    if pid is None:
        return None
    pids = sorted(ctx.pids())
    takes = []
    for q in [pid] + [x for x in pids if x != pid]:
        sl = _table(ctx, "ref_sync", "sliding_lag", [q])
        if sl.empty:
            continue
        sl = sl[sl["ok"]] if "ok" in sl else sl
        hd = _table(ctx, "ref_sync", "heldout", [q])
        iv = (hd[hd["interval"].isin(MOVEMENT_TASKS)].drop_duplicates("interval")
              if not hd.empty else hd)
        takes.append((q, sl, iv))
    if not takes:
        return None

    def se(d: pd.DataFrame) -> np.ndarray:
        return d.get("se_ms", pd.Series(0.0, index=d.index)).to_numpy(float)

    lo = min(float((d["resid_ms"].to_numpy(float) - se(d)).min()) for _, d, _ in takes)
    hi = max(float((d["resid_ms"].to_numpy(float) + se(d)).max()) for _, d, _ in takes)
    lo, hi = 5.0 * np.floor((lo - 1.0) / 5.0), 5.0 * np.ceil((hi + 1.0) / 5.0)
    pitch = (hi - lo) + 4.0                          # distance of the lanes' zero lines (ms)
    p = Panel("Residual lag to Qualisys", Axis("Time in take", SEC), Axis("Residual lag", MSEC),
              [], legend="below")
    marks: list[Series] = []
    ticks: list[float] = []
    labels: list[str] = []
    for j, (q, sl, iv) in enumerate(takes):
        off = -pitch * j
        t0 = float(sl["t_centre_s"].min())
        for k, (a, b) in enumerate(zip(iv["t0_s"].to_numpy(float) - t0,
                                       iv["t1_s"].to_numpy(float) - t0) if len(iv) else ()):
            p.series.append(Series(
                "fill", x=np.array([a, b, b, a]), y=off + np.array([lo, lo, hi, hi]),
                role="faint", style={"alpha": 0.55, "edge": False},
                label="movement tasks" if j == 0 and k == 0 else None))
        mk = pmark(pids.index(q))
        # the poses have no key (it would show one participant's marker): the caption says
        # gray with the participant's marker (2026-12-11)
        for body, role, lab in (("pose", "context", None),
                                ("joint", f"participant:{j}",
                                 f"angular speed, {_who(ctx, q)}")):
            d = sl[sl["body"] == body]
            if d.empty:
                continue
            y = off + d["resid_ms"].to_numpy(float)
            marks.append(Series("errorbar", d["t_centre_s"].to_numpy(float) - t0, y,
                                y2=y + se(d), ylo=y - se(d), role=role, label=lab,
                                style={"ms": mk, "marker": mk, "size": 0.8}))
        t = np.arange(10.0 * np.ceil(lo / 10.0), hi - 1.0, 10.0)
        ticks += list(off + t)
        labels += [f"{v:g}" for v in t]
        marks.append(Series("text", x=np.array([0.0]), y=np.array([off + hi - 0.12 * (hi - lo)]),
                            text=[_who(ctx, q)], style={"anchor": "right", "color": "ink"}))
    zeros = np.array([-pitch * j for j in range(len(takes))])
    p.series.append(Series("hline", y=zeros, role="reference"))
    p.series += marks
    order = np.argsort(ticks)
    p.y.ticks = [float(ticks[i]) for i in order]
    p.y.ticklabels = [labels[i] for i in order]
    p.y.lim = (float(zeros[-1] + lo), float(hi))
    return p


@register("val_timebase", "dashboard", "The time base in one figure", params=("pid",), **G)
def timebase(req: ViewRequest) -> FigureSpec:
    """RQ1 of the systems paper in one row: (a) the deviation of the regular frame intervals
    from their median (``val_frame_intervals`` (b)), (b, c) the frame-trigger association
    under drop bursts and under time-stamp and trigger jitter (``val_assoc_faults``; the
    faults that never caused a wrong assignment are reported in the text), (d) the residual
    lag of both takes to Qualisys over the take, one lane per take (:func:`_lag_lanes`; the
    single-axis form stays in ``val_sync_combined`` (c))."""
    from biomech.viz.spec import Series
    from biomech.viz.views.acquisition_j14 import val_assoc_faults
    from biomech.viz.views.validation_r8 import val_frame_intervals

    fid, title = "val_timebase", "The time base"
    fi, af, sc = val_frame_intervals(req), val_assoc_faults(req), sync_combined(req)
    a = _panel(fi, "Trigger jitter")
    b = _panel(af, "Drop bursts")
    c = _panel(af, "Frame timestamp jitter")
    tj = _panel(af, "Trigger time jitter")
    d = _lag_lanes(req)
    if b is not None:
        # the unassigned share of the drop bursts stays below 1 % (dropped frames never reach
        # the host), so its grey line lies on the axis: keyed under (c), where it shows
        for s in b.series:
            if s.kind == "line" and s.role == "accent":
                s.label = "wrong trigger"
            elif s.kind == "line":
                s.label = None
    if c is not None and tj is not None:
        # both jitters share the axis (SD in ms): time-stamp jitter circles (as drawn), trigger
        # jitter triangles; the legend of (b) explains the black line, that of (c) the grey one
        for s in c.series:                 # keys on the markers, so the legend shows them
            if s.role == "accent" and s.kind in ("line", "scatter"):
                s.label = "frame timestamps" if s.kind == "scatter" else None
            elif s.kind == "line":
                s.label = "unassigned"
        for s in tj.series:
            if s.kind in ("line", "scatter") and s.role == "accent":
                c.series.append(dataclasses.replace(
                    s, style={**(s.style or {}), "ms": "^"},
                    label="trigger times" if s.kind == "scatter" else None))
        # the grey line keyed last, after both marker keys
        grey = [s for s in c.series if s.label == "unassigned"]
        c.series = [s for s in c.series if s.label != "unassigned"] + grey
        c.title = "Timestamp and trigger jitter"
        c.x.label = "Jitter SD (ms)"       # SD of the injected noise per time stamp
        c.y.lim = None
    for p in (b, c):                       # markers readable at a quarter of the text width
        for s in (p.series if p is not None else ()):
            if s.kind == "scatter":
                s.style = {**(s.style or {}), "size": 1.9 if s.style.get("ms") == "^" else 1.6}
    if a is not None:
        a.title = "Frame-interval deviation"
    if b is not None:
        b.title = "Frame drop\nbursts"          # two lines as (a, c, d): the rows align
    panels = [p for p in (a, b, c, d) if p is not None]
    if not panels:
        return _empty(fid, title, "no timing results")
    # finer x ticks than the automatic two or three of a quarter-width panel
    # every multiple of the step inside the padded data range
    from biomech.viz.layout import data_extent
    for p, step in ((a, 5.0), (b, 10.0), (c, 1.0), (d, 100.0)):
        ext = data_extent(p)["x"] if p is not None else None
        if ext:
            pad = 0.04 * (ext[1] - ext[0])
            k0, k1 = np.ceil((ext[0] - pad) / step), np.floor((ext[1] + pad) / step)
            p.x.ticks = [float(k * step) for k in np.arange(k0, k1 + 1)]
    for p in panels:
        p.height = 1.0
        if p.legend_entries():
            p.legend = "below"
    _letter(panels)
    spec = FigureSpec(fid, title, panels, rows=1, cols=len(panels), width="text",
                      height_in=1.55, sources=_sources(fi, af, sc))
    cf, ca, cs = _cap(fi), _cap(af), _cap(sc)
    return attach(spec, CaptionSpec(
        "the time base of JTS-MM: (a) deviation of the regular camera-frame intervals from "
        "their median, (b, c) frames assigned to a wrong trigger when the recorded streams are "
        "replayed with injected faults, (d) residual lag to Qualisys over the take after the "
        "offline clock fit",
        [("vermillion / sky blue", "T1 / T2"), ("black", "wrongly assigned frames (mean; band: "
                                                       "largest over the runs)"),
         ("grey line", "unassigned frames"),
         ("dashed lines", "30 trigger periods (b); zero residual lag (d)")],
        "; ".join(x for x in (cf.get("n"), ca.get("n"), cs.get("n")) if x),
        statistic="; ".join(x for x in (cf.get("statistic"), ca.get("statistic"),
                                          cs.get("statistic")) if x),
        evidence="descriptive"))


@register("val_difference_sources", "dashboard", "Where the system difference comes from",
          **G)
def difference_sources(req: ViewRequest) -> FigureSpec:
    """RQ3 of the systems paper: (a, b) per-frame incisor and rotation difference in own vs
    aligned frames (``val_kin_error_ecdf``), (c) the frame angle from the marked points vs
    from motion (``val_marking_frames``), (d) the error budget of the motion (``val_budget``
    (b)); the cycle-feature biases go into the agreement table."""
    from biomech.viz.views.validation import marking_frames
    from biomech.viz.views.validation_gallery import kin_error_ecdf
    from biomech.viz.views.validation_part_i import val_budget

    fid, title = "val_difference_sources", "Where the difference comes from"
    ec, frm, bud = kin_error_ecdf(req), marking_frames(req), val_budget(req)
    a, b = _panel(ec, "Incisor"), _panel(ec, "Rotation")
    c = _panel(frm, "Frame angle")
    d = _panel(bud, "Motion: incisor")
    _keys_from(d, _panel(bud, "Point marking"))
    if c is not None:
        c.title = "Frame angle: marks vs motion"
        c.legend = "below"
    if d is not None:
        d.title = "Error budget, motion"
    panels = [p for p in (a, b, c, d) if p is not None]
    if not panels:
        return _empty(fid, title, "no agreement results")
    for p in panels:
        p.height = 1.0
    _letter(panels)
    # compact rows (Sensors page budget, 2026-11-19): every panel, row and key kept
    spec = FigureSpec(fid, title, panels, rows=2, cols=2, width="text", height_in=1.25,
                      sources=_sources(ec, frm, bud))
    ce, cf, cb = _cap(ec), _cap(frm), _cap(bud)
    return attach(spec, CaptionSpec(
        "where the difference between JTS-MM and Qualisys comes from: (a, b) per-frame incisor "
        "and rotation difference in the movement tasks, each system in its own anatomical "
        "frames and after the constant frame alignment; (c) rotation of the anatomical frames "
        "built from the marked points next to the frame offset estimated from motion; (d) the "
        "error budget of the motion split into the Qualisys and the JTS-MM part",
        [("vermillion / sky blue, circle / square", "T1 / T2"),
         ("pale / full curves (a, b)", "own frames / frames aligned"),
         ("dashed line (a, b)", "application bound"),
         ("wide bar / narrow bar / black marker (d)", "observed difference / JTS-MM part / "
                                                      "Qualisys part")],
        ce.get("n") or cf.get("n") or "",
        statistic="; ".join(x for x in (ce.get("statistic"), cb.get("statistic")) if x),
        evidence=cb.get("evidence") or ce.get("evidence") or ""))


# -- tables --------------------------------------------------------------------------------------
def _fmt(v: Any, d: int) -> str:
    """A table cell with ``d`` decimals: the rounding of the in-text numbers
    (:func:`biomech.viz.numfmt.fmt_value`, J33 B6); non-finite as a dash."""
    from biomech.viz.numfmt import fmt_value

    try:
        x = float(v)
    except (TypeError, ValueError):
        return "–"
    return fmt_value(x, d, nan="–") if np.isfinite(x) else "–"


def _mean_cell(vals: list[float], d: int) -> str:
    v = [x for x in vals if np.isfinite(x)]
    return _fmt(np.mean(v), d) if len(v) == len(vals) and v else "–"


def _pick(df: pd.DataFrame, col: str, **filt: Any) -> float:
    """The single value of ``col`` where every filter matches (a list matches any of it);
    NaN when absent or ambiguous."""
    if df.empty or col not in df:
        return float("nan")
    m = np.ones(len(df), bool)
    for k, v in filt.items():
        if k not in df:
            return float("nan")
        m &= df[k].isin(v if isinstance(v, (list, tuple)) else [v]).to_numpy()
    d = df.loc[m, col]
    return float(d.iloc[0]) if len(d) == 1 else float("nan")


def _valid_share(av: pd.DataFrame, pid: str, system: str) -> float:
    """Frames with a valid pose (both plates) over the movement tasks, n-weighted, %."""
    if av.empty:
        return float("nan")
    d = av[(av["pid"] == pid) & (av["system"] == system) & av["segment"].isin(V.TASKS)]
    return float(100 * np.sum(d["n"] * d["valid_frac"]) / d["n"].sum()) if len(d) else np.nan


@register("val_table_integrity", "dashboard", "Table: recording integrity per take", **G)
def table_integrity(req: ViewRequest) -> TableSpec:
    """Recording integrity of the comparison takes from what the validation store keeps; the
    recorder's own sample-loss counters are named in a note (not stored)."""
    ctx = req.ctx
    pids = list(ctx.pids())
    ft, gp = _table(ctx, "ref_diagnostics", "frame_timing"), _table(ctx, "ref_diagnostics",
                                                                   "frame_gaps")
    sy, av = _table(ctx, "ref_sync", "sync"), _table(ctx, "ref_quality", "availability")
    keys = ("dropped", "longest", "drift", "valid_jtsmm", "valid_qualisys")
    dec = {"dropped": 1, "longest": 0, "drift": 1, "valid_jtsmm": 1, "valid_qualisys": 1}
    rows, vals = [], {k: [] for k in keys}
    for pid in pids:
        n_int = _pick(ft, "n_intervals", pid=pid)
        miss = (float(np.sum(gp.loc[gp["pid"] == pid, "missing_frames"]
                             * gp.loc[gp["pid"] == pid, "n"])) if not gp.empty else np.nan)
        v = {"dropped": 100 * miss / (n_int + miss) if np.isfinite(n_int) else np.nan,
             "longest": _pick(ft, "long_max_ms", pid=pid),
             "drift": _pick(sy, "cam_assign_drift_ppm", pid=pid),
             "valid_jtsmm": _valid_share(av, pid, "jtsmm"),
             "valid_qualisys": _valid_share(av, pid, "qualisys")}
        for k in keys:
            vals[k].append(v[k])
        rows.append({"pid": _who(ctx, pid), **{k: _fmt(v[k], dec[k]) for k in keys}})
    if len(pids) > 1:
        rows.append({"_rule": True})
        rows.append({"pid": "Mean", **{k: _mean_cell(vals[k], dec[k]) for k in keys}})
    cols = [Column("pid", "Participant", align="l"),
            Column("dropped", "dropped (%)", align="r", group="JTS-MM camera frames"),
            Column("longest", "longest gap (ms)", align="r", group="JTS-MM camera frames"),
            Column("drift", "assignment drift (µs/s)", align="r",
                   group="JTS-MM camera frames"),
            Column("valid_jtsmm", "JTS-MM", align="r", group="Valid poses (%)"),
            Column("valid_qualisys", "Qualisys", align="r",
                   group="Valid poses (%)")]
    notes = ("Dropped: camera frames missing from the hardware-triggered sequence (intervals "
             "of two or three frame periods), share of the expected frames over the take. "
             "Longest gap: longest frame interval. Assignment drift: slope of the residual "
             "between the camera frames and the trigger pulses they are assigned to (cam0, "
             "the recorder's sync report). Valid poses: frames with both plates tracked on the "
             "movement tasks. Not stored in the validation results (checked at recording, "
             "not reported here): sEMG and IMU sample loss and the median frame-to-trigger "
             "assignment residual.")
    t = TableSpec("val_table_integrity", "", cols, rows, notes=notes, width="column",
                  sources=["ref_diagnostics:frame_timing", "ref_diagnostics:frame_gaps",
                           "ref_sync:sync", "ref_quality:availability"])
    return attach(t, CaptionSpec(
        "recording integrity of the two comparison takes: dropped JTS-MM camera frames, the "
        "drift of the frame-to-trigger assignment, and the share of valid poses of both "
        "systems on the movement tasks (columns defined below the table)", [],
        n_text(ctx, pids, "one take each"),
        statistic="per take: shares and extremes over the take; mean of the participants",
        evidence="descriptive"))


@register("val_table_timebase", "dashboard", "Table: the time base per take", **G)
def table_timebase(req: ViewRequest) -> TableSpec:
    """Table III of the systems paper (Sensors revision 2026-11-19): the time base of the two
    comparison takes in one table -- JTS-MM frame intervals (SD of the regular intervals,
    dropped frames, longest gap, assignment drift), the IMU-to-camera lag, and the affine
    clock to Qualisys (drift and offset SE). Merges the integrity table, the timing columns
    of the methods table and the lag; the fault-replay tolerances are pooled over takes and
    stay in the text and the time-base figure."""
    ctx = req.ctx
    pids = list(ctx.pids())
    ft, gp = _table(ctx, "ref_diagnostics", "frame_timing"), _table(ctx, "ref_diagnostics",
                                                                   "frame_gaps")
    sy, lag = _table(ctx, "ref_sync", "sync"), _table(ctx, "ref_assoc", "lag")
    keys = ("sd", "dropped", "longest", "assign", "imu_lag", "drift", "offset_se")
    dec = {"sd": 1, "dropped": 1, "longest": 0, "assign": 1, "imu_lag": 1, "drift": 1,
           "offset_se": 2}
    rows, vals = [], {k: [] for k in keys}
    for pid in pids:
        n_int = _pick(ft, "n_intervals", pid=pid)
        miss = (float(np.sum(gp.loc[gp["pid"] == pid, "missing_frames"]
                             * gp.loc[gp["pid"] == pid, "n"])) if not gp.empty else np.nan)
        v = {"sd": _pick(ft, "interval_sd_us", pid=pid),
             "dropped": 100 * miss / (n_int + miss) if np.isfinite(n_int) else np.nan,
             "longest": _pick(ft, "long_max_ms", pid=pid),
             "assign": _pick(sy, "cam_assign_drift_ppm", pid=pid),
             "imu_lag": _pick(lag, "lag_ms", pid=pid, take="comparison"),
             "drift": _pick(sy, "alpha_ppm", pid=pid),
             "offset_se": _pick(sy, "se_offset_ms_hac", pid=pid)}
        se_drift = _pick(sy, "se_alpha_ppm_hac", pid=pid)
        for k in keys:
            vals[k].append(v[k])
        row = {"pid": _who(ctx, pid), **{k: _fmt(v[k], dec[k]) for k in keys}}
        if np.isfinite(se_drift) and row["drift"] != "–":
            row["drift"] = f"{row['drift']} ± {_fmt(se_drift, 1)}"
        rows.append(row)
    if len(pids) > 1:
        rows.append({"_rule": True})
        rows.append({"pid": "Mean", **{k: _mean_cell(vals[k], dec[k]) for k in keys}})
    cols = [Column("pid", "Participant", align="l"),
            Column("sd", "interval SD (µs)", align="r", group="JTS-MM camera frames"),
            Column("dropped", "dropped (%)", align="r", group="JTS-MM camera frames"),
            Column("longest", "longest gap (ms)", align="r", group="JTS-MM camera frames"),
            Column("assign", "assignment drift (µs/s)", align="r",
                   group="JTS-MM camera frames"),
            Column("imu_lag", "IMU behind optics (ms)", align="r"),
            Column("drift", "drift (ppm)", align="r", group="Clock to Qualisys"),
            Column("offset_se", "offset SE (ms)", align="r", group="Clock to Qualisys")]
    notes = ("Interval SD: SD of the regular frame intervals (at most 1.5 times the median). "
             "Dropped: frames missing from the triggered sequence, share of the expected "
             "frames. Assignment drift: slope of the frame-to-trigger residual. Clock: affine "
             "fit, drift ± its HAC standard error.")
    t = TableSpec("val_table_timebase", "", cols, rows, notes=notes, width="text",
                  sources=["ref_diagnostics:frame_timing", "ref_diagnostics:frame_gaps",
                           "ref_sync:sync", "ref_assoc:lag"])
    return attach(t, CaptionSpec(
        "the time base of the two comparison takes: JTS-MM camera frames, the lag of the "
        "IMU behind the optics, and the affine clock that maps the JTS-MM master clock "
        "onto the Qualisys time", [], n_text(ctx, pids, "one take each"),
        statistic="per take; mean of the participants (descriptive)", evidence="descriptive"))


def _median_of(df: pd.DataFrame, col: str, **filt: Any) -> float:
    """Median of ``col`` over the rows where every filter matches (NaN when none)."""
    if df.empty or col not in df:
        return float("nan")
    m = np.ones(len(df), bool)
    for k, v in filt.items():
        if k not in df:
            return float("nan")
        m &= df[k].isin(v if isinstance(v, (list, tuple)) else [v]).to_numpy()
    d = pd.to_numeric(df.loc[m, col], errors="coerce").dropna()
    return float(d.median()) if len(d) else float("nan")


@register("val_table_agreement", "dashboard", "Table: agreement per participant", **G)
def table_agreement(req: ViewRequest) -> TableSpec:
    """Table IV of the systems paper (Sensors revision 2026-11-19): the agreement of JTS-MM
    with Qualisys per participant in one table -- RMS differences in own frames and with
    the frames aligned (incisor, rotation, condyles; movement tasks pooled), the Qualisys
    share of the observed incisor variance (budget, median over the tasks), the equivalence
    margins of the cycle amplitude and of the incisor and rotation excursion (median over the
    tasks, frames aligned), and (2026-11-30, J44) the observed incisor scatter at rest
    next to that of the tasks; the IMU opening column left the table (it is in the text).
    Each value is computed as the paper's macro of the same quantity."""
    ctx = req.ctx
    pids = list(ctx.pids())
    own = _table(ctx, "ref_kinematics", "segments")
    al = _table(ctx, "ref_kinematics", "segments_aligned")
    bud = _table(ctx, "ref_budget", "budget")
    fa = _table(ctx, "ref_agreement", "features_aligned")
    if "gated" in own:
        own = own[own["gated"].astype(bool)]
    keys = ("own_inc", "own_rot", "own_tmj", "al_inc", "al_rot", "al_tmj", "s_rest", "s_task",
            "share", "m_amp", "m_inc", "m_rot")
    pair = {"own_tmj", "al_tmj"}
    rows, vals = [], {k: [] for k in keys if k not in pair}
    tmj_vals: dict[str, list[tuple[float, float]]] = {"own_tmj": [], "al_tmj": []}

    def tmj(d: pd.DataFrame, pid: str) -> tuple[float, float]:
        return (_pick(d, "tmj_left_rms_mm", pid=pid, segment="movement_pooled"),
                _pick(d, "tmj_right_rms_mm", pid=pid, segment="movement_pooled"))

    for pid in pids:
        v = {"own_inc": _pick(own, "incisor_rms_mm", pid=pid, segment="movement_pooled"),
             "own_rot": _pick(own, "rot_rms_deg", pid=pid, segment="movement_pooled"),
             "al_inc": _pick(al, "incisor_rms_mm", pid=pid, segment="movement_pooled"),
             "al_rot": _pick(al, "rot_rms_deg", pid=pid, segment="movement_pooled"),
             "s_rest": _pick(bud, "sigma_obs", pid=pid, part="motion", segment="rest",
                             outcome="incisor"),
             "s_task": _median_of(bud, "sigma_obs", pid=pid, part="motion", kind="movement",
                                  outcome="incisor"),
             "share": 100 * _median_of(bud, "ref_var_share", pid=pid, part="motion",
                                       kind="movement", outcome="incisor"),
             "m_amp": _median_of(fa, "equiv_margin", pid=pid, feature="amp_mm"),
             "m_inc": _median_of(fa, "equiv_margin", pid=pid, feature="excursion_mm"),
             "m_rot": _median_of(fa, "equiv_margin", pid=pid, feature="rot_excursion_deg")}
        for k in vals:
            vals[k].append(v[k])
        t_own, t_al = tmj(own, pid), tmj(al, pid)
        tmj_vals["own_tmj"].append(t_own)
        tmj_vals["al_tmj"].append(t_al)
        rows.append({"pid": _who(ctx, pid),
                     # own frames with the precision of the aligned values they are compared
                     # with (2026-12-11; the macros ownRotation* are .2f too)
                     "own_inc": _fmt(v["own_inc"], 2), "own_rot": _fmt(v["own_rot"], 2),
                     "own_tmj": f"{_fmt(t_own[0], 1)} / {_fmt(t_own[1], 1)}",
                     "al_inc": _fmt(v["al_inc"], 2), "al_rot": _fmt(v["al_rot"], 2),
                     "al_tmj": f"{_fmt(t_al[0], 1)} / {_fmt(t_al[1], 1)}",
                     "scatter": f"{_fmt(v['s_rest'], 2)} / {_fmt(v['s_task'], 2)}",
                     "share": _fmt(v["share"], 0), "m_amp": _fmt(v["m_amp"], 1),
                     "m_inc": _fmt(v["m_inc"], 1), "m_rot": _fmt(v["m_rot"], 1)})
    if len(pids) > 1:
        dec = {"own_inc": 2, "own_rot": 2, "al_inc": 2, "al_rot": 2, "s_rest": 2, "s_task": 2,
               "share": 0, "m_amp": 1, "m_inc": 1, "m_rot": 1}
        mean = {k: _mean_cell(vals[k], dec[k]) for k in vals}
        mean["scatter"] = f"{mean.pop('s_rest')} / {mean.pop('s_task')}"
        for k in ("own_tmj", "al_tmj"):
            lr = list(zip(*tmj_vals[k]))
            mean[k] = f"{_mean_cell(list(lr[0]), 1)} / {_mean_cell(list(lr[1]), 1)}"
        rows += [{"_rule": True}, {"pid": "Mean", **mean}]
    cols = [Column("pid", "Participant", align="l"),
            Column("own_inc", "incisor (mm)", align="r", group="Own frames, RMS"),
            Column("own_rot", "rotation (°)", align="r", group="Own frames, RMS"),
            Column("own_tmj", "condyles L / R (mm)", align="r", group="Own frames, RMS"),
            Column("al_inc", "incisor (mm)", align="r", group="Frames aligned, RMS"),
            Column("al_rot", "rotation (°)", align="r", group="Frames aligned, RMS"),
            Column("al_tmj", "condyles L / R (mm)", align="r", group="Frames aligned, RMS"),
            Column("scatter", "scatter rest / tasks (mm)", align="r", group="Incisor budget"),
            Column("share", "Qualisys share (%)", align="r", group="Incisor budget"),
            Column("m_amp", "cycle amplitude (mm)", align="r", group="Equivalence margin"),
            Column("m_inc", "incisor excursion (mm)", align="r", group="Equivalence margin"),
            Column("m_rot", "rotation excursion (°)", align="r", group="Equivalence margin")]
    notes = ("RMS differences over the movement tasks pooled. Scatter: bias-removed RMS "
             "difference at the incisor in own frames, in the rest phase and in the tasks "
             "(median). Qualisys share of that variance in the tasks from the white-noise "
             "model, an upper bound (Sec. VI-C). Equivalence margin: smallest symmetric bound "
             "the bias CI lies inside, frames aligned, median over the tasks with cycles (T2: "
             "open–close and protrusion only).")
    t = TableSpec("val_table_agreement", "", cols, rows, notes=notes, width="text",
                  sources=["ref_kinematics:segments", "ref_kinematics:segments_aligned",
                           "ref_budget:budget", "ref_agreement:features_aligned"])
    return attach(t, CaptionSpec(
        "agreement of JTS-MM with Qualisys per participant: RMS differences in own frames "
        "and with the frames aligned, the Qualisys share of the error budget, equivalence "
        "margins of the cycle features, and the IMU opening angle", [],
        n_text(ctx, pids, "one take each"),
        statistic="per participant; mean of the participants (descriptive)",
        evidence="descriptive"))


def _first(d: pd.DataFrame, c: str) -> Any:
    """The first value of column ``c`` (NaN when absent)."""
    return d[c].iloc[0] if len(d) and c in d else np.nan


def _bench(name: str) -> pd.DataFrame:
    from biomech.viz.numbers import bench_table

    return bench_table(name)


@register("val_table_emg_bench", "dashboard", "Table: sEMG front end on the bench", **G)
def table_emg_bench(req: ViewRequest) -> TableSpec:
    """The recorder's sEMG front end per channel: B1 impedance scale at the dataset's lead-off
    current (6 nA) and B2 shorted-input noise against the in-vivo pre-take checks."""
    imp, noi = _bench("emg_impedance_channels"), _bench("emg_noise_channels")
    tid = "val_table_emg_bench"
    if imp.empty and noi.empty:
        return TableSpec(tid, "", [Column("x", "–", align="l")], [{"x": "no bench tables"}])
    imp = imp[imp["current_na"] == 6] if not imp.empty else imp
    chans = sorted({str(c) for d in (imp, noi) if not d.empty for c in d["channel"]},
                   key=lambda c: (c == "all", c))
    rows = []
    for ch in chans:
        if ch == "all":
            rows.append({"_rule": True})
        i = imp[imp["channel"].astype(str) == ch] if not imp.empty else imp
        n = noi[noi["channel"].astype(str) == ch] if not noi.empty else noi
        k = (f"{_fmt(_first(i, 'k'), 2)} ({_fmt(_first(i, 'k_min'), 2)}–{_fmt(_first(i, 'k_max'), 2)})"
             if ch == "all" else _fmt(_first(i, "k"), 2))
        noise = (_fmt(_first(n, "noise_median_uv"), 1) if ch == "all" else
                 f"{_fmt(_first(n, 'noise_median_uv'), 1)} ({_fmt(_first(n, 'noise_min_uv'), 1)}–"
                 f"{_fmt(_first(n, 'noise_max_uv'), 1)})")
        rows.append({"channel": "All channels" if ch == "all" else f"CH{ch}",
                     "k": k, "err": _fmt(_first(i, "max_abs_err_pct"), 1),
                     "repeat": _fmt(_first(i, "repeat_max_pct"), 1), "noise": noise,
                     "limit": _fmt(_first(n, "limit_uv"), 0),
                     "vivo": _fmt(_first(n, "vivo_noise_median_uv"), 1),
                     "ratio": _fmt(_first(n, "ratio_bench_vivo"), 2)})
    cols = [Column("channel", "Channel", align="l"),
            Column("k", "scale k", align="r", group="B1 impedance (6 nA)"),
            Column("err", "max |error| (%)", align="r", group="B1 impedance (6 nA)"),
            Column("repeat", "repeat (%)", align="r", group="B1 impedance (6 nA)"),
            Column("noise", "bench (µV)", align="r", group="B2 noise RMS"),
            Column("limit", "check limit (µV)", align="r", group="B2 noise RMS"),
            Column("vivo", "in vivo (µV)", align="r", group="B2 noise RMS"),
            Column("ratio", "bench /\nin vivo", align="r", group="B2 noise RMS")]
    k24 = _bench("emg_impedance_channels")
    k24 = (k24[(k24["current_na"] == 24) & (k24["channel"].astype(str) == "all")]
           if not k24.empty else k24)
    notes = ("Scale k: the recorder's impedance |Z| against the multimeter value of known "
             "resistors (10–100 kΩ), least squares through the origin; all channels: median "
             "(range). Max |error|: largest relative error of a single capture. Repeat: largest "
             "difference between two captures of one resistor after re-seating. Noise RMS: root "
             "mean square (RMS) of the pre-take check's 20–450 Hz band with mains removed, "
             "inputs shorted; median (range) over the captures; all channels: median. In vivo: the same check before "
             "the participants' motion takes (median over participants). Bench / in vivo: "
             "median over the channels of the per-channel ratio"
             + (f". At 24 nA (not the dataset's current) the scale is "
                f"{_fmt(k24['k'].iloc[0], 2)}" if len(k24) else "") + ".")
    t = TableSpec(tid, "", cols, rows, notes=notes, width="text",
                  sources=["bench:emg_impedance_channels", "bench:emg_noise_channels"])
    n_vivo = int(noi.loc[noi["channel"].astype(str) == "all", "n_vivo"].iloc[0]) \
        if not noi.empty and (noi["channel"].astype(str) == "all").any() else 0
    return attach(t, CaptionSpec(
        "the recorder's sEMG front end on the bench, per channel: (B1) the impedance scale "
        "against known resistors at the dataset's lead-off current and (B2) the noise with "
        "shorted inputs next to the same check in vivo (columns defined below the table)", [],
        "no participants for B1 and the bench noise (hardware of the setup); in vivo: "
        f"{n_vivo} pre-take checks", statistic="per channel: least-squares scale, largest "
        "errors; medians and ranges over the captures", evidence="descriptive",
        notes=["The dataset's impedances are reported as recorded; the sensitivity to the "
               "per-channel scale is given in the text."]))


# quantity rows of the fitness table: (heading, label with unit, decimals (as the numbers),
# stage, table, column, filter); one value per participant
FITNESS: tuple[tuple[str, str, int, str, str, str, dict[str, Any]], ...] = (
    ("Hinge models of the requirements study (open-close, incisor residual)",
     "best-fit fixed axis, JTS-MM (mm)", 2, "ref_hinge", "hinge", "hinge_fit_mm",
     {"task": "open_close", "system": "jtsmm"}),
    ("", "best-fit fixed axis, Qualisys (mm)", 2, "ref_hinge", "hinge", "hinge_fit_mm",
     {"task": "open_close", "system": "qualisys"}),
    ("", "axis through the condyles, JTS-MM (mm)", 2, "ref_hinge", "hinge", "hinge_tmj_mm",
     {"task": "open_close", "system": "jtsmm"}),
    ("", "axis through the condyles, Qualisys (mm)", 2, "ref_hinge", "hinge", "hinge_tmj_mm",
     {"task": "open_close", "system": "qualisys"}),
    ("Camera-free (four tasks pooled, RMS difference to Qualisys)",
     "opening, JTS-MM optics (°)", 2, "ref_camerafree", "cf_val_segments", "rmse_open_deg",
     {"segment": "movement_pooled", "estimator": "F0"}),
    ("", "opening, anchored IMU rotation (°)", 2, "ref_camerafree", "cf_val_segments",
     "rmse_open_deg", {"segment": "movement_pooled", "estimator": "E3b"}),
    ("", "opening, calibrated IMU rotation (°)", 2, "ref_camerafree", "cf_val_segments",
     "rmse_open_deg", {"segment": "movement_pooled", "estimator": "E2b"}),
    # incisor rows to 2 decimals as the rest of the table and Table IV (2026-12-11; the
    # macros cfIncRmse* keep 1 decimal, the JNER text cites them)
    ("", "incisor, JTS-MM optics (mm)", 2, "ref_camerafree", "cf_val_segments", "rmse_inc_mm",
     {"segment": "movement_pooled", "estimator": "F0"}),
    ("", "incisor, per-user translation model (mm)", 2, "ref_camerafree", "cf_val_segments",
     "rmse_inc_mm", {"segment": "movement_pooled", "estimator": "E4own"}),
    ("Dataset chain",
     "peak opening velocity, 40 Hz chain / 200 Hz", 2, "ref_sampling", "peak_ratio_open",
     "ratio_median", {"task": "open_close", "pipeline": "ref40",
                      "quantity": "peak_open_vel_dps"}),
)
# Sensors review 2026-12-10: the two agreement rows after the pose chain were not discussed
# and read like the camera-free optics rows; Table IV and the camera-free rows cover them



@register("val_table_fitness", "dashboard", "Table: fitness for purpose", **G)
def table_fitness(req: ViewRequest) -> TableSpec:
    """Fitness for purpose of the dataset's analyses in one table, per participant + mean:
    the hinge models on both systems (VD21), the camera-free opening (VD20) and the dataset's
    sampling chain (VD9, VD12)."""
    ctx = req.ctx
    pids = list(ctx.pids())
    who = [_who(ctx, p) for p in pids]
    cache: dict[tuple[str, str], pd.DataFrame] = {}
    rows, srcs = [], []
    for head, label, d, stage, table, col, filt in FITNESS:
        if (stage, table) not in cache:
            cache[(stage, table)] = _table(ctx, stage, table)
            srcs.append(f"{stage}:{table}")
        df = cache[(stage, table)]
        if head:
            rows.append({"quantity": head, "_head": True})
        v = [_pick(df, col, pid=p, **filt) for p in pids]
        rows.append({"quantity": label, **{f"p{i}": _fmt(x, d) for i, x in enumerate(v)},
                     "mean": _mean_cell(v, d)})
    cols = ([Column("quantity", "Quantity", align="X")]
            + [Column(f"p{i}", w, align="r") for i, w in enumerate(who)]
            + [Column("mean", "Mean", align="r")])
    notes = ("Hinge models: incisor RMS residual over the same openings in both systems, "
             "unfiltered. Camera-free: the estimators that need no camera against Qualisys, "
             "through the dataset's processing chain, free motion left out (T2 calibrated: "
             "heading from the optical rest pose). Dataset chain: run on Qualisys at 40 Hz, its "
             "peak opening velocity over Qualisys at 200 Hz (median per-cycle ratio).")
    t = TableSpec("val_table_fitness", "", cols, rows, notes=notes, width="column",
                  sources=srcs)
    return attach(t, CaptionSpec(
        "fitness of JTS-MM for the analyses of the dataset: the hinge models on both systems, "
        "the camera-free opening against Qualisys and the effect of the dataset's sampling "
        "chain (definitions below the table)", [], n_text(ctx, pids, "one take each"),
        statistic="per participant: RMS / RMSE over the pooled movement tasks or the "
                  "open-close openings, median per-cycle ratio; mean of the participants",
        evidence="exploratory"))

