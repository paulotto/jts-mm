#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Wiring diagrams of the cables, one per cable type, for the build guide.

    software/jtsmm/.venv/bin/python scripts/media/wiring.py [--only emg|imu|trigger]

Draws the cables as built for the recordings (``docs/hardware/h03_emg_cable_assembly.md``,
``h04_imu_cable_assembly.md``, ``h06_trigger_cable_assembly.md``): the HAT end with pin
numbers and signal names, the cable body (twisted pairs, the shield and where it is cut back
and insulated, the unshielded pigtail) and the far end (electrode snaps, BNO085 breakout pads,
camera trigger pins). The sEMG diagram includes the DRL lead and the shield wire.

Writes ``docs/media/assembly/wiring_emg.svg``, ``wiring_imu.svg`` and ``wiring_trigger.svg``
(named Inkscape layers ``background``, ``cable`` (jackets, cable breaks), ``shield``
(foil, braid, drain and shield wire), ``wires``, ``connectors`` (sockets, housings, snaps,
breakout), ``labels``; text as text) and their exports ``*.png`` and ``*_dark.png``
(``svgfig.publish``). Wires are ink and marked + / − or by signal name: the diagrams set no
wire colours. The shield is the one accent hue (purple), caution notes carry the vermillion
mark. The script overwrites the SVGs: change the parameters below, not the SVGs.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from svgfig import (CAUTION, FAINT, HALO, INK, INK2, MUTED, SHIELD, WHITE,  # noqa: E402
                    Figure, circle, group, line, path, publish, rect, text)

# -- common style (px of the canvas; the PNGs are exported 1600 px wide) --------------------
W = 1600
SIZE_TITLE, SIZE_HEAD, SIZE_TEXT, SIZE_SMALL = 28, 21, 19, 17
WIRE_W, HALO_W = 2.4, 7.0           # wire stroke and the gap at a crossing
TWIST_PERIOD = 52.0                  # one full twist of a pair, px (schematic)
JACKET_W, FOIL_W = 2.6, 2.2
SOCKET = (26, 14)                    # Dupont socket, w x h
SNAP_R = 9
CELL = 30                            # pitch of a JST housing position
LAYERS = ("cable", "shield", "wires", "breaks", "connectors", "labels")   # bottom to top

# -- sEMG (h03) --------------------------------------------------------------------------------
EMG_H = 880
EMG_TITLE = "sEMG cables: three shielded 2-channel cables, the DRL lead and the shield wire"
EMG_SUB = ("Belden 8723 (2 twisted pairs, foil shield and drain wire per pair), 1.5 m each; "
           "DRL lead HELU SiF 0.25 mm², 1.5 m")
EMG_CABLES = [   # (cable name, cable centre y, [(channel, muscle), (channel, muscle)])
    ("right face", 236, [(1, "masseter, right"), (2, "anterior temporalis, right")]),
    ("chin", 406, [(3, "anterior digastric, right"), (4, "anterior digastric, left")]),
    ("left face", 576, [(5, "masseter, left"), (6, "anterior temporalis, left")]),
]
EMG_PAIR_DY = 37        # pair centre from the cable centre
EMG_ROW_DY = 15         # wire row from the pair centre at the HAT end and at the snaps
EMG_TWIST_HALF = 6.5    # half spacing of the two wires in the twisted part
EMG_X = dict(socket=292, jacket0=476, foil0=484, brk=790, cut=1052, pig1=1236, snap=1296,
             snaplabel=1316, muscle=1392, bus=26)
EMG_DRL_Y = 722
EMG_PLUG = (44, 808)    # left, top of the 7-pin housing of the shield wire
EMG_NOTES = [
    (760, 796, ["+ is the wire to J_EMG_P1, − the wire to J_EMG_N1, same pin number. "
                "Which electrode of a pair",
                "is +: choose one rule for all channels (e.g. the upper one) and write it on "
                "the labels."]),
    (760, 848, ["!Board rev 0.0.1: channels 2, 4 and 6 are crossed on the board (raw sign "
                "flipped)."]),
]

