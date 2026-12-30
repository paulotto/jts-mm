<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Offline analysis (`biomech`)

How recorded JTS-MM sessions (JTS-MM: the open-source multimodal jaw tracking system, i.e.
optical tracking, inertial measurement units (IMU) and surface EMG (sEMG) on one clock) become
study results: the pipeline, the method definitions (with the mathematics), the tools, and
where the code is. Two studies use it:
- the **dataset study** (dataset paper): configuration in
  [`experiments/dataset_study`](../../experiments/dataset_study/README.md), frozen analysis plan in
  [`analysis_plan.md`](../../experiments/dataset_study/analysis_plan.md), every amendment (D…),
  erratum (E…) and exploratory addition (X…) in
  [`change_log.md`](../../experiments/dataset_study/change_log.md).
- the **system-validation study** (systems paper, JTS-MM against Qualisys and Delsys):
  [`experiments/jtsmm_validation`](../../experiments/jtsmm_validation/README.md), its own plan
  [`analysis_plan.md`](../../experiments/jtsmm_validation/analysis_plan.md) and
  [`change_log.md`](../../experiments/jtsmm_validation/change_log.md) (deviations VD…,
  errata EV…), method doc an14.

Short codes such as C1, D14, X5 or VD13 name outcomes and entries of these plans and change
logs. The [glossary of codes](#glossary-of-codes) gives their plain names and the papers that
cite them, and [an07](an07_statistics.md) (*Evaluation stance*, *Families and multiplicity*)
explains the evidence levels.

```mermaid
flowchart LR
  H5["session.h5<br/>(jtsmm record)"] --> IO["biomech.io<br/>SessionData"]
  M[cohort.yaml] --> P
  IO --> P["biomech.pipeline.run<br/>stages, cache keys"]
  P --> S[("ResultStore<br/>data/analysis/&lt;study&gt;")]
  S --> V["viz views<br/>(registry)"]
  V --> X["TikZ/pgfplots, PNG/PDF<br/>biomech export"]
  V --> W["viewer<br/>biomech view"]
  V --> A["videos<br/>biomech animate"]
  S --> C["biomech check-outputs"]
  S --> ML["ml: intent decoding<br/>(ml_windows, ml_eval)"]
```

**Layering:** `jtsmm` holds the signal primitives shared with real-time use (mains removal,
causal filters, onset detectors, IMU maths). `biomech` holds the study-level analysis,
including its own landmark calibration and jaw kinematics (`biomech/kinematics/`). `ml` holds
intent decoding. Dependencies only point downstream. The analysis does not import
[JTS](https://github.com/paulotto/jaw_tracking_system) (`jaw-tracking-system` on PyPI). The `jts`
extra of `jtsmm` serves only the JTS tools in `jtsmm/tools/` and the JTS reader of `ml`
(`pip install -e "software/jtsmm[jts]"`). JTS has its own licence (CC BY-NC-SA 4.0,
non-commercial).

## 1. Quick start (the recorded data of the dataset study)

```bash
# once: one venv for everything (repo root)
python -m venv software/jtsmm/.venv
software/jtsmm/.venv/bin/pip install -e "software/jtsmm[analysis,dev]" \
    -e "software/biomech[all,dev]" -e "software/ml[dev]" -e "software/optical[dev]"
. software/jtsmm/.venv/bin/activate     # or call software/jtsmm/.venv/bin/biomech
```

All four packages belong to the install: the code hash of the analysis covers them, and without
one the pinned snapshots are refused as stale. The paper exports, `biomech report --compile`
and the figure checks need LuaLaTeX, and the videos and their check need ffmpeg and ffprobe.

<a id="data-availability"></a>

**Data availability.** The recordings are not in the repository. On request the authors send
the JTS-MM dataset package: the pseudonymized takes of the 13 adults (`P01` … `P13`, motion and
MVC take, sEMG, both IMUs, the tag poses), the optical reference of the jaw motion per
participant and task, the IMU mounting calibrations and the recordings of the validation
study, with its own documentation and a small Python reader. It holds no camera images, no
per-person demographics and no recording dates, and it works without this repository. The
pipeline below needs the raw recorder sessions, which are not shared. Without them,
`biomech synth` runs every stage of the dataset study on a synthetic study with a known truth,
and the published numbers can be compared with `supplementary_results/` of each study
([`experiments/`](../../experiments/README.md)).

With the raw sessions (the authors' set-up), the sessions are expected in
`data/pilot_study/jtsmm_data/` (`--data-dir` or `$JTSMM_DATA_DIR` override it). Results go to
`data/analysis/icorr2027/`. Both are git-ignored.

| Step | Command (`make -C experiments/dataset_study <target>` or the `biomech` CLI) |
|---|---|
| Validate the cohort manifest | `make check` · `biomech cohort check --config experiments/dataset_study/study.yaml` |
| Run everything (cached, ≈ 40 min cold on the dataset study, `ml_eval` and `ml_online` are most of it) | `make all` · `biomech run --config … -j 6` |
| Run one stage / participant | `biomech run --config … --stage timing --subject s03` (dependencies first, `--force` re-runs) |
| What is up to date | `make status` · `biomech status --config …` |
| Per-stage timing of a run | `biomech bench --config … [--run ID]` (→ `<out_dir>/bench/<run>.csv`) |
| Sensitivity variant (e.g. pre-D14 masking) | `biomech sensitivity --config … lowfreq_mask -j 6` (no name: list the variants, an08 §1) |
| Print or save one table | `biomech show --config … stats_timing timing_cohort [--csv out.csv]` |
| What a stored column means (label, unit, description) | `biomech describe --config … [STAGE] [TABLE]` |
| Viewer (http://127.0.0.1:8060, local only) | `make view` · `biomech view --config … [--port 8061]` |
| Paper figures and tables (+ `preview.pdf`, size check) | `make paper` after the steps of [§1.1](#11-from-the-data-to-a-paper-figure) |
| Every view, perspective and participant | `make export-all` · `biomech export --config … --all [--kind data] [--perspectives default] [--pid s01] [--to DIR]` |
| Participant report (all data views + key tables, PDF) | `biomech report --config … --pid s01 --compile` (without `--compile` only the `.tex`) |
| Synchronized video (+ LaTeX filmstrip) | `make video [PID=s03 LAYOUT=kinematics PHASE=open_close SPEED=0.25]` · `biomech animate --config … --pid s01 --layout multimodal --phase chewing` |
| Check every output (numbers, figures, videos, privacy) | `make check-all` · `biomech check-outputs --config …`. The `recompute` area needs the manuscripts and fails without them ([an12](an12_output_check.md)) |
| Remove leftovers of interrupted writes | `biomech gc --config …` |
| Try everything without subject data | `biomech synth --out /tmp/jtsmm_synth` (4 synthetic participants with a known truth, runs all stages), then use `--config /tmp/jtsmm_synth/study.yaml` |

The Makefile uses `biomech` from the activated venv, or else `software/jtsmm/.venv/bin/biomech`
(`make BIOMECH=… ` overrides). Camera frames enter a video only with `biomech animate
--with-camera`. They show the participant and are never committed.

The viewer has pages for the run status, the synchronized signals, the results, the paper
sets and the videos ([an09](an09_viewer.md)).

### 1.1 From the data to a paper figure

The paper sets read a pinned snapshot, and the dataset paper set reads the store of the
reporting population (13 adults, a sensitivity variant). `make all` writes neither. The full
sequence:

```bash
make -C experiments/dataset_study all                                  # analysis of record
biomech sensitivity --config experiments/dataset_study/study.yaml reporting_population -j 6
biomech snapshot --config experiments/dataset_study/study.yaml --variant reporting_population r25a
make -C experiments/dataset_study paper-journal                       # reads snapshot r25a
```

The snapshot name must equal `snapshot:` of the paper set (`paper_dataset.yaml`). Without a
snapshot, `biomech export --config … --paper experiments/dataset_study/paper_dataset.yaml
--snapshot live` reads the live store. The validation study works the same way with its own
store: `make -C experiments/jtsmm_validation all`, then `biomech snapshot --config
experiments/jtsmm_validation/study.yaml v23` (the pin of `paper_systems.yaml`), then `make -C
experiments/jtsmm_validation paper`.

### 1.2 Your own recordings

`biomech cohort check` reads id, sex and age from the session folder names
(`session_<sNN>_<m|f>_<age>[_mvc]_<UTC>_<id8>`, [an01 §1](an01_cohort_and_quality.md#1-cohort-manifest)).
The recorder names a folder after `session.experiment.name`, so set it once per participant
before recording, for example `s01_f_99`. `jtsmm record --mvc` appends `_mvc` by itself
([op01](../operations/op01_setup_checklist.md) §4 and §5). Folders can also be renamed afterwards.
Each participant needs a motion take with the eight landmark holds and tag tracking, and an MVC
take. For a new study, `biomech cohort draft --data-dir <sessions>` prints a manifest to save as
`cohort.yaml` next to a copy of `experiments/dataset_study/study.yaml` (`paths.cohort` is
relative to the study file). The synthetic study of `biomech synth` is a smaller template.

## 2. The pipeline

Each stage is a pure function registered in `biomech/stages.py`. `biomech.pipeline.run`
executes the graph participant-major: one worker runs a participant's whole chain of stages
with a shared `UnitCache` (open sessions, the cleaned EMG `EmgPrep`, the pose chain), and each
cohort stage starts as soon as its inputs are finished (an08 §1). Every result is cached under a
key = hash(stage name and version, stage parameters + `signals` block, analysis code, the
participant record and input-file fingerprints, upstream keys), so a changed parameter or code
line re-runs exactly what depends on it (an08 §2). Presentation code (`viz`, `viewer`, `anim`,
`check`) never invalidates results.

| Stage | Scope | Depends on | Computes | Doc |
|---|---|---|---|---|
| `qc` | participant | none | phase inventory, sync, EMG line frequency, SNR, mains share, artifact masks (analysis mask, low-frequency rule as a flag, D14), usability flags (shape / amplitude / rest / low-frequency), IMU and optical coverage | an01 §3, an03 §2 |
| `qc_cohort` | cohort | qc | aggregate demographics, flags, overview, electrode impedance (D21) | an01 §3, §3.4 |
| `kinematics` | participant | qc | relative pose chain → maxillary frame, landmark roles, cycles and flags, clinical metrics, derivatives, helical axes, hinge models, coupling, jaw geometry (D21) | an02 |
| `emg` | participant | qc, kinematics | references (largest activity recorded, D11), normalized activation per task, cycle profiles, co-contraction index (CCI), asymmetry/activity indices, spectra (X1), mask validation and mask sensitivity (D14) | an03 §2, §4, §5, §7 |
| `acquisition` | participant | none | acquisition quality of the motion take: camera frame drops and the frame-trigger association, camera time base, IMU-to-camera lag, stereo calibration in use, recording day (X11) | an20 §1–§4 |
| `acquisition_cohort` | cohort | acquisition | acquisition quality over the cohort, the calibration cross test and the trajectory sensitivity to the extrinsic calibration | an20 §4, §5 |
| `imu` | participant | qc, kinematics, acquisition | sanitized streams, one-time calibration (mounting, heading), opening estimators, onset signals, movement bandwidth (X1) | an04 §1–§6 |
| `emg_relevance` | participant | emg | which muscle is active in which task (D19) | an03 §4.1 |
| `uncertainty` | participant | kinematics | Monte Carlo noise floor of the hinge residual (G′1): bench and in-vivo nulls, the D24 / D25 variants and the D33 condyle-hinge nulls, Monte-Carlo p | an06 §3, an02 §6b, an07 §14 |
| `labels` | participant | kinematics | intent labels from kinematics (the decoding ground truth) | an05 §4 |
| `labels_check` | cohort | labels, kinematics | validity of the intent labels: Cohen's κ against a second, independent rule on random windows (fixed and rest-floor thresholds, table `kappa`) | an05 §4.1, an07 §16.3 |
| `timing` | participant | kinematics, imu, emg | mechanical and EMG onsets (3 detectors × 3 rules), lead, causal margin, chance null of the lead (D23). Ensemble timing (X2). Causal release (X3). Post hoc family C2-E with its surrogates (X6) | an05 §1–§3 |
| `stats_kinematics` | cohort | kinematics, uncertainty | reference values, reliability (ICC/SEM/MDC), hinge and noise summaries, FHA, condyle sensitivity | an02 §7, an07 §8, §12, §14 |
| `stats_emg` | cohort | emg, qc | activation (linear mixed model, LMM), rest activity, CCI, indices, statistical parametric mapping (SPM, confirmatory + descriptive), spectral cohort, mask validation | an03 §4, an07 §6, §10 |
| `stats_timing` | cohort | timing | lead and margin per detector × rule (Wilcoxon, Holm families), the test against the chance null, specification values, usability, ensemble and release cohorts. C2-E cohort tests (intersection-union, serial gatekeeping) and decision | an05 §3, an07 §4.2, §7 |
| `stats_imu` | cohort | imu, kinematics | IMU agreement, repeated-measures Bland–Altman (subject and leave-one-subject-out (LOSO) models) | an04 §4a, an07 §9 |
| `variability` | cohort | kinematics, emg, stats_kinematics, stats_timing, qc | specification curve, cycles needed, protocol heterogeneity (S2) | an07 §11 |
| `requirements` | cohort | kinematics, imu, uncertainty, stats_kinematics, stats_timing, stats_imu | derived exoskeleton requirements: design value (Harrell–Davis P95 with its order-statistic lower bound and the maximum, E31), performance medians, MOVER interval of the IMU limits (D26), post hoc C2-E rows. Statistic, derivation, evidence level | an07 §13, an02 §7a |
| `camerafree`, `camerafree_cohort` | participant / cohort | qc, kinematics, imu, labels → camerafree | camera-free jaw pose (X5): rotation ladder E1–E3, translation E4–E6, anchors, drift. X5b / X5c. Cohort medians, ladder contrasts, E4gen | an04 §7, an07 §15, an13 §6 |
| `imu_dyncal`, `imu_dyncal_cohort` | participant / cohort | camerafree → imu_dyncal | stored audit of the IMU dynamic calibration (J4.6): steps and drift of the camera-free opening error around still periods, and the cohort test of transitions after stillness | an04 §1 |
| `validation` | cohort | qc | reference-system validation (G) when reference data exist (status only in the dataset study) | an06 §1 |
| `ref_*` (group `validation`, 20 stages) | participant / cohort | per stage | the separate system-validation study (JTS-MM vs Qualisys / Delsys): `ref_sync`, `ref_tip`, `ref_quality`, `ref_kinematics`, `ref_landmarks`, `ref_agreement`, `ref_sampling`, `ref_emg`, `ref_emg_side`, `ref_trueness`, `ref_fusion`, `ref_camerafree`, `ref_hinge`, `ref_budget`, `ref_imu_lever`, `ref_imu_accel`, `ref_diagnostics`, `ref_assoc`, `ref_assoc_cohort`, `ref_cal_repeat` | an14 §2 (stage table), §3–§11b |
| `ml_windows`, `ml_eval` | participant / cohort | labels, qc → ml_windows | decoding windows and features. Nested LOSO, blocked cross-validation (CV), latency, false activations (`software/ml`) | an05 §5, docs/ml |
| `ml_online` | cohort | ml_windows, ml_eval, timing, labels | pseudo-online (simulated real-time) replay of the causal chain and decoder in 20 ms chunks (X4, exploratory) | an05 §5, docs/ml (ml08) |

Parameters and their defaults: `software/biomech/biomech/etc/biomech.yaml` (each line
commented). A study overrides them in its `study.yaml`. Column names, units, decimals and
plausible ranges: `biomech/etc/catalog.yaml`.

## 3. Reading order and index

Start with an01 → an02 → an03 → an04 → an05 for the measurements, an06 → an07 for uncertainty
and statistics (an07 is the reference for every statistical procedure, the method docs link to
it), then an08 for the results API, export and the command reference (§6), an13 for what each
paper figure and table shows, and an09–an12 for the tools. The method docs an01–an07 and an14
open with a notation table and give each computation as *what and why*, the formula as the
code computes it, the parameters, the code pointer and a *Paper wording* paragraph.

| Doc | Content |
|---|---|
| [an01](an01_cohort_and_quality.md) | Notation. Cohort manifest, inclusion and repeated takes, QC metrics (EMG, IMU, optical), usability flags instead of exclusion, electrode impedance (§3.4, D21) |
| [an02](an02_frames_and_kinematics.md) | §0 notation and rigid-body primitives. Pose chain, the eight landmarks, maxillary frame, cycles, clinical metrics, derivatives, helical axes, hinge models (C1), jaw geometry (§6a), the hinge residual against measurement noise (§6b), participant metrics and norms, kinematic inputs of the requirements (§7a) |
| [an03](an03_emg_processing.md) | Notation. Montage, EMG cleaning (grid frequency, mains model), artifact masks, MVC/RVC normalization (largest activity recorded, D11), usability per analysis family, outcomes and activity relevance (§4.1, D19), spectra (X1), low-frequency mask validation |
| [an04](an04_imu_processing.md) | §0 notation. What was recorded (game rotation vector + raw acceleration incl. gravity, dynamic calibration), preprocessing, calibration, opening estimators, the IMU opening model and the C3a outcome (§4a), timing/decoding signals, bandwidth (X1), and the camera-free jaw-pose study (§7, X5 / X5b / X5c) |
| [an05](an05_timing_and_onsets.md) | §0 notation. Onset detectors and rules, mechanical onsets (ω, \|a_rel\|, α), EMG→motion lead and its chance null (D23 / D34), causal budget, ensemble timing (X2), causal release (X3), the post hoc family C2-E (X6), intent labels (§4) and their validity check (§4.1, stage `labels_check`), decoding with the full mathematics (§5: features, SVM, protocols, metrics, permutation and few-shot tests, pseudo-online replay) |
| [an06](an06_uncertainty_and_validation.md) | Notation. Reference validation (G) and backup G′ (Monte Carlo nulls incl. D24 / D25 / D33, in-vivo noise floor, cross-modal), the Qualisys hinge check (VD21) and the error budget (cited from an14) |
| [an07](an07_statistics.md) | **Statistics reference** with notation and an index (method → section → where used): reporting population (D35), evaluation stance, families and multiplicity, descriptives and bootstrap, signed-rank tests and Hodges–Lehmann, Monte-Carlo and permutation p, Holm, intersection-union and gatekeeping, models (LMM), C2 families, reliability, Bland–Altman, SPM, variability (S2), norms, requirements (E31, D26), C1 nulls, camera-free, Cohen's κ, the systems-study agreement statistics, thresholds and exclusions |
| [an08](an08_results_api_and_export.md) | Run API and cache keys, snapshots, sensitivity runs, ResultStore, catalog, figure/table export (venues, reader text, captions, paper sets, in-text numbers), synthetic ground truth, command reference, adding an analysis |
| [an09](an09_viewer.md) | Analysis viewer (all pages) |
| [an10](an10_data_atlas.md) | Data atlas (views of the data itself), perspectives, participant report |
| [an11](an11_animation.md) | Animated visualizer: videos, Plotly preview, filmstrip and `animate` export |
| [an12](an12_output_check.md) | `biomech check-outputs`: every check area, the variant-aware paper checks, participant counts (caption n against the item's source tables), reader text (incl. codes dropped from labels and sentences), `check-paper` |
| [an13](an13_paper_views_and_dashboards.md) | Paper sets (dataset: blocks A / B / C, systems: metrology order, the reporting-population variant), paper figures and tables (every number's rule), dashboards, the C2-E and camera-free views |
| [an14](an14_system_validation.md) | System validation against Qualisys/Delsys (separate study, systems paper), with notation (§0), the stage table (§2), clock and frame timing (§3.1–§3.8), CT tip, reference quality, primary outcome and error budget, cycle agreement, EMG and bench metrology, fusion, point marking, the later additions (VD9–VD23, EV6–EV14) and the views (§12) |
| [an20](an20_acquisition_quality.md) | Acquisition quality of the dataset (X11, change-log entry J14), taken over from the earlier evaluation of the recording system: frame drops and the frame-trigger association, camera time base, IMU-to-camera lag per take (three takes ~10 ms late, the `imu_latency` variant), stereo calibration in use and its cross test, recording days, trajectory sensitivity to the calibration. Checks against the original evaluation scripts |
| [Seed inventory](j33_b7_seed_inventory.md) | The random seeds of the analysis: every seed in the code, the declared `seeds:` block of `biomech.yaml`, and which seeds feed a paper number |

## 4. Code map (`software/biomech/biomech/`)

| Module | Role | Doc |
|---|---|---|
| `config.py`, `paths.py`, `cohort.py` | defaults + study YAML (strict types), data-dir resolution, cohort manifest | an01, an08 |
| `pipeline.py`, `stages.py` | stage registry and plugins, cache keys, `run()` (participant-major scheduler, shared `UnitCache`), the stage functions | an08 §1 |
| `sensitivity.py` | sensitivity runs (`biomech sensitivity`) and their table-by-table comparison | an08 §1 |
| `results/` (`store.py`, `provenance.py`, `access.py`, `bench.py`, `snapshot.py`, `schema.py`, `release.py`) | `ResultStore` (atomic writes, run lock, `gc`), manifests, read tracking (coverage guard), run timing, snapshots and `compare`, data dictionary (`describe`), pseudonymized dataset release (`export-data`) | an08 §1, §2 |
| `io/` (`session.py`, `inventory.py`, `context.py`, `reference.py`) | phase-windowed session access, inventory, `DataContext` (cached per-participant data), the Qualisys (QTM `.mat`) and Delsys CSV readers of the validation study | an01, an08, an14 |
| `qc/` (`metrics`, `report`, `streams`, `impedance`) | QC metrics, the usability table, stream products for the atlas, electrode impedance (D21) | an01 |
| `frames/` | landmark roles and their checks, maxillary frame | an02 |
| `kinematics/` (`pose_chain`, `se3`, `cycles`, `peak_cycles`, `clinical`, `derivatives`, `helical`, `hinge_fit`, `coupling`, `geometry`, `traces`, `analysis`) | pose chain → metrics, cycles, finite helical axes (FHA), hinge models, coupling, jaw geometry | an02 |
| `emg/` (`pipeline`, `artifacts`, `prepare`, `analysis`, `causal`, `relevance`) | cleaning chain, masks, references, activation, profiles, indices, the causal chain, activity relevance (D19) | an03 |
| `spectral.py` | Welch PSD, MNF/MDF, band shares, power quantiles (X1) | an03 §5, an04 §6 |
| `imu/` (`preprocess`, `calibration`, `analysis`, `lever`, `camerafree`, `stage_camerafree`) | streams, calibration, estimators, onset signals, bandwidth. The camera-free study (X5) | an04, an07 |
| `timing/` (`lead.py`, `ensemble.py`, `release.py`, `surrogates.py`, `locking.py`, `coupling.py`, `changepoint.py`, `c2e.py`) | single-cycle onsets and leads, the chance null (D23). Ensemble timing (X2). Causal release detector (X3). The one surrogate engine (S1, S2, seeding). Locking, mixture location and Theil–Sen (C2-E P1–P3). Lagged correlation and continuous coupling (P5). Variance changepoint (P6). The C2-E family | an05 |
| `labels/` (`auto_labels`, `kappa`) | intent labels. Their validity check against a second rule (stage `labels_check`, `scripts/audit_recompute/labels_kappa.py` runs the same code on older snapshots) | an05 §4, §4.1 |
| `uncertainty/` (`montecarlo`) | Monte Carlo noise floor and its nulls | an06 §3 |
| `stats/` (`core`, `families`, `waveforms`, `requirements`, `cohort_*` incl. `cohort_c2e`, `cohort_camerafree`) | descriptives, shared test building blocks, LMM, reliability, SPM, requirements, cohort tables | an07 |
| `validation/` (`stages.py`, `stages_ref.py`, `stages_camerafree.py` and the method modules) | the system-validation study (`ref_*` stages) | an14 |
| `papers.py` | paper sets: items, targets, the reporting-population variant, the pinned store | an13 |
| `timebase.py`, `ensembles.py` | gap-aware time base and resampling. Trial ensembles and perspectives | an08, an10 |
| `catalog.py` + `etc/catalog.yaml` | labels, units, decimals, plausible ranges of every column | an08 §3 |
| `viz/` (`spec`, `layout`, `style`, `render_pgf/mpl/plotly`, `export`, `downsample`, `caption`, `manifest`, `numbers`, `serialize`, `gallery`) | figure/table specs, one layout engine, three renderers, LTTB/min-max downsampling of long signals, structured captions, export manifest, in-text numbers, spec and source-data files, the depiction gallery | an08 §4 |
| `viz/views/` (`registry`, `blocks`, `vocab`, `forms`, `tables`, view modules `paper`, `paper_icorr`, `paper_journal`, `paper_dataset`, `paper_c2e`, `camerafree`, `dashboards`, `data`, `frequency`, `results_emg`, `results_timing`, `results_ml`, `results_kinematics`, `results_qc`, `results_online`, `results_pipeline`, `results_sensitivity`, `validation*`) | registered views (auto-discovered, grouped by domain), shared panel builders, labels/units | an08 §7, an10, an13 |
| `report.py` | participant report | an10 |
| `anim/` | videos, Plotly preview, filmstrip | an11 |
| `check/outputs.py`, `check/coverage.py`, `check/integrity.py`, `check/text.py` | `check-outputs` (incl. the participant counts). Which stored outputs no view shows. Export integrity. Reader text (incl. `dropped_code_issues`) | an12, an13 §4 |
| `viewer/` | Dash viewer (`pages/control`, `explorer`, `analysis` (Results + table browser + paper board), `animation`, `runs.py`, `videos.py`) | an09 |
| `testing/synth.py` | synthetic ground-truth study generator | an08 §5 |
| `cli.py` | the `biomech` command | an08 §6 |

The decoding stages live in `software/ml/ml/` (`biomech_stages.py`: `ml_windows`,
`ml_eval`, `online/`: the pseudo-online replay stage `ml_online`, X4), registered through the
`biomech.stages` entry point ([`software/ml/README.md`](../../software/ml/README.md),
[`docs/ml/`](../ml/README.md)). The camera-free stages are in `imu/stage_camerafree.py`, the
validation stages in `validation/stages*.py`. `biomech stages` lists every registered stage
with its group (dataset / validation) and dependencies.

Signal primitives used here live in `software/jtsmm/jtsmm/emg/` (`mains.py`: harmonic mains model,
`onset.py`: TKEO / Hodges–Bui / envelope detectors) and `software/jtsmm/jtsmm/imu/`.
Tests: `software/biomech/tests/`. `pytest software/biomech` runs the fast tests (the default selection, `not slow and not ml`). `-m slow` runs the full-graph tests on the synthetic ground truth, `-m ml` the ML tests, and `-m "slow or ml or not slow"` everything.

<a id="glossary"></a>

## Glossary of codes

The short codes of the analysis pages, the two change logs and the papers. Pages name an
analysis, a claim or a change by its plain name. Where a paper or a supplement cites the code,
the code follows once in parentheses after the plain name, and the column *Cited by* says
which one (JNER, JNER AF1 = its Additional file 1, ICORR, Sensors, Sensors suppl. = its
supplement). Change-log entries keep their ids in the
[dataset-study change log](../../experiments/dataset_study/change_log.md) (A amendment, B bench
check, D deviation, E erratum, X added analysis, J work-plan entry) and in the
[validation-study change log](../../experiments/jtsmm_validation/change_log.md) (VD deviation or
added analysis, EV erratum, J work-plan entry). Several families reuse a letter, so the last
table lists the codes that live inside one method.

**Claims and outcomes of the dataset study.** Plain names as in the Methods of the JNER paper. Its Table 1 lists the codes C1 to S2 with their questions.

| Code | Plain name | Meaning | Cited by |
|---|---|---|---|
| C1 | misalignment of a fixed hinge against its noise | Whether one fixed compromise axis misaligns a device beyond the participant's own noise (primary, confirmatory). | JNER, JNER AF1 |
| C2 | lead of muscle activity over motion | Whether muscle activity leads the onset of motion (primary, confirmatory, reported as not confirmed). | JNER, JNER AF1 |
| C3a | agreement of the inertial with the optical opening | Agreement of the opening from two IMUs with the optical opening (primary, estimate without a test). | JNER, JNER AF1 |
| C3b | decoding of movement intent in new users | Leave-one-subject-out decoding of movement intent (primary, confirmatory). | JNER, JNER AF1 |
| S1 | requirements and reference values | What a device must allow and follow, with design values and reference values (secondary, descriptive). | JNER, JNER AF1 |
| S2 | variability and robustness of the data | Variability of the data and robustness to processing choices (secondary, descriptive). | JNER |
| C2-E | order of muscle and motion events | Post hoc family on the order of EMG and motion events within the cycle, next to C2 (same as X6). | none |
| G | validation against a reference system | Validation of the measurement against Qualisys and Delsys, done in the validation study. | none |
| G′1 | Monte Carlo noise floor | Residual of a perfect hinge under bench and in-vivo noise against the observed residual. | none |
| G′2 | in-vivo stability floor | Pose scatter in the quietest second of rest. | none |
| G′3 | step-ladder trueness | Trueness and precision on the printed step ladder, measured in the validation study. | none |
| G′4 | cross-modal validity | IMU angle against optical angle, and the lead per mechanical onset source. | none |
| G′5 | onset robustness | Specification curve of the EMG onsets over detectors, onset sources and rules. | none |
| G′6 | Qualisys check of the hinge models | Hinge models fitted on Qualisys data of the two comparison takes (VD21). | none |

**Validation study.** Plan decisions, deviations (VD) and errata (EV) of the validation study. The Sensors supplement cites every VD and EV code in its table of analysis steps.

| Code | Plain name | Meaning | Cited by |
|---|---|---|---|
| T1, T2 | comparison participants T1 and T2 | The two participants of the validation study, named after their comparison take (T1 = s10, T2 = s14). | Sensors, Sensors suppl. |
| R1 … R6 | requirements of the system | Rows of the requirements table of the systems paper (Table I). R1 length trueness on the bench, precision on the bench, and cycle features in vivo with frames aligned. R2 sEMG with six bipolar channels. R3 orientation and acceleration of jaw and head. R4 timing uncertainty of the stamps. R5 cost. R6 openness. | Sensors |
| P1, P2 | T1, T2 | Names of the two validation participants in the code, the stored tables and the macros (`…POne`, `…PTwo`). P1 = T1, P2 = T2. | none |
| D0b | data use per metric | Section of the validation plan on which data each metric uses (central 80 % of a hold, sync windows). | none |
| D5 | EMG comparability | Section of the validation plan on comparing the JTS-MM and Delsys sEMG (not the dataset entry D5). | none |
| D6 | bench ladder trueness and precision | Section of the validation plan on trueness and precision on the step ladder (not the dataset entry D6). | none |
| V1 | clock from the pointer alone | Frozen decision that the pointer alone fits the clock model and the camera registration. | none |
| V4 | fusion settings fixed in advance | Frozen decision that the optical and IMU fusion is exploratory, with settings from JTS-MM data only. | none |
| V5 | own frames (primary outcome) | Frozen decision that the primary outcome uses the anatomical frames each system builds from its own marking. | none |
| V6 | clock selection | Frozen decision that the clock model is chosen before any agreement result. | none |
| V7 | pointer tip | Frozen decision that each system's own verified pointer tip is primary. | none |
| V8 | reference-quality gate | Frozen decision that Qualisys frames with missing or gap-filled markers or large marker residuals are left out. | none |
| V9 | error budget | Frozen decision on the reference-uncertainty budget and its adequacy. | none |
| VD1 | fusion noise settings | Fusion noise settings from the structure function of the optical against IMU residual. | Sensors suppl. |
| VD2 | displacement from the cycle start | Waveform agreement also as displacement from the cycle start. | Sensors suppl. |
| VD3 | frames aligned | Agreement after removing constant frame offsets fitted on the other tasks (leave-one-task-out). | Sensors suppl. |
| VD4 | landmark marking | Point-marking accuracy of each landmark against Qualisys. | Sensors suppl. |
| VD5 | own frames and frames aligned | Both forms of the motion agreement are reported with equal weight. | Sensors suppl. |
| VD6 | position fusion | Kalman filter of position, velocity and accelerometer bias corrected by the optics. | Sensors suppl. |
| VD7 | free-motion alignment | Sensitivity with the frame offsets fitted once on free motion. | Sensors suppl. |
| VD8 | fusion as a secondary result | The fusion becomes a secondary result, scored leave-one-task-out. | Sensors suppl. |
| VD9 | sampling rate and filter chain | Peak speeds at 200 Hz against the 40 Hz chain of the dataset study. | Sensors suppl. |
| VD10 | IMU alone | IMU orientation without optical correction, scored against Qualisys. | Sensors suppl. |
| VD11 | muscles active in both systems | sEMG agreement only for muscle and task cells active in both systems. | Sensors suppl. |
| VD12 | dataset filter chain | Motion agreement recomputed after the pose chain of the dataset study. | Sensors suppl. |
| VD13 | equivalence margin | A bound-free equivalence margin per outcome next to the application bound. | Sensors suppl. |
| VD14 | hand-eye mounting before each take | Each take uses the latest hand-eye IMU mounting recorded before it. | Sensors suppl. |
| VD15 | IMU lever arm | Position of the IMU on its plate from the hand-eye sessions. | Sensors suppl. |
| VD16 | smoothness | Stored incisor trajectories and a smoothness table per estimator. | Sensors suppl. |
| VD17 | accelerometer against Qualisys | IMU acceleration against the Qualisys acceleration at the IMU site. | Sensors suppl. |
| VD18 | jitter | Jitter as the RMS above 6 Hz of each estimator's difference to Qualisys. | Sensors suppl. |
| VD19 | clock drift uncertainty | Standard error of the clock drift from a HAC estimator and a jackknife. | Sensors suppl. |
| VD20 | camera-free estimators on the comparison takes | The camera-free estimators of the dataset study scored against Qualisys. | Sensors suppl. |
| VD21 | hinge models on Qualisys | The hinge models of the dataset study fitted in both systems. | Sensors suppl. |
| VD22 | error budget per participant | Observed difference split into a Qualisys part and a JTS-MM part. | Sensors suppl. |
| VD23 | digastric side check | Shape correlation of JTS-MM and Delsys profiles per muscle pair. | Sensors suppl. |
| VD24 | stored diagnostics | Values once quoted from audit scripts become stored tables. | Sensors suppl. |
| VD25 | sign conventions | Kinematic differences are JTS-MM minus Qualisys, sEMG differences Delsys minus JTS-MM. | Sensors suppl. |
| VD26 | injected faults | Frame-trigger association replayed with injected faults. | Sensors suppl. |
| VD27 | calibration repeatability | Ten repeated pivot and hand-eye calibrations refitted. | Sensors suppl. |
| VD28 | one camera | Bench ladder also evaluated with one camera, scale error with CI. | Sensors suppl. |
| VD29 | lever arms and pose noise | Lever arms of the arrays, corner noise and Monte Carlo pose noise. | Sensors suppl. |
| VD30 | viewing geometry of the tags | Incidence angle, tag size, residual and detection rate per take and array. | Sensors suppl. |
| VD31 | Qualisys head cluster | Rotation noise of the Qualisys head cluster split by its long axis. | Sensors suppl. |
| VD32 | hinge noise floor on Qualisys | Monte Carlo noise floor of the hinge residuals on Qualisys. | Sensors suppl. |
| VD33 | Qualisys and Delsys by name | Exported text names Qualisys or Delsys instead of reference, and says difference instead of error. | Sensors suppl. |
| VD34 | observed Qualisys scatter | Observed Qualisys orientation scatter against the Monte Carlo prediction. | Sensors suppl. |
| VD35 | tag model from the takes | Tag corners re-estimated from each take and the comparison rerun. | Sensors suppl. |
| VD36 | scaled hinge noise floor | VD32 repeated with the marker noise scaled by the VD34 ratio. | Sensors suppl. |
| VD37 | backward IMU stamps | Share of IMU intervals that step backwards per take and stream. | Sensors suppl. |
| VD38 | delivered IMU rate | Delivered IMU rate per take and stream. | Sensors suppl. |
| VD39 | seed spread | Seeded computations repeated with 20 seeds. | Sensors suppl. |
| VD40 | sEMG stamp scatter | Scatter of the sEMG time stamps per comparison take. | Sensors suppl. |
| VD41 | one visible seed | Every seeded computation draws its own stream from the study seed 42. | Sensors suppl. |
| VD42 | head IMU only and fused ranges of motion | Fusion of the head array alone, and fused cycle features. | Sensors suppl. |
| VD43 | rest against motion | Difference at rest against motion and task-matched effect ratios. | Sensors suppl. |
| VD44 | rejected frames in the held-out tasks | Share of camera frames the innovation gate rejected. | Sensors suppl. |
| VD45 | head tilt against the head IMU | Head tilt between rest phases from the head IMU, JTS-MM and Qualisys. | Sensors suppl. |
| VD46 | pivot calibration in both systems | The pivot recording of both systems at once, refitted. | Sensors suppl. |
| VD47 | sources of the slow wander at rest | Incisor at rest with only the head or only the jaw pose varying. | Sensors suppl. |
| VD48 | fusion at rest | Kalman smoother and causal filter evaluated on the rest phase. | Sensors suppl. |
| VD49 | tag-line noise term | Kalman smoother with extra variance along each tag line (F2L), not adopted. | Sensors suppl. |
| VD50 | head-IMU calibration for large head turns | Fusion with the hand-eye mounting held fixed, evaluated on large head turns. | Sensors suppl. |
| VD51 | fusion with the hand-eye mounting | Every fusion estimator keeps the hand-eye IMU mounting fixed. | Sensors suppl. |
| EV1 | label swaps | Swapped pointer markers in the Qualisys data corrected per run. | Sensors suppl. |
| EV2 | shared still windows | Both systems digitize each landmark over their shared still windows. | Sensors suppl. |
| EV3 | typed value of the position fusion | A hand-typed value corrected, in-text numbers generated from then on. | Sensors suppl. |
| EV4 | median frame offsets | Frame offsets from motion are the median over the five folds. | Sensors suppl. |
| EV5 | order of the MVC recordings | The Delsys MVC recording of T2 came before the JTS-MM one (wording). | Sensors suppl. |
| EV6 | effective-sample-size interval | CI of a cycle-feature bias as a t-interval with the effective sample size. | Sensors suppl. |
| EV7 | opening-rate spectrum | Spectrum from the unfiltered 200 Hz Qualisys opening angle minus the rest floor. | Sensors suppl. |
| EV8 | per-participant values | In-text values per participant plus the mean instead of pooled medians. | Sensors suppl. |
| EV9 | concordance with 1/n moments | Lin's CCC computed with 1/n moments. | Sensors suppl. |
| EV10 | cycle-return fraction | Cycle-return fraction 0.2 as in the dataset study. | Sensors suppl. |
| EV11 | EMG relevance parameters | Relevance parameters read from the study configuration. | Sensors suppl. |
| EV12 | digastric sides | JTS-MM channel 3 is the right and channel 4 the left digastric. | Sensors suppl. |
| EV13 | condyle row of the error budget | Observed condyle value is the RMS of left and right. | Sensors suppl. |
| EV14 | waveform bands | Band of the waveform mean difference uses the EV6 interval. | Sensors suppl. |

**Dataset study decisions and fixes.** Amendments (A), bench checks (B), deviations (D), errata (E), added analyses (X) and work-plan entries (J). JNER Additional file 1 cites some of them in its table of analysis steps.

| Code | Plain name | Meaning | Cited by |
|---|---|---|---|
| A1 | low-frequency artifact rule | Amendment before the first outcome. The movement-artifact mask also needs 1 to 20 Hz power above 3 times the 20 to 450 Hz envelope. | none |
| A3 | decoding inputs | Amendment by which decoding masks only physically missing EMG, with count features at 1 SD of rest. | none |
| A4 | condyle outcomes secondary | Amendment by which outcomes from the skin-palpated condyle points are secondary with a caveat. | none |
| B1 | impedance scale on the bench | Bench check of the electrode-impedance scale with 1 % resistors. | Sensors suppl. |
| B2 | board noise on the bench | Bench check of the sEMG board noise with shorted inputs. | Sensors suppl. |
| D1 | self-paced and largest opening | S1 reports a self-paced opening and the largest observed opening as a lower bound of maximal opening. | none |
| D3 | in-vivo noise floor | The in-vivo noise floor is the quietest 1-s window of rest. | none |
| D4 | blocked within-subject folds | Blocks of the within-subject decoding are cut inside every phase with a guard. | JNER AF1 |
| D5 | closing-direction leads | Closing leads are descriptive, the primary C2 lead stays the opening lead. | JNER AF1 |
| D6 | driving-burst rule | A second onset rule selects the burst that drives the movement, reported next to the first-onset rule. | JNER AF1 |
| D7 | limits of agreement for repeated cycles | Bland-Altman limits for repeated measures. | JNER AF1 |
| D8 | robust mains removal | Burst-down-weighted harmonic fit with the measured grid frequency. | JNER AF1 |
| D9 | amplitude usability | At most 10 % masked samples among the reference-effort samples. | JNER AF1 |
| D10 | condyle-point translation | Translation requirement is the model-free excursion of the condyle point. | JNER AF1 |
| D11 | largest activity recorded | EMG is normalized to the largest activity recorded for the channel. | JNER AF1 |
| D12 | movement bandwidth | Bandwidth from the coherence-weighted IMU spectrum on the opening tasks. | JNER AF1 |
| D13 | EMG features relative to rest | Decoding features relative to the participant's unlabelled rest. | JNER AF1 |
| D14 | low-frequency artifact flag | The low-frequency rule of A1 flags instead of excluding. | JNER AF1 |
| D15 | pooled opener channel-cycles | Participant lead from pooled digastric channel-cycles (at least 3), Holm over four tests. | JNER AF1 |
| D16 | free-motion label floor | Axis scales of the free-motion labels floored at 0.25 of the largest. | JNER AF1 |
| D17 | cohort of 14 | The analysed cohort grows from 12 to 14 participants. | JNER AF1 |
| D18 | condyle depth check | Third condyle plausibility check: the mean depth of the two condyle points behind the upper incisor is at least 40 mm (revised from 60 mm for both points on the same day). | JNER AF1 |
| D19 | activity rule | A muscle and task cell is active when its envelope rises clearly above rest. | JNER AF1 |
| D20 | low-pass sensitivity | Sensitivity runs with pose low-pass cutoffs of 8, 10 and 12 Hz. | JNER AF1 |
| D21 | electrode impedance and jaw geometry | Descriptive tables of electrode impedance and jaw geometry. | JNER AF1 |
| D22 | no decoding in some sensitivity runs | The low-pass and masking sensitivity runs skip the decoding stages. | none |
| D23 | shift null | Chance null of the onset lead from circular shifts of the EMG, next to the frozen test. | JNER AF1 |
| D23a | shift null in open-close | Open-close uses the circular shift within the phase, as chewing does. | JNER AF1 |
| D24 | hinge null with 1000 simulations | 1000 simulations, Monte Carlo p per participant, noise variants and a cohort test. | JNER AF1 |
| D25 | teeth-only hinge and plausible subset | Sensitivities of the hinge and translation rows. | JNER AF1 |
| D26 | own opening model out of sample | Own model evaluated leave-one-cycle-out, MOVER interval of the larger limit. | JNER AF1 |
| D27 | largest-cycle and single-modality sensitivities | Requirement rows as the largest cycle value, bandwidth from one modality. | none |
| D28 | routing of the camera-free study | Where the camera-free study is reported was decided after its synthetic gate (later the ICORR paper). | none |
| D29 | threshold sensitivity | Threshold-dependent outcomes also at fixed neighbouring thresholds. | JNER AF1 |
| D31 | onset-source sensitivity | The C2 rows also against the angular-velocity onset and the optical onset. | none |
| D32 | hyperparameters of the blocked folds | Blocked folds use the hyperparameters of the nested leave-one-subject-out search. | JNER AF1 |
| D33 | hinge at the joint | The hinge through the condyle points tested against its own Monte Carlo null (post hoc). | JNER AF1 |
| D34 | window bias | The shift null is read as the bias of the search window, not as a test of the lead. | JNER AF1 |
| D35 | reporting population | Every paper item reports the 13 adults, the analysis of record keeps 14. | JNER AF1 |
| D36 | reporting population in sensitivity runs | The participant outside the protocol appears in neither paper, sensitivity runs use the 13 adults. | none |
| D37 | IMU mounting by take date | The hand-eye mounting of each take is the latest calibration recorded before it (as in the validation study), not one calibration for every take. | none |
| D40 | exact bootstrap interval | The BCa interval of a cohort median from the exact bootstrap distribution. | none |
| D41 | declared seeds | The random seeds are declared in one block of the configuration. | none |
| D42 | one visible seed | Every seeded computation draws its own stream from the study seed 42, so one number fixes all random draws (from runs r20 and r20a on). | none |
| E9 | cycle selection | Cut, non-returning and too short cycles are flagged and left out. | none |
| E10 | smaller kinematic and IMU fixes | Per-segment differentiation, own group for unknown plausibility, fit to convergence. | none |
| E13 | condyle height check | Condyle plausibility also needs both points 5 mm above the incisal level. | none |
| E14 | decoding fixes | Count-feature thresholds, SVM grid, LDA priors and the normalization chain fixed. | none |
| E15 | exact rotation and translation fit | Exact per-frame fit, bootstrap starts from the full-data fit. | none |
| E16 | seeded single-participant SPM | Fixed seed per participant for the permutation SPM. | none |
| E17 | odd smoothing windows | Every centred moving average uses an odd window (one entry with E26). | none |
| E18 | masked samples in the ensembles | Masked samples no longer filled with zero before smoothing. | none |
| E19 | filtered bench null | Bench null filtered like the data. | none |
| E20 | permutation test configuration | The permutation test uses the inner folds of the observed run. | none |
| E21 | gaps in the release detector | Missing envelope values hold the last valid value. | none |
| E22 | unmasked rest RMS | Rest RMS uses unmasked samples only. | none |
| E23 | IMU to optical lag | Lag ignores gaps, tilt agreement uses quasi-static samples. | none |
| E24 | missing condyle height | A missing condyle height gives level unknown. | none |
| E25 | interval and model fallbacks | Undefined BCa falls back to percentile, non-converged models flagged. | none |
| E27 | causal EMG chain | Causal onset quantities and the release detector use a fully causal chain. | none |
| E28 | in-vivo null from rest residuals | The in-vivo hinge null resamples the participant's own rest residuals. | none |
| E29 | IMU low-pass before interpolation | 16 Hz low-pass of the IMU angular velocity before the 40 Hz grid. | none |
| E30 | impedance change test | Impedance change between takes tested over participants. | none |
| E31 | design values | Harrell-Davis P95 with an exact lower bound, and the sample maximum. | JNER AF1 |
| E32 | every participant with the input | Each requirement row uses every participant with the input it needs. | none |
| E33 | wording of thresholds and exclusions | Fourteen wording corrections that align the text with the code. | none |
| E34 | mechanical onset and latency disclosure | Documents the mechanical onset and that the latency chain favours EMG first by 5 to 8 ms. | none |
| E37 | digastric sides exchanged | The two digastric channel names are exchanged on read. | none |
| E38 | axis of the condyle-hinge null | The ideal motion rotates about the measured opening axis. | none |
| E39 | Hodges-Lehmann interval | Correct order statistics of the Walsh averages. | none |
| E40 | accelerometer and own model estimator | Per-axis SDs in the combined accelerometer and model estimator. | none |
| E41 | cycle-shuffle anchor | The anchor is the end of the cycle just before the opening. | none |
| E42 | chance level of the replay | Pseudo-online replay draws its chance level by circular shift. | none |
| X1 | frequency content and movement bandwidth | EMG mean and median frequency, band shares, and the jaw movement bandwidth. | JNER AF1 |
| X2 | group envelopes | Detector-free EMG timing from event-aligned envelopes. | JNER AF1 |
| X3 | causal closer-release detector | Causal detector of the closer release with a chance level. | none |
| X4 | decoding in simulated real time | Each take replayed in 20-ms chunks through a causal chain. | none |
| X5 | tracking the jaw without cameras | Camera-free jaw pose, steps of camera removal from the optics to IMU-only (the ICORR paper). | none |
| X5b | error decomposition | Camera-free incisor error split into translation-model and rotation parts. | none |
| X5c | task model | Translation model per movement class with the true task label. | none |
| X5d | camera-free free motion | Estimators without free-motion optics scored on free motion. | none |
| X6 | order of muscle and motion events | The post hoc family C2-E. | none |
| X7 | dynamic limits | Further requirement rows for closing velocity, free-motion velocity and angular acceleration. | JNER AF1 |
| X8 | sample size of a future study | Coverage of the sample maximum for 13 to 30 participants. | JNER AF1 |
| X9 | coupling | Per-participant condyle-incisor coupling (Theil-Sen slope). | JNER AF1 |
| X10 | decoding without one muscle group | Leave-one-subject-out decoding with one muscle group left out. | JNER AF1 |
| X11 | acquisition quality | Frame drops, camera clock, IMU to camera lag and stereo calibration per take. | JNER AF1 |
| J2 | new figure forms and video layouts | New figure, table and video forms beside the existing ones. | none |
| J3 | final look at the onsets | C2 leads and H1 to H3 recomputed independently, onset sensitivities defined. | none |
| J4.6 | stored audits | Audit values become stored results, among them the IMU dynamic-calibration audit. | JNER AF1 |
| J11 | method documents | Method documents updated and checked against the code. | none |
| J14 | acquisition quality integration | Acquisition-quality analyses integrated, with an IMU latency sensitivity run. | JNER AF1 |
| J15 | camera-free free motion | Camera-free estimators scored on free motion (X5d). | none |
| J17 | shift null without period multiples | Shift null redrawn without shifts near a multiple of the cycle period. | JNER AF1 |
| J21 | indirect stereo check | Rigid-fit residual per take for takes without stored calibration corners. | JNER AF1 |
| J26 | pre-take check verdicts | Verdicts of the pre-take EMG check removed from the dataset paper. | none |
| J29 | hinge at the joint for small openings | Hinge at the joint on openings truncated at 10 mm, 20 mm and 12 degrees. | JNER AF1 |
| J30 | analyses for the validation paper | Comparison analyses for the validation paper (VD29 to VD33). | none |
| J32 | integrity check, phase A | Manuscripts against exports, independent recompute of every number, raw re-derivation. | none |
| J32.2 | seed-sensitive interval ends | Three bootstrap interval ends classed as seed-sensitive. | none |
| J33 | integrity check, phase B | Checklist of permanent checks (items B1 to B10). | none |
| J34 | start gate and decoding chance level | Usability flow of the C2 start gate and checks of the decoding null. | none |
| J34.2 | in-task baseline | Detector level over the first 0.3 s of the window relative to rest. | none |
| J36 | release cleanup | Plans published as frozen, names and documentation cleaned for the release. | none |
| J42 | IMU fusion in the systems paper | IMU fusion enters the main text of the systems paper (VD42). | none |
| J43 | incremental re-runs | Each stage carries a fingerprint, a unit reruns only when it changed. | none |
| J43.2 | hashed outputs | Tables and arrays are hashed on write (step of J43). | none |
| J43.3 | early cutoff | A unit whose output is unchanged keeps its key (step of J43). | none |
| J44 | review rounds of the systems paper | Data-set values cited by the systems paper read from the pinned store (VD43). | none |

**Run names and participants.** Snapshot names move with the pins of the paper sets (`snapshot:` in `experiments/*/paper_*.yaml`), so this table gives the patterns.

| Code | Plain name | Meaning | Cited by |
|---|---|---|---|
| r… | analysis of record | Stored run (snapshot) of the dataset study with all 14 analysed participants. | none |
| r…a | paper store | The same run restricted to the reporting population (13 adults), read by JNER and ICORR. | JNER AF1 |
| v… | validation run | Stored run of the validation study, read by the systems paper. | Sensors suppl. |
| s01 … s14 | participant ids | Pseudonymous ids of the recordings. | none |
| P1 … P13 | participant pseudonyms | Participant labels in the figures and tables of the dataset papers. The dataset package writes them with two digits (`P01` is P1). | JNER, JNER AF1, ICORR |

**Codes inside a method.** Labels used within one method or page. They are not change-log entries, and several reuse a letter of the families above.

| Code | Plain name | Meaning | Cited by |
|---|---|---|---|
| E0 … E7 | steps of camera removal | Estimator steps of the camera-free study, not errata (see the rows below). | none |
| E0 | optics | The optical reference. | none |
| E1 | in-take fit | Mountings and heading fitted to the optics of the take. | none |
| E2a | optical heading | Hand-eye mountings, heading from one optical closed pose. | none |
| E2b | IMU heading | Hand-eye mountings, heading from IMU-detected rest poses. | none |
| E2 | mountings calibrated once | E2a and E2b together, the step before the resets. | none |
| E3, E3a, E3b | resets | Heading and zero reset at every detected rest pose (E3 = E3b). | none |
| E4hinge | condyle hinge | Rotation about the condyle midpoint, no translation. | none |
| E4own | own model | Translation regression trained on the participant's free motion. | none |
| E4gen | generic model | Translation regression trained on the other participants. | none |
| E5 | accelerometers | Double integration of the accelerometers between rest poses. | none |
| E6 | accelerometers + own model | E5 fused with the own model. | none |
| E7 | movement-class model | Not computed. | none |
| F0 | optics alone | SLERP between valid optical frames (F0_hold keeps the last pose). | none |
| F1 | complementary filter | Causal complementary filter of IMU and optics. | none |
| F2 | Kalman smoother | Error-state Kalman filter with smoothing, and F2_causal the causal Kalman filter. | none |
| F2P | Kalman smoother + position | F2 plus the position filter with the accelerometer. | none |
| H0 | perfect-hinge null | Null hypothesis of the hinge test, a perfect hinge. | none |
| H1, H2, H3 | hypotheses of C2-E | Closers lead closing, closer release before opening in open-close and in chewing. | none |
| P1 … P6 | measures of C2-E | Locking, location, release, re-referenced leads, coupling, changepoint. | none |
| S1, S2 (surrogates) | circular shift, cycle shuffle | The two surrogate types of C2-E. | none |
| B1 … B5 (C2-E) | building blocks of C2-E | Mechanical events, the two surrogates, the bias margin and the intersection-union test. | none |
| G1 … G6 | synthetic gates of C2-E | Simulation checks of calibration, cycle structure, power, bias, artefacts and release. | none |
| V1, V2, V3 (videos) | supplementary videos | Videos of the hinge, of intent cues in simulated real time, and of the release. | none |
| A1 … C4 (paper blocks) | blocks of the dataset paper | Sections of the dataset paper, A requirements, B sensing and C timing and intent. | none |
| C1 … C5, F1 … F10 (seeds) | rows of the seed inventory | C rows changed to the study seed, F rows literal seeds flagged. | none |
| J32 A…, J33 B… | items of the integrity check | Numbered items of the two phases of the integrity check. | none |

## See also

Up: [`docs/`](../README.md). Code: [`software/`](../../software/README.md). Studies: [`experiments/`](../../experiments/README.md).
