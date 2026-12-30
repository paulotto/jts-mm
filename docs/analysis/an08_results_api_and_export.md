<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an08 — Results API, run API and export

This page explains how the analysis runs, where its results are stored, and how they become the
figures, tables and numbers of the papers. Read §1 and §2 to run or read an analysis, §4 to
export a paper and §8 to add your own analysis. The command line, the viewer and the paper
export all use the same code and the same stored results.

Install the packages first, as in the
[quick start of the analysis](README.md#1-quick-start-the-recorded-data-of-the-dataset-study).
Exporting a paper also needs LuaLaTeX. Without recordings, start with the synthetic study of §5.

**At a glance**

| Step | Command | Output |
|---|---|---|
| Run the analysis | `biomech run --config STUDY.yaml -j N` | the result store, `cache/` (§2) |
| Freeze the results | `biomech snapshot --config STUDY.yaml NAME` | `snapshots/NAME/` (§1.5) |
| Export a paper | `biomech export --config STUDY.yaml --paper paper_*.yaml --target T` | the export folder of the paper (§4) |
| Check the export | `biomech verify-export --config STUDY.yaml FOLDER` | exit code 1 on any difference |
| Copy it into a manuscript | `biomech paper-sync FOLDER --to MANUSCRIPT/results` | the `results/` folder the paper reads |

## 1. Run API (`biomech.pipeline`)

The analysis is a graph of stages. A run brings the requested stages and everything they depend
on up to date, and skips what is already current. In daily use you type `biomech run`. The same
from Python:

```python
import threading
from biomech.config import load_config
from biomech.pipeline import run, stage_status

cfg = load_config("experiments/dataset_study/study.yaml")
summary = run(cfg, stages=["qc_cohort"], pids=None, n_jobs=6, force=False,
              on_event=print, cancel=threading.Event(), scheduler="participant")
stage_status(cfg)          # DataFrame: stage, unit, status (missing|missing-input|failed|stale|up-to-date)
```

### 1.1 Stages

- A participant stage runs once per participant, a cohort stage once for the whole group. One
  such result is called a unit.
- A stage returns tables and arrays. It never writes files itself.
- A study runs the stage groups listed under `pipeline.groups`. `biomech stages` prints all
  stages with their dependencies.
- Every random draw follows from the study seed. Participant stages combine it with the
  participant id, so participants never share draws.

### 1.2 Scheduling

By default each participant's chain of stages is one task in its own process. A cohort stage
starts as soon as its inputs are finished, so independent cohort stages overlap. The alternative
`scheduler="stage"` runs one stage at a time. Both give the same results.

### 1.3 When a result is stale

A stored result must match the code and data that are on the disk now. To decide this without
computing again, the analysis builds a fingerprint (the cache key) from everything a result
depends on. If the fingerprint differs from the stored one, the result is out of date.

A unit becomes `stale` when one of these changes:

| Part of the key | Contents |
|---|---|
| Code | the stage, its version and the analysis code it uses |
| Parameters | the block of the stage, the shared `signals` block and the seeds |
| Inputs | the participant record, and size and modification time of the input files |
| Upstream | the results of the stages it depends on |

- Code for plots, viewer, checks and wording is not part of the key. Editing a figure never
  invalidates an analysis.
- If an upstream stage re-runs with identical output, the stages after it stay valid and are
  reported as `cached`.
- When the code of a stage cannot be traced reliably, any change in its stage group makes it
  stale. `BIOMECH_GROUP_CODE_HASH=1` forces this stricter rule.

### 1.4 Failures and cancelling

A statistic is never computed silently from a subset of participants.

- A failure is stored with its traceback, and the other units continue. Stages that depend on it
  are stored as `skipped` with the reason.
- A cohort stage leaves out a participant whose stage failed or whose session is missing, and
  records the reason.
- A participant whose results are only stale or not computed blocks the cohort stage.
- Every cohort unit stores a `coverage` table with the participants used and left out.
- Ctrl-C lets the running tasks finish and drops the rest. A second Ctrl-C stops at once.
- Results are renamed into place when complete, so a unit is never half-written. After a killed
  process, `biomech gc` cleans up. Only one run at a time can write a store.

### 1.5 Snapshots and bundles

A snapshot freezes the store, so that a paper can always be rebuilt from the results it was
written with.

- `biomech snapshot NAME` copies the store together with the code version, the configuration, the
  cohort list and a data dictionary.
- A snapshot that a paper set names is pinned and cannot be deleted.
- `biomech compare OLD [NEW]` lists every cohort table of two snapshots value by value. `live`
  stands for the current store.
- `biomech bundle NAME` writes a snapshot as one HDF5 file with checksums and verifies it. The
  public [supplementary results](../../experiments/dataset_study/supplementary_results/README.md)
  of the dataset paper name their bundle.

### 1.6 Sensitivity runs

Every analysis contains choices that could have been made differently, such as a threshold. A
sensitivity run repeats the analysis with one choice changed and shows whether the conclusion
still holds. It is a named set of overrides
in the `sensitivity` block of `etc/biomech.yaml` or of the study file:

```yaml
sensitivity:
  lowfreq_mask:
    description: "D14 sensitivity: the low-frequency rule excludes samples (pre-D14 masking)"
    set:
      signals.emg.mask.analysis_rules: [rail, leadoff, envelope, lowfreq]
```

- `biomech sensitivity lowfreq_mask -j 12` writes to a store of its own under
  `sensitivity/lowfreq_mask/`. Only stages whose inputs change are computed again. Without a name
  the command lists all variants.
- `comparison.parquet` sets every cohort value of the variant next to the primary value. The
  Results page of the viewer shows it.
- `skip_stages` leaves a stage and everything after it out of the run, for example the decoding.

**Reporting population.** The papers on the dataset report 13 adults, while the analysis of
record keeps 14 participants. The 13 are a sensitivity run named `reporting_population`. A paper
set with `variant: reporting_population` reads that store everywhere, in the export, the numbers
and the checks. `check-paper` fails when one manuscript mixes both populations.

### 1.7 Dataset release

`biomech export-data --to DIR` writes every stored table with pseudonyms (`P<n>`) instead of
study ids, as CSV or HDF5, with a data dictionary. It leaves out participants outside the cohort
and all per-person demographics. A release that still contains a study id is refused.

## 2. ResultStore (`biomech.results`)

All results live in one folder per study, `data/analysis/<study>/` (`paths.out_dir`), and are
read and written only through the `ResultStore`.

| Folder | Contents |
|---|---|
| `cache/<stage>/<unit>/` | the results: `meta.json`, one Parquet file per table, `arrays.npz` |
| `runs/<run_id>/` | `events.jsonl` (what happened) and `manifest.json` (code, configuration, versions) |
| `snapshots/<name>/` | frozen copies and bundles (§1.5) |
| `sensitivity/<variant>/` | a store of its own per variant, with `comparison.parquet` (§1.6) |
| `paper_<set>/<target>/` | exported papers (§4) |
| `model_cache/` | fitted decoding models |
| `check/`, `audit/` | reports of [`check-outputs`](an12_output_check.md) and of the audits |
| `bench/`, `videos/`, `reports/` | timing, [videos](an11_animation.md), [participant reports](an10_data_atlas.md) |

- `read_table(stage, name)` returns a table of all participants with a `unit` column.
  `read_arrays(stage, unit)` returns the arrays of one unit.
- Tables have one row per participant and measured item, for example per task or cycle.
  Time stamps are in µs, positions are in the frame of the upper jaw.
- `biomech describe [STAGE [NAME]]` prints the label, unit and definition of every column and
  array.
- Reads can be tracked. The check that every stored result is shown by some view uses this
  ([an12](an12_output_check.md)).

## 3. Catalog (`biomech.catalog`)

The file `etc/catalog.yaml` gives each result column its label, symbol, unit, number of decimals,
plausible range and definition. Tables, figures and the viewer all take these from the catalog,
so a quantity is named and rounded the same way everywhere. Add an entry whenever a stage gains a
column. A column without an entry gets a label guessed from its name, which the output check
reports.

## 4. Figure and table export (`biomech/viz/`)

A paper never contains a typed result. Its figures, tables and numbers come from an export of one
pinned snapshot, which is checked and then copied into the manuscript.

```bash
make -C experiments/dataset_study paper              # JNER
make -C experiments/dataset_study paper-camerafree   # ICORR
make -C experiments/jtsmm_validation paper           # IEEE Sensors
make -C experiments/dataset_study verify             # check the exports of the dataset study
make -C experiments/dataset_study sync-paper         # copy into the JNER manuscript
```

| Paper | Paper set | Export folder in `data/analysis/` |
|---|---|---|
| JNER (dataset) | `experiments/dataset_study/paper_dataset.yaml` | `icorr2027/paper_dataset/journal` |
| ICORR (camera-free) | `experiments/dataset_study/paper_camerafree.yaml` | `icorr2027/paper_camerafree/conference` |
| IEEE Sensors (system) | `experiments/jtsmm_validation/paper_systems.yaml` | `jtsmm_validation/paper_systems` |
| Sensors graphical abstract | `paper_sensors_ga.yaml` in both studies | `<study>/paper_sensors_ga` |

### 4.1 Paper sets

A paper set is a YAML file next to the study file. It names the store and lists what the paper
shows. The current pins and items are in
[an13 §1](an13_paper_views_and_dashboards.md#1-paper-sets-and-what-each-paper-uses).

| Key | Meaning |
|---|---|
| `snapshot`, `variant` | the store that every number comes from |
| `record_snapshot`, `submitted` | further snapshots to keep, not read by the export |
| `targets`, `default_target` | journal format (`venue`) and output folder per target |
| `items` | figures and tables, each with view `id`, LaTeX `label`, `part` and options |
| `numbers`, `captions` | the files with the in-text numbers and the written captions |
| `supplementary_videos`, `_interactive`, `_data` | additional files ([videos](an11_animation.md#45-videos-the-papers-ship), 3-D pages, CSV) |

An item can offer several depictions of the same numbers, chosen with `form`, for example strip,
box or violin. `biomech export --paper … --gallery` renders all of them for comparison.

### 4.2 What an export contains

| File | Contents |
|---|---|
| `figures/<id>/fig.tex`, `<id>.pdf` | the figure as TikZ and as the PDF the papers use |
| `figures/<id>/spec.json`, `source_data.csv` | the full figure description and its data |
| `tables/<id>.tex`, `.csv`, `.json` | the table |
| `numbers.tex`, `numbers.json` | the in-text numbers |
| `captions.tex` | `\figcaption{label}` and `\figsources{label}` per item |
| `captioned/`, `previews/` | PDFs and images for reading |
| `manifest.json` | provenance and a SHA-256 checksum of every file |

`biomech render figures/<id>/spec.json --to pdf` draws a figure again from its description alone,
also as `pgf`, `png` or `html`.

`biomech paper-sync` verifies the export first and refuses a failing one. It then copies the
figure PDFs, tables, numbers and captions into `results/` of the manuscript, named by label. It
replaces or removes only files it wrote itself. `--additional` adds videos and interactive files,
`--source-data` the CSV files.

### 4.3 In-text numbers

Every number of a manuscript is declared once, in the numbers file of its paper set, and becomes
a LaTeX macro. A declaration names the table, a filter that selects exactly one row, and the
column:

```yaml
reqOpening:                             # letters only
  source: requirements:requirements     # stage:table
  filter: {key: opening_mm}             # must select exactly one row
  column: value
  ci: [ci_lo, ci_hi]                    # optional confidence interval
  fmt: ".1f"                            # default: decimals of the catalog
  unit: "\\milli\\metre"                # default: unit of the catalog
```

The export writes up to four macros per key (LaTeX package siunitx, version 3). A key named `key`
gives:

```text
\numKey      value with unit
\numKeyVal   value alone
\numKeyCI    confidence interval with unit
\numKeyN     number of participants
```

| Source | Reads |
|---|---|
| `stage:table` | a stored result, with `agg` also a median, mean or count over several rows |
| `config:<path>` | a method parameter, as used in the computation |
| `const:<module>:<name>` | a constant of the code |
| `prov:<field>` | provenance of the export, for example the code version |
| `sensitivity:<variant>` | the comparison of a sensitivity run |
| `hw:`, `bench:`, `bom:` | tables of the hardware, of bench tests and the bill of materials |
| `derived:<name>` | a small table computed from stored results |
| `cite:` group | numbers of the other study, from its own pinned snapshot |

The export fails when a number cannot be resolved. `biomech check-paper TEX_DIR --export DIR`
then finds macros the manuscript uses but no export defines. With `--strict` it also checks
labels, file checksums, the snapshot and that the code was committed. `--typed-allow FILE` fails
every digit typed in the text that is not on the allowed list.

**Numbers in these docs.** The docs quote results with the same macros. The value stands in the
text, and the macro name follows in a comment that a reader does not see. Several values share
one comment, in the same order.

```text
The opening was 12.3 mm<!-- \numX -->.
The two leads were 12 / 34 ms<!-- \numX \numKey -->.
```

`biomech check-docs` compares each quoted value with the current exports. After a new run,
`biomech check-docs --fill` replaces the outdated values. It lists the places that need a human,
where the count of numbers and macros differs.

### 4.4 Format and style

The `venue` of a target sets widths, fonts and the smallest allowed text.

| Venue | Column / text width | Font sizes | Smallest text |
|---|---|---|---|
| `ieee` (default) | 3.5 / 7.16 in | 6 to 8 pt, font of the document | 6 pt |
| `ieee8` (ICORR) | 3.5 / 7.16 in | 8 pt, font of the document | 8 pt |
| `springer` (JNER) | 85 / 170 mm | 7 to 8 pt, sans serif | 7 pt |
| `nature` | 89 / 183 mm | 5 to 8 pt, sans serif | 5 pt |

- `--check-size` compiles every figure alone. It fails when the figure is too wide, higher than
  8.5 in, or has text below the smallest size.
- Colours carry one meaning each and come from the colour-blind safe Okabe–Ito palette. Every
  muscle keeps its colour, cohort summaries are dark, reference lines are grey and dashed.
- Reader text contains no internal codes or raw identifiers. The names of stored values come from
  `etc/vocab.yaml`. `check-outputs` fails a paper item that breaks this rule.
- Captions state what is shown, the meaning of each mark, n, the statistic and the evidence level.

`biomech export --all` writes every registered view, not only those of a paper, to
`export_all/`.

## 5. Synthetic ground truth and tests (`biomech/testing/synth.py`)

`biomech synth --out DIR` writes a small study with known answers and runs the analysis on it. It
needs no recorded data, so it is the first thing to try after an installation.

```bash
biomech synth --out /tmp/jtsmm_synth                   # last lines: "run …: 0 failed" and the next command
biomech view --config /tmp/jtsmm_synth/study.yaml      # open http://127.0.0.1:8060
```

Each synthetic participant has a motion take and a maximal-contraction take in the real
`session.h5` format. All signals follow from one model of jaw motion, tracking noise, two IMUs
and six EMG channels.

| Participant | Condyle translation | EMG lead | Special case |
|---|---|---|---|
| s01 | none (pure hinge) | 60 ms | |
| s02 | 4 mm | 90 ms | electrode off on `digastric_r` |
| s03 | 6 mm | 120 ms | opening of only 28° |
| s04 | 3 mm | 75 ms | 60 Hz grid, EMG band 20–250 Hz |

The tests run all stages on this study and check that the known values are recovered.

| Command | Runs |
|---|---|
| `pytest software/biomech` | the fast tests |
| `pytest software/biomech -m slow` | the full analysis on the synthetic study |
| `pytest software/biomech -m ml` | the decoding tests |
| `pytest software/biomech -m "slow or ml or not slow"` | everything |

## 6. Command reference (`biomech`)

`biomech COMMAND --help` lists all options. Most commands need `--config STUDY.yaml` and accept
these:

- `--data-dir` is the folder of the recorded sessions. Without it, `$JTSMM_DATA_DIR`, then
  `paths.data_dir`, then `data/pilot_study/jtsmm_data` is used.
- `--out-dir` is the result folder.
- `--snapshot NAME` reads a frozen snapshot, `--variant NAME` a sensitivity run.

| Command | Purpose |
|---|---|
| **Run** | |
| `cohort draft`, `cohort check` | write a draft cohort file, check it against the sessions |
| `stages`, `status` | list the stages, show what is up to date |
| `run` (`--stage`, `--subject`, `--force`, `-j`) | bring stages up to date |
| `sensitivity [NAME]` | run a variant and compare it |
| `bench` | timing per stage of a run |
| `gc` | remove leftovers of a killed run |
| **Read** | |
| `show STAGE TABLE` (`--csv`) | print one table |
| `describe [STAGE [NAME]]` | data dictionary |
| `view` | the [viewer](an09_viewer.md) |
| `report --pid sNN` | [participant report](an10_data_atlas.md) |
| `animate` | [videos](an11_animation.md) |
| **Freeze and share** | |
| `snapshot [NAME]` (`--list`, `--delete`) | freeze the results |
| `compare OLD [NEW]` | two snapshots side by side |
| `bundle [NAME]` (`--verify FILE`) | one HDF5 file per snapshot, or check one |
| `audit-manifest NAME` | freeze the audit files of a snapshot |
| `export-data --to DIR` (`--format csv/hdf5`) | tables with pseudonyms |
| **Papers** | |
| `export` (`--paper`, `--target`, `--all`, `--compile`) | figures, tables and numbers |
| `numbers --paper FILE` (`--dry-run`) | resolve only the in-text numbers |
| `render SPEC --to FORMAT` | draw one item again from its files |
| `verify-export FOLDER` | rebuild an export and compare ([an12](an12_output_check.md)) |
| `paper-sync FOLDER --to DIR` (`--dry-run`) | copy into a manuscript |
| `check-paper TEX_DIR --export DIR` | manuscript against its exports |
| **Check** | |
| `check-outputs` | check every figure, table and video ([an12](an12_output_check.md)) |
| `check-docs [DOC …]` (`--fill`) | docs against the exports |
| `synth --out DIR` | synthetic study (§5) |

**Makefiles.** Each study folder has a `Makefile` for the common sequences. Set `JOBS=` for the
number of workers and `DATA=` for the data folder.

| Target | Does |
|---|---|
| `all`, `status` | run every stage, show the status |
| `paper`, `gallery` | export the paper, render all depictions |
| `verify`, `sync-paper` | check the exports, copy into the manuscript |
| `integrity` | exports, manuscripts and all outputs in one go |
| `check-all` | `check-outputs` of the current store |
| `view`, `qc`, `video` | dataset study only: viewer, quality control, one video |
| `paper-camerafree`, `sync-paper-icorr` | dataset study only: the ICORR paper |

## 7. View registry and perspectives

A view is a function that turns stored results into one figure or table. All views are registered
in one place, so the viewer, the export and the checks show the same thing and no other list has
to be kept.

- A view declares its kind (paper, dashboard, data or animation), its section on the Results
  page and its parameters, such as participant or task.
- Exported file names carry every setting that is not the default, for example
  `fig_kinematics--pid-P3--persp-participant`. They contain the pseudonym, never the study id.
- A perspective sets the level of a curve plot, which is single trials, participant or cohort.
  Cohort statistics run over the centres of the participants. A point is drawn only where at
  least half of the participants have data.

## 8. Adding an analysis mode

A new analysis is a stage and a view. It then appears in the viewer, the export and the checks
without further registration.

1. **Stage.** Write a function with `@stage(...)` in `biomech/stages.py`, or in your own package
   through the entry point `biomech.stages`. Take shared inputs from the context, with
   `ctx.session()` for the recording and `ctx.emg_prep()` for the cleaned EMG. Raise its
   `version` whenever a change alters the results.
2. **Array names.** Use `<task>__<quantity>` per participant and `<quantity>__<pid>__...` for the
   cohort.
3. **Wording.** Add every new column to `etc/catalog.yaml`, every new table to `etc/tables.yaml`
   and the names of new categories to `etc/vocab.yaml`. `check-outputs` reports missing entries.
4. **View.** Add a function to any module in `biomech/viz/views/`, as in the example below. The
   shared panels in `blocks.py` keep the look consistent.
5. **Tests.** Build the view on the synthetic study. `test_view_coverage.py` fails until some
   view reads every table and array of the new stage.

```python
from biomech.viz.spec import FigureSpec
from biomech.viz.views import blocks as B, vocab as V
from biomech.viz.views.registry import ViewRequest, register

@register("my_metric", "dashboard", "My metric", domain="emg_freq",
          params=("phase",), phase="chewing", phases=("chewing", "open_close"),
          choices={"muscle": V.MUSCLES})        # choices become menus in the viewer
def my_metric(req: ViewRequest) -> FigureSpec:
    t = req.ctx.table("my_stage", "my_table")
    t = t[(t.task == req.phase) & (t.muscle == req.options["muscle"])]
    p = B.strip_by(t, "my_value", "task", "My metric per participant")
    return FigureSpec("my_metric", "My metric", [p], caption="...",
                      sources=["my_stage:my_table"])
```

## Where it is in the code

Paths are relative to `software/biomech/biomech/`.

| Topic | File |
|---|---|
| Runs, cache keys, scheduling | `pipeline.py` |
| Stage functions | `stages.py`, `imu/stage_camerafree.py`, `validation/stages*.py` |
| Store, snapshots, bundles, release | `results/` |
| Sensitivity runs | `sensitivity.py` |
| Paper sets | `papers.py` |
| Export and renderers | `viz/export.py`, `viz/render_pgf.py`, `viz/render_mpl.py`, `viz/render_plotly.py` |
| Styles and venues | `viz/style.py` |
| In-text numbers, check of the docs | `viz/numbers.py`, `check/docs.py` |
| Views and registry, perspectives | `viz/views/`, `ensembles.py` |
| Command line | `cli.py` |

## See also

- [an13](an13_paper_views_and_dashboards.md): what each paper figure and table shows.
- [an12](an12_output_check.md): the checks of outputs and exports.
- [an09](an09_viewer.md): the viewer.
- [an11](an11_animation.md): the videos.
- [README](README.md): the stage graph and the glossary.

<!-- docs-reviewed: 2026-12-30 -->
