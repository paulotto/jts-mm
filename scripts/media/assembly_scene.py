# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Assembly views of the build guide, built and rendered by Blender (Eevee) from the parts of the
dataset study and the library ``scene3d/``.

    blender --background --factory-startup --python scripts/media/assembly_scene.py -- \
        [--view jaw_array|pointer|head_array ...] [--still-only] [--samples N] [--save-blend]

Three views (``scripts/media/assembly_views.yaml``, every position, size, colour, camera and time
is set there):

* ``jaw_array``: the jaw array slides down its T-rail into the teeth attachment, the BNO085
  breakout (four corner holes) with its soldered cable stub slides into the IMU seat, and two
  cable ties are threaded, each through the two corner holes along one edge of the board and two
  holes drilled into the seat floor behind them (the lips of the seat trimmed over the holes);
* ``pointer``: the brass 2BA adapter is screwed, male end first, into the bore of the pointer's
  rod end, then the steel dart point with its male thread into the adapter's female end (tip
  22 mm beyond the rod end);
* ``head_array``: the breakout and its two cable ties on the head array, then the 2 cm
  hook-and-loop strap pulled through the slot of the right arm and folded back.

Each view gives a still (assembled, ``<out>.png``) and a loop (exploded, assembling, assembled,
back) as ``<out>.webp`` and ``<out>.mp4`` in ``docs/media/assembly/``. Nothing is written into the
renders (labels belong in the docs). The steps that need the venv (YAML, OpenCV tag images,
Pillow, ffmpeg) run in this same file with the venv Python (``$JTSMM_PY`` or
``software/jtsmm/.venv/bin/python``): ``assembly_scene.py prepare`` and ``assembly_scene.py
encode``. Frames and the optional ``.blend`` stay in ``build/media/assembly/`` (git-ignored).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scene3d.assets import BUILD, ROOT  # noqa: E402

CONFIG = HERE / "assembly_views.yaml"
OUT = BUILD / "assembly"
INPUTS = OUT / "inputs.json"
VENV_PY = ROOT / "software" / "jtsmm" / ".venv" / "bin" / "python"
OPTICAL = ROOT / "software" / "optical" / "etc"
VIEWS = ("jaw_array", "pointer", "head_array")


# ==== host side (venv) ===========================================================================
def prepare() -> None:
    """Write the inputs of the scene: the configuration, the part meshes of the study, the tag
    mounts, the ArUco tag images and the pivot-calibrated tip of the pointer."""
    import yaml
    from scene3d import host

    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    opt = yaml.safe_load((OPTICAL / "optical.yaml").read_text(encoding="utf-8"))["markers"]
    bodies = {b: {"tag_ids": opt["rigid_bodies"][b]["tag_ids"],
                  "mounts": {str(i): opt["mounts_T_body_tag"][str(i)]
                             for i in opt["rigid_bodies"][b]["tag_ids"]}}
              for b in ("HP", "MP", "CT")}
    ids = [i for b in bodies.values() for i in b["tag_ids"]]
    out = {"config": cfg,
           "parts": host.parts_of_study(cfg["study"]),
           "bodies": bodies,
           "tag_size_mm": opt["detector"]["tag_size_mm"],
           "tags": host.tag_images(ids, OUT / "tags"),
           "ct_tip_body_mm": json.loads((OPTICAL / "ct_tip_calibration.json").read_text())["tip_body_mm"]}
    INPUTS.parent.mkdir(parents=True, exist_ok=True)
    INPUTS.write_text(json.dumps(out, indent=1))
    print(f"wrote {INPUTS}")