# -- IMU (h04) ---------------------------------------------------------------------------------
IMU_H = 560
IMU_TITLE = "IMU cable: one per IMU, jaw array 1 m (J_IMU_MTA1), head array 1.5 m (J_IMU_CRA1)"
IMU_SUB = ("LAPP UNITRONIC LiYCY (TP) 3 × 2 × 0.14 mm²: three twisted pairs, "
           "overall copper braid shield")
IMU_PINS = [("1", "+3.3 V", "VIN"), ("2", "DGND", "GND"), ("3", "SDA", "SDA"),
            ("4", "SCL", "SCL"), ("5", "INT", "INT"), ("6", "nRST", "RST"),
            ("7", "AGND, shield", None)]
IMU_TOP = 196           # y of position 1
IMU_TWIST_HALF = 6.5
IMU_X = dict(housing=262, jacket0=430, braid0=438, brk=790, cut=1150, pads=1318, board0=1296,
             board1=1560)
IMU_NOTES = [
    (40, 500, ["Pin 1 of the HAT socket is the end marked on the silkscreen (the left end, "
               "see the connector map). The braid goes to position 7 (AGND) only,"]),
    (40, 524, ["never to pin 2 (DGND). Breakout pads are drawn in pin order: solder each wire "
               "to the pad with that name. The other pads stay free."]),
]

# -- trigger (h06) -----------------------------------------------------------------------------
TRIG_H = 380
TRIG_TITLE = "Camera trigger cable: one per camera, J_TRIG_CSI1 and J_TRIG_CSI2"
TRIG_SUB = ("Two stranded 28 AWG wires twisted together (about 2 to 3 turns per cm), no "
            "shield; HAT to camera plus slack")
TRIG_PINS = [("1", "trigger, 1.8 V", "T+", "Trig+"), ("2", "DGND (return)", "T−",
                                                       "Trig−")]
TRIG_TOP = 186
TRIG_TWIST_HALF = 6.5
TRIG_X = dict(housing=262, tw0=380, brk=760, tw1=1120, socket=1200, module0=1262,
              module1=1500)
TRIG_NOTES = [
    (40, 314, ["Swapped at the camera: no frames in trigger mode, nothing is damaged. Other "
               "IMX296 modules name the pins XTR+ / XTR−; the Raspberry Pi"]),
    (40, 338, ["Global Shutter Camera has solder pads XTR and GND and needs a resistor removed "
               "(h01 §3.1). Label both ends TRIG 1 or TRIG 2."]),
]


# -- drawing helpers ---------------------------------------------------------------------------
def labels_block(x, y, lines, size=SIZE_TEXT, colour=INK2, pitch=24, anchor="start") -> list:
    """Text lines; a line starting with '!' gets the caution mark in front."""
    out = []
    for k, ln in enumerate(lines):
        yy = y + k * pitch
        if ln.startswith("!"):
            ln = ln[1:]
            out.append(rect(x - 14, yy - 16, 6, 20, stroke="none", fill=CAUTION, width=0))
        out.append(text(x, yy, ln, size, colour, anchor=anchor))
    return out


def twisted(x0: float, x1: float, yc: float, half: float, ident: str) -> str:
    """Two wires twisted around ``yc`` from ``x0`` to ``x1``; the upper wire starts and ends on
    top, the wire on top alternates at every crossing (gap drawn in the page colour)."""
    n = max(1, round((x1 - x0) / TWIST_PERIOD))
    per = (x1 - x0) / n
    items = []
    for i in range(2 * n):
        xa = x0 + i * per / 2
        xs = [xa + per / 2 * j / 12 for j in range(13)]

        def wire(sign):
            return [(x, yc - sign * half * math.cos(2 * math.pi * (x - x0) / per)) for x in xs]

        under, over = (wire(-1), wire(1)) if i % 2 == 0 else (wire(1), wire(-1))
        items += [line(under, INK, WIRE_W), line(over, HALO, HALO_W, cap="butt"),
                  line(over, INK, WIRE_W)]
    return group(ident, items)


