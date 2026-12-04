#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""A static 3-D page of the printed parts in use (for GitHub Pages), ``docs/media/parts_3d.html``.

    python3 scripts/media/parts_3d.py

Lists the variants named in ``usage`` of ``hardware/mechanical/parts.yaml`` (sizes and masses
from ``hardware/mechanical/renders/index.json``) and loads their STL files from
``hardware/mechanical/parts/`` and three.js from ``software/jtsmm/viewer_web/vendor/`` by
relative paths. The page therefore works wherever the repository is served as static files:
GitHub Pages (branch root), or ``python3 -m http.server`` in the repository root, then
``http://127.0.0.1:8000/docs/media/parts_3d.html``. It does not open from ``file://``
(browsers block module and fetch requests there). Only part geometry is loaded: no scan, no
anatomical mesh. The full design viewer stays ``hardware/mechanical/viewer/``.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
MECH = ROOT / "hardware" / "mechanical"
OUT = ROOT / "docs" / "media" / "parts_3d.html"
PART = {"teeth_attachment": "Teeth attachment", "mouth_marker": "Jaw array",
        "head_marker": "Head array", "calibration_tool": "Pointer",
        "ct_calibrater": "Pivot cup", "trueness_ladder": "Trueness ladder",
        "trueness_array": "Trueness array"}