def encode(view: str, still_only: bool = False) -> None:
    """Still PNG, animated WebP and MP4 of one view from its rendered frames."""
    from PIL import Image

    from media_common import save_clean_png
    from scene3d import host

    inp = json.loads(INPUTS.read_text())
    cfg = inp["config"]
    v = cfg["views"][view]
    rc, ec = cfg["render"], cfg["encode"]
    dst = ROOT / cfg["out_dir"]
    dst.mkdir(parents=True, exist_ok=True)
    W, H = rc["size"]
    limit = float(ec["limit_mb"]) * 2 ** 20
    src = OUT / view
    with Image.open(src / "still.png") as im:
        sw = int(rc["still_width"])
        still = im.convert("RGBA").resize((sw, round(im.height * sw / im.width)), Image.Resampling.LANCZOS)
    save_clean_png(still, dst / f"{v['out']}.png")
    _report(dst / f"{v['out']}.png", limit)
    if still_only:
        return
    names = sorted(src.glob("f_*.png"))
    frames = []
    for p in names:
        with Image.open(p) as im:
            frames.append(im.convert("RGBA").resize((W, H), Image.Resampling.LANCZOS))
    fps = float(rc["fps"])
    q = int(ec["webp_quality"])
    while True:
        host.save_webp(frames, dst / f"{v['out']}.webp", fps, q, int(ec["webp_alpha_quality"]))
        if (dst / f"{v['out']}.webp").stat().st_size <= limit or q <= 40:
            break
        q -= 8
    _report(dst / f"{v['out']}.webp", limit)
    bg = host._mp4_background((W, H))
    crf = int(ec["mp4_crf"])
    mp4 = dst / f"{v['out']}.mp4"
    while True:
        proc = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                 "-s", f"{W}x{H}", "-r", f"{fps:g}", "-i", "-", "-c:v", "libx264",
                                 "-preset", "slower", "-crf", str(crf), "-pix_fmt", "yuv420p",
                                 "-movflags", "+faststart", "-map_metadata", "-1", str(mp4)],
                                stdin=subprocess.PIPE)
        for f in frames:
            c = bg.copy()
            c.alpha_composite(f)
            proc.stdin.write(c.convert("RGB").tobytes())
        proc.stdin.close()
        if proc.wait():
            raise SystemExit("ffmpeg failed")
        if mp4.stat().st_size <= limit or crf >= 34:
            break
        crf += 2
    _report(mp4, limit)


def _report(p: Path, limit: float) -> None:
    s = p.stat().st_size
    print(f"{p.relative_to(ROOT)}: {s / 2 ** 20:.2f} MB" + ("  ABOVE THE LIMIT" if s > limit else ""))


def host_main() -> None:
    ap = argparse.ArgumentParser(description="host steps of assembly_scene.py (venv)")
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("prepare")
    e = sp.add_parser("encode")
    e.add_argument("--view", required=True)
    e.add_argument("--still-only", action="store_true")
    a = ap.parse_args()
    if a.cmd == "prepare":
        prepare()
    else:
        encode(a.view, a.still_only)


# ==== Blender side ===============================================================================
def run_host(cmd: list[str]) -> None:
    py = os.environ.get("JTSMM_PY", str(VENV_PY))
    subprocess.run([py, str(Path(__file__).resolve()), *cmd], check=True, cwd=str(ROOT))


def ease(u: float) -> float:
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)


def share(p: float, window) -> float:
    """Eased progress (0..1) of an element whose move fills ``window`` of the assembly."""
    a, b = window
    return ease((p - a) / (b - a))


def frame_from(up, front) -> np.ndarray:
    """``R_world<-cad``: the CAD axis ``up`` to world +z, ``front`` to world -y (the viewer at
    azimuth 0)."""
    a1, a2 = np.asarray(up, float), np.asarray(front, float)
    A = np.column_stack([a1, a2, np.cross(a1, a2)])
    Bw = np.column_stack([[0, 0, 1.0], [0, -1.0, 0], np.cross([0, 0, 1.0], [0, -1.0, 0])])
    return Bw @ A.T


def rot(axis, deg) -> np.ndarray:
    from scene3d import geometry as geo
    return geo.rot_axis(axis, deg)


