# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Audit files of a frozen snapshot: the audit manifest and the one verified reader (J33 B3).

The audit scripts (``scripts/audit_recompute/``) write their result files into the ``audit/``
folder of the store whose snapshot they read (``<store>/audit/<name>_<snapshot>.<ext>``,
mostly with a JSON sidecar that records the sha256 of what they wrote). The export
(``biomech.viz.derived_dataset`` / ``derived_systems``), the independent recompute
(``scripts/audit_recompute/recipes``) and some audit scripts read them again.

**Audit manifest** -- ``<snapshot>/audit_manifest.json`` freezes them with the snapshot::

    {"schema": 1, "snapshot", "study", "variant", "snapshot_code_hash",
     "snapshot_json_sha256", "code_hash_at_build", "git", "created_utc",
     "audit_dir": "../../audit",
     "entries": [{"name", "path", "sha256", "size", "script", "script_sha256", "sidecar",
                  "git_sha", "modified_utc"}, ...]}

One entry per file of ``<store>/audit/`` whose name carries the snapshot name as an
``_``-separated token (``vd29_array_noise_frames_v17.parquet``, ``c2_null_period_r19a_desc.
parquet``, the JSON sidecars), except the reports of the checking tools
(:data:`REPORT_PREFIXES`: ``recompute_used_*``, ``units_*``, ...; they are rewritten by every
check run). ``script`` is the producing script (longest script name the file starts with,
:data:`PRODUCERS` for the files named otherwise), ``git_sha`` the commit its sidecar records.
:func:`build` refuses a sidecar whose recorded sha256 matches no audit file (the file changed
after its script wrote it). The manifest needs only the snapshot directory and the audit
folder of its store, so it is built post hoc on a copied snapshot as well::

    biomech audit-manifest --config experiments/<study>/study.yaml NAME [--variant V]

Every non-cache file of a snapshot is bundled (:mod:`biomech.results.bundle`), so the next
``biomech bundle NAME`` holds the manifest; a bundle written before the manifest no longer
verifies against the snapshot (``not in the bundle: audit_manifest.json``) and is written
again with ``--overwrite``.

**Reader** -- :func:`verified` (and :func:`read_parquet`, :func:`read_json`,
:func:`read_csv`) is the one way the export, the recipes and the audit scripts open an audit
file: the file must be listed in the manifest of the snapshot the configuration reads, with
the recorded sha256 and size, else :class:`AuditFileError`. A snapshot frozen before B3 has no
manifest: the reader then warns once per snapshot and reads the file unverified, unless
``require=True`` or ``BIOMECH_REQUIRE_AUDIT_MANIFEST=1``. :func:`check` is the whole-manifest
check of ``biomech audit-manifest --check`` and the ``integrity`` area of check-outputs.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

MANIFEST = "audit_manifest.json"
SCHEMA = 1
AUDIT = "audit"
REQUIRE_ENV = "BIOMECH_REQUIRE_AUDIT_MANIFEST"
# Reports of the checking tools in the audit folder (recompute_used.py, recompute.py,
# compare_units.py, results_vs_export.py): outputs of a check, rewritten by every run, not
# audit results that anything reads -- never frozen.
REPORT_PREFIXES = ("recompute_used_", "recompute_", "units_", "compare_", "results_vs_export")
# Audit files whose name does not start with their script's name.
PRODUCERS = {"vd36_hinge_floor_scaled_": "vd32_hinge_floor.py",
             "j34_shift_ceiling_": "j34_label_shift.py",
             "j18_rise_": "j18_emg.py", "j18_coupling_": "j18_emg.py",
             "j18_device_": "j18_emg.py"}
REPO = Path(__file__).resolve().parents[4]
SCRIPTS_DIR = REPO / "scripts" / "audit_recompute"


class AuditFileError(RuntimeError):
    """An audit file that is missing, not in the snapshot's audit manifest, or not the file the
    manifest recorded; or a manifest that cannot be built or does not match its snapshot."""


# -- paths -----------------------------------------------------------------------------------
def audit_dir(snap_dir: str | Path) -> Path:
    """``<store>/audit`` of the store that holds snapshot directory ``snap_dir``
    (``<store>/snapshots/<name>``)."""
    return Path(snap_dir).resolve().parents[1] / AUDIT


def manifest_path(snap_dir: str | Path) -> Path:
    return Path(snap_dir) / MANIFEST


def _snap_dir_of(where: Any) -> Path | None:
    """The snapshot directory a configuration reads (None: the live store), or ``where``
    itself when it is a path."""
    if isinstance(where, (str, Path)):
        return Path(where)
    if getattr(where, "snapshot", None) and getattr(where, "store_dir", None) is not None:
        return Path(where.read_dir)
    return None


def audit_dir_of(where: Any) -> Path:
    """The audit folder for a configuration (its snapshot's store, else ``out_dir/audit``)
    or a snapshot directory."""
    sd = _snap_dir_of(where)
    return audit_dir(sd) if sd is not None else Path(where.out_dir) / AUDIT


