#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Connector map of the HAT for the build guide: every connector a builder touches, on the
real board.

    software/jtsmm/.venv/bin/python scripts/media/hat_connectors.py

Reads ``hardware/jtsmm_hat/jtsmm_hat.kicad_pcb`` (positions, courtyards, pads and their nets)
and plots its F.Silkscreen and F.Mask with ``kicad-cli pcb export svg`` from a copy in a
temporary folder, so the KiCad project is never touched. Before drawing, it checks every pin
fact the labels state against the pad nets of the board (sEMG inputs and the crossed channels
2, 4, 6, IMU socket pinout, trigger, SWD, BOOTSEL, AGND test pad) and that all labelled parts
sit on the top side; a changed board stops the script with the fact that no longer holds.

Writes ``docs/media/assembly/hat_connectors.svg`` with the named Inkscape layers ``background``,
``board`` (outline, pads, silkscreen; vector), ``highlights`` (an outline per connector),
``pin1`` (pin 1 marks and pin numbers), ``leaders`` and ``labels`` (text as text), and the
exports ``hat_connectors.png`` and ``hat_connectors_dark.png`` (``svgfig.publish``). The
script overwrites the SVG: change the parameters below, not the SVG.
"""

from __future__ import annotations

import math
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from media_common import ROOT, need, run  # noqa: E402
from svgfig import (BOARD, CAUTION, CONTEXT, FAINT, IMU, INK, INK2, MUTED, SEMG, SHIELD,  # noqa: E402
                    TRIG, Figure, circle, group, line, publish, rect, text)

PCB = ROOT / "hardware" / "jtsmm_hat" / "jtsmm_hat.kicad_pcb"
STEM = "hat_connectors"

# -- layout (px of the canvas; the PNG is exported 1600 px wide) ----------------------------
W, H = 1600, 800
SCALE = 8.4                      # px per mm of the board
ORIGIN_MM = (-35.0, 0.0)         # board corner (left, top) in KiCad coordinates ...
ORIGIN_PX = (380.0, 150.0)       # ... and on the canvas
PAD_MM = 0.25                    # margin of a highlight around the pads (or courtyard)
BOX_FROM_COURTYARD = {"SW_BOOTSEL1"}   # parts boxed by their courtyard, not pads
TITLE = "JTS-MM HAT, board rev 0.0.1, top side: the connectors of the build"
SIZE_TITLE, SIZE_REF, SIZE_TEXT, SIZE_PIN = 28, 21, 19, 16
LINE = 23                        # line pitch of the labels
LEGEND = [(SEMG, "sEMG"), (IMU, "IMU"), (TRIG, "camera trigger"), (SHIELD, "shield, AGND"),
          (INK, "Pi and MCU"), (CAUTION, "caution")]
LEGEND_XY = (40, 92)
LAYERS = ("board", "highlights", "leaders", "pin1", "labels")   # bottom to top
LEGEND_CHAR_PX = 7.6              # mean width of a legend character (spacing estimate)

# Connectors: reference -> hue of the highlight. All must be on the top side (F.Cu).
PARTS = {
    "J_EMG_P1": SEMG, "J_EMG_N1": SEMG, "J_EMG_DRL1": SEMG,
    "J_IMU_MTA1": IMU, "J_IMU_CRA1": IMU, "J_IMU_DP1": SHIELD, "TP_AGND1": SHIELD,
    "J_TRIG_CSI1": TRIG, "J_TRIG_CSI2": TRIG,
    "J_SWD1": INK, "J_USB1": INK, "SW_BOOTSEL1": INK, "J1": INK,
}

# Labels: id, text position (x, y of the first line), anchor, lines, leaders.
# A leader is a list of points, the last one may be a part side.
# A line is a string or a list of (text, weight) runs; a line starting with "!" is a caution
# (vermillion mark in front). A leader runs from a point near the label to a side of a part
# ("left", "right", "top", "bottom", "centre") or to an explicit point.
LABELS = [
    dict(id="J_EMG_DRL1", xy=(350, 318), anchor="end",
         lines=[[("J_EMG_DRL1", "bold"), ("  DRL (bias) electrode", "normal")]],
         leaders=[((356, 312), ("J_EMG_DRL1", "left"))]),
    dict(id="J_EMG_P1", xy=(350, 398), anchor="end",
         lines=[[("J_EMG_P1", "bold"), ("  sEMG +", "normal")],
                "IN1P to IN6P, pin 1 = square pad",
                "(bottom), pin 6 at the top"],
         leaders=[((356, 392), ("J_EMG_P1", "left"))]),
    dict(id="J_EMG_N1", xy=(350, 520), anchor="end",
         lines=[[("J_EMG_N1", "bold"), ("  sEMG −", "normal")],
                "IN1N to IN6N, both wires of a",
                "pair on the same pin number"],
         leaders=[((356, 514), ("J_EMG_N1", "bottom"))]),
    dict(id="caution_emg", xy=(40, 610), anchor="start",
         lines=["!Channels 2, 4 and 6 are crossed on",
                "board rev 0.0.1: their J_EMG_P1 pin",
                "reaches the inverting input."]),
    dict(id="J1", xy=(947, 132), anchor="middle",
         lines=[[("J1", "bold"), ("  Raspberry Pi socket, 2 × 20, bottom entry: the Pi's pins "
                                  "enter from below", "normal")]],
         leaders=[]),
    dict(id="SW_BOOTSEL1", xy=(1250, 228), anchor="start",
         lines=[[("SW_BOOTSEL1", "bold"), ("  BOOTSEL button", "normal")],
                "(SW_RESET1 to its left: RESET)"],
         leaders=[((1244, 222), (1072, 222))]),      # between J1 and J_USB1
    dict(id="J_USB1", xy=(1250, 296), anchor="start",
         lines=[[("J_USB1", "bold"), ("  USB-C, short cable", "normal")],
                "to a USB port of the Pi (data)"],
         leaders=[((1244, 290), ("J_USB1", "right"))]),
    dict(id="J_TRIG", xy=(1250, 372), anchor="start",
         lines=[[("J_TRIG_CSI1, J_TRIG_CSI2", "bold")],
                "camera trigger, one per camera:",
                "pin 1 = trigger, 1.8 V",
                "pin 2 = DGND"],
         leaders=[((1244, 366), ("J_TRIG_CSI1", "right")), ((1244, 366), ("J_TRIG_CSI2", "right"))]),
    dict(id="TP_AGND1", xy=(40, 702), anchor="start",
         lines=[[("TP_AGND1", "bold"), ("  AGND test pad", "normal")],
                "(shield-wire continuity check)"],
         leaders=[((250, 682), ("TP_AGND1", "centre"))]),
    dict(id="J_SWD1", xy=(392, 702), anchor="start",
         lines=[[("J_SWD1", "bold"), ("  SWD, first flash", "normal")],
                "1 DGND, 2 SWCLK, 3 SWDIO",
                "!Debug Probe cable: 1 SWCLK, 2 GND,",
                "swap contacts 1 and 2"],
         leaders=[((600, 682), ("J_SWD1", "bottom"))]),
    dict(id="J_IMU_MTA1", xy=(812, 672), anchor="middle",
         lines=[[("J_IMU_MTA1", "bold")], "jaw-array IMU"],
         leaders=[((818, 652), ("J_IMU_MTA1", "bottom"))]),
    dict(id="J_IMU_CRA1", xy=(968, 672), anchor="middle",
         lines=[[("J_IMU_CRA1", "bold")], "head-array IMU"],
         leaders=[((955, 652), ("J_IMU_CRA1", "bottom"))]),
    dict(id="J_IMU_DP1", xy=(1100, 672), anchor="start",
         lines=[[("J_IMU_DP1", "bold"), ("  free IMU socket:", "normal")],
                "pin 7 = AGND, sEMG shield wire"],
         leaders=[((1094, 664), ("J_IMU_DP1", "bottom"))]),
    dict(id="imu_pinout", xy=(756, 742), anchor="start",
         lines=["All three IMU sockets: 7-pin JST-SH, pin 1 at the left end:",
                "1 +3.3 V, 2 DGND, 3 SDA, 4 SCL, 5 INT, 6 nRST, 7 AGND (shield)"]),
]

# Pin marks: reference -> list of (pad number, label offset in px from the pad, text anchor);
# pin 1 gets a filled dot, every listed pad its number.
PINS = {
    "J_EMG_P1": [("1", (-24, 6), "middle"), ("6", (-24, 6), "middle")],
    "J_EMG_N1": [("1", (24, 6), "middle"), ("6", (24, 6), "middle")],
    "J_IMU_MTA1": [("1", (0, -16), "middle"), ("7", (0, -16), "middle")],
    "J_IMU_CRA1": [("1", (0, -16), "middle"), ("7", (0, -16), "middle")],
    "J_IMU_DP1": [("1", (0, -16), "middle"), ("7", (0, -16), "middle")],
    "J_TRIG_CSI1": [("1", (-21, 6), "middle")],
    "J_TRIG_CSI2": [("1", (-21, 6), "middle")],
    "J_SWD1": [("1", (-22, 6), "middle")],
}


# -- board file -----------------------------------------------------------------------------
def parse_sexpr(s: str) -> list:
    stack: list[list] = [[]]
    for m in re.finditer(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+', s):
        t = m.group(0)
        if t == "(":
            stack.append([])
        elif t == ")":
            node = stack.pop()
            stack[-1].append(node)
        else:
            stack[-1].append(t[1:-1] if t.startswith('"') else t)
    return stack[0][0]


def kids(node: list, name: str) -> list[list]:
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def kid(node: list, name: str) -> list | None:
    k = kids(node, name)
    return k[0] if k else None


def rot(x: float, y: float, deg: float) -> tuple[float, float]:
    """KiCad rotation of a footprint-local point (counter-clockwise on screen, y down)."""
    a = math.radians(deg)
    return x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)


class Footprint:
    def __init__(self, node: list):
        props = {p[1]: p[2] for p in kids(node, "property")}
        self.ref, self.value = props.get("Reference", ""), props.get("Value", "")
        self.layer = kid(node, "layer")[1]
        at = [float(v) for v in kid(node, "at")[1:]]
        self.x, self.y, self.rot = at[0], at[1], (at[2] if len(at) > 2 else 0.0)
        self.pads: dict[str, dict] = {}
        for p in kids(node, "pad"):
            px, py = (float(v) for v in kid(p, "at")[1:3])
            gx, gy = self.to_board(px, py)
            net = kid(p, "net")
            self.pads.setdefault(p[1], {"shape": p[3], "x": gx, "y": gy,
                                        "net": net[1] if net else None})
        # box of the highlight: the pads (with their sizes), or the courtyard for the parts
        # in BOX_FROM_COURTYARD
        side = "F" if self.layer == "F.Cu" else "B"
        pts = []
        if self.ref in BOX_FROM_COURTYARD:
            for g in node:
                if not (isinstance(g, list) and g[0] in ("fp_line", "fp_rect", "fp_poly",
                                                          "fp_arc", "fp_circle")):
                    continue
                if kid(g, "layer")[1] != f"{side}.CrtYd":
                    continue
                for k in ("start", "end", "mid", "center"):
                    if kid(g, k):
                        pts.append(tuple(float(v) for v in kid(g, k)[1:3]))
                if kid(g, "pts"):
                    pts += [tuple(float(v) for v in xy[1:3]) for xy in kids(kid(g, "pts"), "xy")]
        if not pts:
            for p in kids(node, "pad"):
                at = [float(v) for v in kid(p, "at")[1:]]
                prot = (at[2] if len(at) > 2 else 0.0) - self.rot
                sx, sy = (float(v) for v in kid(p, "size")[1:3])
                for cx, cy in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2),
                               (-sx / 2, sy / 2)):
                    dx, dy = rot(cx, cy, prot)
                    pts.append((at[0] + dx, at[1] + dy))
        gp = [self.to_board(*p) for p in pts or [(0.0, 0.0)]]   # logos have no pads
        self.bbox = (min(p[0] for p in gp), min(p[1] for p in gp),
                     max(p[0] for p in gp), max(p[1] for p in gp))

    def to_board(self, x: float, y: float) -> tuple[float, float]:
        dx, dy = rot(x, y, self.rot)
        return self.x + dx, self.y + dy


def load_board(pcb: Path) -> tuple[dict[str, Footprint], list]:
    root = parse_sexpr(pcb.read_text(encoding="utf-8"))
    fps = {f.ref: f for f in (Footprint(n) for n in kids(root, "footprint"))}
    edges = []
    for g in root:
        if isinstance(g, list) and g[0] in ("gr_line", "gr_arc") and kid(g, "layer") \
                and kid(g, "layer")[1] == "Edge.Cuts":
            seg = {k: tuple(float(v) for v in kid(g, k)[1:3]) for k in ("start", "mid", "end")
                   if kid(g, k)}
            edges.append(seg)
    return fps, edges


# -- facts ------------------------------------------------------------------------------------
def net_members(fps: dict[str, Footprint]) -> dict[str, list[tuple[str, str]]]:
    nets: dict[str, list] = {}
    for f in fps.values():
        for num, p in f.pads.items():
            if p["net"]:
                nets.setdefault(p["net"], []).append((f.ref, num))
    return nets


def emg_input(fps, nets, start_net: str) -> str:
    """The ADS1299 input net (``/emg/INxP`` or ``/emg/INxN``) a header net reaches through
    the series resistor array (RN, pin p <-> 9 - p) and the common-mode filter (FL, 1-2, 4-3)."""
    other = {"RN": lambda p: str(9 - int(p)), "FL": lambda p: {"1": "2", "2": "1", "4": "3",
                                                               "3": "4"}[p]}
    net, seen = start_net, set()
    for _ in range(4):
        if re.fullmatch(r"/emg/IN\d[PN]", net):
            return net
        seen.add(net)
        nxt = None
        for ref, num in nets[net]:
            kind = re.match(r"[A-Z]+", ref).group(0)
            if kind in other:
                cand = fps[ref].pads[other[kind](num)]["net"]
                if cand not in seen:
                    nxt = cand
        if nxt is None:
            break
        net = nxt
    raise SystemExit(f"sEMG input not found from {start_net}")


def check_facts(fps: dict[str, Footprint]) -> None:
    """Every pin fact of the labels, against the pad nets of the board."""
    nets = net_members(fps)

    def need_net(ref, pad, pattern):
        n = fps[ref].pads[pad]["net"] or ""
        if not re.search(pattern, n):
            raise SystemExit(f"{ref} pad {pad}: net {n!r} does not match {pattern!r}")

    for ref in PARTS:
        if fps[ref].layer != "F.Cu":
            raise SystemExit(f"{ref} is on {fps[ref].layer}: draw a bottom-side map")
    for k in range(1, 7):
        need_net("J_EMG_P1", str(k), rf"IN{k}P\)?$")
        need_net("J_EMG_N1", str(k), rf"IN{k}N\)?$")
        p_in = emg_input(fps, nets, fps["J_EMG_P1"].pads[str(k)]["net"])
        n_in = emg_input(fps, nets, fps["J_EMG_N1"].pads[str(k)]["net"])
        want = (f"/emg/IN{k}N", f"/emg/IN{k}P") if k % 2 == 0 else (f"/emg/IN{k}P",
                                                                    f"/emg/IN{k}N")
        if (p_in, n_in) != want:
            raise SystemExit(f"sEMG channel {k}: J_EMG_P1 -> {p_in}, J_EMG_N1 -> {n_in}; "
                             f"the label expects {want}")
    for ref in ("J_EMG_P1", "J_EMG_N1"):
        if fps[ref].pads["1"]["shape"] != "rect":
            raise SystemExit(f"{ref} pin 1 is not the square pad")
    need_net("J_EMG_DRL1", "1", r"DRL")
    imu = {"1": r"^\+3V3D$", "2": r"^DGND$", "5": r"INT", "6": r"IMU_NRST$", "7": r"^AGND$"}
    for ref in ("J_IMU_MTA1", "J_IMU_CRA1", "J_IMU_DP1"):
        for pad, pat in imu.items():
            need_net(ref, pad, pat)
    need_net("J_IMU_MTA1", "3", r"SDA$")
    need_net("J_IMU_MTA1", "4", r"SCL$")
    for ref in ("J_TRIG_CSI1", "J_TRIG_CSI2"):
        need_net(ref, "1", r"XTR\+")
        need_net(ref, "2", r"^DGND$")
    need_net("J_SWD1", "1", r"^DGND$")
    for pad, mcu_pin in (("2", "24"), ("3", "25")):       # RP2350A QFN-60: 24 SWCLK, 25 SWDIO
        n = fps["J_SWD1"].pads[pad]["net"]
        if ("U_MCU1", mcu_pin) not in nets[n]:
            raise SystemExit(f"J_SWD1 pad {pad} does not reach U_MCU1 pin {mcu_pin}")
    need_net("SW_BOOTSEL1", "1", r"^DGND$")
    need_net("TP_AGND1", "1", r"^AGND$")
    for pad in ("A6", "A7"):
        need_net("J_USB1", pad, r"USB1-D[+-]$")
    # pin 1 at the left of the IMU sockets, as the label says
    for ref in ("J_IMU_MTA1", "J_IMU_CRA1", "J_IMU_DP1"):
        xs = [fps[ref].pads[str(k)]["x"] for k in range(1, 8)]
        if xs != sorted(xs):
            raise SystemExit(f"{ref}: pin 1 is not the left end")
    # pin 1 of the sEMG headers at the bottom
    for ref in ("J_EMG_P1", "J_EMG_N1"):
        if not fps[ref].pads["1"]["y"] > fps[ref].pads["6"]["y"]:
            raise SystemExit(f"{ref}: pin 1 is not at the bottom")
    print("pin facts verified against the pad nets of", PCB.relative_to(ROOT))


# -- drawing --------------------------------------------------------------------------------
def px(x: float, y: float) -> tuple[float, float]:
    return (ORIGIN_PX[0] + SCALE * (x - ORIGIN_MM[0]), ORIGIN_PX[1] + SCALE * (y - ORIGIN_MM[1]))


def outline_path(edges: list) -> str:
    """One closed path through the Edge.Cuts segments (lines and three-point arcs)."""
    segs = [dict(e) for e in edges]
    chain = [segs.pop(0)]
    while segs:
        end = chain[-1]["end"]
        for i, s in enumerate(segs):
            if math.dist(s["start"], end) < 1e-3:
                chain.append(segs.pop(i))
                break
            if math.dist(s["end"], end) < 1e-3:
                s = segs.pop(i)
                s["start"], s["end"] = s["end"], s["start"]
                chain.append(s)
                break
        else:
            raise SystemExit("board outline is not closed")
    x0, y0 = px(*chain[0]["start"])
    d = [f"M{x0:.2f},{y0:.2f}"]
    for s in chain:
        ex, ey = px(*s["end"])
        if "mid" in s:
            (ax, ay), (mx, my), (bx, by) = s["start"], s["mid"], s["end"]
            # circle through the three points
            dd = 2 * (ax * (my - by) + mx * (by - ay) + bx * (ay - my))
            ux = ((ax**2 + ay**2) * (my - by) + (mx**2 + my**2) * (by - ay)
                  + (bx**2 + by**2) * (ay - my)) / dd
            uy = ((ax**2 + ay**2) * (bx - mx) + (mx**2 + my**2) * (ax - bx)
                  + (bx**2 + by**2) * (mx - ax)) / dd
            r = math.dist((ux, uy), (ax, ay)) * SCALE
            cross = (mx - ax) * (by - my) - (my - ay) * (bx - mx)
            sweep = 1 if cross > 0 else 0
            d.append(f"A{r:.2f},{r:.2f} 0 0 {sweep} {ex:.2f},{ey:.2f}")
        else:
            d.append(f"L{ex:.2f},{ey:.2f}")
    return " ".join(d) + " Z"


def kicad_layer(pcb: Path, layer: str, colour: str, tmp: Path) -> str:
    """The plotted layer as SVG elements in board millimetres (page coordinates = KiCad
    coordinates), recoloured, hidden search text and descriptions dropped, numbers rounded."""
    work = tmp / "kicad"
    if not work.exists():
        work.mkdir()
        shutil.copy2(pcb, work / pcb.name)
        pro = pcb.with_suffix(".kicad_pro")
        if pro.exists():
            shutil.copy2(pro, work / pro.name)
    out = tmp / "plot"
    run([need("kicad-cli"), "pcb", "export", "svg", "--mode-multi", "-o", str(out), "-l", layer,
         "--black-and-white", "--exclude-drawing-sheet", "--page-size-mode", "1",
         "--drill-shape-opt", "0", str(work / pcb.name)], capture_output=True)
    name = {"F.SilkS": "F_Silkscreen", "F.Mask": "F_Mask"}[layer]
    svg = (out / f"{pcb.stem}-{name}.svg").read_text(encoding="utf-8")
    body = svg[svg.index(">", svg.index("<svg")) + 1:svg.rindex("</svg>")]
    body = re.sub(r"<title>.*?</title>|<desc>.*?</desc>", "", body, flags=re.S)
    body = re.sub(r"<text[^>]*>.*?</text>", "", body, flags=re.S)
    body = body.replace("#000000", colour)
    body = re.sub(r"(\d+\.\d\d)\d+", r"\1", body)
    body = re.sub(r"\s*\n\s*", "\n", body)
    return body


def side_point(f: Footprint, side) -> tuple[float, float]:
    x0, y0 = px(f.bbox[0] - PAD_MM, f.bbox[1] - PAD_MM)
    x1, y1 = px(f.bbox[2] + PAD_MM, f.bbox[3] + PAD_MM)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    return {"left": (x0, cy), "right": (x1, cy), "top": (cx, y0), "bottom": (cx, y1),
            "centre": (cx, cy)}[side]


def draw(fps: dict[str, Footprint], edges: list, tmp: Path) -> Figure:
    fig = Figure(W, H, "JTS-MM HAT connector map", LAYERS)
    # board: outline (filled), pads (solder-mask openings), silkscreen
    s = SCALE
    tf = (f"translate({ORIGIN_PX[0] - s * ORIGIN_MM[0]:.3f},{ORIGIN_PX[1] - s * ORIGIN_MM[1]:.3f}) "
          f"scale({s:g})")
    fig.add("board",
            f'<path id="outline" d="{outline_path(edges)}" '
            f'style="fill:{BOARD};stroke:{MUTED};stroke-width:1.6;stroke-linejoin:round"/>',
            f'<g id="pads" transform="{tf}">{kicad_layer(PCB, "F.Mask", FAINT, tmp)}</g>',
            f'<g id="silkscreen" transform="{tf}">{kicad_layer(PCB, "F.SilkS", CONTEXT, tmp)}</g>')
    # highlights
    for ref, hue in PARTS.items():
        f = fps[ref]
        x0, y0 = px(f.bbox[0] - PAD_MM, f.bbox[1] - PAD_MM)
        x1, y1 = px(f.bbox[2] + PAD_MM, f.bbox[3] + PAD_MM)
        fig.add("highlights", group(f"hl-{ref}", [
            rect(x0, y0, x1 - x0, y1 - y0, stroke=hue, fill=hue, width=2.6, r=4,
                 fill_opacity=0.14)]))
    # pin marks
    for ref, marks in PINS.items():
        f, hue = fps[ref], PARTS[ref]
        items = []
        for pad, (dx, dy), anchor in marks:
            x, y = px(f.pads[pad]["x"], f.pads[pad]["y"])
            if pad == "1":
                items.append(circle(x, y, 3.6, stroke=INK, fill=INK, width=1))
            items.append(text(x + dx, y + dy, pad, SIZE_PIN, INK, "bold", anchor))
        fig.add("pin1", group(f"pins-{ref}", items))
    # labels and leaders
    for lab in LABELS:
        x, y = lab["xy"]
        items = []
        for k, ln in enumerate(lab["lines"]):
            yy = y + k * LINE
            if isinstance(ln, str) and ln.startswith("!"):
                ln = ln[1:]
                w = 6
                bx = x - 14 if lab["anchor"] == "start" else x + 8
                items.append(rect(bx, yy - 16, w, 20, stroke="none", fill=CAUTION, width=0))
            first = k == 0 and not isinstance(ln, str)
            items.append(text(x, yy, ln, SIZE_REF if first else SIZE_TEXT,
                              INK if first else INK2, anchor=lab["anchor"]))
        fig.add("labels", group(f"label-{lab['id']}", items))
        for k, leader in enumerate(lab.get("leaders", [])):
            pts = list(leader)
            if isinstance(pts[-1][0], str):
                pts[-1] = side_point(fps[pts[-1][0]], pts[-1][1])
            fig.add("leaders", group(f"leader-{lab['id']}-{k}", [
                line(pts, INK2, 1.5), circle(*pts[-1], 2.6, stroke=INK2, fill=INK2, width=1)]))
    # title and legend
    fig.add("labels", text(40, 50, TITLE, SIZE_TITLE, INK, "bold", ident="title"))
    lx, ly = LEGEND_XY
    items = []
    for hue, name in LEGEND:
        if hue == CAUTION:       # drawn as the caution mark of the labels
            items.append(rect(lx + 6, ly - 16, 6, 20, stroke="none", fill=CAUTION, width=0))
        else:
            items.append(rect(lx, ly - 14, 18, 18, stroke=hue, fill=hue, width=2.2, r=3,
                              fill_opacity=0.14))
        items.append(text(lx + 26, ly, name, SIZE_TEXT, INK2))
        lx += 26 + LEGEND_CHAR_PX * len(name) + 30
    fig.add("labels", group("legend", items))
    return fig


def main() -> None:
    fps, edges = load_board(PCB)
    missing = [r for r in PARTS if r not in fps]
    if missing:
        raise SystemExit(f"not on the board: {missing}")
    check_facts(fps)
    with tempfile.TemporaryDirectory() as tmp:
        fig = draw(fps, edges, Path(tmp))
    publish(fig, STEM)


if __name__ == "__main__":
    main()
