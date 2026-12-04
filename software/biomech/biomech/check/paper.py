# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""``biomech check-paper --strict``: a manuscript's synced results folder against the export
it came from (J33 B2).

On top of the default check (every ``\\numX`` and ``\\figcaption{label}`` defined, one
reporting population; :func:`biomech.viz.numbers.check_manuscript`), ``--strict`` fails on

* **labels**: a ``\\resultfig{label}`` without ``results/figures/<label>.pdf``, a
  ``\\resulttable{label}`` without ``results/tables/<label>.tex``, a ``\\resultcaption{label}``
  (also ``\\afcap``, ``\\figcaption``, ``\\figsources``) without the caption of that label in
  ``results/captions.tex``. The manuscript is what its root files include: every ``.tex``
  with ``\\documentclass`` that inputs the results folder, followed through ``\\input`` /
  ``\\include`` / ``\\subfile`` (old drafts lying in the folder are not read);
* **hashes**: every file the results manifest lists exists with its sha256 and no figure,
  table or source file in the folder is unlisted; every file with a hash in the export
  manifest (item files by label, ``artifacts`` for numbers, captions and style, additional
  files) equals it; the export manifest is the one the sync verified (sha256 recorded under
  ``verify``) and that verify-export passed;
* **pin**: the export came from the snapshot (and variant) the paper set pinned when it was
  exported, and the paper set still pins it;
* **git**: the export was written from a clean working tree (``provenance.git.dirty`` False).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

INPUT_RE = re.compile(r"\\(?:input|include|subfile)\{([^}]+)\}")
COMMENT_RE = re.compile(r"(?<!\\)%.*")
DEFINE_RE = re.compile(r"\\(?:newcommand|renewcommand|providecommand|def)\b")
# \resultfig[width]{label}, \resulttable{label}, \resultcaption{label}; \afcap (JNER
# additional file) and \figcaption / \figsources read the same captions
LABEL_RE = re.compile(r"\\(resultfig|resulttable|resultcaption|afcap|figcaption|figsources)"
                      r"\*?(?:\[[^\]]*\])?\{([A-Za-z]+)\}")
CAPTION_CMDS = ("resultcaption", "afcap", "figcaption", "figsources")
SKIP_DIRS = {"results", ".git", "submission", "references_pdf"}


def _tex(path: Path) -> str:
    """TeX source without comments."""
    return "\n".join(COMMENT_RE.sub("", ln)
                     for ln in path.read_text(encoding="utf-8", errors="replace").splitlines())


def root_files(tex_dir: Path, results: list[Path]) -> list[Path]:
    """The manuscript's root files: every ``.tex`` under ``tex_dir`` (not in a results folder
    or :data:`SKIP_DIRS`) with ``\\documentclass`` that inputs a results folder."""
    tex_dir = Path(tex_dir).resolve()
    names = {Path(r).name for r in results} or {"results"}
    out = []
    for f in sorted(tex_dir.rglob("*.tex")):
        rel = f.relative_to(tex_dir).parts
        if any(p in SKIP_DIRS or p.startswith(".") for p in rel[:-1]):
            continue
        t = _tex(f)
        if "\\documentclass" not in t:
            continue
        if any(any(f"{n}/" in m or m.rstrip("/").endswith(n) for n in names)
               for m in INPUT_RE.findall(t)):
            out.append(f)
    return out


def manuscript_files(tex_dir: Path, roots: list[Path],
                     results: list[Path] | None = None) -> list[Path]:
    """The ``.tex`` files the roots include (``\\input`` / ``\\include`` / ``\\subfile``,
    relative to the including file or to ``tex_dir``), roots first; the generated files in
    the results folders (default: ``<tex_dir>/results``) are not followed."""
    tex_dir = Path(tex_dir).resolve()
    skip = [Path(r).resolve() for r in (results or [tex_dir / "results"])]
    seen: list[Path] = []

    def walk(f: Path) -> None:
        f = f.resolve()
        if f in seen or not f.is_file():
            return
        seen.append(f)
        for t in INPUT_RE.findall(_tex(f)):
            if "#" in t or "\\" in t:
                continue
            for base in (f.parent, tex_dir):
                cand = base / t
                c = cand if cand.is_file() else cand.with_name(cand.name + ".tex")
                if c.is_file():
                    if not any(c.resolve().is_relative_to(r) for r in skip):
                        walk(c)
                    break

    for r in roots:
        walk(Path(r))
    return seen