def lead(x0, y0, x1, y1, colour=INK, width=WIRE_W) -> str:
    """A wire between two points with horizontal ends (cubic)."""
    xm = (x0 + x1) / 2
    return path(f"M{x0:.1f},{y0:.1f} C{xm:.1f},{y0:.1f} {xm:.1f},{y1:.1f} {x1:.1f},{y1:.1f}",
                colour, width)


def cable_break(x: float, y0: float, y1: float) -> str:
    """Two slanted lines with a gap: length not to scale."""
    s, g = 10, 9
    poly = (f"M{x - s:.1f},{y1:.1f} L{x + s:.1f},{y0:.1f} L{x + s + g:.1f},{y0:.1f} "
            f"L{x - s + g:.1f},{y1:.1f} Z")
    return group(f"break-{x:.0f}-{y0:.0f}", [
        path(poly, "none", 0, fill=HALO),
        line([(x - s, y1), (x + s, y0)], MUTED, 1.8),
        line([(x - s + g, y1), (x + s + g, y0)], MUTED, 1.8)])


def socket(x, y) -> str:
    w, h = SOCKET
    return rect(x, y - h / 2, w, h, stroke=INK, fill=WHITE, width=1.6, r=2)


def snap(x, y) -> str:
    return group(f"snap-{x:.0f}-{y:.0f}", [circle(x, y, SNAP_R, INK, WHITE, 2),
                                          circle(x, y, 3.2, INK, INK, 1)])


def heat_shrink(x, y0, y1) -> str:
    return rect(x - 8, y0, 16, y1 - y0, stroke=MUTED, fill=FAINT, width=1.4, r=3)


def jst_housing(fig: Figure, x, y_top, n, used, ident, horizontal=False) -> list[tuple]:
    """A JST-SH housing of ``n`` positions; ``used`` maps position -> colour of its contact.
    Returns the contact points (right side, or bottom side when horizontal)."""
    items, pts = [], []
    for k in range(n):
        if horizontal:
            cx, cy = x + k * CELL, y_top
            items.append(rect(cx, cy, CELL, CELL, stroke=INK, fill=WHITE, width=1.6))
            pts.append((cx + CELL / 2, cy))
            num_xy = (cx + CELL / 2, cy + CELL / 2 + 6)
        else:
            cx, cy = x, y_top + k * CELL - CELL / 2
            items.append(rect(cx, cy, CELL, CELL, stroke=INK, fill=WHITE, width=1.6))
            pts.append((cx + CELL, cy + CELL / 2))
            num_xy = (cx + CELL / 2, cy + CELL / 2 + 6)
        pos = k + 1
        if pos in used:
            items.append(circle(num_xy[0], num_xy[1] - 6, 9, used[pos], used[pos], 1))
            items.append(text(*num_xy, str(pos), SIZE_SMALL, WHITE, "bold", "middle"))
        else:
            items.append(text(*num_xy, str(pos), SIZE_SMALL, MUTED, anchor="middle"))
    fig.add("connectors", group(ident, items))
    return pts


def title(fig: Figure, t: str, sub: str) -> None:
    fig.add("labels", text(40, 50, t, SIZE_TITLE, INK, "bold", ident="title"),
            text(40, 82, sub, SIZE_TEXT, INK2, ident="subtitle"))


def heads(fig: Figure, items: list[tuple[float, str, str]], y: float = 128) -> None:
    fig.add("labels", group("column-heads", [text(x, y, s, SIZE_HEAD, INK, "bold", a)
                                             for x, s, a in items]))


