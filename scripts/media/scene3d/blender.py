# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Blender helpers of the 3-D scenes: materials, meshes from numpy, primitives, labels, axis
triads, landmark dots, lights and the Eevee setup. Scene units are metres; the scene frame is
the frame of the base-mesh head (x to the left of the head, y posterior, z up)."""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

# Okabe-Ito key of the papers and the neutrals (scripts/media/media_common.py)
BLUE, ORANGE, VERMILLION, PURPLE = "#0072B2", "#E69F00", "#D55E00", "#CC79A7"
SKY, GREEN = "#56B4E9", "#009E73"
INK = "#1F2328"
AXIS_RGB = ("#D62728", "#2CA02C", "#1F5FD6")     # x red, y green, z blue


def hexcol(h: str, a: float = 1.0) -> list[float]:
    h = h.lstrip("#")
    return [(int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)] + [a]


def material(name, col, rough=0.55, alpha=1.0, emit=0.0, metal=0.0, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexcol(col)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if coat:
        b.inputs["Coat Weight"].default_value = coat
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (0.004, 0.002, 0.0015)
    if emit:
        b.inputs["Emission Color"].default_value = hexcol(col)
        b.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
    return m


def flat_material(name, col, strength=1.0, alpha=1.0):
    """Unlit colour (emission), for triads, dots and label text: reads the same in every view."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = hexcol(col)
    em.inputs["Strength"].default_value = strength
    if alpha < 1.0:
        tr = nt.nodes.new("ShaderNodeBsdfTransparent")
        mix = nt.nodes.new("ShaderNodeMixShader")
        mix.inputs["Fac"].default_value = alpha
        nt.links.new(tr.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs["Surface"])
    else:
        nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def skin_material(name, col, face_alpha=0.16, edge_alpha=0.80, power=2.2):
    """Semi-transparent skin: nearly clear where the surface faces the camera, denser towards the
    silhouette (layer weight "facing"), so that the outline of the head reads while teeth,
    skull and condyles show through. Back faces are culled (only the near shell is drawn), and
    the surface is blended, not dithered, so that it needs no extra samples to be smooth."""
    m = material(name, col, 0.6)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = power
    nt.links.new(lw.outputs["Facing"], pw.inputs[0])
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["To Min"].default_value = face_alpha
    mp.inputs["To Max"].default_value = edge_alpha
    nt.links.new(pw.outputs[0], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], b.inputs["Alpha"])
    m.use_backface_culling = True
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"       # smooth (dithered transparency is grainy)
    if hasattr(m, "use_transparency_overlap"):
        m.use_transparency_overlap = False
    return m


def assign(o, m):
    o.data.materials.clear()
    o.data.materials.append(m)
    return o


def link(o, coll=None):
    (coll or bpy.context.scene.collection).objects.link(o)
    return o


def empty(name, M=None, size=0.01):
    e = link(bpy.data.objects.new(name, None))
    e.empty_display_size = size
    if M is not None:
        e.matrix_world = M
    return e


def smooth(o):
    o.data.shade_smooth()
    return o


def mesh_from_numpy(name, V, F, mat=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in np.asarray(V, float)], [], [tuple(f) for f in np.asarray(F)])
    me.validate()
    o = link(bpy.data.objects.new(name, me))
    if mat is not None:
        assign(o, mat)
    return o