def belongs(name: str, snapshot: str) -> bool:
    """A file name of snapshot ``snapshot``'s audit results (the name as a ``_``-separated
    token of the stem; the check reports excluded)."""
    if name.startswith(REPORT_PREFIXES) or name.startswith("."):
        return False
    stem = name.split(".", 1)[0]
    return re.search(rf"(?:^|_){re.escape(snapshot)}(?:_|$)", stem) is not None


def producer(name: str, scripts_dir: Path = SCRIPTS_DIR) -> str | None:
    """The script of ``scripts_dir`` that writes audit file ``name`` (None: not found)."""
    for pre, script in PRODUCERS.items():
        if name.startswith(pre):
            return script
    stems = sorted((p.stem for p in scripts_dir.glob("*.py") if not p.stem.startswith("_")),
                   key=len, reverse=True) if scripts_dir.is_dir() else []
    for s in stems:
        if name.startswith(s + "_"):
            return f"{s}.py"
    return None


# -- hashing ---------------------------------------------------------------------------------
_SHA_CACHE: dict[tuple[str, int, int], str] = {}


def file_sha256(path: str | Path) -> str:
    """sha256 of a file, cached per (path, mtime, size): the export reads an audit file once
    per view."""
    p = Path(path)
    st = p.stat()
    key = (str(p.resolve()), st.st_mtime_ns, st.st_size)
    if key not in _SHA_CACHE:
        h = hashlib.sha256()
        with p.open("rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
        _SHA_CACHE[key] = h.hexdigest()
    return _SHA_CACHE[key]


def _recorded_shas(doc: Any) -> list[str]:
    """The sha256 values a sidecar records for the files it wrote: top-level keys ``sha256``,
    ``sha256_*``, ``*_sha256``; a string or a {part: sha} mapping."""
    out: list[str] = []
    if not isinstance(doc, dict):
        return out
    for k, v in doc.items():
        if not (k == "sha256" or k.startswith("sha256_") or k.endswith("_sha256")):
            continue
        vals = v.values() if isinstance(v, dict) else [v]
        out += [str(x) for x in vals if isinstance(x, str) and re.fullmatch(r"[0-9a-f]{64}", x)]
    return out


# -- build / write / check -------------------------------------------------------------------
def build(snap_dir: str | Path, *, code_hash: str | None = None) -> dict[str, Any]:
    """The audit manifest of snapshot directory ``snap_dir`` (not written; :func:`write`).
    Raises :class:`AuditFileError` when a sidecar records a sha256 that no audit file has."""
    from biomech.results.provenance import git_state

    snap_dir = Path(snap_dir)
    sj = snap_dir / "snapshot.json"
    if not sj.is_file():
        raise AuditFileError(f"{snap_dir}: no snapshot.json (not a snapshot directory)")
    info = json.loads(sj.read_text(encoding="utf-8"))
    name = str(info.get("name") or snap_dir.name)
    if name != snap_dir.name:
        raise AuditFileError(f"{snap_dir}: snapshot.json names {name!r}")
    adir = audit_dir(snap_dir)
    files = sorted(p for p in adir.iterdir() if p.is_file() and belongs(p.name, name)) \
        if adir.is_dir() else []
    shas = {p.name: file_sha256(p) for p in files}
    by_sha: dict[str, list[str]] = {}
    for n, s in shas.items():
        by_sha.setdefault(s, []).append(n)
    sidecar_of: dict[str, tuple[str, str | None]] = {}
    probs = []
    for p in files:
        if p.suffix != ".json":
            continue
        try:
            doc = json.loads(p.read_text(encoding="utf-8"))
        except ValueError as exc:
            probs.append(f"{p.name}: not readable as JSON ({exc})")
            continue
        sidecar_of.setdefault(p.name, (p.name, doc.get("git_sha")
                                       if isinstance(doc, dict) else None))
        for s in _recorded_shas(doc):
            if s not in by_sha:
                probs.append(f"{p.name} records sha256 {s[:16]} that no audit file of "
                             f"{name} has (a file changed after its script wrote it?)")
            for n in by_sha.get(s, []):
                sidecar_of[n] = (p.name, doc.get("git_sha") if isinstance(doc, dict) else None)
    if probs:
        raise AuditFileError(f"audit manifest of {name}: " + " | ".join(probs))
    entries = []
    for p in files:
        script = producer(p.name)
        sp = SCRIPTS_DIR / script if script else None
        sc = sidecar_of.get(p.name)
        entries.append({
            "name": p.name, "path": f"{AUDIT}/{p.name}", "sha256": shas[p.name],
            "size": p.stat().st_size, "script": script,
            "script_sha256": file_sha256(sp) if sp is not None and sp.is_file() else None,
            "sidecar": sc[0] if sc else None, "git_sha": sc[1] if sc else None,
            "modified_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                          time.gmtime(p.stat().st_mtime))})
    store = snap_dir.resolve().parents[1]
    if code_hash is None:
        from biomech.pipeline import code_hash as _ch

        code_hash = _ch()
    return {"schema": SCHEMA, "snapshot": name, "study": info.get("study"),
            "variant": store.name if store.parent.name == "sensitivity" else None,
            "snapshot_code_hash": info.get("code_hash"),
            "snapshot_json_sha256": file_sha256(sj),
            "code_hash_at_build": code_hash, "git": git_state(),
            "created_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "audit_dir": f"../../{AUDIT}", "entries": entries}


def write(snap_dir: str | Path, *, overwrite: bool = False,
          code_hash: str | None = None) -> Path:
    """Build and write ``<snap_dir>/audit_manifest.json`` (atomic); an existing manifest only
    with ``overwrite``. Returns its path."""
    p = manifest_path(snap_dir)
    if p.exists() and not overwrite:
        raise FileExistsError(f"{p} exists (use --overwrite)")
    doc = build(snap_dir, code_hash=code_hash)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, p)
    return p


def load(snap_dir: str | Path) -> dict[str, Any] | None:
    """The audit manifest of a snapshot directory (None: none written)."""
    p = manifest_path(snap_dir)
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def check(snap_dir: str | Path) -> list[str]:
    """Problems of the snapshot's audit manifest (empty: every listed file present with its
    sha256 and size, no audit file of the snapshot unlisted, the manifest of this freeze).
    A missing manifest is one problem starting with ``no audit manifest``."""
    snap_dir = Path(snap_dir)
    doc = load(snap_dir)
    if doc is None:
        return [f"no audit manifest {MANIFEST} in {snap_dir}"]
    probs = []
    if doc.get("snapshot") != snap_dir.name:
        probs.append(f"manifest of snapshot {doc.get('snapshot')!r} in {snap_dir.name}")
    sj = snap_dir / "snapshot.json"
    if sj.is_file() and doc.get("snapshot_json_sha256") != file_sha256(sj):
        probs.append("snapshot.json differs from the one the manifest was built for")
    adir = audit_dir(snap_dir)
    listed = set()
    for e in doc.get("entries") or []:
        listed.add(e["name"])
        p = adir / e["name"]
        if not p.is_file():
            probs.append(f"missing: {e['path']}")
        elif p.stat().st_size != e.get("size") or file_sha256(p) != e.get("sha256"):
            probs.append(f"changed since the freeze: {e['path']}")
    if adir.is_dir():
        for p in sorted(adir.iterdir()):
            if p.is_file() and belongs(p.name, snap_dir.name) and p.name not in listed:
                probs.append(f"not in the audit manifest: {AUDIT}/{p.name} (written after the "
                             "freeze? rebuild with biomech audit-manifest --overwrite)")
    return probs


# -- reader ----------------------------------------------------------------------------------
_WARNED: set[str] = set()


def verified(where: Any, name: str, *, require: bool | None = None) -> Path:
    """Path of audit file ``name`` of the snapshot ``where`` reads (a configuration or a
    snapshot directory), checked against the snapshot's audit manifest: listed, present, same
    size and sha256, else :class:`AuditFileError`. Without a manifest (snapshots frozen
    before J33 B3, the live store): a warning once per snapshot and the file unverified, or
    :class:`AuditFileError` with ``require`` (default: ``BIOMECH_REQUIRE_AUDIT_MANIFEST``)."""
    if require is None:
        require = os.environ.get(REQUIRE_ENV, "") not in ("", "0")
    sd = _snap_dir_of(where)
    adir = audit_dir(sd) if sd is not None else Path(where.out_dir) / AUDIT
    p = adir / name
    doc = load(sd) if sd is not None else None
    if doc is None:
        where_s = str(sd) if sd is not None else f"the live store {adir.parent}"
        if require:
            raise AuditFileError(f"{name}: no audit manifest for {where_s} "
                                 f"({REQUIRE_ENV} or require=True)")
        if not p.is_file():
            raise FileNotFoundError(f"{p} missing")
        if where_s not in _WARNED:
            _WARNED.add(where_s)
            print(f"warning: no audit manifest for {where_s}: audit files read unverified "
                  "(biomech audit-manifest, J33 B3)", file=sys.stderr)
        return p
    ent = {e["name"]: e for e in doc.get("entries") or []}.get(name)
    if ent is None:
        raise AuditFileError(f"{name} is not in the audit manifest of snapshot "
                             f"{doc.get('snapshot')} ({manifest_path(sd)})")
    if not p.is_file():
        raise AuditFileError(f"{p} missing (listed in the audit manifest of "
                             f"{doc.get('snapshot')})")
    got = file_sha256(p)
    if p.stat().st_size != ent.get("size") or got != ent.get("sha256"):
        raise AuditFileError(f"{p}: sha256 {got[:16]} != {str(ent.get('sha256'))[:16]} "
                             f"recorded in the audit manifest of {doc.get('snapshot')}")
    return p


def read_parquet(where: Any, name: str, **kw: Any) -> Any:
    import pandas as pd

    return pd.read_parquet(verified(where, name), **kw)


def read_csv(where: Any, name: str, **kw: Any) -> Any:
    import pandas as pd

    return pd.read_csv(verified(where, name), **kw)


def read_json(where: Any, name: str) -> Any:
    return json.loads(verified(where, name).read_text(encoding="utf-8"))