STUDY = {"icorr2027": "Dataset study", "jtsmm_validation": "Systems study"}
COLOUR = "#8fb3d9"
BLOCKED = re.compile(r"teeth_02|scan|artisynth", re.I)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>JTS-MM printed parts</title>
<script type="importmap">
{"imports": {"three": "../../software/jtsmm/viewer_web/vendor/three.module.js"}}
</script>
<style>
:root { --bg: #ffffff; --panel: #f6f8fa; --ink: #1f2328; --ink2: #57606a; --line: #d0d7de;
        --accent: #0072b2; }
@media (prefers-color-scheme: dark) {
  :root { --bg: #0d1117; --panel: #161b22; --ink: #e6edf3; --ink2: #a8b3bd; --line: #30363d;
          --accent: #56b4e9; } }
html, body { margin: 0; height: 100%; background: var(--bg); color: var(--ink);
  font: 14px/1.4 system-ui, -apple-system, "Segoe UI", sans-serif; }
#app { display: flex; height: 100%; }
aside { width: 290px; flex: none; overflow-y: auto; padding: 16px; background: var(--panel);
  border-right: 1px solid var(--line); box-sizing: border-box; }
h1 { font-size: 17px; margin: 0 0 4px; }
h2 { font-size: 13px; margin: 16px 0 6px; color: var(--ink2); text-transform: uppercase;
  letter-spacing: .04em; }
p { margin: 0 0 8px; color: var(--ink2); font-size: 12.5px; }
button { display: block; width: 100%; text-align: left; margin: 0 0 4px; padding: 6px 8px;
  border: 1px solid var(--line); border-radius: 6px; background: var(--bg); color: var(--ink);
  font: inherit; cursor: pointer; }
button small { display: block; color: var(--ink2); font-size: 11.5px; }
button.on { border-color: var(--accent); box-shadow: inset 3px 0 0 var(--accent); }
#view { flex: 1; position: relative; min-width: 0; }
#status { position: absolute; left: 12px; bottom: 10px; color: var(--ink2); font-size: 12px; }
@media (max-width: 700px) { #app { flex-direction: column; }
  aside { width: 100%; height: 42%; border-right: none; border-bottom: 1px solid var(--line); } }
</style>
</head>
<body>
<div id="app">
<aside>
  <h1>JTS-MM printed parts</h1>
  <p>The 3D-printed parts in use. Drag to rotate, right-drag to pan, scroll to zoom.
  Files: <code>hardware/mechanical/parts/</code>.</p>
  <div id="list"></div>
</aside>
<div id="view"><div id="status"></div></div>
</div>
<script type="module">
import * as THREE from 'three';
import { OrbitControls } from '../../hardware/mechanical/viewer/vendor/OrbitControls.js';

const PARTS = __PARTS__;
const view = document.getElementById('view');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
} catch (e) {
  document.getElementById('status').textContent =
    'This browser offers no WebGL, so the parts cannot be shown in 3-D here.';
  throw e;
}
renderer.setPixelRatio(window.devicePixelRatio);
view.prepend(renderer.domElement);
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(35, 1, 0.1, 5000);
camera.up.set(0, 0, 1);
scene.add(new THREE.HemisphereLight(0xffffff, 0x8899aa, 1.6));
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(1, -1.5, 2);
camera.add(sun);
scene.add(camera);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.autoRotate = true;
controls.autoRotateSpeed = 1.2;
renderer.domElement.addEventListener('pointerdown', () => { controls.autoRotate = false; });

function parseSTL(buf) {          // binary STL (every part file is binary)
  const dv = new DataView(buf);
  const n = dv.getUint32(80, true);
  const pos = new Float32Array(n * 9);
  for (let i = 0; i < n; i++)
    for (let k = 0; k < 9; k++) pos[i * 9 + k] = dv.getFloat32(84 + i * 50 + 12 + k * 4, true);
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  g.computeVertexNormals();
  g.computeBoundingSphere();
  return g;
}

let current = null;
const status = document.getElementById('status');
async function show(p, btn) {
  document.querySelectorAll('button').forEach((b) => b.classList.toggle('on', b === btn));
  status.textContent = 'loading ' + p.file;
  const r = await fetch(p.url);
  if (!r.ok) { status.textContent = r.status + ' ' + p.url; return; }
  const g = parseSTL(await r.arrayBuffer());
  if (current) { scene.remove(current); current.geometry.dispose(); }
  current = new THREE.Mesh(g, new THREE.MeshStandardMaterial(
    { color: '__COLOUR__', roughness: 0.55, metalness: 0.0, flatShading: false }));
  scene.add(current);
  const s = g.boundingSphere;
  controls.target.copy(s.center);
  camera.position.copy(s.center).add(new THREE.Vector3(1.3, -1.9, 1.2).multiplyScalar(s.radius * 1.35));
  controls.update();
  status.textContent = p.title + ', ' + p.info;
}

const list = document.getElementById('list');
let first = null;
for (const [study, items] of Object.entries(PARTS)) {
  const h = document.createElement('h2'); h.textContent = study; list.append(h);
  for (const p of items) {
    const b = document.createElement('button');
    b.innerHTML = `${p.title}<small>${p.variant}, ${p.info}</small>`;
    b.onclick = () => show(p, b);
    list.append(b);
    first = first || [p, b];
  }
}

function resize() {
  const w = view.clientWidth, h = view.clientHeight;
  renderer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();
renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });
show(...first);
</script>
</body>
</html>
"""


def variant_label(title: str) -> str:
    t = re.sub(r"\s*\((?:print|CAD state)[^)]*\)", "", title)
    return re.sub(r"\s*\d{4}-\d{2}-\d{2}", "", t).strip()


def main() -> None:
    doc = yaml.safe_load((MECH / "parts.yaml").read_text(encoding="utf-8"))
    index = json.loads((MECH / "renders" / "index.json").read_text(encoding="utf-8"))
    usage = doc.get("usage") or {}
    parts: dict[str, list[dict]] = {}
    for study, label in STUDY.items():
        for pid, vid in (usage.get(study) or {}).items():
            var = doc["parts"][pid]["variants"][vid]
            stl = (MECH / var["stl"]).resolve()
            rel = stl.relative_to(ROOT).as_posix()
            if BLOCKED.search(rel) or not stl.is_file():
                raise SystemExit(f"refusing or missing STL: {rel}")
            g = index[f"{pid}/{vid}"]
            size = " × ".join(f"{v:.0f}" for v in g["size_mm"])
            mass = g.get("mass_printed_g")
            parts.setdefault(label, []).append({
                "title": PART.get(pid, doc["parts"][pid]["title"]),
                "variant": html.escape(variant_label(var["title"])),
                "info": f"{size} mm" + (f", ≈{mass:.0f} g printed" if mass else ""),
                "file": rel, "url": "../../" + rel})
    page = PAGE.replace("__PARTS__", json.dumps(parts, ensure_ascii=False, indent=1))
    page = page.replace("__COLOUR__", COLOUR)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(page, encoding="utf-8")
    n = sum(len(v) for v in parts.values())
    print(f"{OUT.relative_to(ROOT)}: {OUT.stat().st_size // 1024} kB, {n} parts")


if __name__ == "__main__":
    main()
