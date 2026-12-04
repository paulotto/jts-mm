# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Reader-facing text of figures and tables.

A paper item must read on its own: no internal plan codes (``D6``, ``VD3``), no raw
identifiers (``movement_pooled``, ``f95_coh_hz``), no raw values (``True``, ``nan``,
``n/a``), no column label guessed from a column name, every categorical value known to the
vocabulary, and no label or sentence left empty or gapped by a dropped code
(:func:`dropped_code_issues`). :func:`item_issues` builds one item and lists what it finds;
``check-outputs`` runs it over the study's paper sets (paper items fail, dashboards are reported).
"""

from __future__ import annotations

import re
from typing import Any

# A lower-case word with an underscore (a Python/stage identifier). LaTeX math such as
# "M_Q" or "σ_ref" starts with a capital or a non-ASCII letter and is not matched.
RAW_ID_RE = re.compile(r"(?<![\w\\{$])([a-z][a-z0-9]*(?:_[a-z0-9]+)+)(?![\w}$])")
RAW_VALUE_RE = re.compile(r"(?<![\w/])(nan|NaN|n/a)(?![\w/])")
RAW_WHOLE = {"True", "False", "None", "nan", "NaN", "inf", "-inf"}


def _all_texts(spec: Any) -> list[str]:
    """Every reader-facing slot of a FigureSpec / TableSpec, empty ones included, in a fixed
    order (a spec and its :func:`~biomech.viz.views.vocab.reader_spec` copy line up)."""
    from biomech.viz.spec import FigureSpec

    out = [getattr(spec, "title", ""), getattr(spec, "caption", ""), getattr(spec, "notes", "")]
    if isinstance(spec, FigureSpec):
        for p in spec.panels:
            out += [p.title, p.note]
            for a in (p.x, p.y, p.z):
                if a is not None:
                    out += [a.label, *(a.ticklabels or [])]
            if p.colorbar is not None:
                out.append(p.colorbar.label)
            for s in p.series:
                out += [s.label or "", *(s.text or [])]
    else:
        out += [c.header for c in spec.columns] + [c.group or "" for c in spec.columns]
        out += [v for r in spec.rows for v in r.values() if isinstance(v, str)]
    return [str(t) if t else "" for t in out]


def reader_texts(spec: Any) -> list[str]:
    """Every reader-facing string of a FigureSpec / TableSpec (title, caption, notes, panel
    titles, axis labels and tick labels, legend entries, in-panel text, table headers and
    text cells)."""
    return [t for t in _all_texts(spec) if t]


def dropped_code_issues(raw: Any, shown: Any) -> list[str]:
    """Where the reader wording loses content: a label, tick label or table cell that only
    held a dropped code (errata / plan-item codes such as ``E3b`` have no reader word) comes
    out empty, and a dropped code between two words leaves a gap in the sentence ("the slope
    of E2 against time" -> "the slope of against time"). ``raw`` is the built spec, ``shown``
    its reader copy."""
    from biomech.viz.views import vocab as V

    before, after = _all_texts(raw), _all_texts(shown)
    emptied = sorted({b.strip() for b, a in zip(before, after) if b.strip() and not a.strip()})
    gaps = sorted({m.group(0) for t in before for m in V.CODE_RE.finditer(t)
                   if V.CODE_WORD[m.group(1)] is None
                   and re.search(r"[A-Za-z]\s+$", t[:m.start()])
                   and re.match(r"\s+[a-z]", t[m.end():])})
    issues = []
    if emptied:
        issues.append(f"labels emptied by dropping plan codes: {', '.join(emptied[:12])}")
    if gaps:
        issues.append(f"plan codes dropped mid-sentence (name what they are): "
                      f"{', '.join(gaps[:12])}")
    return issues


def raw_id_cells(spec: Any) -> dict[str, list[str]]:
    """Where the raw identifiers of ``spec`` sit: table column key -> identifiers (for a
    figure: its texts under "figure"), so the vocabulary gap can be closed at the column."""
    from biomech.viz.spec import TableSpec

    out: dict[str, set[str]] = {}
    if isinstance(spec, TableSpec):
        for r in spec.rows:
            for k, v in r.items():
                if isinstance(v, str):
                    out.setdefault(str(k), set()).update(m.group(1) for m in
                                                         RAW_ID_RE.finditer(v))
        texts = [spec.caption or "", spec.notes or ""] + [c.header for c in spec.columns]
    else:
        texts = reader_texts(spec)
    out.setdefault("figure" if not isinstance(spec, TableSpec) else "text", set()).update(
        m.group(1) for t in texts for m in RAW_ID_RE.finditer(t))
    return {k: sorted(v) for k, v in out.items() if v}


def text_issues(spec: Any) -> list[str]:
    """Plan codes, raw identifiers and raw values in the reader-facing text of ``spec``
    (labels guessed from column names are caught while building: :func:`item_issues`)."""
    from biomech.viz.views import vocab as V

    texts = reader_texts(spec)
    issues: list[str] = []
    codes = sorted({c for t in texts for c in V.internal_codes(t)})
    if codes:
        issues.append(f"plan codes: {', '.join(codes)}")
    ids = sorted({m.group(1) for t in texts for m in RAW_ID_RE.finditer(t)})
    if ids:
        issues.append(f"raw identifiers: {', '.join(ids[:12])}")
    vals = sorted({m.group(1) for t in texts for m in RAW_VALUE_RE.finditer(t)}
                  | {t.strip() for t in texts if t.strip() in RAW_WHOLE})
    if vals:
        issues.append(f"raw values: {', '.join(vals)}")
    return issues


# -- one meaning per colour within a figure (colour harmonisation 2026-11-05) ---------------------
# A hue may carry one meaning per figure; the meaning of a series is its role (dashed / dotted
# variants ``:alt`` / ``:dot`` count as the same). Neutral roles (ink, greys, references) and
# the labelled phase lanes (``hspan``) are exempt. Roles that are one concept by design:
COLOUR_SAME = {"entity:masseter_r": "group:closers", "entity:digastric_r": "group:openers"}
COLOUR_NEUTRAL = {"accent", "context", "muted", "faint", "flagged", "reference", "threshold",
                  "band", "noise"}


def colour_meaning_issues(spec: Any) -> list[str]:
    """Colours that carry two meanings (roles) in one figure."""
    from collections import defaultdict

    from biomech.viz import style as ST

    def base(role: str) -> str:
        r = role or ""
        for suf in (":alt", ":dot", ":fill"):   # a line and its fill are one meaning
            r = r[: -len(suf)] if r.endswith(suf) else r
        return COLOUR_SAME.get(r, r)

    use: dict[str, set[str]] = defaultdict(set)
    for p in getattr(spec, "panels", None) or []:
        for s in p.series:
            r = base(s.role)
            # colormap-coloured kinds carry no role colour
            if s.kind in ("hspan", "text", "image", "heatmap", "surface3d") or r in COLOUR_NEUTRAL:
                continue
            explicit = (s.style or {}).get("color")
            # an explicit colour is the meaning itself (e.g. a muscle's colour on both systems,
            # the role then only sets the line style)
            c = explicit or (ST.ROLES.get(s.role or "") or (None,))[0]
            if c and c not in ("ink", "ink2", "grey", "lightgrey", "black"):
                use[c].add(f"colour:{explicit}" if explicit else r)
    return [f"colour {c} has {len(r)} meanings in one figure: {', '.join(sorted(r))}"
            for c, r in sorted(use.items()) if len(r) > 1]


def item_issues(ctx: Any, view_id: str, params: dict[str, Any],
                spec_out: list[Any] | None = None) -> list[str]:
    """Build one item (as the export does: reader wording applied) and list its text issues,
    the catalog labels it guessed and the categorical values the vocabulary lacks. The built
    spec is appended to ``spec_out`` when given (further checks without a second build)."""
    from biomech import catalog
    from biomech.viz.views import registry as R
    from biomech.viz.views import vocab as V

    catalog.misses(reset=True)
    V.unknown_terms(reset=True)
    raw = R.build(view_id, R.request(ctx, view_id, **params))
    spec = V.reader_spec(raw)
    if spec_out is not None:
        spec_out.append(spec)
    issues = text_issues(spec) + dropped_code_issues(raw, spec) + colour_meaning_issues(spec)
    miss = sorted(catalog.misses(reset=True))
    if miss:
        issues.append(f"labels guessed (no catalog entry): {', '.join(miss[:12])}")
    unk = sorted(f"{d}:{v}" for d, v in V.unknown_terms(reset=True))
    if unk:
        issues.append(f"values without a vocabulary entry: {', '.join(unk[:12])}")
    if not (getattr(spec, "meta", None) or {}).get("caption"):
        issues.append(UNSTRUCTURED)
    return issues


# Reported separately (a warning while the paper items migrate to CaptionSpec).
UNSTRUCTURED = "caption not structured (viz.caption.CaptionSpec)"


# -- caption rubric (J1.2) ----------------------------------------------------------------
CAPTION_MIN_WORDS = 25        # below: the caption cannot say what, how, n and the statistic
CAPTION_MAX_WORDS = 250       # above: split the figure or move details into the notes ...
CAPTION_WORDS_PER_PANEL = 50  # ... plus this per panel beyond two (multi-panel journal figures)
CAPTION_MAX_CAP = 400
# Abbreviations in column headers must be spelled out in the caption or the table note
# (the glossary does it at first use in the caption); symbols ($...$) need the note.
# Hyphenated names (the system JTS-MM) are names, not abbreviations.
ABBREV_RE = re.compile(r"(?<![\w$\\-])([A-Z]{2,}[a-z]?)(?![\w-])")


def caption_rubric_issues(spec: Any) -> list[str]:
    """What keeps a built (reader-worded) caption from being self-explanatory without the
    text: too short or too long, a figure without its encodings (``marks``), no statistic,
    no n, a table whose symbols / abbreviations have no note. Purely descriptive items
    (protocol, schematic) state "n" and the encodings only."""
    from biomech.viz.spec import TableSpec

    cap = (getattr(spec, "meta", None) or {}).get("caption") or {}
    text = getattr(spec, "caption", "") or ""
    words = len(text.split())
    out: list[str] = []
    if words < CAPTION_MIN_WORDS:
        out.append(f"caption short ({words} words < {CAPTION_MIN_WORDS})")
    panels = len(getattr(spec, "panels", []) or [])
    limit = min(CAPTION_MAX_CAP, CAPTION_MAX_WORDS + CAPTION_WORDS_PER_PANEL * max(0, panels - 2))
    if words > limit:
        out.append(f"caption long ({words} words > {limit}): split or use notes")
    if not cap:
        return out
    if not cap.get("n"):
        out.append("no n")
    if isinstance(spec, TableSpec):
        heads = " ".join(f"{c.header} {c.group or ''}" for c in spec.columns)
        told = f"{text} {spec.notes or ''}"
        unexplained = sorted({a for a in ABBREV_RE.findall(heads) if f"({a})" not in told
                              and f"{a}:" not in told and f"{a} =" not in told})
        if unexplained:
            out.append(f"table abbreviations not spelled out: {', '.join(unexplained)}")
        if "$" in heads and not spec.notes:
            out.append("table symbols without a note")
        if not cap.get("statistic"):
            out.append("no statistic")
    else:
        if not cap.get("marks"):
            out.append("encodings not stated (marks)")
        if not cap.get("statistic") and not cap.get("evidence") == "descriptive":
            out.append("no statistic")
    return out


# -- hand-typed numbers in the manuscript prose (J33 B2) -----------------------------------
# Every number of a manuscript's prose comes from a macro (\numX of numbers.tex) or stands on the
# manuscript's allow list (a yaml next to the paper set, e.g. typed_allow.yaml) with its reason:
# physical or literature constants, standards, protocol counts, ... A digit counts as typed when it
# stands as a number in the prose. Not prose: TeX comments, display math (equation, align, ...,
# \[ \]), the digits of inline math except the numbers of siunitx commands in it (\SI{0.5}{mm} in
# $\pm\SI{0.5}{mm}$ is typed), citations, labels and references, optional arguments, figure and
# table inclusion, column specifications, lengths, unit arguments, and notes (todo blocks).
# Digits inside words are identifiers (IMX296, T1, RQ2, HDF5); ordinals (99.9th) are numbers.
from dataclasses import dataclass as _dataclass  # noqa: E402

TYPED_SKIP_ENVS = ("equation", "equation*", "align", "align*", "gather", "gather*", "multline",
                   "multline*", "eqnarray", "eqnarray*", "displaymath", "math", "flalign",
                   "flalign*", "alignat", "alignat*", "todolist", "comment", "verbatim",
                   "lstlisting", "tikzpicture", "filecontents", "filecontents*")
# commands whose every brace argument is not prose
TYPED_SKIP_CMDS = ("label", "ref", "autoref", "Autoref", "eqref", "cref", "Cref", "pageref",
                   "nameref", "vref", "cite", "citep", "citet", "citealp", "citeauthor",
                   "citeyear", "nocite", "input", "include", "includegraphics", "includepdf",
                   "resultfig", "resulttable", "resultcaption", "figcaption", "figsources",
                   "url", "bibliography", "bibliographystyle", "usepackage", "documentclass",
                   "setlength", "addtolength", "setcounter", "vspace", "hspace", "vskip", "hskip",
                   "todo", "dummyfig", "color", "rule", "newcommand", "renewcommand",
                   "providecommand", "def", "hypersetup", "graphicspath", "cmidrule",
                   "cline", "arraystretch", "fontsize", "linespread", "IEEEpubid",
                   "IEEEoverridecommandlockouts", "markboth", "thanks", "texttt")
# commands with a fixed number of leading non-prose arguments
TYPED_SKIP_LEADING = {"href": 1, "textcolor": 1, "colorbox": 1, "multicolumn": 2, "multirow": 2,
                      "makebox": 0, "parbox": 1, "resizebox": 2, "scalebox": 1, "raisebox": 1}
# environments whose first brace arguments after \begin{env} are specifications
TYPED_SPEC_ENVS = {"tabular": 1, "tabular*": 2, "tabularx": 2, "tabulary": 2, "array": 1,
                   "longtable": 1, "minipage": 1, "wrapfigure": 2, "multicols": 1, "tblr": 1}
# siunitx: (number arguments, unit arguments) in order; True = a number, False = a unit
TYPED_SIUNITX = {"SI": (True, False), "qty": (True, False), "num": (True,),
                 "SIrange": (True, True, False), "qtyrange": (True, True, False),
                 "numrange": (True, True), "SIlist": (True, False), "qtylist": (True, False),
                 "numlist": (True,), "ang": (True,), "si": (False,), "unit": (False,),
                 "SIproduct": (True, True, False), "qtyproduct": (True, False)}

_NUM_RE = re.compile(r"(?<![A-Za-z0-9.\\@_])(\d+(?:[.,]\d+)*)(?:st|nd|rd|th)?"
                     r"(?![A-Za-z0-9]|[.,]\d)")
_CMD_RE = re.compile(r"\\([A-Za-z@]+)\*?")


@_dataclass(frozen=True)
class TypedNumber:
    """A typed number of the prose (``kind="typed"``) or an allow-list entry that matched
    nothing (``kind="allow-unused"``: a stale entry; ``number`` holds its pattern)."""
    file: str
    line: int
    number: str
    context: str
    kind: str = "typed"

    def __str__(self) -> str:
        if self.kind == "allow-unused":
            return f"{self.file}: allow-list entry matches nothing: {self.number!r}"
        return f"{self.file}:{self.line}: typed number {self.number!r}: {self.context}"


def _group_end(t: str, i: int, open_: str = "{", close: str = "}") -> int:
    """Index after the group opening at ``t[i]`` (``open_``), nested and escape-aware; the
    end of the text when unbalanced."""
    depth = 0
    j = i
    while j < len(t):
        c = t[j]
        if c == "\\":
            j += 2
            continue
        if c == open_:
            depth += 1
        elif c == close:
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return len(t)


def _skip_ws(t: str, i: int) -> int:
    while i < len(t) and t[i] in " \t\n":
        i += 1
    return i


def _blank(buf: list[str], a: int, b: int) -> None:
    for k in range(a, min(b, len(buf))):
        if buf[k] != "\n":
            buf[k] = " "


def _strip_comments(t: str) -> str:
    out = []
    for ln in t.split("\n"):
        m = re.search(r"(?<!\\)%", ln)
        out.append(ln if m is None else ln[: m.start()] + " " * (len(ln) - m.start()))
    return "\n".join(out)


def _mask_args(t: str, buf: list[str], i: int, n: int | None, *, opts: bool = True) -> int:
    """Blank the optional ``[...]`` and the next ``n`` (all when None) brace arguments from
    ``i``; return the index after them."""
    k = 0
    while True:
        j = _skip_ws(t, i)
        if j < len(t) and t[j] == "[" and opts:
            e = _group_end(t, j, "[", "]")
            _blank(buf, j, e)
            i = e
            continue
        if j < len(t) and t[j] == "{" and (n is None or k < n):
            e = _group_end(t, j)
            _blank(buf, j, e)
            i, k = e, k + 1
            continue
        return i


def prose_mask(text: str, skip_envs: tuple[str, ...] = ()) -> str:
    """``text`` with every non-prose character blanked (line structure kept): what
    :func:`typed_numbers` scans."""
    t = _strip_comments(text)
    buf = list(t)
    # a root file: the preamble and what follows \end{document} are not prose
    b = re.search(r"\\begin\{document\}", t)
    if b:
        _blank(buf, 0, b.end())
    e = re.search(r"\\end\{document\}", t)
    if e:
        _blank(buf, e.start(), len(t))
    envs = set(TYPED_SKIP_ENVS) | set(skip_envs)
    # display math and skipped environments
    for m in re.finditer(r"\\begin\{([^}]+)\}", t):
        if m.group(1) in envs:
            end = re.compile(r"\\end\{" + re.escape(m.group(1)) + r"\}").search(t, m.end())
            _blank(buf, m.start(), end.end() if end else len(t))
    for pat in (r"\\\[(.*?)\\\]", r"\$\$(.*?)\$\$"):
        for m in re.finditer(pat, t, re.S):
            _blank(buf, m.start(), m.end())
    t2 = "".join(buf)
    # inline math: keep only the number arguments of siunitx commands inside it
    for m in re.finditer(r"(?<![\\$])\$(?!\$)(.+?)(?<![\\])\$|\\\((.+?)\\\)", t2, re.S):
        keep: list[tuple[int, int]] = []
        for c in _CMD_RE.finditer(t2, m.start(), m.end()):
            spec = TYPED_SIUNITX.get(c.group(1))
            if not spec:
                continue
            j = c.end()
            for is_num in spec:
                j = _skip_ws(t2, j)
                while j < m.end() and t2[j] == "[":
                    j = _skip_ws(t2, _group_end(t2, j, "[", "]"))
                if j >= m.end() or t2[j] != "{":
                    break
                e = _group_end(t2, j)
                if is_num:
                    keep.append((j + 1, e - 1))
                j = e
        for k in range(m.start(), m.end()):
            if buf[k] != "\n" and not any(a <= k < b for a, b in keep):
                buf[k] = " "
    t3 = "".join(buf)
    # commands
    for c in _CMD_RE.finditer(t3):
        name = c.group(1)
        if name in TYPED_SKIP_CMDS:
            _mask_args(t3, buf, c.end(), None)
        elif name in TYPED_SKIP_LEADING:
            _mask_args(t3, buf, c.end(), TYPED_SKIP_LEADING[name])
        elif name in TYPED_SIUNITX:
            j = c.end()
            for is_num in TYPED_SIUNITX[name]:
                j = _skip_ws(t3, j)
                while j < len(t3) and t3[j] == "[":
                    e = _group_end(t3, j, "[", "]")
                    _blank(buf, j, e)
                    j = _skip_ws(t3, e)
                if j >= len(t3) or t3[j] != "{":
                    break
                e = _group_end(t3, j)
                if not is_num:
                    _blank(buf, j, e)
                j = e
        elif name in ("begin", "end"):
            j = _skip_ws(t3, c.end())
            if j < len(t3) and t3[j] == "{":
                e = _group_end(t3, j)
                env = t3[j + 1:e - 1]
                _blank(buf, j, e)
                if name == "begin":
                    _mask_args(t3, buf, e, TYPED_SPEC_ENVS.get(env, 0))
        else:
            # optional arguments of any command (\item[...], \resultfig[...], \\[2pt])
            j = c.end()
            if j < len(t3) and t3[j] == "[":
                _blank(buf, j, _group_end(t3, j, "[", "]"))
        _blank(buf, c.start(), c.end())          # the command name itself
    return "".join(buf)


def load_typed_allow(allow: Any) -> dict[str, Any]:
    """The allow list: a path to the yaml, its loaded dict, or a list of entries. Keys:
    ``files`` (globs of the prose files relative to the manuscript root; default
    ``content/*.tex``), ``skip_environments`` (more environments that are not prose) and
    ``allow`` (entries ``{match: <regex searched in the source line>, why: <reason>,
    file: <optional path suffix>}``; a number is allowed when it lies inside a match)."""
    import yaml
    from pathlib import Path

    if allow is None:
        doc: Any = {}
    elif isinstance(allow, (str, Path)):
        doc = yaml.safe_load(Path(allow).read_text(encoding="utf-8")) or {}
    else:
        doc = allow
    if isinstance(doc, list):
        doc = {"allow": doc}
    entries = []
    for i, e in enumerate(doc.get("allow") or []):
        e = {"match": e} if isinstance(e, str) else dict(e)
        if not e.get("match"):
            raise ValueError(f"typed allow list: entry {i} has no 'match'")
        try:
            e["_re"] = re.compile(str(e["match"]))
        except re.error as exc:
            raise ValueError(f"typed allow list: entry {i} ({e['match']!r}): {exc}") from exc
        entries.append(e)
    return {"files": list(doc.get("files") or ["content/*.tex"]),
            "skip_environments": tuple(doc.get("skip_environments") or ()),
            "allow": entries}


def typed_numbers(tex_paths: Any, allow: Any = None) -> list[TypedNumber]:
    """Hand-typed numbers in the prose of ``tex_paths`` (rules above the
    :class:`TypedNumber` class) that no allow-list entry covers, with file:line, and the
    allow-list entries that matched nothing (``kind="allow-unused"``). ``allow``: see
    :func:`load_typed_allow`."""
    from pathlib import Path

    al = load_typed_allow(allow)
    used = [0] * len(al["allow"])
    out: list[TypedNumber] = []
    for p in [Path(x) for x in tex_paths]:
        src = p.read_text(encoding="utf-8", errors="replace")
        masked = prose_mask(src, al["skip_environments"]).split("\n")
        lines = src.split("\n")
        for ln_no, (ln, mk) in enumerate(zip(lines, masked), start=1):
            if not any(ch.isdigit() for ch in mk):
                continue
            spans = []
            for k, e in enumerate(al["allow"]):
                if e.get("file") and not str(p).replace("\\", "/").endswith(str(e["file"])):
                    continue
                spans += [(m.start(), m.end(), k) for m in e["_re"].finditer(ln)]
            for m in _NUM_RE.finditer(mk):
                cover = [k for a, b, k in spans if a <= m.start() and m.end() <= b]
                if cover:
                    for k in cover:
                        used[k] += 1
                    continue
                a, b = max(0, m.start() - 30), min(len(ln), m.end() + 30)
                ctx = ("…" if a else "") + ln[a:b].strip() + ("…" if b < len(ln) else "")
                out.append(TypedNumber(str(p), ln_no, m.group(0), ctx))
    out += [TypedNumber("allow list", 0, str(e["match"]), str(e.get("why", "")),
                        "allow-unused") for e, u in zip(al["allow"], used) if not u]
    return out


def manuscript_prose_files(tex_dir: Any, allow: Any = None) -> list[Any]:
    """The prose files of a manuscript: the allow list's ``files`` globs under ``tex_dir``."""
    from pathlib import Path

    al = load_typed_allow(allow)
    root = Path(tex_dir)
    return sorted({f for g in al["files"] for f in root.glob(g) if f.is_file()})