class AssemblyScene:
    """One view: the parts placed in the CAD frame of its base part (mm), that frame placed in
    the world (m), the camera and the lights, and :meth:`pose` for the assembly progress."""

    CENTRE = np.array([0.0, 0.0, 0.70])    # world position of the camera target (m)

    def __init__(self, inputs, view, samples=None):
        import bpy
        from scene3d import blender as B

        self.I, self.cfg = inputs, inputs["config"]
        self.view = view
        self.v = self.cfg["views"][view]
        rc = self.cfg["render"]
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.sc = bpy.context.scene
        k = float(rc["scale"])
        self.res = (round(rc["size"][0] * k), round(rc["size"][1] * k))
        B.eevee(self.sc, self.res, int(samples or rc["samples"]))
        B.world_bg(self.sc)
        self.cam = B.camera(self.sc)
        self.M = self._materials()
        self.items = []                 # callables u -> None, by progress p
        # the assembly frame (CAD of the base part, mm) in the world (m): target on CENTRE
        R = frame_from(self.v["up"], self.v["front"])
        tgt = np.asarray(self.v["camera"]["target_mm"], float)
        self.T_world_asm = np.eye(4)
        self.T_world_asm[:3, :3] = R
        self.T_world_asm[:3, 3] = self.CENTRE - R @ tgt * 1e-3
        self.root = B.empty("assembly")
        from scene3d import parts as P3
        self.root.matrix_world = P3.mm_to_scene(self.T_world_asm)
        self.outlined = []
        getattr(self, f"_build_{view}")()
        B.soft_lights(tuple(self.CENTRE + np.array([0, -0.08, 0.01])), 0.0, float(rc["light_scale"]))
        _outlines(self.sc, self.outlined, rc["outline"][0], float(rc["outline"][1]) * k)

    # -- helpers --
    def _materials(self):
        from scene3d import blender as B
        c = self.cfg["colours"]
        M = {"part": B.material("part", c["part"], 0.42), "attach": B.material("attach", c["attachment"], 0.4),
             "pcb": B.material("pcb", c["pcb"], 0.45, coat=0.3), "chip": B.material("chip", c["chip"], 0.35),
             "connector": B.material("connector", c["connector"], 0.5), "pad": B.material("pad", c["pad"], 0.3, metal=1.0),
             "hole": B.material("hole", c["hole"], 0.6), "solder": B.material("solder", c["solder"], 0.25, metal=1.0),
             "steel": B.material("steel", c["steel"], 0.22, metal=1.0),
             "brass": B.material("brass", c["brass"], 0.3, metal=1.0),
             "tie": B.material("tie", c["tie"], 0.4), "strap": B.material("strap", c["strap"], 0.95),
             "jacket": B.material("jacket", c["jacket"], 0.6), "heatshrink": B.material("heatshrink", c["heatshrink"], 0.5),
             "imu": B.material("imu_unused", c["pcb"], 0.45)}
        M["wire"] = [B.material(f"wire{i}", w, 0.45) for i, w in enumerate(c["wires"])]
        return M

    def _part(self, part, mat=None, with_tags=True):
        """A printed part (mesh in its CAD frame, mm) with its tags, without the generic IMU
        board of ``scene3d.parts``."""
        import bpy
        from scene3d import parts as P3
        M = {**self.M, "part": mat or self.M["part"]}
        eye = np.eye(3).tolist()           # IMU frames are not drawn here
        o, fr = P3.import_part(part, {**self.I, "imu_mount": {"head": eye, "jaw": eye}}, M, with_tags=with_tags)
        for c in list(o.children):
            if c.name.startswith(f"{part}_imu"):
                bpy.data.objects.remove(c)
        o.parent = self.root
        o.matrix_parent_inverse.identity()
        self.outlined += [o] + [c for c in o.children if c.name.startswith(f"{part}_tag")]
        return o, fr

    @staticmethod
    def _set(o, T):
        from scene3d import blender as B
        o.matrix_basis = B.to_matrix(T)

    @staticmethod
    def _T(R=None, t=(0, 0, 0)):
        T = np.eye(4)
        if R is not None:
            T[:3, :3] = R
        T[:3, 3] = t
        return T

    def _camera(self, key="camera"):
        from scene3d import blender as B
        c = self.v[key]
        a, e = math.radians(c["az"]), math.radians(c["el"])
        d = np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
        tgt = self.T_world_asm[:3, :3] @ np.asarray(c["target_mm"], float) * 1e-3 + self.T_world_asm[:3, 3]
        B.place_camera(self.cam, tgt + c["dist_mm"] * 1e-3 * d, tgt, c["lens"])

    # -- the IMU on an array --
    def _imu_on_array(self, part_obj, V, F, ic):
        """Breakout, cable stub, drilled holes and the two cable ties on the IMU seat of an array,
        in the array's CAD frame. Returns the board group (to slide) and the ties (to thread)."""
        import bpy
        from scene3d import fixings as FX
        from scene3d import geometry as geo
        from scene3d.parts import IMU_SEAT
        bc = self.cfg["breakout"]
        name = part_obj.name
        c, ext = geo.rect_seat(V, F, *IMU_SEAT[name])
        into = np.asarray(ic["seat_into"], float)
        z = np.array([0, 0, 1.0])
        x = np.cross(into, z)
        R_cad_seat = np.column_stack([x, into, z])
        L_pocket = float(ext[np.argmax(np.abs(into[:2]))])
        T_cad_seat = self._T(R_cad_seat, c)
        seat = bpy.data.objects.new(f"{name}_seat", None)
        bpy.context.scene.collection.objects.link(seat)
        seat.parent = part_obj
        self._set(seat, T_cad_seat)

        # the board: pushed to the closed end of the pocket; its corner holes and the holes
        # drilled into the seat floor behind them
        Lb, Wb, Tb = bc["size_mm"]
        tie = self.cfg["cable_tie"]
        cy = L_pocket / 2 - float(ic["closed_gap_mm"]) - Wb / 2          # board centre (seat y)
        ins = float(bc["hole_inset_mm"])
        xh = Lb / 2 - ins
        yh = [cy - (Wb / 2 - ins), cy + (Wb / 2 - ins)]                     # hole rows (seat y)
        foot = (np.abs((V - c) @ x) < Lb / 2 + 1.5) & (np.abs((V - c) @ into) < L_pocket / 2 + 1.5)
        floor = float(V[foot][:, 2].min() - c[2])                          # underside of the floor
        print(f"{name}: seat floor {-floor:.1f} mm thick")
        hs = float(tie["hole_mm"])
        cut = [(np.abs(R_cad_seat @ np.array([hs, hs, -floor + 2.0])), geo.apply(T_cad_seat, [sx * xh, y, floor / 2]))
               for sx in (-1, 1) for y in yh]
        # the lips over the corner holes trimmed back (as on the photos of both arrays), so that
        # the ties reach the holes
        nx0, nx1 = self.cfg["seat"]["lip_notch_x_mm"]
        nl = float(self.cfg["seat"]["lip_notch_len_mm"])
        cut += [(np.abs(R_cad_seat @ np.array([nx1 - nx0, nl, 3.0])),
                 geo.apply(T_cad_seat, [sx * (nx0 + nx1) / 2, y, float(self.cfg["seat"]["lip_under_mm"]) + 1.4]))
                for sx in (-1, 1) for y in yh]
        FX.cut_holes(part_obj, cut)

        # the board group: breakout and cable stub, slides into the pocket
        grp = bpy.data.objects.new(f"{name}_imu_group", None)
        bpy.context.scene.collection.objects.link(grp)
        grp.parent = seat
        T_seat_board = self._T(rot((0, 0, 1), float(ic.get("rotate_deg", 0.0))), (0, cy, 0))
        board, pads = FX.breakout(f"{name}_bno085", bc, self.M, grp)
        self._set(board, T_seat_board)
        pads_seat = [geo.apply(T_seat_board, p) for p in pads]
        cc = dict(self.cfg["cable"])
        ye = L_pocket / 2                       # routes are given from the closed end (seat frame)
        route = [np.array([r[0], ye + r[1], r[2]]) for r in ic["cable_route_mm"]]
        cc["wire_via_mm"] = [[0.0, ye + v[0], v[1]] for v in ic.get("wire_via_mm", [])]
        FX.cable_stub(f"{name}_cable", pads_seat, route, cc, self.M, grp)

        # two cable ties, each through the corner holes of one edge of the board and the holes in
        # the floor, closed behind the seat; across the face (over the STEMMA QT socket), the head
        # on the front at one side
        t = float(tie["thick_mm"])
        zt = Tb + t / 2 + 0.03
        zb = floor - t / 2 - 0.03
        kl, _, kh = bc["connector_mm"]
        zk = Tb + kh + t / 2 + 0.05
        hx, hl = float(tie["head_x_mm"]), float(tie["head_mm"][0])
        ties = []
        for k, y in enumerate(yh):
            a, b = kl / 2 + 0.4, kl / 2 + 1.8
            loop = [(hx + hl / 2 + 0.1, y, zt), (-b, y, zt), (-a, y, zk), (a, y, zk), (b, y, zt), (xh, y, zt),
                    (xh, y, zb), (-xh, y, zb), (-xh, y, zt), (hx - hl / 2 - 0.1, y, zt)]
            path = _densify(FX.fillet(loop, tie["corner_mm"], closed=False, per_arc=8), 0.2)
            rib = FX.Ribbon(f"{name}_tie{k}", path, (0, 1.0, 0), tie["width_mm"], t, self.M["tie"], seat, n=360)
            head = FX.tie_head(f"{name}_tie{k}_head", (hx, y, Tb + tie["head_mm"][2] / 2 + 0.03), (1, 0, 0),
                               (0, 0, 1), tie, self.M["tie"], seat)
            ties.append((rib, head))
        return {"seat": seat, "group": grp, "ties": ties, "T_cad_seat": T_cad_seat,
                "slide_dir": np.array([0, -1.0, 0])}

    def _imu_items(self, imu, ic):
        slide = float(ic["slide_mm"])

        def board(u):
            self._set(imu["group"], self._T(None, imu["slide_dir"] * slide * (1 - u)))
        self.items.append((ic["window"], board))

        def tie(rib, head):
            def f(u):
                rib.show(0.0, rib.L * u)
                head.hide_render = u <= 0.0
            return f
        for (rib, head), w in zip(imu["ties"], ic["tie_windows"]):
            self.items.append((w, tie(rib, head)))

    # -- views --
    def _build_jaw_array(self):
        v = self.v
        att, _ = self._part("teeth_attachment", self.M["attach"], with_tags=False)
        self._set(att, np.eye(4))
        mm, fr = self._part("mouth_marker")
        way = np.asarray(v["jaw_array"]["path_mm"], float)          # exploded ... assembled
        sw = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(way, axis=0), axis=1))])
        imu = self._imu_on_array(mm, fr["V"], fr["F"], v["imu"])

        def array(u):
            off = np.array([np.interp(u * sw[-1], sw, way[:, k]) for k in range(3)])
            self._set(mm, self._T(None, np.asarray(v["jaw_array"]["at_mm"]) + off))
        self.items.append((v["jaw_array"]["window"], array))
        self._imu_items(imu, v["imu"])

    def _build_pointer(self):
        import bpy
        from scene3d import fixings as FX
        from scene3d import parts as P3
        v = self.v
        ptr, fr = self._part("calibration_tool")
        self._set(ptr, np.eye(4))
        V = fr["V"]
        tip = np.asarray(fr["tip_cad"], float)
        u0 = tip - V.mean(0)
        u0 /= np.linalg.norm(u0)
        end = V[V @ u0 > (V @ u0).max() - 3.0].mean(0)
        axis = tip - end
        L = float(np.linalg.norm(axis))
        axis /= L
        print(f"pointer: tip {L:.1f} mm beyond the rod end")
        ac, dc = v["adapter"], v["dart"]
        a = np.cross(axis, [0, 0, 1.0])
        a = a / np.linalg.norm(a) if np.linalg.norm(a) > 1e-6 else np.array([1.0, 0, 0])
        R_ax = np.column_stack([a, np.cross(axis, a), axis])     # local z along the rod axis, outwards
        # the brass 2BA adapter (the rod end has a printed bore, 6.5 x 13 mm, that takes it): local
        # z = 0 at its outer (female) face, the male thread at z = -length; assembled, the outer
        # face stands protrude_mm out of the rod end
        La, rb = float(ac["length_mm"]), float(ac["body_mm"]) / 2
        rm, lm = float(ac["male_mm"][0]) / 2, float(ac["male_mm"][1])
        rf, df = float(ac["female_mm"][0]) / 2, float(ac["female_mm"][1])
        pitch, e = float(ac["pitch_mm"]), float(ac["protrude_mm"])
        rc = rm - 0.4                                             # core of the male thread
        adapter = bpy.data.objects.new("dart_adapter", None)
        bpy.context.scene.collection.objects.link(adapter)
        adapter.parent = self.root
        FX.revolve("dart_adapter_body", [(-df, 0.0), (-df, rf), (-0.3, rf), (0.0, rf + 0.3), (0.0, rb - 0.25),
                                         (-0.25, rb), (-La + lm + 0.25, rb), (-La + lm, rb - 0.25),
                                         (-La + lm, rc), (-La + 0.3, rc), (-La, rc - 0.3), (-La, 0.0)],
                   self.M["brass"], adapter, 48)
        FX.helix("dart_adapter_male", rc + 0.1, pitch, -La + 0.3, -La + lm - 0.3, 0.27, self.M["brass"],
                 adapter, per_turn=36, seg=8)
        FX.helix("dart_adapter_female", rf + 0.02, pitch, -df + 0.4, -0.5, 0.2, self.M["brass"], adapter,
                 per_turn=36, seg=8)
        # the steel point: male 2BA thread at its rear, the collar on the adapter's face, the cone
        # to the calibrated tip (22 mm beyond the rod end)
        Ld = L - e
        rt, lt = float(dc["thread_mm"][0]) / 2, float(dc["thread_mm"][1])
        prof = ([(-lt, 0.0), (-lt, rt - 0.55), (-lt + 0.3, rt - 0.35), (0.0, rt - 0.35)]
                + [(s_, r) for s_, r in P3.DART_PROFILE_MM] + [(Ld - 0.05, 0.12), (Ld, 0.0)])
        dart = bpy.data.objects.new("dart_point", None)
        bpy.context.scene.collection.objects.link(dart)
        dart.parent = self.root
        FX.revolve("dart_point_body", prof, self.M["steel"], dart, 48, flats=tuple(dc["flats"]))
        FX.helix("dart_point_thread", rt - 0.2, pitch, -lt + 0.35, -0.3, 0.2, self.M["steel"], dart,
                 per_turn=36, seg=8)
        print(f"pointer: adapter {La} mm, {e} mm out of the rod; point {Ld:.1f} mm from its collar")
        face = end + axis * e                                     # adapter face, assembled

        def screw(obj, base, dist, turns, travel_mm):
            def f(u):
                d = dist * (1 - u)                                # distance still to go
                ang = -360.0 * turns * min(d, travel_mm) / travel_mm
                self._set(obj, self._T(R_ax, base + axis * d) @ self._T(rot((0, 0, 1), ang)))
            return f
        self.items += [(ac["window"], screw(adapter, face, La - e + float(ac["from_mm"]), ac["turns"], La - e)),
                       (dc["window"], screw(dart, face, float(dc["from_mm"]), dc["turns"], lt))]

    def _build_head_array(self):
        from scene3d import fixings as FX
        v = self.v
        hm, fr = self._part("head_marker")
        self._set(hm, np.eye(4))
        imu = self._imu_on_array(hm, fr["V"], fr["F"], v["imu"])
        self._imu_items(imu, v["imu"])
        sc = v["strap"]
        path, s_in, slot_s = _strap_path(sc)
        wmax, wslot = float(sc["width_mm"]), float(sc["slot_width_mm"])

        def width(s):
            d = min(abs(s - q) for q in slot_s)
            return wslot + (wmax - wslot) * min(max((d - float(sc["gather_mm"])) / 6.0, 0.0), 1.0)
        rib = FX.Ribbon("strap", path, (0, 1.0, 0), width, sc["thick_mm"], self.M["strap"], self.root, n=1400)
        rib.obj.matrix_parent_inverse.identity()
        s_from = s_in - float(sc["start_mm"])

        def strap(u):
            rib.show(0.0, s_from + (rib.L - s_from) * u)
        self.items.append((sc["window"], strap))

    # -- time --
    def pose(self, p: float) -> None:
        import bpy
        for window, f in self.items:
            f(share(p, window))
        bpy.context.view_layer.update()

    def progress(self, t: float) -> float:
        tm = self.cfg["timing"]
        a, b, c, d = tm["hold_start"], tm["assemble"], tm["hold_end"], tm["back"]
        if t < a:
            return 0.0
        if t < a + b:
            return (t - a) / b
        if t < a + b + c:
            return 1.0
        return 1.0 - ease((t - a - b - c) / d)

    def duration(self) -> float:
        return sum(self.cfg["timing"][k] for k in ("hold_start", "assemble", "hold_end", "back"))

    def render(self, path: Path, p: float, camera="camera"):
        import bpy
        self._camera(camera)
        self.pose(p)
        self.sc.render.filepath = str(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.render.render(write_still=True)


def _outlines(scene, objs, col, px):
    """Freestyle contour of the printed parts and their tags only (``scene3d.blender.outlines``
    also outlines every child, here the breakout, the wires and the tie)."""
    import bpy
    from scene3d import blender as B
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = px
    coll = bpy.data.collections.new("outlined")
    for o in objs:
        coll.objects.link(o)
    fs = scene.view_layers[0].freestyle_settings
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    ls = fs.linesets.new("parts")
    ls.select_by_collection = True
    ls.collection = coll
    ls.select_silhouette = True
    ls.select_border = ls.select_crease = False
    ls.select_by_visibility, ls.visibility = True, "VISIBLE"
    fs.use_culling = True
    ls.linestyle.color = B.hexcol(col)[:3]
    ls.linestyle.thickness = px


def _matrix(T):
    from mathutils import Matrix
    return Matrix([list(r) for r in T])


def _densify(P, step):
    P = np.asarray(P, float)
    out = [P[0]]
    for a, b in zip(P[:-1], P[1:]):
        k = max(1, int(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * (i / k) for i in range(1, k + 1)]
    return np.array(out)


# the strap slots at the ends of the arms of the head array (head-marker CAD, mm, right arm; the
# left is its mirror image): slot centre, the arm's direction towards its free end and its
# outward normal (in the x-z plane), half the arm thickness; from the STL (aruco_2026-08-18)
SLOT = {"centre": (84.85, -150.0, -14.9), "along": (0.517, 0.0, -0.856), "half_thick": 2.45, "to_end": 4.6}


def _strap_path(sc):
    """The strap from the end of its fold at the left slot, through the left slot, round the
    back of the head, through the right slot and folded back onto itself: a polyline (mm), the
    arc length where it enters the right slot and the arc lengths of both slot passages."""
    from scene3d import fixings as FX
    c = np.array(SLOT["centre"])
    t = np.array(SLOT["along"]) / np.linalg.norm(SLOT["along"])
    n = np.cross([0, 1.0, 0], t)                   # outward normal in the x-z plane
    if n[0] < 0:
        n = -n
    g = SLOT["half_thick"] + sc["thick_mm"] / 2 + 0.4
    e = SLOT["to_end"]

    def side(sgn):
        cc, tt, nn = c.copy(), t.copy(), n.copy()
        if sgn < 0:
            cc[0], tt[0], nn[0] = -cc[0], -tt[0], -nn[0]
        P = lambda s, h: cc + tt * s + nn * h    # noqa: E731
        inside = [P(e + 10, -g), P(e + 4, -g), P(2.5, -g), P(0.9, -g + 0.6)]   # from the back
        return inside, [P(0.0, 0.0)], [P(0.9, g - 0.6), P(2.5, g), P(e + 1, g)], P
    iR, sR, oR, PR = side(+1)
    iL, sL, oL, PL = side(-1)
    hw, hd = sc["head_mm"]
    zc = iR[0][2]
    back = [np.array([hw / 2 * math.cos(th), c[1], zc - hd * math.sin(th)])
            for th in np.linspace(0.18, math.pi - 0.18, 15)]
    main = oL[::-1] + sL + iL[::-1] + back[::-1] + iR + sR + oR
    C = FX.spline(main, 1400)
    C[:, 1] = c[1]
    s = FX.arclength(C)

    def fold(k_end, direction):
        """The folded end: the main strap from its point ``k_end`` (behind the arm end) on for
        ``pull_mm``, lifted off it outwards by the arm thickness, then by the strap thickness."""
        ks = [k_end]
        while 0 < ks[-1] < len(C) - 1 and abs(s[ks[-1]] - s[k_end]) < sc["pull_mm"]:
            ks.append(ks[-1] + direction)
        out = []
        for k in ks:
            T = C[min(k + 1, len(C) - 1)] - C[max(k - 1, 0)]
            T /= np.linalg.norm(T)
            nn = np.cross([0, 1.0, 0], T)
            if nn @ (C[k] - np.array([0, c[1], zc - hd * 0.5])) < 0:
                nn = -nn
            u = min(abs(s[k] - s[k_end]) / 12.0, 1.0)
            out.append(C[k] + nn * ((1 - u) * 2 * g + u * (sc["thick_mm"] + 0.15)))
        return np.array(out)
    kR = int(np.argmin(np.linalg.norm(C - PR(e + 1, -g), axis=1)))
    kL = int(np.argmin(np.linalg.norm(C - PL(e + 1, -g), axis=1)))
    C = np.vstack([fold(kL, +1)[::-1], C, fold(kR, -1)])
    s = FX.arclength(C)
    slots = [float(s[np.argmin(np.linalg.norm(C - q[0], axis=1))]) for q in (sL, sR)]
    s_in = float(s[np.argmin(np.linalg.norm(C - iR[-1], axis=1))])
    return C, s_in, slots


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--view", action="append", choices=VIEWS, help="view(s) to render (default: all)")
    ap.add_argument("--still-only", action="store_true", help="only the stills")
    ap.add_argument("--samples", type=int, help="Eevee samples (default: render.samples)")
    ap.add_argument("--frames", type=int, help="render only every n-th frame (preview)")
    ap.add_argument("--no-encode", action="store_true", help="render the frames only")
    ap.add_argument("--preview", help="comma-separated progress values (0 exploded .. 1 assembled): "
                    "render only these poses into build/media/assembly/<view>/preview_*.png")
    ap.add_argument("--camera", default="camera", help="camera of the previews (a key of the view: "
                    "camera, still_camera, detail_camera)")
    ap.add_argument("--save-blend", action="store_true", help="save build/media/assembly/<view>.blend")
    return ap.parse_args(argv)


def blender_main():
    import bpy
    a = parse()
    t0 = time.time()
    run_host(["prepare"])
    inputs = json.loads(INPUTS.read_text())
    fps = float(inputs["config"]["render"]["fps"])
    for view in a.view or VIEWS:
        tv = time.time()
        S = AssemblyScene(inputs, view, a.samples)
        dst = OUT / view
        dst.mkdir(parents=True, exist_ok=True)
        if a.preview:
            for q in a.preview.split(","):
                S.render(dst / f"preview_{a.camera}_{float(q):.2f}.png", float(q), a.camera)
            continue
        for p in dst.glob("f_*.png"):
            p.unlink()
        S.render(dst / "still.png", float(S.v.get("still_progress", 1.0)), "still_camera")
        if a.save_blend:
            bpy.ops.wm.save_as_mainfile(filepath=str(OUT / f"{view}.blend"))
        if not a.still_only:
            S._camera("camera")
            n = int(round(S.duration() * fps))
            for i in range(0, n, a.frames or 1):
                S.render(dst / f"f_{i:04d}.png", S.progress(i / fps))
        if not a.no_encode:
            run_host(["encode", "--view", view] + (["--still-only"] if a.still_only else []))
        print(f"{view}: {time.time() - tv:.0f} s")
    print(f"assembly views: {time.time() - t0:.0f} s")


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401,F811
    except ImportError:
        host_main()
    else:
        blender_main()