# -- sEMG ----------------------------------------------------------------------------------------
def emg() -> Figure:
    X = EMG_X
    fig = Figure(W, EMG_H, "JTS-MM sEMG cable wiring", LAYERS)
    title(fig, EMG_TITLE, EMG_SUB)
    heads(fig, [(40, "HAT end", "start"), ((X["jacket0"] + X["cut"]) / 2, "cable", "middle"),
                (X["snap"] - 20, "electrode end (on the face)", "start")])
    sw, sh = SOCKET
    bus_pts = []
    for name, cy, chans in EMG_CABLES:
        top, bot = cy - EMG_PAIR_DY - 19, cy + EMG_PAIR_DY + 19
        fig.add("cable", group(f"jacket-{name}", [
            rect(X["jacket0"], top, X["cut"] - X["jacket0"], bot - top, stroke=MUTED,
                 width=JACKET_W, r=12)]))
        fig.add("labels", text(X["jacket0"] + 10, top - 10, f"{name} cable", SIZE_SMALL, INK2,
                               "bold"))
        for p, (ch, muscle) in enumerate(chans):
            pc = cy + (2 * p - 1) * EMG_PAIR_DY
            ident = f"CH{ch}"
            # foil shield of the pair, cut back at the electrode end and covered
            fig.add("shield", group(f"foil-{ident}", [
                rect(X["foil0"], pc - 14, X["cut"] - X["foil0"], 28, stroke=SHIELD,
                     width=FOIL_W, r=9)]))
            fig.add("cable", heat_shrink(X["cut"], pc - 17, pc + 17))
            # wires: HAT sockets -> twisted pair -> pigtail -> snaps
            items = []
            rows = (pc - EMG_ROW_DY, pc + EMG_ROW_DY)
            ends = (pc - EMG_TWIST_HALF, pc + EMG_TWIST_HALF)
            for r, e in zip(rows, ends):
                items.append(lead(X["socket"] + sw, r, X["jacket0"] - 2, e))
                items.append(line([(X["jacket0"] - 2, e), (X["foil0"] + 8, e)], INK, WIRE_W))
                items.append(lead(X["pig1"], e, X["snap"] - SNAP_R, r))
            fig.add("wires", group(f"leads-{ident}", items))
            fig.add("wires", twisted(X["foil0"] + 8, X["pig1"], pc, EMG_TWIST_HALF,
                                     f"pair-{ident}"))
            fig.add("connectors", group(f"sockets-{ident}", [socket(X["socket"], r)
                                                             for r in rows]))
            fig.add("connectors", group(f"snaps-{ident}", [snap(X["snap"], r) for r in rows]))
            fig.add("labels", group(f"hat-{ident}", [
                text(X["socket"] - 10, rows[0] + 6,
                     [(f"J_EMG_P1 pin {ch}", "bold"), (f"  IN{ch}P", "normal")],
                     SIZE_SMALL, INK, anchor="end"),
                text(X["socket"] - 10, rows[1] + 6,
                     [(f"J_EMG_N1 pin {ch}", "bold"), (f"  IN{ch}N", "normal")],
                     SIZE_SMALL, INK, anchor="end")]))
            fig.add("labels", group(f"snap-{ident}", [
                text(X["snaplabel"], rows[0] + 6, f"CH{ch} +", SIZE_SMALL, INK, "bold"),
                text(X["snaplabel"], rows[1] + 6, f"CH{ch} −", SIZE_SMALL, INK, "bold"),
                text(X["muscle"], pc + 6, muscle, SIZE_SMALL, INK2)]))
        # drain wires of both pairs, twisted together at the HAT end, to the shield wire
        dy = bot + 26
        fig.add("shield", group(f"drain-{name}", [
            line([(X["foil0"] + 4, cy + EMG_PAIR_DY + 14), (X["foil0"] - 18, dy),
                  (X["bus"], dy)], SHIELD, WIRE_W)]))
        bus_pts.append((X["bus"], dy))
        fig.add("breaks", cable_break(X["brk"], top - 6, bot + 6))
    # shield wire: joined drains -> 7-pin housing, position 7 only -> J_IMU_DP1
    px0, py0 = EMG_PLUG
    pins = jst_housing(fig, px0, py0, 7, {7: SHIELD}, "plug-shield", horizontal=True)
    p7 = pins[6]
    fig.add("shield", group("shield-wire", [
        line([bus_pts[0], (X["bus"], py0 - 22), (p7[0], py0 - 22), p7], SHIELD, WIRE_W),
        *[circle(x, y, 4, SHIELD, SHIELD, 1) for x, y in bus_pts]]))
    fig.add("labels", group("label-plug", [
        text(px0 + 7 * CELL + 16, py0 + 21, [("J_IMU_DP1", "bold"),
                                             ("  shield wire, contact in position 7 only (AGND)",
                                              "normal")], SIZE_SMALL, INK),
        *labels_block(px0 + 7 * CELL + 16, py0 + 45,
                      ["!positions 1 to 6 stay empty (pin 1 is +3.3 V, pin 2 DGND)"],
                      SIZE_SMALL)]))
    fig.add("labels", text(X["bus"] + 14, EMG_CABLES[-1][1] + EMG_PAIR_DY + 19 + 54,
                           "shield wire: the drain wires of all three cables soldered to it",
                           SIZE_SMALL, INK2))
    # DRL lead
    y = EMG_DRL_Y
    fig.add("wires", group("drl", [line([(X["socket"] + sw, y), (X["snap"] - SNAP_R, y)], INK,
                                        WIRE_W)]))
    fig.add("breaks", cable_break(X["brk"], y - 10, y + 10))
    fig.add("connectors", socket(X["socket"], y), snap(X["snap"], y))
    fig.add("labels", group("label-drl", [
        text(X["socket"] - 10, y + 6, [("J_EMG_DRL1", "bold"), ("  DRL", "normal")], SIZE_SMALL,
             INK, anchor="end"),
        text(X["jacket0"] + 10, y - 12, "DRL lead, unshielded", SIZE_SMALL, INK2, "bold"),
        text(X["snaplabel"], y + 6, "DRL", SIZE_SMALL, INK, "bold"),
        text(X["muscle"], y + 6, "forehead", SIZE_SMALL, INK2)]))
    # cut back and pigtail
    c1 = EMG_CABLES[0][1] - EMG_PAIR_DY - 19
    fig.add("labels", group("dim-pigtail", [
        line([(X["cut"], c1 - 28), (X["pig1"], c1 - 28)], INK2, 1.4),
        line([(X["cut"], c1 - 34), (X["cut"], c1 - 22)], INK2, 1.4),
        line([(X["pig1"], c1 - 34), (X["pig1"], c1 - 22)], INK2, 1.4),
        text((X["cut"] + X["pig1"]) / 2, c1 - 38, "5 to 10 cm unshielded", SIZE_SMALL, INK2,
             anchor="middle")]))
    fig.add("labels", group("label-cut", [
        line([(X["cut"] - 4, c1 - 4), (X["cut"] - 22, c1 - 24)], INK2, 1.4),
        text(X["cut"] - 26, c1 - 28, "foil and drain cut back, heat-shrink (not connected)",
             SIZE_SMALL, INK2, anchor="end")]))
    for x, y, lines in EMG_NOTES:
        fig.add("labels", group(f"note-{y}", labels_block(x, y, lines, SIZE_SMALL, pitch=22)))
    return fig