def used_labels(files: list[Path]) -> dict[str, dict[str, list[str]]]:
    """``{command: {label: [file:line, ...]}}`` of the result-label commands used (not in
    comments, not in ``\\newcommand`` lines)."""
    out: dict[str, dict[str, list[str]]] = {}
    for f in files:
        for i, ln in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            ln = COMMENT_RE.sub("", ln)
            if DEFINE_RE.search(ln):
                continue
            for cmd, lab in LABEL_RE.findall(ln):
                out.setdefault(cmd, {}).setdefault(lab, []).append(f"{f.name}:{i}")
    return out


def _sha(p: Path) -> str:
    from biomech.viz.manifest import sha256

    return sha256(p)


def label_problems(results: list[Path], labels: dict[str, dict[str, list[str]]]) -> list[str]:
    """Every used label resolved in one of the results folders."""
    caps: set[str] = set()
    for r in results:
        cf = Path(r) / "captions.tex"
        if cf.is_file():
            caps |= set(re.findall(r"jtsmmcap@([A-Za-z]+)\\endcsname", cf.read_text()))
    probs = []
    for cmd, labs in sorted(labels.items()):
        for lab, where in sorted(labs.items()):
            if cmd == "resultfig":
                ok = any((Path(r) / "figures" / f"{lab}.pdf").is_file() for r in results)
                what = f"figures/{lab}.pdf"
            elif cmd == "resulttable":
                ok = any((Path(r) / "tables" / f"{lab}.tex").is_file() for r in results)
                what = f"tables/{lab}.tex"
            else:
                ok, what = lab in caps, f"the caption of {lab} in captions.tex"
            if not ok:
                probs.append(f"\\{cmd}{{{lab}}} ({', '.join(where[:3])}): no {what} in the "
                             "results folder")
    return probs


def results_problems(results: Path) -> list[str]:
    """A synced results folder against its own manifest, the export manifest, the pin and
    the git state of the export (module docstring)."""
    from biomech.viz import paper_sync as P

    results = Path(results)
    mf = results / "manifest.json"
    if not mf.is_file():
        return [f"{results}: no manifest.json (not a paper-sync folder)"]
    man = json.loads(mf.read_text(encoding="utf-8"))
    if (man.get("sync") or {}).get("generator") != P.GENERATOR:
        return [f"{results}: not written by {P.GENERATOR} (--strict needs a synced folder)"]
    probs: list[str] = []
    files = man.get("files") or {}
    # 1. the folder against its own manifest (nothing edited or added by hand)
    for rel, h in sorted(files.items()):
        p = results / rel
        if not p.is_file():
            probs.append(f"{rel}: listed in the results manifest, missing")
        elif _sha(p) != h:
            probs.append(f"{rel}: changed after the sync (sha256 differs from the results "
                         "manifest)")
    for sub in ("figures", "tables", "source_data", "additional"):
        for p in sorted((results / sub).rglob("*")) if (results / sub).is_dir() else []:
            rel = str(p.relative_to(results))
            if p.is_file() and rel not in files and not p.name.endswith(".tmp"):
                probs.append(f"{rel}: in the results folder but not in its manifest")
    # 2. against the export manifest
    ver = man.get("verify") or {}
    ex = Path(str((man.get("sync") or {}).get("export") or ""))
    emf = ex / "manifest.json"
    if not emf.is_file():
        probs.append(f"export folder {ex} (recorded by the sync) has no manifest.json")
    else:
        eman = json.loads(emf.read_text(encoding="utf-8"))
        if "artifacts" not in eman:
            probs.append("the export manifest records no hashes of numbers.tex, numbers.json, "
                         "captions.tex and the style (an export from before J33 B1: export "
                         "and sync again)")
        rec = {dest: (src, h) for src, dest, h in P.mapping(eman, True, True, ex)}
        for rel, (src, h) in sorted(rec.items()):
            p = results / rel
            if not p.is_file():
                if rel in files or not rel.startswith(("source_data/", "additional/")):
                    probs.append(f"{rel}: in the export, missing in the results folder")
                continue
            if h is None:               # no hash recorded (before B1): the export file itself
                q = Path(src) if Path(src).is_absolute() else ex / src
                if q.is_file() and _sha(q) != _sha(p):
                    probs.append(f"{rel}: differs from the export's {src} (sync again)")
            elif _sha(p) != h:
                probs.append(f"{rel}: differs from the export manifest (sync again)")
        for rel in files:
            if rel.startswith(("figures/", "tables/")) and rel not in rec:
                probs.append(f"{rel}: not an item of the export")
        if ver.get("export_manifest_sha256") and \
                ver["export_manifest_sha256"] != _sha(emf):
            probs.append("the export changed after the sync (its manifest differs from the one "
                         "verified at the sync): sync again")
    st = ver.get("status")
    if st != "pass":
        probs.append(f"verify-export before the sync: {st or 'not recorded'} (sync with "
                     "verify; J33 B1)")
    # 3. pin and 4. git state of the export
    prov, meta = man.get("provenance") or {}, man.get("meta") or {}
    probs += pin_problems(prov, meta)
    git = prov.get("git") or {}
    if git.get("dirty") is not False:
        paths = git.get("dirty_paths") or []
        probs.append("exported from a working tree with uncommitted changes"
                     + (f" ({', '.join(map(str, paths[:5]))})" if paths else
                        "" if git.get("dirty") else " (git state not recorded)"))
    return probs


