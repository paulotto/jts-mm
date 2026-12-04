#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""J32 A2: each manuscript's results/ folder against its export, independent of paper_sync.

1. every file in results/ has the sha256 its own manifest records; no unlisted file;
2. every file in results/ (README.md and manifest.json are written by the sync) is
   byte-identical to a file of the export; an item's file equals a file of the export item
   with the same label;
3. numbers.tex parsed here against numbers.json (macro, bare value, CI, n);
4. captions.tex against the export manifest's caption_latex per label.
"""
import hashlib, json, re, sys
from pathlib import Path

X = Path(__file__).resolve().parents[2] / "data" / "analysis"
P = Path(__import__("os").environ.get("JTSMM_PAPER_ROOT", "paper"))  # folder of the manuscripts
PAPERS = {
    "JNER": (P / "Springer/JNER/2026/6ae0b7349cf328e128286e13/results", X / "icorr2027/paper_dataset/journal"),
    "ICORR": (P / "IEEE/ICORR/2027/6af576b41cd3735a37b309f6/results", X / "icorr2027/paper_camerafree/conference"),
    "Sensors": (P / "IEEE/Sensors_Journal/2026/6ab1222f0a4a877fcd0876ab/results", X / "jtsmm_validation/paper_systems"),
}
NUM = re.compile(r"[-+−]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def toks(s):
    if isinstance(s, (list, tuple)): s = " ".join(str(v) for v in s)
    return [t.replace("−", "-") for t in NUM.findall(str(s) if s is not None else "")]


def macros(tex):
    out = {}
    for m in re.finditer(r"\\newcommand\{\\(num[A-Za-z]+)\}\{(.*)\}\s*$", tex, re.M):
        out[m.group(1)] = m.group(2)
    return out


def body_value(b):
    """Numeric tokens of a macro body without the unit argument of \\qty."""
    m = re.fullmatch(r"\\qty\{(.*?)\}\{.*\}", b)
    return toks(m.group(1) if m else re.sub(r"\\[a-zA-Z]+", " ", b))


def check(name, res, exp):
    prob = []
    mf = json.loads((res / "manifest.json").read_text())
    listed = mf["files"]
    on_disk = {str(f.relative_to(res)): f for f in res.rglob("*") if f.is_file()}
    for rel, h in listed.items():
        if rel not in on_disk: prob.append(f"listed but missing: {rel}")
        elif sha(on_disk[rel]) != h: prob.append(f"sha differs from the sync manifest: {rel}")
    for rel in on_disk:
        if rel not in listed and rel != "manifest.json": prob.append(f"not in the sync manifest: {rel}")
    exp_sha = {}
    for f in exp.rglob("*"):
        if f.is_file(): exp_sha.setdefault(sha(f), []).append(str(f.relative_to(exp)))
    n_cmp = 0
    for rel, f in on_disk.items():
        if rel in ("manifest.json", "README.md", "results.tex"): continue
        n_cmp += 1
        if sha(f) not in exp_sha: prob.append(f"no identical file in the export: {rel}")
    emf = json.loads((exp / "manifest.json").read_text())
    by_label = {it["label"]: it for it in emf["items"]}
    for it in mf["items"]:
        e = by_label.get(it["label"])
        if e is None: prob.append(f"item not in the export manifest: {it['label']}"); continue
        hs = set()
        def walk(o):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k == "sha256" and isinstance(v, str): hs.add(v)
                    elif k == "files" and isinstance(v, dict): hs.update(x for x in v.values() if isinstance(x, str))
                    else: walk(v)
            elif isinstance(o, list):
                for v in o: walk(v)
        walk(e)
        if it["sha256"] not in hs:
            prob.append(f"item {it['label']}: file sha not among the export item's files")
    # provenance
    pv, epv = mf["provenance"], emf["provenance"]
    for k in ("snapshot", "variant"):
        if pv.get(k) != epv.get(k): prob.append(f"provenance {k}: {pv.get(k)} vs export {epv.get(k)}")
    if pv["git"]["sha"] != epv["git"]["sha"]: prob.append("export commit differs between results/ and export")
    if epv["git"].get("dirty"): prob.append("export made from a dirty tree")
    # numbers.tex against numbers.json
    tex = macros((res / "numbers.tex").read_text())
    nj = json.loads((res / "numbers.json").read_text())
    nums = nj["numbers"]; nums = dict(nums) if isinstance(nums, list) else dict(nums)
    cited_nums = nj.get("cited") or {}
    cited_nums = dict(cited_nums) if isinstance(cited_nums, list) else cited_nums
    n_cited = 0
    for k, d in cited_nums.items():
        if isinstance(d, dict) and "macro" in d:
            nums.setdefault("cited:" + k, d); n_cited += 1
    seen, n_num = set(), 0
    for key, d in nums.items():
        mac = d["macro"].lstrip("\\"); n_num += 1
        seen.update({mac, mac + "Val", mac + "CI", mac + "N"})
        if mac not in tex: prob.append(f"numbers.tex lacks {mac}"); continue
        if d.get("text") is not None and toks(str(d["text"])) != body_value(tex[mac]):
            prob.append(f"{mac}: tex {tex[mac]!r} vs json text {d['text']!r}")
        if mac + "Val" in tex and d.get("text") is not None and toks(str(d["text"])) != body_value(tex[mac + "Val"]):
            prob.append(f"{mac}Val: tex {tex[mac + 'Val']!r} vs json text {d['text']!r}")
        if d.get("ci_text"):
            if mac + "CI" not in tex: prob.append(f"numbers.tex lacks {mac}CI")
            elif toks(d["ci_text"]) != body_value(tex[mac + "CI"]):
                prob.append(f"{mac}CI: tex {tex[mac + 'CI']!r} vs json {d['ci_text']!r}")
        elif mac + "CI" in tex and "n/a" not in tex[mac + "CI"]:
            prob.append(f"{mac}CI in tex without a CI in json")
        if d.get("n") is not None:
            if mac + "N" not in tex: prob.append(f"numbers.tex lacks {mac}N")
            elif toks(tex[mac + "N"]) != [str(int(d["n"]))]: prob.append(f"{mac}N: tex {tex[mac + 'N']!r} vs json n {d['n']}")
    orphan = sorted(m for m in tex if m not in seen)
    # captions.tex against the export manifest
    caps = dict(re.findall(r"jtsmmcap@([A-Za-z]+)\\endcsname\{(.*)\}\s*$", (res / "captions.tex").read_text(), re.M))
    n_cap = 0
    for lab, it in by_label.items():
        cl = it.get("caption_latex")
        if cl is None: continue
        n_cap += 1
        if lab not in caps: prob.append(f"captions.tex lacks {lab}")
        elif " ".join(caps[lab].split()) != " ".join(cl.split()): prob.append(f"caption {lab} differs from the export manifest")
    print(f"== {name}: export {epv['git']['sha'][:8]} snapshot {epv.get('snapshot')} variant {epv.get('variant')}; "
          f"{len(listed)} files listed, {n_cmp} compared with the export, {n_num} numbers, {len(tex)} tex macros, "
          f"{len(orphan)} tex macros without a json entry, {n_cap} captions; {n_cited} of them cited from the other study")
    if orphan: print("   tex-only macros (first 12):", orphan[:12])
    for p in prob: print("   PROBLEM", p)
    print(f"   {len(prob)} problems")
    return len(prob)


if __name__ == "__main__":
    sys.exit(1 if sum(check(n, r, e) for n, (r, e) in PAPERS.items()) else 0)