# -- IMU -------------------------------------------------------------------------------------------
def imu() -> Figure:
    X = IMU_X
    fig = Figure(W, IMU_H, "JTS-MM IMU cable wiring", LAYERS)
    title(fig, IMU_TITLE, IMU_SUB)
    heads(fig, [(40, "HAT end: SHR-07V-S-B (7-pin JST-SH)", "start"),
                ((X["jacket0"] + X["cut"]) / 2, "cable", "middle"),
                (X["board0"], "Adafruit 4754 (BNO085)", "start")], y=140)
    pts = jst_housing(fig, X["housing"], IMU_TOP, 7, {**{k: INK for k in range(1, 7)}, 7: SHIELD},
                      "housing")
    fig.add("labels", group("hat-pins", [
        text(X["housing"] - 12, IMU_TOP + k * CELL + 6, sig, SIZE_SMALL, INK, anchor="end")
        for k, (_, sig, _) in enumerate(IMU_PINS)]))
    ys = [IMU_TOP + k * CELL for k in range(7)]
    centres = [(ys[0] + ys[1]) / 2, (ys[2] + ys[3]) / 2, (ys[4] + ys[5]) / 2]
    top, bot = centres[0] - 30, centres[2] + 30
    fig.add("cable", rect(X["jacket0"], top, X["cut"] - X["jacket0"], bot - top, stroke=MUTED,
                          width=JACKET_W, r=12))
    fig.add("shield", group("braid", [
        rect(X["braid0"], top + 6, X["cut"] - X["braid0"], bot - top - 12, stroke=SHIELD,
             width=FOIL_W, r=10),
        rect(X["braid0"] + 5, top + 11, X["cut"] - X["braid0"] - 10, bot - top - 22,
             stroke=SHIELD, width=1.2, r=8)]))
    fig.add("cable", heat_shrink(X["cut"], top + 2, bot - 2))
    pad_ys = ys[:6]
    for p, pc in enumerate(centres):
        items = []
        for k, e in ((2 * p, pc - IMU_TWIST_HALF), (2 * p + 1, pc + IMU_TWIST_HALF)):
            items.append(lead(pts[k][0], ys[k], X["jacket0"] - 2, e))
            items.append(line([(X["jacket0"] - 2, e), (X["braid0"] + 14, e)], INK, WIRE_W))
            items.append(lead(X["cut"] + 10, e, X["pads"] - 9, pad_ys[k]))
        fig.add("wires", group(f"leads-pair{p + 1}", items))
        fig.add("wires", twisted(X["braid0"] + 14, X["cut"] + 10, pc, IMU_TWIST_HALF,
                                 f"pair-{p + 1}"))
    fig.add("breaks", cable_break(X["brk"], top - 6, bot + 6))
    # braid -> one insulated strand -> position 7
    fig.add("shield", group("braid-strand", [
        lead(X["braid0"] + 2, bot - 8, pts[6][0], ys[6], SHIELD, WIRE_W + 0.6)]))
    fig.add("labels", group("label-braid", [
        text(X["jacket0"] + 6, bot + 46, "braid twisted to one strand, insulated, into position "
             "7 (AGND), at the HAT end only", SIZE_SMALL, INK2)]))
    fig.add("labels", group("label-cut", [
        line([(X["cut"] + 2, bot + 2), (X["cut"] + 14, bot + 26)], INK2, 1.4),
        *labels_block(X["cut"] + 4, bot + 46, ["braid cut back to the jacket,",
                                               "heat-shrink over it"], SIZE_SMALL, pitch=21)]))
    # breakout
    b0, b1 = X["board0"], X["board1"]
    fig.add("connectors", group("breakout", [
        rect(b0, ys[0] - 26, b1 - b0, ys[5] - ys[0] + 52, stroke=INK, fill=WHITE, width=2, r=10),
        *[circle(X["pads"], y, 9, INK, WHITE, 2.2) for y in pad_ys],
        *[circle(X["pads"], y, 3.4, INK, INK, 1) for y in pad_ys]]))
    fig.add("labels", group("pads", [
        text(X["pads"] + 20, y + 6, pad, SIZE_SMALL, INK, "bold")
        for y, (_, _, pad) in zip(pad_ys, IMU_PINS)]))
    fig.add("labels", group("label-solder", labels_block(
        X["pads"] + 96, (ys[0] + ys[5]) / 2 - 4, ["wires soldered", "to the pads"], SIZE_SMALL,
        pitch=21)))
    for x, y, lines in IMU_NOTES:
        fig.add("labels", group(f"note-{y}", labels_block(x, y, lines, SIZE_SMALL, pitch=22)))
    return fig


