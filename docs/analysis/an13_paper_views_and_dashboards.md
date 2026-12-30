<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an13 — Paper figures, tables and dashboards

Which figures and tables each paper prints, what every paper item and dashboard shows, which
stored tables it reads and the rule behind each number. The paper items come from three paper
sets (dataset paper JNER, camera-free paper ICORR, systems paper IEEE Sensors), each pinned to
one frozen snapshot. Code: `software/biomech/biomech/viz/views/` (`paper*.py`, `kin_r8.py`,
`camerafree.py`, `dashboards.py`, `results_*.py`). Every view is a registered spec
([an08 §7](an08_results_api_and_export.md#7-view-registry-and-perspectives)), so the viewer,
`biomech export` and `check-outputs` render the same thing. The export and `paper-sync`
mechanics are in [an08 §4](an08_results_api_and_export.md#4-figure-and-table-export-biomechviz),
the data atlas in [an10](an10_data_atlas.md), the systems-paper views in
[an14 §12](an14_system_validation.md).

## 1. Paper sets and what each paper uses

| Paper | Paper set | Store and pin | Target, venue |
|---|---|---|---|
| JNER (dataset paper, requirements study) | `experiments/dataset_study/paper_dataset.yaml` | `reporting_population` store, snapshot `r25a` (13 adults), analysis of record `r25` (14) | `journal`, Springer |
| ICORR (camera-free paper) | `experiments/dataset_study/paper_camerafree.yaml` | the same store and snapshot | `conference`, IEEE with an 8-pt floor (`ieee8`) |
| IEEE Sensors (systems paper) | `experiments/jtsmm_validation/paper_systems.yaml` | validation store, snapshot `v23` | single target, IEEE |
| Sensors graphical abstract | `paper_sensors_ga.yaml` in both studies | `r25a` and `v23` | single target, IEEE |

**Pins.** The pins of 2026-12-30 (run r25 of 2026-12-18, comments and docstrings only) give the same
values as run r24, wall-clock timings aside (comparison files under `data/analysis/logs/r25/`,
named in the paper sets). The snapshots of the submitted versions and of the later revision
rounds stay pinned in each set's `submitted:` block (dataset `r17a` to `r24a`, systems `v15`
to `v22`), so they are never deleted.
`--snapshot live` reads the live store.

**Reporting population** (D35). With `variant: reporting_population` every consumer
(`export`, `numbers`, `verify-export`, `check-outputs`, `check-paper` and the viewer's gallery)
reads the `reporting_population` store (13 adults) instead of the primary store (14
participants, the analysis of record). Both are resolved in one place
(`PaperSet.store_config` → `sensitivity.store_config`, `papers.paper_context`). The n = 14
values enter the dataset paper only through the robustness items ("including the participant
recorded outside the protocol").

**Items the manuscripts print.** A paper set exports more items than its manuscript prints.
The manuscripts include figures by label (`\resultfig{label}`, `\resulttable{label}`) from the
synced `results/` folder. The lists below are the labels in the manuscript sources.

- **JNER main text.** Figures `setup`, `requirements`, `hinge`, `imu`, `timingOverview`,
  tables `tabRequirements`, `tabCompatibility`, `tabDecoding` (§2.1).
- **JNER Additional file 1.** Figures `suppAxisLocation`, `activation`, `decoding`,
  `envelope`, `suppCoupling`, `suppImuAgreement`, `suppPermutation`, `suppSpm`,
  `suppWindowNull`, `robustness`, `timing`, tables `tabMethods`, `tabReference`,
  `tabReferenceLiterature`, `tabGeometry`, `tabActivation`, `tabRobustness`,
  `suppTabCompleteness` (§2.2). The seven supplementary videos, two interactive 3-D files
  (`interactiveWorkspace`, `interactiveCondylePaths`) and one CSV (`workspaceEnvelope`) are
  additional files too ([an11 §4.5](an11_animation.md#45-videos-the-papers-ship)).
- **JNER release folder.** The other items of the set, which the paper states in one sentence
  each, are published as PDF and CSV in
  [supplementary results](../../experiments/dataset_study/supplementary_results/README.md)
  (`scripts/paper/build_supplementary_results.py`).
- **ICORR.** Figures `cfLadder`, `suppCfDrift`, `suppCfAxes`, `suppCfDecomposition`, tables
  `tabCameraFree`, `suppTabCfOracle` (§6).
- **IEEE Sensors.** The `val*` items of `paper_systems.yaml` (e.g. `valSyncCombined`,
  `valMotionAgreement`, `valTableAgreement`, `valTableFitness`), described in
  [an14 §12](an14_system_validation.md). Two `validation` videos are its additional files.

**Dataset paper storyboard.** `paper_dataset.yaml` orders its items in three blocks, then
robustness and the supplement. A covers requirements (setup and data, requirements, not a
hinge at the joint, geometry and reference values). B covers sensing (the IMU recovers
opening, camera-free rotation, muscle activation and signal quality, electrode impedance).
C covers intent (EMG and motion timing, closer release, intent decoding, decoding in
simulated real time). The sections of the set name them.

**Systems paper storyboard.** Metrology order: bench, synchronisation, (I) point marking,
(II) motion with fusion, IMU and the error budget per participant (VD22), fitness for purpose
(hinge models on Qualisys VD21, camera-free estimators on the comparison takes VD20, and the
dataset bridges VD9, VD10, VD12), (III) EMG with the digastric side check (VD23), supplement.
n = 2 (T1, T2) and the reference limits are named upfront, with per-participant values plus
the mean everywhere (EV8).

**Conventions.** "Participant value" is the participant-level number from the stats stages
(cycles are never pooled across participants). Dots are participants, a diamond is the
median, grey is context. Panel letters are drawn as bold tags, and exported captions use
reader wording (pre-specified, post hoc, exploratory) instead of plan codes. All three
papers replace the generated captions by written ones (`captions_jner.yaml`,
`captions_icorr_cf.yaml`, `captions_sensors.yaml`).

**Uncertainty.**
- Cohort curves show the SD or IQR band (light) plus a pointwise bootstrap 95 % CI of the
  centre curve (darker, 2000 resamples of participants, seed = `config.seed`,
  `blocks.add_curves_ci`).
- Per-participant summaries show strips of all participants with the median and its BCa 95 %
  CI (`blocks.strip_ci`, the routine and seed of the stats stages, `stats.core.describe`).
- CMC values carry cycle-bootstrap CIs. Variance-ratio and CMC CIs are drawn only when the
  view reproduces the stored value exactly, so a stale store never gets a mismatched band.
- Captions take their numbers and method settings from the stored results or the config.
  Figure heights scale with n (`blocks.rows_height`).

## 2. Items of the dataset paper (JNER)

Most items offer several depictions (`form`, chosen in the gallery,
[an08 §4](an08_results_api_and_export.md#4-figure-and-table-export-biomechviz)). The tables
give the form the paper set uses.

### 2.1 Main text

| Label | View (form) | Shows | Source and rule |
|---|---|---|---|
| `setup` | `icorr_setup` (`story`) | (a) the protocol of the motion take as a thin phase lane over the session with the excerpt marked, (b–f) a multimodal excerpt on one time axis: raw EMG, its short-time spectrum, group envelopes, optical and IMU opening angle, intent label with decoder and release decisions. Default participant: all EMG channels usable and self-paced opening closest to the cohort median | `qc.phases`, the excerpt of `emg_story` |
| `requirements` | `jnl_requirements` (`envelope_planes`) | the workspace as sagittal and frontal incisal envelopes of every participant with the design box of the 95th percentiles (P95), plus peak velocity and movement bandwidth | `requirements.requirements`, `stats_kinematics.subjects` |
| `hinge` | `icorr_hinge` (`panels`) | misalignment of a fixed hinge (C1). (a) incisal paths with the arcs the best-fit hinge and the hinge through the palpated condyles (hinge at the joint, D33) predict for the cohort median, (b) condyle translation over opening, (c) per participant the incisal RMS residual of both structures against the participant's in-vivo and bench noise-only P99 (log axis), (d) condyle-point excursion with its design value | `kinematics.hinge`, `stats_kinematics.hinge_noise_summary`, `coupling_summary`, `requirements` |
| `imu` | `icorr_imu` (`bland_altman`) | agreement of the inertial with the optical opening (C3a). Bland–Altman of IMU-estimated against optical incisal opening per open-close cycle (grey) and participant mean (black), (a) generic model (fitted on the other participants), (b) own model, one x range. Bias and repeated-measures limits of agreement (D7) with participant-cluster bootstrap CI bands and the proportional-bias line (slope [CI] in the note), the angle RMSE (`imu_agreement_cohort`, quaternion) in the caption | `stats_imu.imu_opening_cycles`, `imu_opening_ba`, `imu_agreement_cohort` |
| `timingOverview` | `jnl_timing_overview` (`lead`) | lead of muscle activity over motion (C2). (a) opener and closer activity around the motion onset with the median closer release and digastric rise marked, (b) the opening lead per participant under both onset rules with the shift null of each | panels of `jnl_c2` (§2.2) |
| `tabRequirements` | `table_requirements` (`scope: capacities`, `form: notes`) | design values for a jaw exoskeleton (requirements and reference values, S1), below | `requirements` stage (`stats/requirements.py`, [an07](an07_statistics.md)) |
| `tabCompatibility` | `table_compatibility` (`own`) | per candidate structure how far it would misalign the device at the incisor: hinge at the joint, one compromise axis (best-fit hinge), the generic rotation-translation coupling (coupling, X9) and a passive translation (condyle-point translation, D10), with the count of participants beyond their own in-vivo noise where tested | `requirements`, `stats_kinematics.hinge_noise_tests`, `hinge_noise_summary`, `coupling_summary` |
| `tabDecoding` | `jnl_table_decoding` (`offline_protocols`) | decoding of movement intent in new users (C3b), below | `ml_eval.summary`, `variants_summary` |

**Requirements table** (`table_requirements`). One row per requirement, grouped (workspace,
kinematics, dynamics), columns *Requirement*, *Value*, *Statistic*, and with `form: notes`
the derivation and evidence level (pre-specified test, pre-specified description,
exploratory, post hoc) as notes.
- Capacity rows (design values, E31) give the Harrell–Davis P95 across participants with its
  exact one-sided lower 95 % bound (an order statistic) and the sample maximum. No finite
  upper bound exists at this n, which the table says ("P95 (lower 95 % bound; maximum)").
- `scope: capacities` adds the post hoc envelope rows. The intent-detection rows (both C2
  onset rules with the minimum of 3 usable channel-cycles of the pooled opener channel-cycles
  rule, D15, and their chance-null columns for the window bias, D34, the closer release
  before opening and closing, and the decoding rows) are a table of their own
  (`table_requirements_intent`, release folder). `scope: full` shows every group,
  `scope: conference` the shorter cut.
- The IMU opening agreement is the largest absolute repeated-measures limit of agreement with
  its MOVER interval (own opening model out of sample, D26). Without the `requirements` stage
  the table says so in one row.

**Decoding table** (`jnl_table_decoding`). Rows unseen participant (leave-one-subject-out,
all five feature sets), same participant (blocked within-subject folds, D4) and calibrated
(few-shot, largest k). Columns are the balanced accuracy (BA) median [BCa CI] (`summary`) or
median (IQR), the recall range of the pooled confusion, latency and false activations,
"> IMU" (participants with higher BA than IMU alone in the same protocol), the Holm p of
EMG + IMU against IMU (stored, few-shot computed) and the evidence level. Form
`realtime_protocols` has the simulated real-time rows (feature set × calibration mode,
medians of `ml_online.summary`, release folder).

### 2.2 Additional file 1

| Label | View (form) | Shows | Source |
|---|---|---|---|
| `tabMethods` | `table_methods` | modality, signal, sampling rate, timing quality and processing per stream | config, `qc` |
| `suppTabCompleteness` | `jnl_table_completeness` | completeness and exclusions per participant, recording and analysis | stored coverage tables |
| `envelope` | `req_envelope` | peak opening and closing angular velocity (open-close, free motion) and peak angular acceleration per participant with their P95 design values, and the chance that the sample maximum covers a population quantile against n (dynamic limits X7, sample size of a future study X8) | `requirements`, `stats_kinematics` |
| `suppAxisLocation` | `kin_hinge_axis_location` (`scatter`) | where the best-fit opening axis pierces the sagittal plane relative to the palpated condyle midpoint, per participant (plausible condyles filled, electrode impedance and jaw geometry, D21) | `kinematics.hinge`, `landmarks` |
| `suppCoupling` | `kin_coupling_surface` (`curves`) | anterior condyle-midpoint translation over the opening angle per participant with the generic median, slope and generic-curve miss | `kinematics`, `stats_kinematics.coupling_summary` |
| `tabReference` | `table_reference` | reference values, below | `stats_kinematics.reference_values`, `reliability` |
| `tabReferenceLiterature` | `table_reference_literature` | each reference value the literature reports, cohort mean ± SD next to every verified literature value (mean ± SD, range, n, population, method, source) | `stats_kinematics`, `etc/literature.yaml` |
| `tabGeometry` | `table_geometry` | per-participant jaw geometry summarized over all participants and those with plausible palpated condyles | `kinematics.geometry` |
| `suppImuAgreement` | `imu_agreement` | §3 | `imu.agreement` |
| `activation` | `emg_landscape` (`strip`) | (a) task × muscle median over participants of the task 95th percentile of the normalized envelope, with the participants in whom the muscle is active (activity rule, D19), (b) SNR per muscle (maximal contraction against rest), (c) the reference contraction relative to the largest task activity | `emg.activation`, `qc.emg`, `emg.refs` |
| `tabActivation` | `table_emg_activation` | the numbers behind `activation` as a table | as `activation` |
| `suppSpm` | `emg_spm_sigbar` (`band`) | the pre-specified SPM comparisons (openers against closers in open-close, masseter left against right in chewing) as mean ± SD bands with thin bars over the supra-threshold clusters | `stats_emg.spm` |
| `timing` | `jnl_c2` (`slopegraph`) | (a) open-close opening envelopes (`timing` arrays `ensemble__open_close__opening__{agonist,antagonist}`, dB re −600…−300 ms), median and IQR across participants (group envelopes, X2), (b) slopegraph of the per-participant lead (`timing_spec`, TKEO, first onset and driving burst), diamonds the `timing_cohort` median [BCa CI] with n, excluded by the 3-cycle minimum (`n_excluded_min_cycles`) and Holm p (`p_holm`, confirmatory family of four), (c) specification curve of the 36 detector × mechanical source × rule medians [CI] (metrics `lead_ms`, `lead_omega_ms`, `lead_acc_ms`, `lead_opt_ms`) over the indicator matrix, the pre-specified and the driving-burst TKEO specifications highlighted | `timing`, `stats_timing.timing_spec`, `timing_cohort` |
| `suppWindowNull` | `timing_window_null` | per participant the observed EMG lead, the lead the same detector finds at random burst positions in the same search window (chance null) and their difference | `timing.lead_null`, `stats_timing.timing_null` |
| `decoding` | `jnl_decoding` (`strip`) | (a) per participant BA(EMG + IMU) − BA(IMU), leave-one-subject-out (Holm p from `ml_eval.tests`) and few-shot k = 20/50/100 (`ml_eval.variants`, exact Wilcoxon signed-rank, Holm over k, computed in the view), (b) few-shot BA against calibration seconds (k × 0.05 s), median and IQR (`variants_summary`), (c) per-class recall of the pooled confusion (`confusion__{emg_imu,imu,emg}\|svm`), (d) block permutation importance (`permutation_importance`) | `ml_eval` |
| `suppPermutation` | `ml_permutation` | permutation importance per feature block | `ml_eval.permutation_importance` |
| `robustness` | `jnl_robustness` (`per_outcome`) | one panel per outcome. Standardized specification curve (every non-primary variant of `mio_mm`, the open-close opening lead and the masseter R chewing and digastric R open-close activation, mean paired change against the primary over `sd_between` with a t interval, `variability.spec_values`, `spec_curve`), all against plausible condyles (`stats_kinematics.condyle_sensitivity`, C1 count per subset in the caption) | `variability`, `stats_kinematics`, `uncertainty.hinge_noise` |
| `tabRobustness` | `jnl_table_robustness` (`run_matrix`, `detector: "no"`) | key outcome × sensitivity run: the four C2 leads, the group-envelope closer release, masseter R chewing activation, unseen-participant BA and the C1 above-noise count, primary against run value from `sensitivity/<name>/comparison.parquet` († = the comparison's primary differs from the current analysis), a mark where the conclusion differs (same decision at p < 0.05, Holm where stored, noise count at most one participant below). The `labels_p95` row states the free-motion label floor (D16), identical by construction | comparison files, `labels.label_agreement` |

**Reference values table** (`table_reference`). One row per metric in `REF_ROWS`
(self-paced opening, largest observed opening, opening angle, protrusion, laterotrusion L and
R, opening deviation, condylar path L, peak opening velocity, chewing frequency, definitions in
[an02 §4](an02_frames_and_kinematics.md)). Mean, SD (ddof 1) and BCa CI of the mean from
`stats_kinematics.reference_values` (group `all`), F and M means, Hedges' g (F − M,
exploratory), and ICC(3,1) and MDC95 across the first 8 cycles from
`stats_kinematics.reliability`, matched by `REL_KEY` (task, metric, side).

## 3. Dashboards (viewer *Results* page, exportable like paper items)

| Id | Shows | Source |
|---|---|---|
| `landmark_qc` | hold MAD of the 8 landmarks per participant (heatmap) and condyle–incisor distances against the 70 mm plausibility limit | `kinematics.landmarks`, `anatomy` |
| `qc_emg` | participant × muscle heatmaps of SNR (reference against rest, dB) and masked task samples (%) | `qc.emg` ([an01](an01_cohort_and_quality.md)) |
| `activation_map` | task × muscle heatmap of the cohort median activation (% of max recorded, largest activity recorded, D11) | `stats_emg.activation_cohort` |
| `imu_agreement` | per estimator (quaternion, complementary, tilt) a strip per task of the opening-angle RMSE against optical (log axis) | `imu.agreement` ([an04](an04_imu_processing.md)) |
| `timing_detectors` | opening lead per detector × mechanical source × onset rule (36 variants: first onset, driving burst, driving burst with in-task threshold), per-participant dots | `stats_timing.timing_spec` ([an05](an05_timing_and_onsets.md)) |
| `ml_overview` | unseen-participant BA per model × feature set, chance line | `ml_eval.loso` |
| `emg_spectra` | normalized log PSD per muscle, participants grey, cohort mean ± SD, SPM bars along frequency (frequency content and movement bandwidth, X1) | `emg.spectral`, `stats_emg.spectral_spm` ([an03](an03_emg_processing.md) §5) |
| `spectral_variability` | mean frequency per participant and muscle, between- against within-participant SD of MNF | `emg.spectral`, `stats_emg.spectral_cohort` |
| `movement_bandwidth` | per task the per-participant raw f95 of the IMU angular-velocity power (dots) and the median optical-confirmed f95 over non-noise-limited participants (square) (movement bandwidth, D12) | `imu.bandwidth` ([an04](an04_imu_processing.md) §6) |
| `timing_ensemble` | per phase (open-close, chewing), opening and closing, per-participant median envelopes of agonists and antagonists around the mechanical onset (dB re −600…−300 ms), median of participants, event medians in the note | `timing.ensemble` + arrays ([an05](an05_timing_and_onsets.md) §3.1) |

`emg_spectra` and `spectral_variability` (chewing, open-close, MVC closing) and
`timing_ensemble` (open-close, chewing) take a `phase` parameter, the rest are cohort-level.

## 4. Result views by domain (Results page)

Every stored analysis output is shown by at least one view. `tests/test_view_coverage.py`
builds all views (every declared phase, perspective and picker value) on the synthetic study
and fails on a stored table or array family that no view reads (inputs of other stages are
listed with their reason in `check/coverage.py:INTERNAL`). Modules are discovered
automatically ([an08 §7](an08_results_api_and_export.md#7-view-registry-and-perspectives)),
and the ids below are the export names. The registry holds about 600 views (56 paper,
22 data, the rest dashboards including one complete table view per stored table).

| Domain (Results section) | Module | Views (pickers / phases in brackets) |
|---|---|---|
| Paper | `paper.py`, `paper_icorr.py`, `paper_journal.py`, `paper_combined.py`, `paper_dataset.py`, `paper_c2e.py`, `kin_r8.py`, `additional_af4.py`, `paper_ga.py`, `power_j27.py`, `hardware.py` | the items of §2 and §5, `c2e_sequence` (form), `c2e_locking` (form), `c2e_table` (§6), the hardware parts views, the graphical-abstract items |
| Kinematics | `results_kinematics.py`, `frequency.py`, `kin_r8.py` | `kin_summary` (metric), `kin_anatomy` (column) + `_table`, `kin_opening_model`, `kin_coupling` (pid), `kin_coupling_cohort`, `kin_hinge_frames` (pid), `kin_theta_raw` (pid, phase), `kin_fha_cohort`, `kin_condyle_sensitivity`, `kin_norms` + `_table`, `kin_influence`, `kin_subjects` (metric), `kin_reliability`, `kin_hinge_summary`, `kin_phase_portrait`, `chewing_rate` |
| EMG, time domain | `results_emg.py`, `emg_r8.py`, dashboards | `emg_activation` (phase), `emg_cycles` (phase: per-cycle means, profiles, CCI), `emg_refs` + `_table` (reference provenance), `emg_mask_sensitivity` (phase: cycles kept and activation under the low-frequency artifact flag, D14, against the rule that excludes samples), `emg_envelope` (pid, phase, units `uv` = µV / `norm` = % of max recorded), `emg_indices`, `emg_rest_activity`, `emg_cci`, `emg_activation_lmm`, `emg_spm` (test) + `emg_spm_table`, `emg_varratio`, dashboard `activation_map` |
| EMG, frequency domain | `frequency.py`, dashboards | `emg_psd` (pid, phase: stored Welch PSD per muscle, mains harmonics marked), `emg_spectral_descriptors` (phase: MNF/MDF strips, band-share heatmap), `emg_spectral_spm` (L-vs-R SPM{t} along frequency, participants ANOVA), `emg_spectral_cohort` (+ `_table`), `emg_mask_validation` (low-frequency-flagged against clean windows), `emg_mains` (line frequency, mains share raw → clean, rest RMS), dashboards `emg_spectra` (phase), `spectral_variability` (phase) |
| Camera-free (IMU domain) | `camerafree.py` | `cf_ladder`, `cf_opening_ladder`, `cf_drift` (pid), `cf_incisor_axes`, `cf_traces` (pid), `cf_table_results`, `cf_decomposition`, `cf_table_oracle`, `cf_oracle_tasks` (estimator) (§6) |
| IMU | `frequency.py`, `results_qc.py`, dashboards | `imu_spectra` (pid, phase: angular-velocity PSD with f50/f95/f99/f95_coh, coherence C′ with the 0.5 threshold and the coherent band), `imu_calibration`, `imu_cycles` (task), `imu_quasi_static` (pid, phase), dashboards `movement_bandwidth`, `imu_agreement` |
| Timing and intent cues | `results_timing.py`, `results_online.py`, `paper_c2e.py`, `timing_j18.py`, dashboards | `c2e_cycles` (phase, lead source), `c2e_release` (phase) (§6), `timing_onsets` (phase, detector, rule), `timing_release` (phase: causal closer-release detector per cycle), `timing_release_sweep` (phase: drop × hold), `timing_usability`, `timing_cohort` (phase) + `timing_cohort_table` (phase), `online_release` (the detector on the causal stream against offline, per participant, [ml08](../ml/ml08_online.md)), dashboards `timing_detectors`, `timing_ensemble` (phase) |
| Uncertainty | `results_kinematics.py` | `unc_null` (pid: H0 histograms with the observed residual), `unc_ci` (bootstrap CIs), `unc_hinge_noise` |
| Variability and sensitivity | `results_kinematics.py`, `results_sensitivity.py` | `var_spec_values` (outcome), `var_cycles_needed`, `var_protocol`, `var_spec_curve`, `sensitivity_changes` (variant, table, column: the up to 25 values with the largest relative change), `sensitivity_table` (variant, table: every compared value, first 400), both from `sensitivity/<variant>/comparison.parquet` ([an08 §1](an08_results_api_and_export.md#1-run-api-biomechpipeline)), pseudonyms only |
| Quality control | `results_qc.py`, `results_pipeline.py`, `paper_dataset.py`, `acquisition_j14.py`, dashboards | `pipeline_coverage` (participants per cohort statistic), `emg_opener_detectability`, `emg_impedance`, `kin_hinge_axis_location`, `qc_heatmap_emg\|emg_check\|imu\|optical\|phases\|sessions` (column), `qc_overview`, `qc_emg_flags`, `qc_demographics` (aggregate only), `qc_validation`, dashboards `landmark_qc`, `qc_emg` |
| Intent decoding | `results_ml.py`, `results_qc.py`, `results_online.py`, dashboards | `ml_confusion` (config), `ml_timeline` (pid, fset: true against decoded class over time), `ml_summary` (metric), `ml_permutation`, `ml_variants` (few-shot, late fusion, reduced EMG), `ml_ablation` (decoding without one muscle group), `ml_fusion`, `ml_tests`, `ml_generalization`, `ml_windows_table`, `labels_timeline` (pid, phase), `labels_counts` (phase), `labels_rule_agreement`, simulated real time: `online_accuracy` (stream BA, latency, false activations per feature set × calibration mode), `online_timeline` (pid), `online_compute` (time per 20-ms chunk, real-time factor), `online_feature_deviation` (stream against offline window features), dashboard `ml_overview` |
| Recorded data | `data.py` | the 22 `data_*` views of the data atlas ([an10](an10_data_atlas.md)) |
| System validation | `validation.py`, `validation_*.py` | the `val_*` views of the systems study (about 90), listed in [an14 §12](an14_system_validation.md#12-views) |
| Result tables | `tables.py` | one complete table view per stored stage table declared in `etc/tables.yaml` (`tab_<stage>__<table>`: every column, reader headers and cells, redaction, [an12](an12_output_check.md) *Completeness*), e.g. `tab_labels_check__kappa` for the label validity check ([an05](an05_timing_and_onsets.md) §4.1) |

Phases in brackets are expanded by `export` and `check-outputs` over the view's declared
`phases`, pickers (`choices`) over every value (`registry.expand_phases`). Labels and units
come from `etc/catalog.yaml`. Columns without an entry get a label from their words and the
unit from their suffix (`catalog.guess`: `_mm`, `_deg`, `_hz`, `_ms`, `_uv`, `_dps`, `_pct`, …).

## 5. Paper views not printed by a current paper

These paper-kind views stay registered (Results page, `export --all`), and several are
building blocks of the printed items. The former sets `paper_icorr.yaml` and
`paper_journal.yaml` that used them were removed.

| View | Shows (default form) |
|---|---|
| `fig_kinematics` | (a) sagittal incisal path relative to the cycle start (`align=path`), participant means grey and the cohort centre, (b) helical-axis migration per participant from the median pierce point of the early steps (θ ≤ 10°) to that of the later steps ([an02 §5](an02_frames_and_kinematics.md)), (c) RMS incisal residual of `hinge_tmj`, `hinge_fit`, `rot_trans` against the range of the in-vivo noise-only P99, (d) anterior condyle-midpoint displacement over the opening angle. Panels (a, b) feed `icorr_hinge` |
| `fig_emg_timing` | (a) opening angle over the open-close cycle, (b) opener and closer activation per cycle (normalized to the cycle's maximum) with the SPM clusters of the openers-against-closers test, (c) EMG events before motion onset (first onset, driving burst, group envelopes, causal release and margin) per participant |
| `fig_wearable` | (a) Bland–Altman of IMU against optical opening, (b) BA per feature set unseen against same participant (chance 1/7), (c) row-normalized confusion of the SVM with EMG + IMU features |
| `fig_variability` | (a) processing spread over between-subject SD of the specification curve (`SPEC_NAMES`), (b) pointwise between-over-within variance ratio along the cycle (variability and robustness of the data, S2) |
| `jnl_requirements` (`panels`, `ecdf`, `budget`) | per-participant ranges with P95 [CI] and the latency budget on one ms axis (group-envelope closer release, causal decision, C2 lead under both rules, offline and stream decoder latency) |
| `jnl_x3` | the causal closer-release detector (X3, exploratory). Detected against chance per participant, anticipation and false releases of the offline replay and the stream (`ml_online.release`), and detected − chance against false releases over the drop × hold sweep. Release folder |
| `jnl_online` | decoding in simulated real time (X4, exploratory, `ml_online`). Stream BA per participant per feature set × calibration mode with the offline median, ECDF of the latency of every detected onset, false activations at rest, compute per 20-ms chunk. Release folder |
| `jnl_timing_cues`, `jnl_sensing`, `jnl_h2_power`, `table_requirements_intent`, `table_label_kappa` and the other supplement items of `paper_dataset.yaml` | items of the release folder (§1) or not used since the 2026-11 compression rounds (marked as comments in the set) |

The thin journal blocks (`views.blocks`: `strip_mark`, `ecdf` + `ecdf_steps`, `slopegraph`,
`paired_forest`, `spec_curve`) are tested in `tests/test_r4_journal_blocks.py` (blocks fast,
every `jnl_*` view on the synthetic study for the IEEE and Springer venues slow). The views
read stored tables and compute medians and IQRs of participant values only. The one exception
is the few-shot EMG + IMU against IMU test in `jnl_decoding` (exact Wilcoxon signed-rank with
Holm over the calibration amounts), which `ml_eval` does not store.

## 6. C2-E and camera-free views

**Order of muscle and motion events** (C2-E, `viz/views/paper_c2e.py`, post hoc,
[an05 §3.3](an05_timing_and_onsets.md)). Stored results only (`timing:c2e_null`,
`c2e_cycles`, `c2e_release`, `coupling`, `stats_timing:c2e_cohort`). A participant enters a
cohort row with at least `min_usable` usable channel-cycles, as in the tests. The motion
events are the angular-velocity onsets t_ω. On a time axis an EMG event lies at −lead
(negative = before the motion event). The cohort median CI is the BCa routine of the stats
stages, and no test is computed in a view.

| Id | Kind | Shows |
|---|---|---|
| `c2e_sequence` | paper | the event sequence per task (closer release before the opening onset, opening onset at 0, digastric onset, closing onset and the closer onset before it), every participant as a dot, the cohort median with its BCa CI. Forms `timeline` (one axis from the opening onset, the closing onset at each participant's median opening duration), `aligned` (each EMG event against its own motion onset), `raincloud` |
| `c2e_locking` | paper | (a) locking of the closers before closing (both tasks pooled), each participant's lead IQR against the median IQR of its circular-shift surrogates, (b) the EMG-to-acceleration lag per task (coupling measure), residualised and raw. Forms `dumbbell`, `slopegraph`. Release folder |
| `c2e_table` | paper table | the rows of `stats_timing:c2e_cohort`: closers lead closing (H1), the two gated release hypotheses, the supporting block, the structure rows (descriptive, cohort p withheld) and the decision. Release folder |
| `c2e_cycles` | dashboard | every channel-cycle lead per participant (task, lead source picker) |
| `c2e_release` | dashboard | every cycle's closer release and the release depth against the surrogates |

Captions state the temporal-order wording ("precedes … within the cycle") and the post hoc
evidence level.

**Tracking the jaw without cameras** (`viz/views/camerafree.py`, dataset group, domain IMU,
tables `camerafree:*` and `camerafree_cohort:*`, [an04 §7](an04_imu_processing.md)). The
estimator steps remove the cameras step by step: E1 in-take fit, E2a and E2b mountings
calibrated once with optical or IMU heading, E3b resets at every detected rest pose, E4own and
E4gen translation from the participant's own or a generic model. The ICORR paper prints the
first six items below (forms as in `paper_camerafree.yaml`), the JNER release folder the
same views in the dataset set.

| Id | ICORR label | Shows |
|---|---|---|
| `cf_opening_ladder` | `cfLadder` (`rows`, causal steps only) | opening-angle RMSE against the optics per participant and step (median over the scored tasks), cohort median with 95 % BCa CI, the 1.2° bound |
| `cf_decomposition` | `suppCfDecomposition` | error decomposition: incisor RMSE per task of the oracle combinations next to E4own (optical rotation + own model gives the translation-model error alone, camera-free rotation + optical translation the rotation-induced error alone, the task-conditioned model, the full E4own), participants and cohort median with BCa CI, the 2 mm bound for orientation |
| `cf_table_results` | `tabCameraFree` | per step the cohort median opening and incisor RMSE with BCa CI and the verdict against the bound in the same cell, and the paired contrast to the step it builds on (Hodges–Lehmann with exact CI, exact Wilcoxon p, Holm within the family) |
| `cf_table_oracle` | `suppTabCfOracle` (`rows: groups`) | per task group the cohort median (BCa CI) of the incisor RMSE of the oracle combinations and E4own, with the paired contrasts (rotation-induced − model error, task model − own model) |
| `cf_drift` | `suppCfDrift` | E2 against E3 opening error over the take (pid), drift since the reference and resets at the anchors |
| `cf_incisor_axes` | `suppCfAxes` | translation, incisor error per axis and step |
| `cf_ladder` | | which camera data each step uses |
| `cf_traces` | | estimates against the optics over the take (pid) |
| `cf_oracle_tasks` | | participant × task heatmap of one oracle combination (estimator picker) |

The systems-paper counterparts (`val_camerafree`, `val_table_camerafree` for the
camera-free estimators on the comparison takes, `val_hinge`, `val_table_hinge` for the hinge
models on Qualisys, `val_budget`, `val_table_budget`, `val_table_marking_gap` for the error
budget, `val_emg_side`, `val_table_emg_side` for the digastric side check) are described in
[an14 §12](an14_system_validation.md).

## See also

- [an08](an08_results_api_and_export.md): export, paper sets, numbers and `paper-sync`.
- [an11](an11_animation.md): the supplementary videos.
- [an12](an12_output_check.md): the checks every paper item passes.
- [an14](an14_system_validation.md): the systems-paper views.
- [README](README.md): the glossary of codes.

<!-- docs-reviewed: 2026-12-17 -->
