<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an08 — Results API, run API and export

How the `biomech` analysis runs its stages, stores their outputs and turns them into the
figures, tables and in-text numbers of the papers. The command line (CLI), the paper build
and the viewer share one implementation. The run API executes the stages (§1), the
ResultStore is the only read and write path of their outputs (§2), and the export renders
registered views (§7) for a paper set (§4). Code: `software/biomech/biomech/`
(`pipeline.py`, `results/`, `viz/`, `papers.py`, `cli.py`). What each paper item shows is in
[an13](an13_paper_views_and_dashboards.md).

**At a glance**

| Step | Command | Output |
|---|---|---|
| Run the stages | `biomech run --config STUDY.yaml -j N` | `data/analysis/<study>/cache/` (§1, §2) |
| Freeze the results | `biomech snapshot --config STUDY.yaml NAME` | `<out>/snapshots/NAME/` (§1) |
| Export a paper set | `biomech export --config STUDY.yaml --paper paper_*.yaml --target T` | the target's export folder (§4) |
| Check the export | `biomech verify-export --config STUDY.yaml FOLDER` | exit 1 on any difference ([an12](an12_output_check.md)) |
| Copy it into a manuscript | `biomech paper-sync FOLDER --to MANUSCRIPT/results` | the `results/` folder the papers read (§4) |

## 1. Run API (`biomech.pipeline`)

```python
import threading
from biomech.config import load_config
from biomech.pipeline import run, stage_status

cfg = load_config("experiments/dataset_study/study.yaml")
summary = run(cfg, stages=["qc_cohort"], pids=None, n_jobs=6, force=False,
              on_event=print, cancel=threading.Event(), scheduler="participant")
stage_status(cfg)          # DataFrame: stage, unit, status (missing|missing-input|failed|stale|up-to-date)
```

`run` brings the requested stages and their dependencies up to date (`n_jobs` = 1 runs
in-process, the API default).

**Stages.**
- Registered with `@stage(name, scope="participant"|"cohort", depends=..., version=...,
  group=...)` in `biomech/stages.py` (dataset stages), `imu/stage_camerafree.py`
  (camera-free), `validation/stages*.py` (`group="validation"`) or a plugin package
  (`biomech.stages` entry point, e.g. `software/ml`). A study runs the groups in its
  `pipeline.groups`. `biomech stages` lists every stage with its group and dependencies.
- A stage receives a context (`params`, `participant`/`participants`, `upstream()`) and
  returns a `StageResult(tables, arrays, extra)`. It never writes files itself.
  **Bump `version` whenever a code change alters results.**
- Shared inputs come from the context: `ctx.session("motion"|"mvc")` (an open `SessionData`,
  closed by the run), `ctx.emg_prep()` (the participant's `EmgPrep` under the run's
  `signals.emg`) and `ctx.memo(key, make)` (any other pure per-participant value, e.g. the
  pose chain `jaw_motion:<KinParams>`). Each is built once per participant chain
  (`UnitCache`), so `qc`, `emg`, `timing` and `ml_windows` clean the EMG once, not four times.
- Random draws use `ctx.seed` in participant stages (the study seed combined with the
  participant id, `pipeline.participant_seed`, so participants never share draws) and
  `ctx.config.seed` in cohort stages. The study seed is part of every cache key.
- Cohort stages see `ctx.participants` (see *Failure handling*), `ctx.excluded` (pid →
  reason) and `ctx.cancelled()` (poll it between long steps and raise to stop).

**Scheduling** (`scheduler=`).
- `"participant"` (default). Each participant's chain of participant stages is one task with
  one `UnitCache`, in spawned worker processes with BLAS pinned to one thread (joblib's
  threading backend, used by tests, gives threads). Chains are grouped into waves by their
  cohort-stage inputs (one wave with the built-in stages). A cohort stage starts in a thread
  once the chains of its inputs have returned, so independent cohort stages (`stats_*`,
  `validation`, `variability`) overlap with each other and with `ml_eval`.
- `"stage"`. One stage at a time across participants.
- Both give the same store (`tests/test_scheduler_equality.py`, wall-clock columns
  excepted). Permutation tests that use numpy's global random generator (spm1d) run under a
  lock with a fixed seed (`stats.waveforms.seeded_global_rng`).

**Cache key.** The key of a unit hashes the stage name and version, the stage's code
fingerprint, the study seed, the stage's parameter block and the shared `signals` block, the
participant record, the input files' size and modification time, and per upstream unit its
output digest when it is current (else its expected key).
- The code fingerprint (`pipeline.stage_code_hash`) covers the stage function, the
  definitions of its module it references, the hashed files its imports reach, the context
  code it calls through `ctx` and every hashed data file. Where static analysis is unreliable
  (dynamic imports, `eval`, `globals()`), or with `BIOMECH_GROUP_CODE_HASH=1`, it falls back
  to the code hash of the stage's group (`pipeline.code_hash`).
- Hashed are the analysis files of biomech (`.py`, `.yaml`, `.yml`, `.json` by exact relative
  path, `testing/synth.py` and `norms/` included), the jtsmm packages `config`, `emg`, `imu`,
  `io`, `sync` plus `pipeline.JTSMM_FILES` (e.g. `viewer/processing.py`),
  `pipeline.OPTICAL_FILES`, `pipeline.REPO_FILES`, and plugin packages except their `cli`,
  `labeling` and `training` subpackages.
