<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an12 — Output check

One command checks everything a study produced before it goes into a paper. It reads the
result store, renders every view, re-exports the paper items, checks the recompute of the
manuscript macros and probes the videos. It writes `<out>/check/report.html` (with
`report.json` and contact sheets), every item pass, warn, fail or skip with a detail line, and
exits with 1 when anything fails. Code in `biomech/check/`.

```bash
biomech check-outputs --config experiments/dataset_study/study.yaml       # make -C experiments/dataset_study check-all
```

Options: `--report-dir DIR` (default `<out>/check`), `--no-figures` (skips figures, view
coverage, paper text and export integrity), `--no-pgf` (skips the LuaLaTeX export),
`--no-videos`, `--snapshot NAME` (a frozen store instead of the live one), `--variant NAME`
(the store of a sensitivity variant, `--snapshot` then names a snapshot of it, as `make
integrity` passes for the dataset paper), `-j/--jobs N`
(workers, 0 = up to 8, 1 = in-process, same report). The checked groups are the study's
`pipeline.groups`. The ensemble and reference-table checks run for dataset studies only.

**Which store each check reads.** The store-level areas (coverage, numbers, figures, views)
read the configured store (`--snapshot` or live). Every paper-set check (paper text, caption n,
in-text n, export integrity) reads the paper set's own store, its `variant` (for the dataset
paper `reporting_population`, the reporting population (D35)) at its pinned `snapshot`
(`papers.paper_context`, resolved in one place by `PaperSet.store_config` /
`sensitivity.store_config`). A paper set whose store cannot be opened fails its check.

## Check areas

| Area | Checks |
|---|---|
| `coverage` | every stage × included participant up to date (`stage_status`). Units of participants outside the cohort warn (stored, never read) |
| `numbers` | per task (open-close, chewing) the cycle counts of the kinematics cycles table and the ensembles agree (an10), every EMG profile cycle exists in the cycles table, Table I (`table_reference`) equals `stats_kinematics.reference_values`. Participant-stage values outside the plausible `range` of `biomech/etc/catalog.yaml` warn, more than 5 % outside fail |
| `figures` | every view × perspective builds (per-participant views for the first included participant). No overlapping or clipped text in the matplotlib render, the layout check, Plotly light and dark. No two legend entries of a `paper` panel look alike (`legend_conflicts`). The paper items compile with LuaLaTeX and fit 3.5 in / 7.16 in without an overfull box or pgfplots warning (skip without `lualatex`). No internal plan codes (such as `D6`, `E17`) in exported captions, notes, titles, legends or cells (`exported_code_leaks`). Contact sheets (12 per sheet) for the visual pass |
| `views` | view coverage and completeness (below) |
| `text` | reader text (`check/text.py:item_issues`, an08 §4), see below |
| `n` | participant counts (below) |
| `integrity` | every exported target of the paper sets, from the paper set's store (`check_exports`, `check/integrity.py`): the pinned store matches the current code (stale stages named), the files match `manifest.json` (sha256, no stale or unlisted items, `numbers.tex` regenerated from `numbers.json` equal byte for byte), the export came from that store, and every item rebuilt now equals the exported one (series, labels, captions, cells). A target not exported yet warns. `biomech verify-export DIR` checks one folder |
| `recompute` | the independent recompute of every macro a manuscript uses (also with `--no-figures`). Per paper (`RECOMPUTE_PAPERS`: `paper_dataset/journal` → JNER, `paper_camerafree/conference` → ICORR, `paper_systems` → Sensors) it reads `<store>/audit/recompute_used_<snapshot>_<paper>.csv`, written by `scripts/audit_recompute/recompute_used.py --paper <paper> --strict`. A missing file, one for another snapshot, a recompute FAIL or TODO or a transport FAIL fails, a file older than the export warns. Run the recompute right before `check-outputs`. It reads the manuscripts (`scripts/audit_recompute/paper_macros.py`, folder `$JTSMM_PAPER_ROOT`), which are not in the repository, so without them this area fails and `check-outputs` exits with 1 |
| `videos` | per `<out>/videos/*.mp4`: ffprobe (H.264, even size, duration > 0), the manifest next to it, the duration (±1.5 frames) and the embedded timecode at up to 8 frames equal the timeline. Skip without videos or ffprobe |
| `docs` | the repository docs test (`docs/tests/test_docs_links.py`: links, anchors, stale defaults) |
| `privacy` | no subject data tracked by git (`data/pilot_study`, `data/analysis`), no participant ids (`sNN`) in any view's text (titles, captions, labels, ticks, legends, table cells) or in the exported TeX, and each video manifest declares `with_camera` |

## Reader text (area `text`)

`check/text.py:item_issues` finds plan codes, raw identifiers (snake_case), raw values (`nan`,
a lone `True`), labels guessed from column names, categorical values without a vocabulary
entry, labels or cells left empty by dropping a code that has no reader word ("E3b"), codes
dropped mid-sentence ("the slope of E2 against time", `dropped_code_issues`), and more than one
meaning per colour in a figure (`colour_meaning_issues`, a hue carries one series role, dashed
variants, explicit colours, colormaps and phase lanes exempt). A paper item, in every depiction
(`form`) of the gallery, must have none of them (`check_paper_text`, **fail**). Other views and
unstructured paper captions warn.

