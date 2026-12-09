<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# JTS-MM system validation study

The validation of JTS-MM against commercial reference systems behind the **systems paper**
(*JTS-MM: A Low-Cost, Open-Source Multimodal Sensor System for Hardware-Synchronized Jaw
Kinematics, sEMG, and Inertial Measurement*, IEEE Sensors Journal, in preparation). The
references are Qualisys (optical motion capture, 200 Hz) for the kinematics and Delsys Trigno
for the surface EMG (sEMG).
This is a separate study from `experiments/dataset_study`. It shares the code base
(`software/biomech`), but it has its own cohort, result store, analysis plan and paper set.
No table, figure or claim from here enters the result store or the papers of the dataset study
(its store is named `icorr2027`, a historical name), and the reverse holds too. Each paper cites
numbers of the other study only through the `cite:` block of its numbers file, from a pinned
(frozen) result snapshot of the other study: the systems paper reads snapshot `r21a` of the
dataset study, the dataset papers read snapshot `v19` of this study.

**Paper.** A two-participant feasibility validation, with every result per participant plus
the descriptive mean. The two are reported as two separate reference measurements, without
ranking. The error budget is the neutral account of their differences. The paper is exported
from the frozen snapshot pinned in `paper_systems.yaml` (`snapshot:`) and in the `cite:` block
of the dataset numbers.

**Participant labels.** The paper calls the two comparison participants T1 and T2. The plan,
the change log and the configuration files of this study call them P1 and P2 (number macros
`…POne`, `…PTwo`). T1 is P1 and T2 is P2.

| File | Role |
|---|---|
| `study.yaml` | `biomech` configuration. Runs only the `validation` stage group (`pipeline.groups`). |
| `cohort.yaml` | Participants and their **comparison takes**, i.e. simultaneous JTS-MM + Qualisys + Delsys recordings. Belongs to the data and is not in the public release. |
| `reference.yaml` | Per participant: the QTM (Qualisys Track Manager) export, the Delsys CSVs (take and MVC), the JTS-MM dataset take and MVC take of the same subject (for the cross-session EMG comparison), body correspondences and sync phases. Belongs to the data and is not in the public release. |
| `analysis_plan.md` | Which data each metric uses (D0b), the tolerances, and the stages, as frozen before any agreement result was looked at. |
| `change_log.md` | Concise log of every deviation and added analysis (VD) and every erratum (EV) after the freeze. |
| `paper_systems.yaml` | The systems paper set in the order of the paper: bench, synchronization, landmark marking, motion agreement with the error budget, optical and IMU fusion, fitness for purpose, sEMG, supplement. It pins the snapshot (`snapshot:`). |
| `paper_sensors_ga.yaml` | The comparison data of the graphical abstract of the systems paper (T1, JTS-MM against Qualisys), with its pinned snapshot. |
| `numbers_systems.yaml` | The in-text numbers of the systems paper (`\numKey` macros → `numbers.tex`): per participant (`…POne`, `…PTwo`) plus the descriptive mean (`…Mean`). |
| `captions_sensors.yaml` | Written captions of the exported items. |
| `related_work.yaml` | The related-work table of jaw-motion trackers, each row quoted from its cited source. |
| `typed_allow.yaml` | The numbers the manuscript may type in its prose instead of a macro, each with its reason (`biomech check-paper --strict --typed-allow`). |
| `Makefile` | `all`, `paper`, `gallery`, `verify`, `sync-paper`, `check-all`, `status`, `integrity`, `paper-sensors-ga`. |

The code is in `software/biomech/biomech/validation/` (sync, registration, sample selection,
stages) and `software/biomech/biomech/io/reference.py` (the QTM `.mat` and Trigno CSV readers).

## Data

The comparison takes, `cohort.yaml` and `reference.yaml` are not in the repository. They come
with the data, which are available from the authors on request (see the
[top README](../../README.md)). With the repository alone, the published numbers can be checked
against [`supplementary_results/`](supplementary_results/README.md). The validation stages have
no synthetic stand-in (`biomech synth --out /tmp/jtsmm_synth` makes a synthetic dataset study).

The comparison takes are expected in `data/jtsmm_qualisys_delsys_eval/`, which is not part of the
repository (the recordings are available on request, see the [main README](../../README.md)).
Each take folder has a `qualisys_emg/` subfolder that holds the QTM export (`.mat`, `.qtm`, `cal/`)
and the Delsys CSVs. The JTS-MM dataset takes are read by path from
`data/pilot_study/jtsmm_data/` (`reference.yaml: dataset_dir`). Results go to
`data/analysis/jtsmm_validation/`.

## Run

```bash
make -C experiments/jtsmm_validation all     # every validation stage (cached)
make -C experiments/jtsmm_validation paper   # the paper set from its pinned snapshot, preview.pdf
biomech cohort check --config experiments/jtsmm_validation/study.yaml
biomech run --config experiments/jtsmm_validation/study.yaml          # every validation stage, as make all
biomech show --config experiments/jtsmm_validation/study.yaml ref_sync sync
```

The reference files (QTM, Delsys) are **not** part of the cache key. Only the JTS-MM
`session.h5` files are. After you replace an export, re-run with `--force ref_sync`.

## Stages

- `ref_sync` (per participant, validation plan D2 + D3) estimates the clock model
  `t_Q = t_S + c + α (t_S − t_ref)` together with the spatial registration
  `T_Q,b = X · T_S,b · Y_b` (t_S and t_Q are the JTS-MM and Qualisys times, b ∈ CT calibration tool, MP
  mouthpiece, HP head plate). The fit uses the CT sync windows only.
  - It writes the tables `sync`, `sync_methods`, `registration`, `heldout`, `sliding_lag` and `windows`.
  - It writes the edges and the sliding lags as arrays.
  - `sync_methods` compares the coarse methods (CT visibility edges, CT `|ω|` cross-correlation)
    with the joint fine fit and with two sliding-window checks:
    - `|ω|²` correlation (frame-free),
    - registered-pose time shift (precise, but it uses the registration).

Further stages:
- `ref_tip`, `ref_quality`, `ref_kinematics`, `ref_landmarks`, `ref_agreement`,
  `ref_sampling` (VD9), `ref_emg`, `ref_trueness`, `ref_fusion`,
- `ref_imu_lever` (VD15), `ref_imu_accel` (VD17),
- `ref_hinge` (VD21), `ref_camerafree` (VD20),
- `ref_budget` (VD22), `ref_emg_side` (VD23).

`biomech stages` lists them with their dependencies. Every rule is in
[`docs/analysis/an14_system_validation.md`](../../docs/analysis/an14_system_validation.md)
(§2: every stage with what it reads and stores).

**QTM label swaps (EV1).**
- The CT marker triangle is nearly isosceles, so QTM swaps two of its labels and still fits
  the body, rotated ≈ 180°.
- The reader corrects this when the take is read (`io.reference.read_qtm_mat`, on by
  default, Qualisys data only).
- **Recommendation for future recordings:** a CT marker layout whose side lengths differ
  by ≥ 10 mm, or a fourth marker.

## See also

Up: [`experiments/`](../README.md). Results of the paper:
[`supplementary_results/`](supplementary_results/README.md). Methods:
[`an14_system_validation.md`](../../docs/analysis/an14_system_validation.md). The other paper
study: [`dataset_study/`](../dataset_study/README.md).