- Not hashed is presentation and orchestration code (`pipeline.PRESENTATION`: `viz/`,
  `viewer/`, `results/`, `anim/`, `check/`, and `pipeline.NOT_ANALYSIS`, e.g. `cli.py`,
  `pipeline.py`, `config.py`, `papers.py`, `sensitivity.py`, `ensembles.py`, `io/context.py`
  and the reader files `etc/catalog.yaml`, `codes.yaml`, `vocab.yaml`, `glossary.yaml`,
  `tables.yaml`, `literature.yaml`). Editing a view never invalidates an analysis.

Changing anything upstream marks all dependants `stale` before anything re-runs. Right
before it runs a unit is checked again. If its upstream re-ran with identical output, its key
is unchanged and it is reported `cached` (early cutoff). An equality check compares an
incremental run with a full run of the same code (`scripts/audit_recompute/compare_units.py`).

**Failure handling.** A failure is stored with its traceback, other units continue, and
participant dependants are stored as `skipped` with the reason (also when an upstream unit
is stale). A cohort stage runs on the included participants whose participant-scope upstream
is current (`KeyResolver.coverage`). A participant whose upstream failed or was skipped, or
whose session is missing, is left out with its reason (event `cohort_excluded`). A
participant whose upstream is merely stale or not computed **blocks** the stage, so a
statistic is never computed silently from a subset. Every cohort unit stores a `coverage`
table (pid, used, reason, view `pipeline_coverage`), and its key includes the units used.

**Cancellation.** The cancel event is checked about every second. Tasks not started are
dropped, running chains and cohort stages finish (`ml_eval` and `ml_online` poll
`ctx.cancelled()` between configurations and folds), and every unit that did not run is
reported `cancelled`. An interrupted cohort unit is recorded as failed, never stored
half-written. Ctrl-C in `biomech run` sets the event (exit code 130), a second Ctrl-C exits
at once.

