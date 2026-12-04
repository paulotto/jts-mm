# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Data strip of the graphical abstract of the systems paper (IEEE Sensors; 2026-11-24).

``sensors_ga_strip``: a few seconds of open-close of one dataset take on the master clock,
(a) the opening angle from the optics and from the two IMUs, (b) the sEMG activation of the
closers and the openers (group means), (c) the sagittal incisor path of the same window
(JTS-MM optics; for the 3-D render of the abstract, 2026-11-24). Read from the dataset store (the comparison takes
carry Delsys sEMG, so the three JTS-MM modalities on one clock come from a dataset take).
The figure in the paper is composed by ``tools/fig_graphical_abstract.py`` of the manuscript
from the data files of this export (drawn at the 3-in scale of the abstract); the exported
PDF is the check of the data. Stored results only; nothing is recomputed.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from biomech.viz.caption import CaptionSpec, attach
from biomech.viz.spec import Axis, FigureSpec, Panel, Series
from biomech.viz.views.registry import ViewRequest, register
from biomech.viz.views.vocab import CLOSERS, DEG, OPENERS, PCT, SEC

G = {"group": "dataset", "domain": "paper"}


def _empty(p: Panel, msg: str = "no data") -> Panel:
    p.note = msg
    return p


@register("sensors_ga_strip", "paper", "Graphical abstract: modalities on one clock",
          params=("pid", "phase"), window_s=4.0, lead_in_s=0.4, **G)
def sensors_ga_strip(req: ViewRequest) -> FigureSpec:
    """(a) Opening angle, optics (JTS-MM blue) and IMUs (orange); (b) activation of the
    closers (ink) and openers (grey), group means in % of each channel's largest activity;
    ``window_s`` seconds from ``lead_in_s`` before the first open-close cycle."""
    ctx = req.ctx
    fid, title = "sensors_ga_strip", "Graphical abstract: modalities on one clock"
    pid = req.pid if req.pid in ctx.pids() else None
    ph = req.phase or "open_close"
    w = float(req.options.get("window_s", 4.0))
    lead = float(req.options.get("lead_in_s", 0.4))
    pa = Panel("(a) Opening angle", Axis("Time", SEC), Axis("Angle", DEG), legend="below",
               sharex="t")
    pb = Panel("(b) Activation", Axis("Time", SEC), Axis("Activation", PCT), legend="below",
               sharex="t")
    pc = Panel("(c) Sagittal incisor path", Axis("x (anterior)", "\\milli\\metre"),
               Axis("z (superior)", "\\milli\\metre"), legend="none", equal=True)
    kin = ctx.arrays("kinematics", pid) if pid else {}
    imu = ctx.arrays("imu", pid) if pid else {}
    emg = ctx.arrays("emg", pid) if pid else {}
    cyc = ctx.table("kinematics", "cycles", [pid]) if pid else pd.DataFrame()
    cyc = cyc[cyc.task == ph] if not cyc.empty else cyc
    if cyc.empty or f"{ph}__t_us" not in kin:
        for p in (pa, pb, pc):
            _empty(p)
        return FigureSpec(fid, title, [pa, pb, pc], rows=3, cols=1)
    start = float(cyc.t_start_us.min()) - lead * 1e6

    def rel(t):
        return (np.asarray(t, float) - start) / 1e6

    def win(t):
        x = rel(t)
        return (x >= 0) & (x <= w)

    t = kin[f"{ph}__t_us"]
    m = win(t)
    pa.series.append(Series("line", rel(t)[m], kin[f"{ph}__theta_deg"][m],
                            role="system:jtsmm", style={"width": 1.0}, label="optics"))
    if f"{ph}__incisor" in kin:                       # JTS-MM optics, maxillary frame
        inc = np.asarray(kin[f"{ph}__incisor"], float)[m]
        pc.series.append(Series("line", inc[:, 0], inc[:, 2], role="system:jtsmm",
                                style={"width": 1.0}, label="incisor"))
    if f"{ph}__theta_quat" in imu:
        t = imu[f"{ph}__t_us"]
        m = win(t)
        pa.series.append(Series("line", rel(t)[m], imu[f"{ph}__theta_quat"][m],
                                role="secondary", style={"width": 1.0}, label="IMUs"))
    if f"{ph}__norm_pct" in emg and "profile__names" in emg:
        names = [str(n) for n in emg["profile__names"]]
        t = emg[f"{ph}__t_us"]
        m = win(t)
        for grp, role, lab in ((CLOSERS, "accent", "closers"), (OPENERS, "context", "openers")):
            cols = [names.index(mu) for mu in grp if mu in names]
            if cols:
                with np.errstate(all="ignore"):
                    y = np.nanmean(emg[f"{ph}__norm_pct"][m][:, cols], axis=1)
                pb.series.append(Series("line", rel(t)[m], y, role=role,
                                        style={"width": 1.0}, label=lab))
    for p in (pa, pb):
        p.x.lim = (0.0, w)
    for p in (pa, pb, pc):
        if not p.series:
            _empty(p)
    spec = FigureSpec(fid, title, [pa, pb, pc], rows=3, cols=1, width="column", height_in=2.0,
                      sources=["kinematics:arrays", "imu:arrays", "emg:arrays",
                               "kinematics:cycles"], meta={"pid": pid, "phase": ph, "window_s": w})
    return attach(spec, CaptionSpec(
        f"{w:.0f} s of {ph.replace('_', '-')} of one dataset take on the master clock: (a) opening angle "
        "from the optics and from the relative orientation of the two IMUs, (b) sEMG "
        "activation, mean of the closers (masseters, temporalis) and of the openers "
        "(digastrics), in % of each channel's largest activity, (c) sagittal path of the "
        "lower incisor in the maxillary frame from the optics",
        [("colours", "optics blue, IMUs orange, closers ink, openers grey")],
        "n = 1 participant (one dataset take)", statistic="raw signals of one take window",
        evidence="descriptive"))