def world_verts(o) -> np.ndarray:
    n = len(o.data.vertices)
    co = np.empty(n * 3)
    o.data.vertices.foreach_get("co", co)
    co = co.reshape(n, 3)
    M = np.array(o.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


def bvh_of(o) -> BVHTree:
    bpy.context.view_layer.update()
    V = world_verts(o)
    return BVHTree.FromPolygons([tuple(v) for v in V], [p.vertices[:] for p in o.data.polygons])


def bvh_of_objects(objs) -> BVHTree:
    """One BVH of several mesh objects (world coordinates)."""
    bpy.context.view_layer.update()
    V, F, n = [], [], 0
    for o in objs:
        V += [tuple(v) for v in world_verts(o)]
        F += [tuple(i + n for i in p.vertices) for p in o.data.polygons]
        n += len(o.data.vertices)
    return BVHTree.FromPolygons(V, F)


RAYS = (Vector((0.5773, 0.5774, 0.5775)).normalized(), Vector((-0.6102, 0.2117, 0.7633)).normalized(),
        Vector((0.1931, -0.8817, -0.4304)).normalized())


def inside(bvh: BVHTree, pts, scale=1.0, reach=1.0) -> np.ndarray:
    """Which points lie inside the closed surface(s) of ``bvh``: the parity of the crossings
    of a ray from each point, the majority of three rays (a ray that grazes an edge or runs
    through two touching shells can miscount). ``reach``: ray length, ``scale``: units per m."""
    out = np.zeros(len(pts), bool)
    for i, p in enumerate(np.asarray(pts, float)):
        votes = 0
        for d in RAYS:
            o, n = Vector(p), 0
            for _ in range(64):
                hit = bvh.ray_cast(o, d, reach)
                if hit[0] is None:
                    break
                n += 1
                o = hit[0] + d * (1e-6 * scale)
            votes += n % 2
        out[i] = votes >= 2
    return out


def surface_samples(V, F, n, seed=0) -> np.ndarray:
    """``n`` points on the triangles ``F`` of ``V``, area-weighted, plus the vertices."""
    V, F = np.asarray(V, float), np.asarray(F)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    rng = np.random.default_rng(seed)
    k = rng.choice(len(F), n, p=area / area.sum())
    u, v = rng.random(n), rng.random(n)
    flip = u + v > 1
    u[flip], v[flip] = 1 - u[flip], 1 - v[flip]
    P = a[k] + u[:, None] * (b[k] - a[k]) + v[:, None] * (c[k] - a[k])
    return np.vstack([V, P])


def to_matrix(T) -> Matrix:
    return Matrix([list(r) for r in np.asarray(T, float)])


def to_numpy(M) -> np.ndarray:
    return np.array([list(r) for r in M], float)


def sphere(name, at, r, mat, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=tuple(at), segments=seg, ring_count=seg // 2)
    o = bpy.context.active_object
    o.name = name
    smooth(o)
    return assign(o, mat)


def arrow(name, origin, direction, length, radius, mat):
    """Cylinder shaft and cone head from ``origin`` along ``direction`` (world)."""
    d = Vector(direction).normalized()
    q = d.to_track_quat("Z", "Y")
    head = min(length * 0.28, radius * 6)
    shaft = length - head
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=shaft, vertices=16,
                                        location=Vector(origin) + d * shaft / 2)
    s = bpy.context.active_object
    s.rotation_mode = "QUATERNION"
    s.rotation_quaternion = q
    bpy.ops.mesh.primitive_cone_add(radius1=radius * 2.4, radius2=0, depth=head, vertices=16,
                                    location=Vector(origin) + d * (shaft + head / 2))
    c = bpy.context.active_object
    c.rotation_mode = "QUATERNION"
    c.rotation_quaternion = q
    for o in (s, c):
        assign(o, mat)
    bpy.ops.object.select_all(action="DESELECT")
    s.select_set(True)
    c.select_set(True)
    bpy.context.view_layer.objects.active = s
    bpy.ops.object.join()
    s.name = name
    return s


_MATS: dict[str, bpy.types.Material] = {}


def _flat(col):
    if col not in _MATS:
        _MATS[col] = flat_material(f"flat_{col}", col)
    return _MATS[col]


def label(name, text, at, size, camera, col=INK, pill="#FFFFFF", pill_alpha=0.88, offset=(0, 0)):
    """Text that always faces the camera, on a rounded light pill (reads on light and dark
    backgrounds). ``offset`` shifts it in the camera plane (in units of ``size``)."""
    root = empty(name, Matrix.Translation(Vector(at)), size)
    cu = bpy.data.curves.new(name + "_text", "FONT")
    cu.body = text
    cu.size = size
    cu.align_x, cu.align_y = "CENTER", "CENTER"
    t = link(bpy.data.objects.new(name + "_text", cu))
    t.data.materials.append(_flat(col))
    t.parent = root
    bpy.context.view_layer.update()
    w = max(len(text) * size * 0.56, size)
    bpy.ops.mesh.primitive_plane_add(size=1)
    p = bpy.context.active_object
    p.name = name + "_pill"
    p.scale = (w + size * 0.9, size * 1.45, 1)
    bv = p.modifiers.new("round", "BEVEL")
    bv.affect, bv.width, bv.segments = "VERTICES", size * 0.6, 6
    bpy.ops.object.transform_apply(scale=True)
    p.location = (0, 0, -size * 0.02)
    assign(p, flat_material(name + "_pillmat", pill, 1.0, pill_alpha))
    p.parent = root
    t.location = (offset[0] * size, offset[1] * size, 0)
    p.location = (offset[0] * size, offset[1] * size, -size * 0.02)
    c = root.constraints.new("COPY_ROTATION")
    c.target = camera
    return root


def triad(name, T, length, camera, title=None, letters=False, radius=None, label_size=0.0035,
          title_offset=(0, -1.9)):
    """RGB axis triad (x red, y green, z blue) at the 4 x 4 pose ``T`` (world, metres), with an
    optional title label at the origin and axis letters at the tips."""
    T = np.asarray(T, float)
    root = empty(name, to_matrix(T), length * 0.3)
    o = T[:3, 3]
    r = radius or length * 0.045
    parts = []
    for k in range(3):
        a = arrow(f"{name}_{'xyz'[k]}", o, T[:3, k], length, r, _flat(AXIS_RGB[k]))
        parts.append(a)
        if letters:
            parts.append(label(f"{name}_{'xyz'[k]}_l", "xyz"[k], o + T[:3, k] * (length + label_size * 1.3),
                               label_size * 0.9, camera, col=AXIS_RGB[k], pill_alpha=0.0))
    sphere(f"{name}_o", o, r * 1.6, _flat("#3A3F45"))
    parts.append(bpy.context.active_object)
    if title:
        parts.append(label(f"{name}_title", title, o, label_size, camera, offset=title_offset))
    for p in parts:
        mw = p.matrix_world.copy()
        p.parent = root
        p.matrix_world = mw
    return root


def dot(name, at, r, col):
    return sphere(name, at, r, _flat(col))


def set_visible(o, visible: bool):
    o.hide_render = not visible
    o.hide_viewport = not visible
    for c in o.children:
        set_visible(c, visible)


def look_rot(src, dst, up="Y"):
    return (Vector(dst) - Vector(src)).to_track_quat("-Z", up).to_euler()


def eevee(scene, res=(1600, 1200), samples=48, transparent=True):
    scene.render.engine = "BLENDER_EEVEE"
    ee = scene.eevee
    if hasattr(ee, "taa_render_samples"):
        ee.taa_render_samples = samples
    scene.render.film_transparent = transparent
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    looks = [i.identifier for i in scene.view_settings.bl_rna.properties["look"].enum_items]
    scene.view_settings.look = "AgX - Medium High Contrast" if "AgX - Medium High Contrast" in looks else "None"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.use_stamp = False
    for k, v in (("use_shadows", True), ("shadow_ray_count", 2), ("shadow_step_count", 8),
                 ("use_fast_gi", True), ("fast_gi_method", "AO_ONLY"), ("use_raytracing", True)):
        if hasattr(ee, k):
            try:
                setattr(ee, k, v)
            except (TypeError, ValueError):
                pass
    for k in dir(scene.render):
        if k.startswith("use_stamp_") and isinstance(getattr(scene.render, k), bool):
            try:
                setattr(scene.render, k, False)
            except (AttributeError, TypeError):
                pass


def soft_lights(target, around, scale=1.0):
    """Calm three-point light with soft shadows: a large key from above the front and the head's
    left, a larger, weaker fill from the other side, a rim from behind and above, and a faint
    bounce from below the front (area lights; their size makes the shadows soft)."""
    cx = around
    for name, loc, power, size in (("key", (cx + 0.55, -0.95, 1.35), 62, 1.3),
                                   ("fill", (cx - 0.80, -0.75, 0.95), 34, 1.8),
                                   ("rim", (cx - 0.10, 0.90, 1.30), 36, 0.9),
                                   ("bounce", (cx + 0.05, -0.85, 0.30), 9, 1.4)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size = power * scale, size
        if hasattr(ld, "use_shadow"):
            ld.use_shadow = True
        lo = link(bpy.data.objects.new(name, ld))
        lo.location = loc
        lo.rotation_euler = look_rot(loc, target)


def ground_shadow(centre, radius, strength=0.22):
    """A soft contact shadow on a transparent background: a disc at ``centre`` (its normal up)
    whose opacity falls off from the middle (radial gradient), drawn blended, so that it reads
    on light and dark pages alike."""
    m = bpy.data.materials.new("ground_shadow")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    grad = nt.nodes.new("ShaderNodeTexGradient")
    grad.gradient_type = "SPHERICAL"
    nt.links.new(tc.outputs["Object"], grad.inputs["Vector"])
    pw = nt.nodes.new("ShaderNodeMath")
    pw.operation = "POWER"
    pw.inputs[1].default_value = 1.8
    nt.links.new(grad.outputs["Fac"], pw.inputs[0])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = strength
    nt.links.new(pw.outputs[0], mul.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(mul.outputs[0], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1.0, fill_type="TRIFAN",
                                      location=tuple(centre))
    o = bpy.context.active_object
    o.name = "ground_shadow"
    o.scale = (radius, radius * 0.8, 1.0)
    assign(o, m)
    if hasattr(o, "visible_shadow"):
        o.visible_shadow = False
    return o


def lights(target, around, scale=1.0):
    """Soft key from the upper front, fill, rim (as in the graphical abstract)."""
    cx = around
    for name, loc, power, size in (("key", (cx + 0.7, -0.9, 1.45), 55, 0.9),
                                   ("fill", (cx - 0.9, -0.7, 0.9), 26, 1.4),
                                   ("rim", (cx + 0.4, 0.8, 1.2), 30, 0.6),
                                   ("low", (cx + 0.2, -0.8, 0.35), 8, 1.0)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size = power * scale, size
        lo = link(bpy.data.objects.new(name, ld))
        lo.location = loc
        lo.rotation_euler = look_rot(loc, target)


def world_bg(scene, strength=0.30):
    w = bpy.data.worlds.new("w")
    scene.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (1, 1, 1, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = strength


def camera(scene, name="render"):
    cd = bpy.data.cameras.new(name)
    cam = link(bpy.data.objects.new(name, cd))
    scene.camera = cam
    cd.clip_start = 0.01
    return cam


def place_camera(cam, loc, target, lens):
    cam.location = tuple(loc)
    cam.rotation_euler = look_rot(loc, target)
    cam.data.lens = lens


def smoothstep(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def smootherstep(u):
    """Quintic ease (zero velocity and acceleration at both ends)."""
    u = min(max(u, 0.0), 1.0)
    return u * u * u * (u * (6 * u - 15) + 10)


def pchip(ts, ys, t):
    """Monotone cubic interpolation (Fritsch-Carlson) of the rows ``ys`` at the times ``ts``:
    no overshoot, a continuous velocity, at rest at the first and last key and where the motion
    turns. Returns the interpolated row at ``t`` (clamped to the key range)."""
    ts, ys = np.asarray(ts, float), np.asarray(ys, float)
    if t <= ts[0]:
        return ys[0]
    if t >= ts[-1]:
        return ys[-1]
    h = np.diff(ts)
    dl = np.diff(ys, axis=0) / h[:, None]
    m = np.zeros_like(ys)
    for i in range(1, len(ts) - 1):
        a, b = dl[i - 1], dl[i]
        w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
        with np.errstate(divide="ignore", invalid="ignore"):
            hm = (w1 + w2) / (w1 / a + w2 / b)
        m[i] = np.where((a * b > 0), hm, 0.0)
    i = int(np.searchsorted(ts, t) - 1)
    u = (t - ts[i]) / h[i]
    h00, h10 = 2 * u ** 3 - 3 * u ** 2 + 1, u ** 3 - 2 * u ** 2 + u
    h01, h11 = -2 * u ** 3 + 3 * u ** 2, u ** 3 - u ** 2
    return h00 * ys[i] + h10 * h[i] * m[i] + h01 * ys[i + 1] + h11 * h[i] * m[i + 1]


def rot_about(axis_pt, axis_dir, deg) -> Matrix:
    """World 4 x 4 rotation by ``deg`` about the line through ``axis_pt`` along ``axis_dir``."""
    p = Vector(axis_pt)
    return Matrix.Translation(p) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis_dir).normalized()) \
        @ Matrix.Translation(-p)


def outlines(scene, objs, col, px):
    """Freestyle contour (silhouette, border, crease) of ``objs`` only, so that white parts keep
    an edge on a white page."""
    scene.render.use_freestyle = True
    scene.render.line_thickness_mode = "ABSOLUTE"
    scene.render.line_thickness = px
    coll = bpy.data.collections.new("outlined")
    for o in objs:
        coll.objects.link(o)
        for c in o.children_recursive:
            if c.type == "MESH":
                coll.objects.link(c)
    vl = scene.view_layers[0]
    fs = vl.freestyle_settings
    for ls in list(fs.linesets):
        fs.linesets.remove(ls)
    ls = fs.linesets.new("parts")
    ls.select_by_collection = True
    ls.collection = coll
    ls.select_silhouette = ls.select_border = True
    ls.select_crease = False
    ls.linestyle.color = hexcol(col)[:3]
    ls.linestyle.thickness = px
