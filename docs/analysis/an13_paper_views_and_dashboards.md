<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an13 — Paper figures, tables and dashboards

Use this page to find out what a figure or table of the papers shows, how to read it, and which
stored result it comes from. It also lists the dashboards of the viewer. Each figure and table is
called an item. The papers, the viewer and the checks all draw an item with the same code.

**At a glance**

| You want to | Look at |
|---|---|
| read a figure (dots, diamonds, bands) | [How to read the items](#how-to-read-the-items) |
| know which paper prints what, and from which results | §1 |
| look up an item of the dataset paper (JNER) | §2 |
| look up an item of the camera-free paper (ICORR) | §6 |
| look up an item of the systems paper (IEEE Sensors) | [an14](an14_system_validation.md) |
| browse everything else | §3 and §4, or the [viewer](an09_viewer.md) |
| export items yourself | [an08 §4](an08_results_api_and_export.md#4-figure-and-table-export-biomechviz) |

## How to read the items

Every participant counts once. Movement cycles are first summarized per participant, and only
these participant values enter the statistics. This avoids treating many cycles of one person as
independent evidence.

| Mark | Meaning |
|---|---|
| Dot | one participant |
| Diamond | median over the participants |
| Error bar | 95 % confidence interval of the median, the range that plausibly holds the true median |
| Light band | spread of the participants, standard deviation or middle half |
| Darker band | 95 % confidence interval of the mean or median curve |
| Grey | context, for example single participants or cycles |
| Bar above a curve | part of the movement where two curves differ (SPM test) |

- **Design value (P95).** The value that 95 % of people stay below, estimated from the
  participants. With 13 adults it is uncertain, so the tables also give a lower 95 % bound and the
  largest value seen.
- **Noise-only value (P99).** The error that measurement noise alone stays below in 99 of 100
  cases. Noise alone rarely explains a larger error.
- **Balanced accuracy (BA).** The share of correct decisions, averaged over the movement classes.
  Chance is 1/7 with seven classes.
- **Evidence level.** Captions state whether a result was planned before the analysis
  (pre-specified), added later (post hoc) or is exploratory.

Bootstrap intervals use the seed and method of the statistics stages ([an07](an07_statistics.md)).
The curve bands use 2000 resamples of the participants.

## 1. Paper sets and what each paper uses

A paper set is a file that lists the items of a paper and the frozen results (snapshot) they come
from.

| Paper | Paper set | Snapshot | Format |
|---|---|---|---|
| JNER (dataset paper) | `experiments/dataset_study/paper_dataset.yaml` | `r25a`, 13 adults | Springer |
| ICORR (camera-free paper) | `experiments/dataset_study/paper_camerafree.yaml` | `r25a`, 13 adults | IEEE, text at least 8 pt |
| IEEE Sensors (systems paper) | `experiments/jtsmm_validation/paper_systems.yaml` | `v23`, 2 participants | IEEE |
| Sensors graphical abstract | `paper_sensors_ga.yaml` in both studies | `r25a` and `v23` | IEEE |

**Population.** The dataset papers report 13 adults. The analysis of record, snapshot `r25`, keeps
all 14 participants. The 14th was recorded outside the protocol and enters the papers only through
the robustness items.

**Older snapshots.** Those of submitted and revised versions stay listed under `submitted:`, so
they cannot be deleted. Use `--snapshot live` to read the current results instead.

A paper set holds more items than its paper prints. The printed items, by their LaTeX label:

| Paper, part | Figures | Tables |
|---|---|---|
| JNER main text | `setup`, `requirements`, `hinge`, `imu`, `timingOverview` | `tabRequirements`, `tabCompatibility`, `tabDecoding` |
| JNER Additional file 1 | eleven, see §2.2 | seven, see §2.2 |
| ICORR | `cfLadder`, `suppCfDrift`, `suppCfAxes`, `suppCfDecomposition` | `tabCameraFree`, `suppTabCfOracle` |
| IEEE Sensors | the `val…` items ([an14](an14_system_validation.md)) | the `valTable…` items |

- JNER also ships seven videos ([an11 §4.5](an11_animation.md#45-videos-the-papers-ship)), two
  interactive 3-D files and one CSV file with the workspace envelope.
- The other items of the dataset set are published as PDF and CSV in the
  [supplementary results](../../experiments/dataset_study/supplementary_results/README.md). This
  page calls them the release folder.
- The systems paper reports both participants separately and their mean, because two people allow
  no statement about a population.

## 2. Items of the dataset paper (JNER)

The paper asks three questions. What must a jaw exoskeleton do (A)? Which wearable signals carry
the motion (B)? When can the device know what the user intends (C)?

### 2.1 Main text

| Label | Shows | Source |
|---|---|---|
| `setup` | protocol and an excerpt with all signals on one time axis | `qc.phases` |
| `requirements` | reach of the lower incisor per participant with the design box, peak speed and bandwidth | `requirements`, `stats_kinematics` |
| `hinge` | why a fixed hinge does not fit the jaw | `kinematics.hinge`, `stats_kinematics` |
| `imu` | agreement of the opening from the IMU with the optical opening | `stats_imu` |
| `timingOverview` | how far muscle activity precedes the motion | `timing`, `stats_timing` |
| `tabRequirements` | design values for a jaw exoskeleton | `requirements` |
| `tabCompatibility` | misalignment at the incisor per joint structure of the device | `requirements`, `stats_kinematics` |
| `tabDecoding` | decoding of movement intent | `ml_eval` |

**`setup`.** The excerpt shows raw EMG, its spectrum, envelopes, the opening angle and the intent
label with the decoder decisions. It comes from a participant with all EMG channels usable whose
opening is closest to the cohort median.

**`hinge`.** The jaw turns and slides at the same time, so one fixed axis cannot follow it. The
figure tests two axes, the best-fitting one and one through the condyles found by touch.

- Panel (a) compares the measured incisor path with the arcs of both hinges, (b) shows how far
  the condyle slides during opening.
- Panel (c) compares the remaining error at the incisor with the noise-only P99 of the
  participant, (d) gives the condyle travel with its design value.

**`imu`.** This is a Bland–Altman plot. It shows the difference between both methods against their
mean. The centre line is the bias, and the outer lines (limits of agreement) hold about 95 % of
the differences. Panel (a) uses a model fitted on the other participants, panel (b) the
participant's own model.

**`timingOverview`.** Panel (a) shows opener and closer activity around the start of motion. Panel
(b) shows the lead per participant for both onset rules, next to the lead that chance alone gives
([an05](an05_timing_and_onsets.md)).

**`tabRequirements`.** One row per requirement, in the groups workspace, kinematics and dynamics.

- The design value is the P95 by the Harrell–Davis estimate, with an exact one-sided lower 95 %
  bound and the maximum. No finite upper bound exists for so few participants
  ([an07](an07_statistics.md)).
- The IMU row gives the largest limit of agreement of the opening with its interval.
- Requirements for detecting intent are in a separate table of the release folder
  (`table_requirements_intent`).

**`tabCompatibility`.** It compares a hinge at the joint, a best-fitting hinge, a coupled rotation
and translation, and a device that lets the joint slide freely. Where tested, it counts the
participants whose error exceeds their own noise.

**`tabDecoding`.** Three cases are compared.

| Case | Training data |
|---|---|
| Unseen participant | all other participants |
| Same participant | other time blocks of the same person |
| Calibrated | other participants plus a few examples of the new user |

The columns give balanced accuracy, recall range over the classes, latency, false activations, and
the comparison of EMG + IMU with the IMU alone (Holm-corrected p).

### 2.2 Additional file 1

| Label | View | Shows | Source |
|---|---|---|---|
| `tabMethods` | `table_methods` | signals, sampling rates, timing quality and processing | configuration, `qc` |
| `suppTabCompleteness` | `jnl_table_completeness` | what was complete or excluded per participant | coverage tables |
| `envelope` | `req_envelope` | peak speed and acceleration, and how sample size limits the maximum | `requirements` |
| `suppAxisLocation` | `kin_hinge_axis_location` | position of the best-fitting axis relative to the condyles | `kinematics.hinge` |
| `suppCoupling` | `kin_coupling_surface` | condyle translation against opening angle | `kinematics` |
| `tabReference` | `table_reference` | reference values with sex difference and reliability | `stats_kinematics` |
| `tabReferenceLiterature` | `table_reference_literature` | the same values next to published ones | `etc/literature.yaml` |
| `tabGeometry` | `table_geometry` | jaw dimensions | `kinematics.geometry` |
| `suppImuAgreement` | `imu_agreement` | error of the opening angle for three IMU estimators | `imu.agreement` |
| `activation` | `emg_landscape` | muscle activity per task, signal-to-noise ratio, reference contraction | `emg`, `qc.emg` |
| `tabActivation` | `table_emg_activation` | the numbers behind `activation` | as above |
| `suppSpm` | `emg_spm_sigbar` | openers against closers, left against right masseter | `stats_emg.spm` |
| `timing` | `jnl_c2` | lead of muscle activity in detail | `timing`, `stats_timing` |
| `suppWindowNull` | `timing_window_null` | measured lead against the lead of random bursts | `timing.lead_null` |
| `decoding` | `jnl_decoding` | decoding per participant, calibration time and class | `ml_eval` |
| `suppPermutation` | `ml_permutation` | which features the decoder relies on | `ml_eval` |
| `robustness` | `jnl_robustness` | change of each outcome under other analysis choices | `variability` |
| `tabRobustness` | `jnl_table_robustness` | key outcomes in every sensitivity run | `sensitivity/` |

- **Reference values** give mean, SD and a confidence interval, the difference between women and
  men (Hedges' g, exploratory), and two reliability measures from the first eight cycles. ICC(3,1)
  states how well cycles agree. MDC95 is the smallest change that exceeds measurement variation.
  Definitions of the metrics are in [an02](an02_frames_and_kinematics.md).
- **`timing`** repeats the lead with 36 combinations of detector, motion signal and onset rule.
  This shows how much the result depends on the method. Participants need at least three usable
  cycles.
- **`decoding`** computes one test in the view itself, EMG + IMU against IMU after calibration
  (exact Wilcoxon signed-rank test, Holm-corrected). All other statistics are stored results.
- **`tabRobustness`** marks a run where the conclusion changes. A dagger (†) marks a comparison
  whose primary values differ from the current analysis.

## 3. Dashboards (viewer *Results* page, exportable like paper items)

Dashboards give a quick overview while you work with the data.

| Id | Shows | Method |
|---|---|---|
| `landmark_qc` | steadiness of the eight landmark holds, distances against a 70 mm plausibility limit | [an02](an02_frames_and_kinematics.md) |
| `qc_emg` | signal-to-noise ratio and share of masked samples per muscle | [an01](an01_cohort_and_quality.md) |
| `activation_map` | median activation per task and muscle, in % of the largest recorded activity | [an03](an03_emg_processing.md) |
| `emg_spectra`, `spectral_variability` | frequency content of the EMG, within and between participants | [an03](an03_emg_processing.md) |
| `imu_agreement` | opening-angle error of three IMU estimators per task | [an04](an04_imu_processing.md) |
| `movement_bandwidth` | highest frequency the movement contains, per task | [an04](an04_imu_processing.md) |
| `timing_detectors` | opening lead for all 36 method combinations | [an05](an05_timing_and_onsets.md) |
| `timing_ensemble` | muscle envelopes around the start of motion | [an05](an05_timing_and_onsets.md) |
| `ml_overview` | decoding of unseen participants per model and feature set | [an05](an05_timing_and_onsets.md) |

## 4. Result views by domain (Results page)

Every stored result is shown by at least one view. A test builds all views on the synthetic study,
with every parameter value, and fails when a stored table or array is not read by any of them. The
*Results* page of the viewer lists the views by domain, and you can search them there.

| Domain | Shows | Id prefix |
|---|---|---|
| Paper | items of §2, §5 and §6, hardware parts, graphical abstract | `icorr_`, `jnl_`, `table_`, `fig_`, `c2e_`, `hw_` |
| Kinematics | landmarks, hinge fits, condyle coupling, helical axes, norms, reliability | `kin_` |
| EMG, time domain | activation, cycles, reference contractions, masking, SPM tests | `emg_` |
| EMG, frequency domain | power spectra, mean and median frequency, mains hum | `emg_` |
| IMU | calibration, cycles, spectra, tracking without cameras | `imu_`, `cf_` |
| Timing and intent cues | onsets, closer release, order of events, live release detector | `timing_`, `c2e_`, `online_release` |
| Uncertainty | noise-only distributions, bootstrap intervals | `unc_` |
| Variability and sensitivity | specification curves, cycles needed, sensitivity runs | `var_`, `sensitivity_` |
| Quality control | recording quality, impedance, participants per statistic | `qc_`, `pipeline_coverage` |
| Intent decoding | confusion, timelines, calibration, fusion, labels, simulated real time | `ml_`, `labels_`, `online_` |
| Recorded data | the data atlas ([an10](an10_data_atlas.md)) | `data_` |
| System validation | comparison with Qualisys and Delsys ([an14](an14_system_validation.md)) | `val_` |
| Result tables | one complete table per stored table | `tab_<stage>__<table>` |

Labels and units come from the catalog ([an08 §3](an08_results_api_and_export.md)). How to add a
view is explained in [an08 §8](an08_results_api_and_export.md).

## 5. Paper views not printed by a current paper

These views remain available on the *Results* page, and some provide panels of the printed items.

| View | Shows |
|---|---|
| `fig_kinematics` | incisor path, shift of the helical axis, error of three hinge models, condyle travel |
| `fig_emg_timing` | opening angle, opener and closer activity, EMG events before motion |
| `fig_wearable` | IMU agreement, decoding accuracy, confusion matrix |
| `fig_variability` | effect of processing choices against differences between people |
| `jnl_x3` (release folder) | closer-release detector against chance, with false releases |
| `jnl_online` (release folder) | decoding in simulated real time, with latency and computing time |

## 6. C2-E and camera-free views

**Order of muscle and motion events** (C2-E, post hoc, [an05 §3.3](an05_timing_and_onsets.md)).
These views ask which comes first in a cycle, the release of the closing muscles, the motion or
the opening muscles. On their time axes, negative values lie before the motion event.

| Id | Shows |
|---|---|
| `c2e_sequence` | events per task on one axis, participants and cohort median |
| `c2e_locking` | how tightly the closers are tied to the closing motion, against shifted data |
| `c2e_table` | the tested hypotheses and the decision |
| `c2e_cycles`, `c2e_release` | the same per cycle, as dashboards |

**Tracking the jaw without cameras** ([an04 §7](an04_imu_processing.md)). The method removes the
cameras step by step, and each step shows what is lost. The ICORR paper prints the first six items.

| Step | What replaces the cameras |
|---|---|
| E1 | the IMU mounting is fitted within the take |
| E2a, E2b | the mounting is calibrated once, with the heading from optics or from the IMU |
| E3b | drift is reset at every detected rest pose |
| E4own, E4gen | translation comes from the participant's own or a generic model |

| Id | ICORR label | Shows |
|---|---|---|
| `cf_opening_ladder` | `cfLadder` | error of the opening angle per step, with the 1.2° bound |
| `cf_table_results` | `tabCameraFree` | errors per step, verdict against the bound, test against the step before |
| `cf_drift` | `suppCfDrift` | drift over a take with and without resets |
| `cf_incisor_axes` | `suppCfAxes` | incisor error per axis and translation model |
| `cf_decomposition` | `suppCfDecomposition` | how much of the incisor error comes from rotation and how much from the model |
| `cf_table_oracle` | `suppTabCfOracle` | the same as a table per task group |
| `cf_ladder` | | which camera data each step uses |
| `cf_traces` | | estimates against the optics over a take |
| `cf_oracle_tasks` | | error per participant and task |

The error decomposition replaces one part of the estimate by the optical measurement. The error
that remains then belongs to the other part. These results explain the error and are never
camera-free results themselves.

## Where it is in the code

Paths are relative to `software/biomech/biomech/`.

| Topic | File |
|---|---|
| Paper items | `viz/views/paper*.py`, `viz/views/kin_r8.py` |
| Camera-free and event-order items | `viz/views/camerafree.py`, `viz/views/paper_c2e.py` |
| Dashboards, result views | `viz/views/dashboards.py`, `viz/views/results_*.py` |
| Systems-paper items | `viz/views/validation*.py` |
| Shared panels | `viz/views/blocks.py` |
| Written captions | `captions_*.yaml` next to the paper sets |

## See also

- [an08](an08_results_api_and_export.md): export, paper sets and numbers.
- [an07](an07_statistics.md): the statistical methods.
- [an12](an12_output_check.md): the checks every paper item passes.
- [an14](an14_system_validation.md): the items of the systems paper.
- [README](README.md): the glossary of codes.

<!-- docs-reviewed: 2026-12-30 -->