GV = {"group": "validation", "domain": "paper"}


@register("sensors_ga_compare", "paper", "Graphical abstract: JTS-MM against Qualisys",
          params=("pid", "phase"), window_s=4.0, lead_in_s=0.5, **GV)
def sensors_ga_compare(req: ViewRequest) -> FigureSpec:
    """(a) Superior incisor coordinate and (b) sagittal incisor path of one comparison take,
    JTS-MM with the frames aligned (blue) and Qualisys (ink, dashed), ``window_s`` seconds of
    ``phase`` from ``lead_in_s`` after its start; frames that fail the Qualisys gate masked."""
    ctx = req.ctx
    fid, title = "sensors_ga_compare", "Graphical abstract: JTS-MM against Qualisys"
    pid = req.pid if req.pid in ctx.pids() else None
    ph = req.phase or "open_close"
    w = float(req.options.get("window_s", 4.0))
    lead = float(req.options.get("lead_in_s", 0.5))
    pa = Panel("(a) Incisor, superior", Axis("Time", SEC), Axis("z", "\\milli\\metre"),
               legend="below")
    pb = Panel("(b) Sagittal path", Axis("x (anterior)", "\\milli\\metre"),
               Axis("z (superior)", "\\milli\\metre"), legend="none", equal=True)
    a = ctx.arrays("ref_kinematics", pid) if pid else {}
    if "t_s" not in a:
        for p in (pa, pb):
            _empty(p)
        return FigureSpec(fid, title, [pa, pb], rows=1, cols=2)
    t = np.asarray(a["t_s"], float)
    phase = np.asarray(a["phase"]).astype(str)
    idx = np.nonzero(phase == ph)[0]
    t0 = t[idx[0]] + lead if idx.size else t[0]
    m = (t >= t0) & (t <= t0 + w) & (phase == ph) & ~np.asarray(a["gate"], bool)   # gate = fails
    s_ = np.asarray(a["incisor_s_aligned_mm"], float)
    q_ = np.asarray(a["incisor_q_mm"], float)
    for arr, role, lab in ((q_, "system:qualisys", "Qualisys"), (s_, "system:jtsmm", "JTS-MM")):
        pa.series.append(Series("line", t[m] - t0, arr[m, 2], role=role, style={"width": 1.0},
                                label=lab))
        pb.series.append(Series("line", arr[m, 0], arr[m, 2], role=role, style={"width": 1.0}))
    pa.x.lim = (0.0, w)
    spec = FigureSpec(fid, title, [pa, pb], rows=1, cols=2, width="column", height_in=1.6,
                      sources=["ref_kinematics:arrays"], meta={"pid": pid, "phase": ph,
                                                               "window_s": w})
    return attach(spec, CaptionSpec(
        f"{w:.0f} s of {ph.replace('_', '-')} of one comparison take: incisor of JTS-MM with "
        "the frames aligned and of Qualisys, (a) superior coordinate over time, (b) sagittal "
        "path; frames failing the Qualisys quality gate left out",
        [("colours", "JTS-MM blue, Qualisys ink dashed")],
        "n = 1 participant (one comparison take)", statistic="raw signals of one take window",
        evidence="descriptive"))