# -- trigger ---------------------------------------------------------------------------------------
def trigger() -> Figure:
    X = TRIG_X
    fig = Figure(W, TRIG_H, "JTS-MM camera trigger cable wiring", LAYERS)
    title(fig, TRIG_TITLE, TRIG_SUB)
    heads(fig, [(40, "HAT end: SHR-02V-S-B (2-pin JST-SH)", "start"),
                ((X["tw0"] + X["tw1"]) / 2, "cable", "middle"),
                (X["module0"], "camera module (IMX296)", "start")], y=132)
    pts = jst_housing(fig, X["housing"], TRIG_TOP, 2, {1: INK, 2: INK}, "housing")
    ys = [TRIG_TOP, TRIG_TOP + CELL]
    yc = (ys[0] + ys[1]) / 2
    fig.add("labels", group("hat-pins", [
        text(X["housing"] - 12, y + 6, sig, SIZE_SMALL, INK, anchor="end")
        for y, (_, sig, _, _) in zip(ys, TRIG_PINS)]))
    items = []
    for k, e in ((0, yc - TRIG_TWIST_HALF), (1, yc + TRIG_TWIST_HALF)):
        items.append(lead(pts[k][0], ys[k], X["tw0"], e))
        items.append(lead(X["tw1"], e, X["socket"], ys[k]))
    fig.add("wires", group("leads", items))
    fig.add("wires", twisted(X["tw0"], X["tw1"], yc, TRIG_TWIST_HALF, "pair"))
    fig.add("breaks", cable_break(X["brk"], yc - 22, yc + 22))
    fig.add("connectors", group("sockets", [socket(X["socket"], y) for y in ys]))
    m0, m1 = X["module0"], X["module1"]
    pin_x = m0 + 24
    fig.add("connectors", group("module", [
        rect(m0, ys[0] - 26, m1 - m0, ys[1] - ys[0] + 52, stroke=INK, fill=WHITE, width=2, r=10),
        *[line([(X["socket"] + 6, y), (pin_x, y)], INK, 3.2, cap="butt") for y in ys],
        *[rect(pin_x - 5, y - 5, 10, 10, stroke=INK, fill=INK, width=1) for y in ys]]))
    fig.add("labels", group("socket-labels", [
        text(X["socket"] + SOCKET[0] / 2, ys[0] - 14, TRIG_PINS[0][2], SIZE_SMALL, INK, "bold",
             "middle"),
        text(X["socket"] + SOCKET[0] / 2, ys[1] + 28, TRIG_PINS[1][2], SIZE_SMALL, INK, "bold",
             "middle")]))
    fig.add("labels", group("module-pins", [
        text(pin_x + 18, y + 6, pin, SIZE_SMALL, INK, "bold")
        for y, (_, _, _, pin) in zip(ys, TRIG_PINS)]))
    fig.add("labels", text(pin_x + 96, yc + 6, "header pins", SIZE_SMALL, INK2))
    for x0, x1, lab in ((pts[0][0] + 6, X["tw0"], "2 to 3 cm untwisted"),
                        (X["tw1"], X["socket"], "2 to 3 cm untwisted")):
        fig.add("labels", group(f"dim-{x0:.0f}", [
            line([(x0, ys[1] + 34), (x1, ys[1] + 34)], INK2, 1.4),
            line([(x0, ys[1] + 28), (x0, ys[1] + 40)], INK2, 1.4),
            line([(x1, ys[1] + 28), (x1, ys[1] + 40)], INK2, 1.4),
            text((x0 + x1) / 2, ys[1] + 60, lab, SIZE_SMALL, INK2, anchor="middle")]))
    fig.add("labels", text((X["tw0"] + X["brk"]) / 2, ys[0] - 22, "twisted pair, no shield",
                           SIZE_SMALL, INK2, anchor="middle"))
    for x, y, lines in TRIG_NOTES:
        fig.add("labels", group(f"note-{y}", labels_block(x, y, lines, SIZE_SMALL, pitch=22)))
    return fig


FIGURES = {"emg": emg, "imu": imu, "trigger": trigger}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", choices=sorted(FIGURES), help="draw one diagram only")
    a = ap.parse_args()
    for name, make in FIGURES.items():
        if a.only in (None, name):
            publish(make(), f"wiring_{name}")


if __name__ == "__main__":
    main()