**Store integrity.** A unit is replaced by rename-aside, rename-in, delete, so readers never
see a gap. `biomech gc` removes the dot-prefixed leftovers of a killed process and first
restores a unit that was moved aside but not replaced. One run at a time writes a store
(`<out>/.run.lock`, a dead owner's lock is taken over).

**Events.** Each run writes `runs/<run_id>/events.jsonl` (`run_start`, `stage_start`,
`unit_done`, `unit_skipped`, `cohort_excluded`, `stage_end`, then `run_end` or `cancelled`)
and `runs/<run_id>/manifest.json` (git SHA and dirty flag, config hash and source, cohort,
stages, package versions, final statuses).

**Snapshots** (`results/snapshot.py`). `biomech snapshot NAME [--note …]` copies the live
store into `<out>/snapshots/NAME/` (`cache/` copied, never hard-linked), with `snapshot.json`
(git state, code hash, versions, resolved config, run ids, unit status), `schema.json` (data
dictionary) and copies of the study YAML, cohort manifest and catalog. The reading commands
take `--snapshot NAME` (§6). A snapshot named on a `snapshot:` or `record_snapshot:` line of
any paper set or numbers file is pinned (`snapshot.pinned`), and `biomech snapshot --delete`
refuses it. `biomech compare OLD [NEW]` lines up every cohort table of two snapshots (`live`
= the live store) value by value into a CSV, the source of the old and new values of errata
and deviations.

**Bundles** (`results/bundle.py`, `results/audit.py`). `biomech bundle NAME` writes the
snapshot as one lossless HDF5 file `bundle_NAME.h5` with checksums and provenance, verified
against the snapshot before it gets its final name (`--archive` adds `NAME.tar.zst`,
`--verify FILE [--against NAME]` checks one). `biomech audit-manifest NAME` freezes the
snapshot's audit files (`<store>/audit/*_NAME*`) as `audit_manifest.json`, which the next
bundle holds. The public supplementary results of the dataset paper name their bundle
([supplementary results](../../experiments/dataset_study/supplementary_results/README.md)).

**Reporting population.** The dataset papers report 13 adults (the reporting population, D35),
and the analysis of record keeps 14 participants. A paper set with
`variant: reporting_population` reads that sensitivity variant's store, and its `snapshot:`
names a snapshot of that store (`biomech snapshot --variant reporting_population NAME` →
`<out>/sensitivity/reporting_population/snapshots/NAME/`, with the filtered cohort manifest
and the comparisons). `--out-dir` stays the primary results root.
`sensitivity.store_config(cfg, variant, snapshot)` is the one resolver for `export`,
`numbers`, `verify-export` (from the manifest's provenance), `check-outputs`
(`papers.paper_context`), `animate` and `snapshot`. `--variant NAME|primary` and `--snapshot`
override a paper set's choice. Exports record the variant, and `check-paper` fails when a
manuscript's exports come from different populations.

**Data dictionary** (`results/schema.py`). `biomech describe [STAGE [TABLE|ARRAY]]` lists
every stored column (label, unit and description from the catalog) and every array family
(unit, shape, description from `schema.ARRAYS`, time stamps in µs, positions in the maxillary
frame). A test fails on an array family without an entry.

**Sensitivity runs** (`biomech/sensitivity.py`). A named set of dotted config overrides in
the `sensitivity` block of `etc/biomech.yaml` (or the study file), e.g.

```yaml
sensitivity:
  lowfreq_mask:
    description: "D14 sensitivity: the low-frequency rule excludes samples (pre-D14 masking)"
    set:
      signals.emg.mask.analysis_rules: [rail, leadoff, envelope, lowfreq]
```

- `biomech sensitivity lowfreq_mask -j 12` runs the pipeline with the overrides into
  `<out_dir>/sensitivity/lowfreq_mask/`. Its cache is seeded with copies of the primary's
  units (`sensitivity.seed_cache`) and keys are content addressed, so only stages whose
  inputs change re-run. Without NAME the variants are listed, `--compare-only` only rewrites
  the comparison.
- `comparison.parquet` lines up every cohort table that finished in both stores (`stage,
  table, key, column, primary, variant, match, diff, rel_diff`, `rel_diff = diff / |primary|`,
  `match` = both, primary_only or variant_only). The row key (`a=1|b=2`) is built from the
  identity columns (`sensitivity.IDENTITY_COLUMNS`, e.g. pid, task, muscle, rule), the other
  text columns with identical value sets in both runs, and the numeric parameter columns
  (`sensitivity.PARAM_COLUMNS`, e.g. `drop_db`, `hold_s`, `k`, `seed`, `fold`). A repeated key
  gets `|#n`. Every other shared numeric or boolean column is a value.
- The Results page shows it (`sensitivity_changes`, `sensitivity_table`,
  [an13 §4](an13_paper_views_and_dashboards.md#4-result-views-by-domain-results-page)).
  `load_config(..., overrides={"a.b": v})` applies overrides programmatically with the same
  checks as a study file.
- `skip_stages: [ml_windows]` in a variant leaves that stage and everything downstream
  (`sensitivity.skipped_stages`, here `ml_eval`, `ml_online`) out of the run and the
  comparison (no decoding in some sensitivity runs, D22). `sensitivity.not_run(df)` reads them
  from the parquet metadata, so a view can show "not re-run".

**Dataset release** (`results/release.py`). `biomech export-data --to DIR` writes every
stored table of the included participants and the cohort with pseudonyms (`P<n>`, the figure
numbering) instead of study ids. Participants outside the cohort are dropped, other ids in
text cells become "excluded", per-person demographics are never written. It adds
`data_dictionary.csv` and `release.json` (provenance, file list). `--format csv` writes
`<stage>/<table>.csv`, `hdf5` writes `results.h5` (`/<stage>/<table>/<column>`, with
`--arrays` also `/arrays/<stage>/<P<n>|cohort>/<key>`). A release that still holds a study id
is refused.

**Timing** (`biomech bench`, `results/bench.py:run_timing`). Per stage of a run (default the
latest) the units run and failed, summed and largest unit time, wall span and share of the
summed time, plus the run's wall time, also written to `<out_dir>/bench/<run_id>.csv`.

## 2. ResultStore (`biomech.results`)

The only read and write path for outputs:

```
data/analysis/<study>/cache/<stage>/<unit>/{meta.json, <table>.parquet, arrays.npz}
data/analysis/<study>/runs/<run_id>/{manifest.json, events.jsonl}
```

The same folder (`paths.out_dir` of the study) holds what the other commands write:

| Folder | Written by |
|---|---|
| `snapshots/<name>/` | `biomech snapshot` (frozen copy of the store, bundle and checksums, §1) |
| `sensitivity/<variant>/` | `biomech sensitivity` (a store of its own with `cache/`, `runs/`, `snapshots/`, and `comparison.parquet` against the primary run) |
| `model_cache/` | the decoding stages (`ml_eval`, `ml_online`), fitted models by key |
| `paper_<set>/<target>/` | `biomech export --paper` (default `out_dir` of a paper set, for example `paper_dataset/journal`) |
| `check/` | `biomech check-outputs` ([an12](an12_output_check.md)) |
| `audit/` | audit and recompute tables (`biomech.results.audit`, `scripts/audit_recompute/`) |
| `bench/`, `videos/`, `reports/<pid>/` | `biomech bench`, `biomech animate`, `biomech report` ([an10](an10_data_atlas.md)) |

- `read_table(stage, name, units=None)` concatenates over units and adds a `unit` column.
- `read_arrays(stage, unit)`, `status(stage, unit, expected_key)`, `meta(...)`,
  `units(stage)`, `stages()`, `runs()`, `run_manifest(run_id)`, `run_events(run_id)`, `gc()`.
- **Read tracking** (`results/access.py`). Inside `with track() as log:` every table read
  lands in `log.tables` and every array key a caller looks up in `log.arrays` (arrays come
  back as a `TrackingDict`). `family(key)` maps a key to its pattern
  (`open_close__norm_pct` → `{task}__norm_pct`) for the view-coverage check
  ([an12](an12_output_check.md)).

Writes go to a temporary directory and are renamed into place, so an interrupted run never
leaves a unit that looks complete. Tables are tidy, one row per participant × (task × cycle
×) metric entity, with snake_case column names that match `biomech/etc/catalog.yaml`.

## 3. Catalog (`biomech.catalog`)

`biomech/etc/catalog.yaml` maps each output column to a label, LaTeX symbol, siunitx unit,
decimals, a plausible range and a one-line definition. Tables, the TikZ export and the viewer
format through `catalog.get(name)`. Columns without an entry get a label from their words and
the unit from their suffix (`catalog.guess`). Add an entry whenever a stage gains a column.

## 4. Figure and table export (`biomech/viz/`)

**What the papers use.** Each manuscript reads one folder, `results/`, written by
`biomech paper-sync` from the export of its paper set. It holds `results.tex` (one `\input`
with helper macros, numbers and captions), `numbers.tex` / `numbers.json`, `captions.tex`,
`jtsmm-pgfstyle.tex`, the caption-free figure PDFs `figures/<label>.pdf` (the standalone
compile of each figure), the table bodies `tables/<label>.tex`, `manifest.json` and
`README.md`. `--additional` adds the interactive HTML files and videos
(`additional/<label>.html|.mp4`), `--source-data` the source data CSVs. The TikZ files and
previews of the export folder stay there. The items each paper prints are listed in
[an13 §1](an13_paper_views_and_dashboards.md#1-paper-sets-and-what-each-paper-uses).

| Paper | Paper set | Target, venue | Export folder |
|---|---|---|---|
| JNER (dataset paper) | `experiments/dataset_study/paper_dataset.yaml` | `journal`, `springer` | `data/analysis/icorr2027/paper_dataset/journal` |
| ICORR (camera-free paper) | `experiments/dataset_study/paper_camerafree.yaml` | `conference`, `ieee8` | `data/analysis/icorr2027/paper_camerafree/conference` |
| IEEE Sensors (systems paper) | `experiments/jtsmm_validation/paper_systems.yaml` | single target, `ieee` | `data/analysis/jtsmm_validation/paper_systems` |
| Sensors graphical abstract | `paper_sensors_ga.yaml` in both studies | single target, `ieee` | `paper_sensors_ga` in each study's results |

`paper-sync` checks every file against the export manifest and runs `verify-export` first. A
failing export is not synced, and the result is recorded in the manuscript's `manifest.json`
and `README.md`. The folder is updated in place, and only files this command wrote are
replaced or removed.

**Spec model** (`spec.py`). `FigureSpec` → `Panel` → `Series`, plus `TableSpec` / `Column`.
Series kinds are line, scatter (optionally coloured by `c`), band, bar/barh, errorbar,
hline/vline (labelled in place), hspan, heatmap, text, colorline, arrow, fill, image, sigbar
(SPM supra-threshold clusters as bars in reserved headroom), and line3d/scatter3d/arrow3d.
Colour bars (`Colorbar`) use the sequential or the diverging ramp. A panel carries a legend
policy (`auto` gives none for one labelled series and a legend below for two or more,
`inside:<pos>` on request), `equal` (mm for mm, `meta.equal_scale = "shared"` gives all such
panels one scale), `sharex` / `sharey` (same key, same range, `sharey` includes set limits
and the SPM-bar headroom), `colorbar`, `note` and `tag`. The tag is the panel letter, drawn
bold at the top left of the cell on the first title line. Without one, `Panel.heading()`
takes it from an "(a) ..." title prefix, and the export letters untagged multi-panel figures
(`export.auto_tags`). Specs hold data and meaning, and appearance comes from roles and tokens
(`style.py`: fixed Okabe–Ito order, single-hue sequential ramp, light and dark themes, venue
typography).

**Venues** (`style.VENUES`). `FigureSpec.width` stays `column` / `text`. The active venue
maps it to inches and sets the font sizes (pt), the figure font family and the smallest
allowed glyph.

| Venue | Column / text | Label, title / tick, legend / note / tag | Figure font | `min_pt` |
|---|---|---|---|---|
| `ieee` (default) | 3.5 / 7.16 in | 8 / 7 / 6 / 8 bold | the document's (IEEE: Times) | 6 |
| `ieee8` | 3.5 / 7.16 in | 8 everywhere | the document's | 8 |
| `springer` | 85 / 170 mm | 8 / 7 / 7 / 8 bold | sans (`\sffamily`) | 7 |
| `nature` | 89 / 183 mm | 7 / 6 / 5 / 8 bold | sans | 5 |

The venue comes from `export(..., venue=...)`, `biomech export --venue ieee|springer|nature`
or the `venue` of the paper-set target (the flag wins, default `ieee`). `ieee8` is set by the
ICORR paper set (no figure text below 8 pt). `style.use_venue` makes it the default for
`layout.compute`, the pgf style, the matplotlib previews, the size check and the preview
page (the viewer keeps its own fonts). The pgf style writes the sizes as
`\fontsize{..}{..}\selectfont` macros (`\jtsmmfont<label|tick|title|legend|note|tag>`), never
`\footnotesize`, so the document class does not change a figure. `\jtsmmfigsetup` (first
line of every picture) selects the figure family.

**Style rules** (`style.ROLES`). One meaning per colour. `accent` (and its `band`) is the
cohort summary in the ink colour. Muscles wear their entity colour, and the opener and closer
groups the hue of their lead muscle (digastric R vermillion, masseter R blue). Protocols
(`protocol:loso` orange, `protocol:blocked` sky) and feature sets (`set:*`) avoid those hues.
`reference` and `threshold` lines are grey dashed and labelled at the line. Within a role
family no two roles share colour and marker. Every renderer prints U+2212 for a sign
(`style.unicode_minus`, pgf `\jtsmmminus`).

**Reader text.**
- **No plan codes in reader-facing text.** Views keep codes out of captions and labels.
  `etc/codes.yaml` lists the code families (C, S, A, V pre-specified, D, VD post hoc, X
  exploratory, E, EV, G, W, R dropped), and `vocab.reader_text` applies them as a safety net in
  the export and the viewer.
- **Value vocabularies.** `etc/vocab.yaml` holds the reader name (label, short and title form,
  `vocab.term(domain, value, form)`) of every stored categorical value, and a `columns:` map
  for table cells (`vocab.cell`, `blocks.frame_table`). Both files are presentation data and
  never enter a cache key.
- `check/text.py` flags plan codes, raw identifiers, raw values (`nan`, a lone `True`), labels
  guessed from column names (`catalog.misses`), values without a vocabulary entry
  (`vocab.unknown_terms`) and text emptied or broken by dropping a code
  (`dropped_code_issues`). `check-outputs` fails a paper item with any of them
  (`check_paper_text`) and warns for dashboards.

**Captions** (`viz/caption.py`). `CaptionSpec` holds what the item shows, the meaning of each
mark, n, the statistic and test, the evidence level and notes. `caption.attach(spec, cap)`
renders `spec.caption` and keeps the parts in `spec.meta["caption"]`. Abbreviations are spelled
out at first use from `etc/glossary.yaml` (`vocab.reader_spec`). A paper set may replace a
target's generated captions by written ones (`captions:` key), and all three papers do
(`captions_jner.yaml`, `captions_icorr_cf.yaml`, `captions_sensors.yaml`).

**Layout engine** (`layout.py`). One geometry for every renderer. It resolves limits, ticks
and tick labels, wraps titles, rotates crowded category labels, sizes legends below each
panel and returns every box in inches, so the paper, the viewer and the videos share
geometry.

**Renderers.**
- `render_pgf.py` writes `jtsmm-pgfstyle.tex` (fonts, colours, colormaps `jtseq` and `jtdiv`,
  roles, markers), `figures/<id>/fig.tex` (absolutely positioned `axis` environments with
  explicit ticks, labels, tags and legends as nodes) with external `.dat` files,
  `tables/<id>.tex` (`tabular*`, booktabs, siunitx), `preview.tex` and `standalone_<id>.tex`.
  In `.dat` files `nan` is a break. LTTB thinning runs per finite run and keeps the ends and
  the gaps (3-D lines use RDP).
- `render_mpl.py` writes the PNG and PDF previews, runs the layout tests (`text_overlaps`) and
  draws video frames.
- `render_plotly.py` serves the viewer. Panels sit at the layout's domains, hovers name axis
  titles and units, reference lines span the axis in domain units, and `fit_height` keeps the
  paper aspect (240 to 1100 px).

**Export folder.** Per item `figures/<id>/fig.tex` (with `.dat`, `spec.json`, `spec.npz`,
`source_data.csv`) or `tables/<id>.tex` (with `.csv`, `.json`), `captioned/<id>.pdf` (item with
caption, sources and provenance) and previews in `previews/`. Per folder `manifest.json`,
`captions.tex`, `numbers.tex`, `numbers.json`, `jtsmm-pgfstyle.tex`, `preview.tex` and, with
`--compile`, `preview.pdf`. `--standalone` compiles every figure alone with LuaLaTeX into
`figures/<id>/<id>.pdf`, exactly the layout box with fonts embedded (IEEE: TeX Gyre Termes,
Springer and Nature: TeX Gyre Heros). These are the figure files the papers use.

**Size check.** `--check-size` compiles every figure alone and fails when its natural width
exceeds the venue's column or text width, its height exceeds `max_height_in` (8.5 in), a
glyph is below `min_pt` (logged by a LuaTeX `pre_shipout_filter` as `JTSMM-MINFONT`), or the
log shows overfull boxes or pgfplots warnings. Tables are checked by the preview compile.

```bash
make -C experiments/dataset_study paper              # JNER: --target journal --compile --check-size --standalone
make -C experiments/dataset_study paper-camerafree   # ICORR: --target conference, same flags
make -C experiments/jtsmm_validation paper           # IEEE Sensors
make -C experiments/dataset_study verify             # verify-export of every dataset target
make -C experiments/dataset_study sync-paper         # paper-sync into the JNER manuscript
```

**Paper sets** (`biomech/papers.py`). A `paper_*.yaml` next to the study file names the store
and what a paper shows. The current sets and their pins are in
[an13 §1](an13_paper_views_and_dashboards.md#1-paper-sets-and-what-each-paper-uses).
- **Store.** `snapshot` (the pin every number comes from), `variant` (optional, the reporting
  population), `record_snapshot` (the analysis of record, pinned so it is never deleted) and
  `submitted` (snapshots of submitted versions, pinned). The export reads only `snapshot` and
  `variant`.
- **Targets.** `targets` (venue and `out_dir` each, relative to the paper-set file) and
  `default_target`. The single-target form (`venue`, `out_dir` at the top) loads as target
  `default`.
- **Items.** `id` is the view, `label` the LaTeX name (letters only, unique), `part` core,
  supporting or supplement, `in` the targets (default all), `target_params` per-target view
  parameters, `width` the figure width. Every other key is a view parameter
  (`{id: icorr_hinge, label: hinge, form: panels}`). `- {section: …}` starts a storyboard
  section.
- **Additional files.** `supplementary_videos` (rendered videos, matched by stem,
  [an11 §4](an11_animation.md#4-layouts)), `supplementary_interactive` (interactive HTML,
  `additional/<label>.html`) and `supplementary_data` (table views as CSV).
- **Other keys.** `numbers`, `captions` and `status: legacy` (history, left out of the boards).

**Manifest** (`viz/manifest.py`). Per item the label, part, view, parameters, kind, id,
caption (plain and LaTeX), sources and the sha256 of every file, plus the provenance, paper
set and target. `captions.tex` defines `\figcaption{label}` and `\figsources{label}`.
`check/integrity.py` checks an export against its manifest and the pinned snapshot
([an12](an12_output_check.md)). A paper folder holds exactly its set, so items dropped from
the set lose their files. Single-view exports from the viewer go to `<out>/viewer_exports/`.
`export_paper_set` serves the CLI and the viewer's paper board alike.

**Depictions and the gallery** (`viz/views/forms.py`). A view offers several depictions of the
same numbers through a picker named `form` (id suffix `--form-box`, viewer dropdown
"Depiction", paper-set key `{id: x, form: box}`). `unc` (uncertainty shown) and `colour`
(colour by) work the same way, and the coverage check builds every form.
`forms.summary(form, labels, values, ...)` draws one row per label as strip, box, violin,
raincloud, ECDF or bar with the stats stages' interval routine and returns the meaning of its
marks for the caption. `biomech export --paper … --gallery` writes every item in every
depiction to `<target folder>_gallery` with a compiled preview and `gallery.html`, and the
chosen form is written back into the paper set (`papers.set_item_param`).

**In-text numbers** (`viz/numbers.py`).
- **Declaration.** Every number a manuscript states is declared once in the paper set's
  numbers file (`numbers_dataset.yaml`, `numbers_systems.yaml`): key (letters only), the
  `stage:table` source, a filter that selects exactly one row (or `agg` over the selected
  rows), the column, the CI and n columns, the format, the siunitx unit and a text.
- **Other sources.** `config:<path>` (a method parameter as computed), `const:<module>:<attribute>`
  (a named code constant), `prov:<field>` (export provenance), `sensitivity:<variant>`,
  `hw:<table>` / `bench:<table>` (hardware and bench tables) and `derived:<name>` (a small
  table computed from stored results by the figures' helpers in `viz/derived*.py`, e.g. the
  translation at 10°, `coupling_curve`). A `cite:` group reads another study's pinned
  snapshot. `fmt: req` uses the rounding of the requirements table (`paper.req_decimals`).
- **Output.** `numbers.json` (full values, source, provenance) and `numbers.tex` with `\numX`
  (value with unit), `\numXVal`, `\numXCI` ("[lo, hi] unit") and `\numXN` (siunitx v3). An
  unresolvable key or a filter that does not select one row fails the export, and the
  integrity check re-resolves every number.
- **Checks.** `biomech check-paper TEX_DIR --export DIR` lists every `\numX` and
  `\figcaption{label}` the manuscript uses but no export defines (exit 1), mixed reporting
  populations and unused numbers. `--strict` adds that every `\resultfig` / `\resulttable` /
  `\resultcaption` label resolves, the results files match their manifests, `verify-export`
  passed and the export came from the pinned snapshot and a clean git tree. `--typed-allow
  FILE` fails every digit typed in the prose outside the allow list.
- **Never type a result into a manuscript.** The docs follow the same rule
  (`biomech check-docs`).

**Spec and source data** (`viz/serialize.py`). Each figure writes `spec.json` (the whole
FigureSpec with arrays in `spec.npz`) and `source_data.csv` (the 1-D series in long form,
the journals' "source data"), each table `tables/<id>.csv` and `.json`, all with a provenance
record (also a `% Data:` line in the pgf files). `biomech render figures/<id>/spec.json --to
pgf|pdf|png|html` re-renders an item from these files alone, identically for every view
(`tests/test_r4_serialize.py`).

**Every view.** `biomech export --all` (or `make export-all`, or *Export every view* on the
paper board) writes every registered view (paper, dashboards and data atlas, each
perspective, per-participant views for every included participant) to `<out>/export_all/`.
`--kind`, `--perspectives default` and `--pid` narrow it.

## 5. Synthetic ground truth and tests (`biomech/testing/synth.py`)

`biomech synth --out DIR` (or `write_study(root, specs)`) writes per synthetic participant a
motion take and an MVC take in the real `session.h5` format, every signal from one physical
model, plus `cohort.yaml` and `study.yaml`. `Truth` holds what the analysis must recover.

- **Anatomy** in the maxillary frame (incisors, second molars, skin-palpated condyles).
- **Motion.** open_close and chewing as a hinge about the condyle axis plus a delayed
  translation along u (from 40 % of the opening on, `translation_mm` = 0 is a pure hinge),
  protrusion and laterotrusion as translations, free_motion as a mixture that identifies the
  IMU calibration.
- **Optical poses** with white noise (`pose_noise_mm`, `pose_noise_deg`), the calibration
  tool tip resting on each landmark during its hold.
- **Two IMUs** with known mounting and heading offset (game-rotation-vector quaternions, raw
  acceleration with gravity).
- **Six EMG channels** with bursts whose onsets precede the mechanical onset by `lead_ms`,
  mains hum with harmonics at `mains_hz`, DC offsets, a tissue low-pass `emg_band_hz` and
  optional lead-off.

`DEFAULT_SPECS` are s01 (pure hinge, lead 60 ms), s02 (4 mm translation, 90 ms, lead-off on
digastric_r), s03 (6 mm, 120 ms, 28° opening) and s04 (3 mm, 75 ms, 60 Hz grid, EMG band
20–250 Hz). Optional fields add timing-truth cases and leave these byte-identical.
`tests/test_e2e_synthetic.py` runs the full stage graph on them and asserts the recovery of
anatomy, cycles and clinical metrics, hinge residual against the noise null, translation, IMU
mounting and agreement, the EMG lead under both onset rules and the ensemble rise (±40 ms),
references, mains frequency and lead-off, label classes, spectral shape and bandwidth, and
finite cohort statistics. `pytest software/biomech` runs the fast tests (the default selection, `not slow and not ml`). `-m slow` runs the full-graph tests on the synthetic ground truth, `-m ml` the ML tests, and `-m "slow or ml or not slow"` everything.

## 6. Command reference (`biomech`)

Every command except `stages`, `synth`, `cohort draft`, `render`, `check-docs` and
`check-paper` takes `--config STUDY.yaml` (optional for `animate --from-clip` and
`paper-sync`). Most take `--data-dir` (session root, precedence `--data-dir` >
`$JTSMM_DATA_DIR` > `paths.data_dir` > `data/pilot_study/jtsmm_data`) and `--out-dir`
(results root, default `data/analysis/<study>`). `--snapshot NAME` reads a frozen snapshot,
`--variant NAME|primary` a sensitivity variant's store (§1).

| Command | Options | Does |
|---|---|---|
| `biomech stages` | none | registered stages in dependency order |
| `biomech cohort check` / `cohort draft` | `--config` / `--study NAME --data-dir DIR` | validate the manifest against the session folders / print a draft manifest |
| `biomech run` | `--stage S`, `--subject sNN` (both repeatable), `--force`, `-j N` (default one per participant, at most the performance cores + 4, 1 = in-process) | bring stages up to date |
| `biomech status` | none | stage × participant status (up-to-date / stale / missing / missing-input / failed) |
| `biomech show STAGE TABLE` | `--csv FILE`, `--snapshot` | one table across participants |
| `biomech gc` | none | remove leftovers of interrupted writes |
| `biomech snapshot [NAME]` | `--note`, `--overwrite`, `--list`, `--delete`, `--yes`, `--variant` | freeze the results (§1) |
| `biomech bundle [NAME]` | `--variant`, `--archive`, `--overwrite`, `--verify FILE`, `--against NAME` | snapshot as one HDF5 file, or check one (§1) |
| `biomech audit-manifest NAME` | `--variant`, `--check`, `--overwrite` | freeze the snapshot's audit files (§1) |
| `biomech compare OLD [NEW]` | `--csv FILE` | cohort tables of two snapshots side by side |
| `biomech describe [STAGE [NAME]]` | `--json`, `--snapshot` | data dictionary |
| `biomech sensitivity [NAME]` | `-j N`, `--compare-only` | run a variant and compare it (no NAME lists them) |
| `biomech bench` | `--run RUN_ID` | per-stage timing of a run |
| `biomech export-data` | `--to DIR`, `--format csv/hdf5`, `--arrays`, `--snapshot` | pseudonymized release with data dictionary |
| `biomech render SPEC` | `--to pgf/pdf/png/html`, `--out PATH` | re-render an item from its spec files |
| `biomech export` | `--paper FILE` (`--target`, `--gallery`) or `--all` (`--kind`, `--perspectives all/default`, `--pid`), `--to DIR`, `--venue`, `--compile`, `--check-size`, `--standalone`, `--snapshot`, `--variant`, `-j N` (0 = up to 8) | figures, tables, previews, manifest, captions and numbers (§4) |
| `biomech numbers` | `--paper FILE`, `--target`, `--snapshot`, `--variant`, `--dry-run` | resolve the in-text numbers (§4) |
| `biomech verify-export FOLDER` | `--snapshot`, `--variant` (default from the manifest) | rebuild every item from its store and compare ([an12](an12_output_check.md)) |
| `biomech paper-sync EXPORT_DIR` | `--to DIR`, `--manuscript DIR`, `--source-data`, `--additional`, `--dry-run`, `--no-verify` (development only) | copy a verified export into a manuscript (§4) |
| `biomech check-paper TEX_DIR` | `--export DIR` (repeatable), `--strict`, `--root FILE`, `--typed-allow FILE` | manuscript against its exports (§4) |
| `biomech check-docs [DOC …]` | `-v`, `--fill` | `\num…` macros and file references of the docs against the exports (default all of `docs/analysis` and both analysis plans), `--fill` rewrites the quoted values |
| `biomech report` | `--pid sNN`, `--out DIR`, `--compile/--no-compile`, `--snapshot` | participant report ([an10](an10_data_atlas.md)) |
| `biomech animate` | layout, participant, phases, playback and output options, `--snapshot`, `--variant` | synchronized video ([an11](an11_animation.md) lists the options) |
| `biomech check-outputs` | `--report-dir DIR`, `--no-figures`, `--no-pgf`, `--no-videos`, `--snapshot`, `--variant`, `-j N` | check every output, exit 1 on a failure ([an12](an12_output_check.md)) |
| `biomech synth` | `--out DIR`, `--run/--no-run`, `-j N` (4), `--emg-fs HZ` (2000) | synthetic study with a known truth (§5) |
| `biomech view` | `--port` (8060), `--host` (127.0.0.1), `--debug`, `--verbose`, `--snapshot` | analysis viewer ([an09](an09_viewer.md)) |

**Makefiles.** `experiments/dataset_study/Makefile` has `check`, `qc`, `all`, `status`, `view`,
`paper` (= `paper-journal`, JNER), `paper-camerafree` (ICORR), `paper-sensors-ga`, `gallery`,
`verify`, `sync-paper` (JNER), `sync-paper-icorr`, `sync-paper-additional`, `integrity`
(`verify`, `check-paper --strict` on both synced manuscripts, `check-outputs` on the pinned
snapshot), `export-all`, `check-all` and `video` (`animate … --fps 30 --size 1080p
--filmstrip`). Variables `BIOMECH=`, `DATA=`, `JOBS=` (6), and for `video` `PID=` (s01),
`LAYOUT=` (multimodal), `PHASE=` (chewing), `SPEED=` (0.5).
`experiments/jtsmm_validation/Makefile` has `all`, `status`, `paper` (IEEE Sensors),
`paper-sensors-ga`, `gallery`, `verify` (both exports), `sync-paper`, `sync-paper-additional`,
`integrity` (the same three steps on the Sensors manuscript) and `check-all`, with the
variables `BIOMECH=`, `DATA=` and `JOBS=`.

## 7. View registry and perspectives

**Registry** (`viz/views/registry.py`). Every view is registered with a kind (`paper`,
`dashboard`, `data`, `animation`), its parameters (participant, phase, perspective,
alignment, statistic, window), a `domain` (Results-page section), the `phases` the export and
checks expand (`registry.expand_phases`), pickers (`choices`) and a study `group`. Modules are
discovered automatically (`view_modules()`, every module except `registry.NON_VIEW_MODULES`
`registry`, `blocks`, `vocab`, `forms`). Builders take a `ViewRequest` with a `DataContext`
(included participants only, one global pseudonym map). Exported ids carry every non-default
parameter (`fig_kinematics--pid-P3--persp-participant`, `emg_envelope--units-norm`), with the
participant as its pseudonym, never the study id.

**Perspectives** (`biomech/ensembles.py`). Trials on a common axis (`cycle`, `angle`, `time`,
`event`, `path`) are aggregated at `trials`, `participant` or `cohort` level (`mean_sd`,
`median_iqr`, `mean_ci`). Cohort statistics run over participant centres and need at least
half of the participants at each point (`ensembles.aggregate`, `min_frac` = 0.5).

## 8. Adding an analysis mode

A new analysis is a stage output plus a view, and nothing else keeps a list.

1. **Stage** (`biomech/stages.py`, or a plugin via the `biomech.stages` entry point). Compute
   in an analysis module and return `StageResult(tables, arrays)`, with `ctx.emg_prep()` /
   `ctx.session()` / `ctx.memo()` for shared inputs (§1). Name per-task arrays
   `<task>__<quantity>` and per-participant cohort arrays `<quantity>__<pid>__...`, so the
   coverage guard groups them into families.
2. **Catalog.** Label, unit, decimals and plausible range of every new column in
   `etc/catalog.yaml` (views read them through `views.vocab.axis(col)`), every new table in
   `etc/tables.yaml` (its complete table view, [an12](an12_output_check.md) *Completeness*),
   and a reader name for every new categorical value in `etc/vocab.yaml`. `check-outputs`
   fails a paper item, and warns for other views, until they exist.
3. **View** (any module in `biomech/viz/views/`).

   ```python
   from biomech.viz.spec import FigureSpec
   from biomech.viz.views import blocks as B, vocab as V
   from biomech.viz.views.registry import ViewRequest, register

   @register("my_metric", "dashboard", "My metric", domain="emg_freq",
             params=("phase",), phase="chewing", phases=("chewing", "open_close"),
             choices={"muscle": V.MUSCLES})
   def my_metric(req: ViewRequest) -> FigureSpec:
       t = req.ctx.table("my_stage", "my_table")
       t = t[(t.task == req.phase) & (t.muscle == req.options["muscle"])]
       p = B.strip_by(t, "my_value", "task", "My metric per participant")
       return FigureSpec("my_metric", "My metric", [p], caption="...",
                         sources=["my_stage:my_table"])
   ```

   `choices` become viewer dropdowns (a list, or `lambda ctx: [...]`) and reach the builder as
   `req.options[name]`. The shared panels of `views/blocks.py` (strips, heatmaps, curves with
   bands, spectra, SPM curves, forest, dumbbell, event raster, histogram, table) keep the
   visual language consistent.
4. **Tests.** Build the view on the synthetic study (`synth_study` fixture) and render it with
   the three renderers. `tests/test_view_coverage.py` fails until every stored table and array
   family of the new stage is read by some view (or listed in `check/coverage.py:INTERNAL`
   with the reason).

The view then appears in the viewer, in `biomech export --all`, in `check-outputs` and in the
coverage report without further registration.

## See also

- [an13](an13_paper_views_and_dashboards.md): what each paper item shows and which items
  each paper uses.
- [an12](an12_output_check.md): `check-outputs`, `verify-export` and the integrity checks.
- [an11](an11_animation.md) for the videos, [an09](an09_viewer.md) for the viewer.
- [README](README.md): the stage graph and the glossary of codes.

<!-- docs-reviewed: 2026-12-17 -->