def pin_problems(prov: dict[str, Any], meta: dict[str, Any]) -> list[str]:
    """The export's snapshot and variant against the paper set's pin (when exported, and the
    paper set file now)."""
    probs = []
    snap = prov.get("snapshot")
    pinned = meta.get("snapshot_pinned")
    if "snapshot_pinned" not in meta:
        return ["the export records no pinned snapshot (not a paper-set export)"]
    if not pinned:
        probs.append("the paper set pinned no snapshot when exported (live store)")
    elif snap != pinned:
        probs.append(f"exported from snapshot {snap}, the paper set pinned {pinned}")
    var, var_pin = prov.get("variant") or "primary", meta.get("variant") or "primary"
    if var != var_pin:
        probs.append(f"exported from the {var} store, the paper set reports {var_pin}")
    from biomech import papers

    pf = papers.current_path(str(meta.get("paper_file") or ""))
    if pf.is_file():
        try:
            now = papers.load(pf)
        except Exception as exc:
            return probs + [f"{pf.name}: unreadable ({type(exc).__name__}: {exc})"]
        if now.snapshot != pinned:
            probs.append(f"{pf.name} now pins {now.snapshot}, the export has {pinned}: export "
                         "and sync again")
        if (now.variant or "primary") != var_pin:
            probs.append(f"{pf.name} now reports {now.variant or 'primary'}, the export "
                         f"{var_pin}")
    return probs


def strict_problems(tex_dir: str | Path, results: list[str | Path],
                    roots: list[str | Path] | None = None) -> dict[str, Any]:
    """All ``--strict`` checks: ``{"roots", "files", "labels", "problems"}``."""
    tex_dir = Path(tex_dir).resolve()
    res = [Path(r).resolve() for r in results]
    rts = [Path(r) if Path(r).is_absolute() else tex_dir / r for r in roots] if roots \
        else root_files(tex_dir, res)
    files = manuscript_files(tex_dir, rts, res)
    labels = used_labels(files)
    probs: list[str] = []
    if not rts:
        probs.append(f"{tex_dir}: no root file (\\documentclass and an \\input of the results "
                     "folder); name them with --root")
    probs += label_problems(res, labels)
    for r in res:
        probs += [f"{r.name}: {p}" for p in results_problems(r)]
    return {"roots": rts, "files": files, "labels": labels, "problems": probs}
