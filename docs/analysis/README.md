<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Offline analysis (`biomech`)

These pages explain how recorded JTS-MM sessions become study results, figures and videos. New
here? Read [the theory in plain words](../05_theory.md), follow the
[quick start](#1-quick-start-the-recorded-data-of-the-dataset-study) and continue with an01 to an07.
Short codes such as C2 or D14 are explained in the [glossary](#glossary-of-codes).

Two studies use the analysis. Each has a frozen plan and a log of every later change.

| Study | Paper | Plan and changes |
|---|---|---|
| [Dataset study](../../experiments/dataset_study/README.md) | JNER and ICORR | [plan](../../experiments/dataset_study/analysis_plan.md), [change log](../../experiments/dataset_study/change_log.md) |
| [Validation study](../../experiments/jtsmm_validation/README.md) | IEEE Sensors | [plan](../../experiments/jtsmm_validation/analysis_plan.md), [change log](../../experiments/jtsmm_validation/change_log.md) |

## Pages

**Methods**

| Page | What it explains |
|---|---|
| [an01](an01_cohort_and_quality.md) | who was recorded, data quality, electrode impedance |
| [an02](an02_frames_and_kinematics.md) | frames, landmarks, cycles, hinge models |
| [an03](an03_emg_processing.md) | muscle activity (sEMG), from cleaning to normalized activation |
| [an04](an04_imu_processing.md) | inertial sensors (IMU), jaw opening and tracking without cameras |
| [an05](an05_timing_and_onsets.md) | onsets, lead of muscle activity, intent labels, decoding |
| [an06](an06_uncertainty_and_validation.md) | measurement noise and error budget |
| [an07](an07_statistics.md) | every statistical procedure |
| [an14](an14_system_validation.md) | validation against Qualisys and Delsys |
| [an20](an20_acquisition_quality.md) | frame drops, clocks and stereo calibration of the recordings |
| [Seed inventory](j33_b7_seed_inventory.md) | the random seeds and the numbers they feed |

**Tools**

| Page | What it explains |
|---|---|
| [an08](an08_results_api_and_export.md) | running, stored results, export, all commands |
| [an09](an09_viewer.md) | the viewer in the browser |
| [an10](an10_data_atlas.md) | plots of the recorded data, participant report |
| [an11](an11_animation.md) | synchronized videos |
| [an12](an12_output_check.md) | checking every output before it goes into a paper |
| [an13](an13_paper_views_and_dashboards.md) | what each paper figure and table shows |

## 1. Quick start (the recorded data of the dataset study)

You need Python 3.10 or newer and a copy of this repository. Paper exports and compiled reports also
need LuaLaTeX, and videos need ffmpeg and ffprobe. No recordings are needed for the first try.

1. **Create the environment.** Run this once in the repository root.

   ```bash
   python -m venv software/jtsmm/.venv
   . software/jtsmm/.venv/bin/activate
   ```

2. **Install all four packages.** Leaving one out changes the code hash, and the frozen results are
   then refused as stale.

   ```bash
   pip install -e "software/jtsmm[analysis,dev]" -e "software/biomech[all,dev]" \
       -e "software/ml[dev]" -e "software/optical[dev]"
   ```

3. **Check the installation.** `biomech stages` prints the list of analysis stages, starting with
   `qc`. If the command is not found, activate the environment again as in step 1.
4. **Run the example.** It creates four synthetic participants with a known truth and runs every
   stage. The last lines are `run …: 0 failed` and the command for the viewer.

   ```bash
   biomech synth --out /tmp/jtsmm_synth
   ```

5. **Look at the results.** Start the viewer and open http://127.0.0.1:8060 in a browser.

   ```bash
   biomech view --config /tmp/jtsmm_synth/study.yaml
   ```

**With recordings**, put the sessions into `data/pilot_study/jtsmm_data/` or name another folder
with `--data-dir` or `$JTSMM_DATA_DIR`. Results go to `data/analysis/icorr2027/`. Git ignores
both folders.

| Step | `make -C experiments/dataset_study …` | `biomech …` with `--config <study.yaml>` |
|---|---|---|
| Check the participant list | `check` | `cohort check` |
| Run everything (about 40 min the first time) | `all` | `run -j 6` |
| See what is up to date | `status` | `status` |
| Run one stage for one participant | | `run --stage timing --subject s03` |
| Print a table | | `show stats_timing timing_cohort` |
| Explain a stored column | | `describe` |
| Open the viewer | `view` | `view` |
| Export every plot | `export-all` | `export --all` |
| Write a participant report | | `report --pid s01 --compile` |
| Render a video | `video PID=s03 PHASE=chewing` | `animate --pid s03 --phase chewing` |
| Check every output | `check-all` | `check-outputs` |

The full command list is in [an08 §6](an08_results_api_and_export.md#6-command-reference-biomech).

> [!WARNING]
> Participant reports and videos rendered with `--with-camera` show the participant's face. Never
> commit or share them.

<a id="data-availability"></a>

### Data availability

The recordings are not in the repository. The authors send the JTS-MM dataset package on request.

- It holds the pseudonymized takes of 13 adults (`P01` to `P13`), each with a motion take and a
  take of maximal voluntary contractions (MVC). The signals are sEMG, both IMUs and the tag poses.
- It also holds the optical reference of the jaw motion, the IMU mounting calibrations and the
  recordings of the validation study.
- It comes with its own documentation and a small Python reader, and works without this repository.
- It has no camera images, no per-person demographics and no recording dates.

The pipeline on this page needs the raw recorder sessions, which are not shared. Without them,
use the synthetic study above and compare the published numbers with the
`supplementary_results/` of each study ([`experiments/`](../../experiments/README.md)).

### 1.1 From the data to a paper figure

Paper figures read a frozen copy of the results (a snapshot), not the live results. The dataset
papers report 13 adults, so their snapshot comes from the run `reporting_population`. `make all`
creates neither this run nor the snapshot.

```bash
make -C experiments/dataset_study all                                  # all 14 participants
biomech sensitivity --config experiments/dataset_study/study.yaml reporting_population -j 6
biomech snapshot --config experiments/dataset_study/study.yaml --variant reporting_population r25a
make -C experiments/dataset_study paper-journal                        # reads snapshot r25a
```

The snapshot name must match `snapshot:` in `paper_dataset.yaml`. To skip the snapshot, export
with `--paper experiments/dataset_study/paper_dataset.yaml --snapshot live`.

The validation study needs no variant.

```bash
make -C experiments/jtsmm_validation all
biomech snapshot --config experiments/jtsmm_validation/study.yaml v23   # name in paper_systems.yaml
make -C experiments/jtsmm_validation paper
```

### 1.2 Your own recordings

1. **Name the session.** Set `session.experiment.name` once per participant before recording, for
   example `s01_f_99` (id, sex, age). The analysis reads these from the folder name
   ([an01 §1](an01_cohort_and_quality.md#1-cohort-manifest)). Folders can also be renamed later.
2. **Record two takes** per participant ([op01](../operations/op01_setup_checklist.md) §4 and §5).
   The motion take needs tag tracking and the eight landmark holds. The MVC take is recorded with
   `jtsmm record --mvc`, which adds `_mvc` to the name.
3. **Write the participant list.** Save the output of `biomech cohort draft --data-dir <sessions>`
   as `cohort.yaml`.
4. **Add a study file.** Put a copy of `/tmp/jtsmm_synth/study.yaml` from the quick start next to it.
   Set `study` to a new name and `paths` to your session folder, your results folder and
   `cohort.yaml`. Delete its block `stages`, which only shortens the example.
   Relative paths start at the study file.
5. **Check the list** with `biomech cohort check --config <study.yaml>`. Fix every line that starts
   with `PROBLEM`. The last line shows the number of included participants.
6. **Run the analysis** with `biomech run --config <study.yaml> -j 6`, then open the viewer.
   `biomech status --config <study.yaml>` shows which stages are done or failed.

Jaw tracking without cameras stays empty until `stages.camerafree.mounting` names your IMU mounting
calibration ([an04 §7](an04_imu_processing.md)).

## 2. The pipeline

```mermaid
flowchart LR
  H5["session.h5<br/>(jtsmm record)"] --> P["pipeline<br/>biomech run"]
  M[cohort.yaml] --> P
  P --> S[("stored results")]
  S --> W["viewer"]
  S --> X["figures, tables"]
  S --> A["videos"]
  S --> C["output check"]
```

The pipeline is a chain of stages. Each stage stores its tables and runs again only when its data,
parameters or code change ([an08](an08_results_api_and_export.md)). Plotting code never
invalidates results. `biomech stages` lists all stages with their dependencies.

| Stage | Computes | Page |
|---|---|---|
| `qc`, `qc_cohort` | data quality, usability flags, impedance | an01 |
| `acquisition`, `acquisition_cohort` | frame drops, clocks, stereo calibration | an20 |
| `kinematics`, `stats_kinematics` | jaw motion, cycles, hinge models, reference values | an02 |
| `emg`, `emg_relevance`, `stats_emg` | activation, active muscles per task, waveform tests | an03 |
| `imu`, `stats_imu` | opening angle from the IMUs and its agreement with the optics | an04 |
| `imu_dyncal`, `imu_dyncal_cohort` | audit of the dynamic IMU calibration | an04 §1 |
| `camerafree`, `camerafree_cohort` | jaw pose without cameras | an04 §7 |
| `timing`, `stats_timing` | onsets and lead of muscle activity | an05 §1 to §3 |
| `labels`, `labels_check` | intent labels and their validity | an05 §4 |
| `ml_windows`, `ml_eval`, `ml_online` | intent decoding, also in simulated real time | an05 §5, [ml](../ml/README.md) |
| `uncertainty` | noise floor of the hinge residual | an06 §3 |
| `variability`, `requirements` | robustness, device requirements | an07 §11, §13 |
| `validation` | status of the reference validation | an06 §1 |
| `ref_*` (20 stages) | the validation study | an14 §2 |

Defaults of all parameters are in `software/biomech/biomech/etc/biomech.yaml`, and a study
overrides them in its `study.yaml`. Labels, units and plausible ranges of the columns are in
`catalog.yaml` next to it. The [`biomech` README](../../software/biomech/README.md) maps the code.
The signal functions shared with the recorder are in [`jtsmm`](../../software/jtsmm/README.md), and
the decoder is in [`ml`](../../software/ml/README.md).

`pytest software/biomech` runs the fast tests. Add `-m "slow or ml or not slow"` for all.

<a id="glossary"></a>

## Glossary of codes

Pages call an analysis by its plain name and add the code in parentheses. JNER Additional file 1
cites the codes marked with \*. Every code that is not listed here is explained in the change log of
its study.

| Letter | Kind of entry | Letter | Kind of entry |
|---|---|---|---|
| A | amendment of the plan | X | added analysis |
| B | bench check | J | work-plan entry |
| D, VD | deviation or decision | C, S | claim, secondary aim |
| E, EV | erratum | T, R | participant, requirement of the systems paper |

### Claims of the dataset study

| Code | Meaning |
|---|---|
| C1\* | misalignment of a fixed hinge against its noise |
| C2\* | lead of muscle activity over motion (not confirmed) |
| C3a\* | agreement of the inertial with the optical opening |
| C3b\* | decoding of movement intent in new users |
| S1\* | requirements and reference values |
| S2 | variability and robustness of the data |
| C2-E | order of muscle and motion events, post hoc family next to C2 (X6) |
| H1, H2, H3 | hypotheses of C2-E, closers lead closing, closers release before opening in open-close and in chewing |
| G1 … G6 | simulation checks of C2-E |

### Runs and participants

| Code | Meaning |
|---|---|
| r… | stored run of the dataset study, all 14 participants |
| r…a\* | the same run with the 13 adults of the papers |
| v… | stored run of the validation study |
| s01 … s14 | participant ids of the recordings |
| P1 … P13 | participants in the dataset papers (`P01` in the data package is P1) |
| T1, T2 | the two participants of the validation study (s10, s14), P1 and P2 in its tables |
| R1 … R6 | requirements of the system in Table I of the systems paper |

### Dataset study, decisions and additions

| Code | Meaning |
|---|---|
| A1 | low-frequency rule for movement artifacts |
| A3 | decoding masks only physically missing EMG |
| A4 | outcomes from the condyle points are secondary |
| B1, B2 | impedance scale and board noise on the bench |
| D1 | self-paced opening and largest observed opening |
| D3 | in-vivo noise floor from the quietest second of rest |
| D4\* | blocked folds of the within-subject decoding |
| D5\* | leads in closing direction are descriptive |
| D6\* | second onset rule, the burst that drives the movement |
| D7\* | limits of agreement for repeated cycles |
| D8\* | robust mains removal |
| D9\* | amplitude usability of a channel |
| D10\* | translation requirement from the condyle-point excursion |
| D11\* | EMG normalized to the largest activity recorded |
| D12\* | movement bandwidth from the IMUs |
| D13\* | decoding features relative to rest |
| D14\* | low-frequency artifacts are flagged, not excluded |
| D15\* | participant lead from pooled digastric cycles |
| D16\* | floor for the labels of free motion |
| D17\* | cohort of 14 |
| D18\* | plausibility check of the condyle depth |
| D19\* | rule for an active muscle in a task |
| D20\* | sensitivity to the pose low-pass |
| D21\* | electrode impedance and jaw geometry |
| D22 | no decoding in some sensitivity runs |
| D23\*, D23a\* | chance level of the lead from shifted EMG, and in open-close |
| D24\* | hinge noise test with 1000 simulations |
| D25\* | hinge fitted to teeth only, plausible subset |
| D26\* | own opening model tested out of sample |
| D27 | largest-cycle and single-modality sensitivities |
| D28 | where the camera-free study is reported |
| D29\* | sensitivity to thresholds |
| D31 | sensitivity to the source of the motion onset |
| D32\* | hyperparameters of the blocked folds |
| D33\* | hinge through the condyle points against its own noise |
| D34\* | shifted EMG read as the bias of the search window |
| D35\* | reporting population, 13 adults |
| D36 | sensitivity runs also use the 13 adults |
| D37 | IMU mounting by take date |
| D40 | exact bootstrap interval of a median |
| D41, D42 | declared seeds, one study seed (42) |
| X1\* | frequency content and movement bandwidth |
| X2\* | group envelopes |
| X3 | causal detector of the closer release |
| X4 | decoding in simulated real time |
| X5 | tracking the jaw without cameras |
| X5b, X5c, X5d | its error decomposition, task model and free motion |
| X6 | order of muscle and motion events (C2-E) |
| X7\* | dynamic limits |
| X8\* | sample size of a future study |
| X9\* | coupling of condyle and incisor |
| X10\* | decoding without one muscle group |
| X11\* | acquisition quality |
| J4.6\* | stored audits, among them the dynamic IMU calibration |
| J14\* | integration of the acquisition quality |
| J17\* | shifted EMG without multiples of the cycle period |
| J21\* | indirect check of the stereo calibration |
| J29\* | hinge at the joint for small openings |
| J32, J33 | integrity check, phases A and B |
| J43 | incremental re-runs |

### Dataset study, errata

| Code | Meaning |
|---|---|
| E9 | cycle selection |
| E10 | smaller kinematic and IMU fixes |
| E13 | condyle height check |
| E14 | decoding fixes |
| E15 | exact rotation and translation fit |
| E16 | seeded waveform tests per participant |
| E17 | odd smoothing windows |
| E18 | masked samples in the ensembles |
| E19 | filtered bench noise |
| E20 | setup of the permutation test |
| E21 | gaps in the release detector |
| E22 | rest level from unmasked samples |
| E23 | IMU to optical lag |
| E24 | missing condyle height |
| E25 | fallbacks for intervals and models |
| E27 | fully causal EMG chain |
| E28 | in-vivo noise from rest residuals |
| E29 | IMU low-pass before interpolation |
| E30 | impedance change tested over participants |
| E31\* | design values |
| E32 | every participant with the needed input |
| E33 | wording of thresholds and exclusions |
| E34 | mechanical onset and latency disclosure |
| E37 | digastric sides exchanged |
| E38 | axis of the condyle-hinge test |
| E39 | Hodges-Lehmann interval |
| E40 | accelerometer and own model estimator |
| E41 | anchor of the cycle shuffle |
| E42 | chance level of the simulated real-time replay |

### Validation study

The [study README](../../experiments/jtsmm_validation/README.md#from-the-paper-to-the-code) links
each code to its step and script.

| Code | Meaning |
|---|---|
| D0b, V1 … V9 | sections and decisions of the frozen validation plan |
| VD1 | noise settings of the fusion |
| VD2 | displacement from the cycle start |
| VD3, VD5 | results with frames aligned, reported next to own frames |
| VD4 | accuracy of landmark marking |
| VD6 | position fusion |
| VD7 | alignment on free motion |
| VD8 | fusion as a secondary result |
| VD9 | sampling rate and filter chain |
| VD10 | IMU alone |
| VD11 | muscles active in both systems |
| VD12 | filter chain of the dataset study |
| VD13 | equivalence margin |
| VD14 | hand-eye mounting before each take |
| VD15 | lever arm of the IMU |
| VD16 | smoothness |
| VD17 | accelerometer against Qualisys |
| VD18 | jitter |
| VD19 | uncertainty of the clock drift |
| VD20 | camera-free estimators against Qualisys |
| VD21 | hinge models on Qualisys data |
| VD22 | error budget per participant |
| VD23 | digastric side check |
| VD24 | stored diagnostics |
| VD25 | sign conventions |
| VD26 | injected faults in the frame-trigger association |
| VD27 | repeatability of the calibrations |
| VD28 | bench ladder with one camera |
| VD29 | lever arms and pose noise |
| VD30 | viewing geometry of the tags |
| VD31 | Qualisys head cluster |
| VD32, VD36 | hinge noise floor on Qualisys, and scaled by VD34 |
| VD33 | Qualisys and Delsys called by name |
| VD34 | observed Qualisys scatter |
| VD35 | tag model from the takes |
| VD37 | IMU stamps that step backwards |
| VD38 | delivered IMU rate |
| VD39 | spread over 20 seeds |
| VD40 | scatter of the sEMG stamps |
| VD41 | one study seed (42) |
| VD42 | fusion with the head IMU only |
| VD43 | rest against motion |
| VD44 | rejected frames in the held-out tasks |
| VD45 | head tilt against the head IMU |
| VD46 | pivot calibration in both systems |
| VD47 | sources of the slow wander at rest |
| VD48 | fusion at rest |
| VD49 | tag-line noise term, not adopted |
| VD50 | calibration of the head IMU for large turns |
| VD51 | fusion with fixed hand-eye mounting |
| EV1 | label swaps in the Qualisys data |
| EV2 | shared still windows |
| EV3 | typed value of the position fusion |
| EV4 | median frame offsets |
| EV5 | order of the MVC recordings |
| EV6 | intervals with the effective sample size |
| EV7 | spectrum of the opening rate |
| EV8 | values per participant |
| EV9 | concordance formula |
| EV10 | cycle-return fraction |
| EV11 | parameters of the activity rule |
| EV12 | digastric sides |
| EV13 | condyle row of the error budget |
| EV14 | bands of the waveform difference |

### Estimators

These names belong to one method. E0 to E7 are not errata.

| Code | Meaning |
|---|---|
| E0 | optics, the reference of the camera-free study |
| E1 | IMU mountings and heading fitted within the take |
| E2, E2a, E2b | mountings calibrated once, with optical (a) or IMU (b) heading |
| E3, E3a, E3b | the same with resets at rest |
| E4hinge, E4own, E4gen | translation from a condyle hinge, the own model or the generic model |
| E5, E6 | accelerometers alone, and with the own model |
| E7 | model per movement class, not computed |
| F0 | optics alone, interpolated |
| F1 | causal complementary filter |
| F2, F2P | Kalman smoother, and with position |

## See also

[`docs/`](../README.md), [`software/`](../../software/README.md),
[`experiments/`](../../experiments/README.md)

<!-- docs-reviewed: 2026-12-30 -->