## Participant counts (area `n`)

Functions `check_numbers_n`, `caption_n_issues`, `check_stale_n`. The populations are 14
participants analysed, 13 adults in the papers (the reporting population, the included
participants not flagged `outside_protocol`, `cohort_sizes`) and 2 in the systems study.

- **In-text numbers** (`numbers_*.yaml`, `number_n_issues`). A participant n never exceeds the
  cohort of the paper set's store: 13 for the dataset paper, 2 for a number cited from the
  systems study, 14 for the `primary` column of a variant comparison
  (`sensitivity:<variant>`), the adults for a key with `Adults` or the variant column of the
  `reporting_population` comparison. The item names the three bounds ("reporting_population:
  13; adults 13; analysis 14").
- **Captions.** The count a structured caption states ("k participants", or the distinct
  pseudonyms P1, P2, … it names) is at most the cohort size, equals the participants the item
  labels (ticks, legend entries, panel titles, cells), and is not above the participants of the
  item's source tables (`spec.sources`, `source_participants`: distinct `pid` / `pid_*` ids,
  else the largest of `n_participants`, `n_subjects`, `n_pid`, `n`). A caption may state fewer,
  the usable subset. A single-participant item names its participant first ("P1, comparison
  take"). An uncheckable count warns (none in any paper set since 2026-11-01).
- **Stale n.** No "n = 12" or "n ≈ 12" (the cohort size of earlier rounds) as a participant
  count in the paper-writing notes, paper sets and numbers files (warn, "n = 12 cycles" is not
  counted).

## View coverage and completeness (area `views`)

**View coverage** (`check/coverage.py`, with figures). Every `paper`, `dashboard` and `data`
view is built under read tracking (`results/access.py`, an08 §2) for every phase of
`registry.expand_phases` × every perspective, plus every picker value once. It fails on a view
that does not build and on a stored table or array family (ok units, array keys reduced to
families) that no view reads. Exempt are the stage-internal inputs in `coverage.INTERNAL`,
each with its reason, for example the audit intermediates of `ref_sync`, `ref_fusion` and
`ref_trueness` that the recompute recipes read, the `ml_windows` matrices (`X_*`, `y`, `t_end_us`, `phase`, `norm_*`),
`emg:spectral__{task}__win`, `kinematics:spec`, `emg:spec`, the pose matrices
`kinematics:{task}__T`, `T_max_hp`, `T_closed`, and the SPM inputs
`stats_emg:spm1__left|right`, `spm2__openers|closers` and the per-phase tracking scenes
`qc:scene__*`. `tests/test_view_coverage.py` runs the
same check on the synthetic study.

**Completeness.**

- **Every stored column reaches an artefact.** Under read tracking a table is a
  `TrackingFrame` that notes the columns a view uses (indexing, attributes, `.loc`/`.at`,
  `get`, whole-frame reads count as all columns). The only exceptions, with a reason, are in
  `check/coverage_exempt.yaml` (bookkeeping `unit` and the private columns withheld from every
  artefact). Both stores must report 0 unused columns.
- **Every stored table has its complete table view.** `etc/tables.yaml` declares each stage
  table with title and caption, `viz/views/tables.py` registers it ("Result tables", reader
  headers, privacy redaction, pseudonymized ids). **A new stage table fails the check until it
  is declared.**
- `coverage_matrix.csv` lists per stored column the artefacts that use it, `text_gaps.json` the
  full lists behind the reader-text warnings.
- The clip file next to each rendered video equals the clip loaded from the store
  (`integrity.verify_clip`).

## Manuscript check

`biomech check-paper TEX_DIR --export DIR …`. Every `\num…` macro and `\figcaption{label}` the
manuscript uses must be defined by the exports, and all exports must come from one reporting
population (the same sensitivity variant). A mix is reported as "MIXED POPULATION" and exits 1.
Unused numbers are listed.

## Tests

`tests/test_check_outputs.py` corrupts one artefact of each kind (a table cell, a clipped
figure with a leaked id, an oversized pgf figure, an off-sync video, a stray unit outside the
cohort) and requires the check to catch it. A clean synthetic study must pass.
`tests/test_r7_integrity.py` seeds the integrity failures and requires them to be caught: an
edited `.dat`, changed array values with consistent hashes, an edited caption and table cell,
an unlisted export, an unread column.

## See also

[an08 results API and export](an08_results_api_and_export.md) (store, read tracking, reader text),
[an13 paper views and dashboards](an13_paper_views_and_dashboards.md),
[an10 data atlas](an10_data_atlas.md),
[an07 statistics](an07_statistics.md) (reporting population),
[glossary of codes](README.md#glossary).

<!-- docs-reviewed: 2026-12-17 -->
