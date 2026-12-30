<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# Data checks and pilot figures

Per-participant plausibility checks and exploratory figures over recorded takes. Nothing here
writes into a session folder.

## Contents

| Script | What it does | Output (default) |
|---|---|---|
| `check_subject.py <sNN[_sex_age]>` | PASS, WARN and FAIL checks of electrode impedance, EMG (`EmgPrep` chain, masked), trajectory and IMU for every motion take of one participant, each against the MVC take recorded before it. Exit 0 with no FAIL, 1 with a FAIL, 2 with no take. | stdout |
| `eval_trajectory_quality.py` | rest scatter, share of valid frames, pose-fit RMS and cycle repeatability of the jaw landmark, also with the head-array rotation fused with the head IMU | `<results>/data/trajectory_quality/trajectory_quality.{json,md}` |
| `preview_imu_rotation.py` | optical against IMU-fused head-array rotation, 3D jaw path per participant | `<results>/data/imu_rotation_preview/<subject>.png` |
| `plot_mp_in_hp_all.py` | origin of the jaw array in the dental-model axes, one panel per participant | `<results>/data/trajectory_quality/mp_in_hp_all_subjects.png` |
| `plot_tmj_subjects.py [session ...]` | both condyles per participant | `<results>/data/<subject>/tmj/tmj_left_right.png` |
| `run_jts_plots.py <session>` | EMG plots, JTS analysis and the 3D plotly path of one take, each step run with this interpreter (`sys.executable`) | `<results>/data/<subject>/jts/` |

`<results>` is `$BIOMECH_RESULTS_DIR`, else `~/experiments`. The jaw array (MP tags) and the
head array (HP tags) are named in [`docs/README.md`](../../docs/README.md#naming-and-the-hardware-stack).
JTS is the jaw-tracking analysis of the first-generation system (`jts`, package
`jaw-tracking-system>=1.2.0`).

## How to use

Run from any directory with the Python of the venv that has `jtsmm`, `jts` and `biomech`
installed (on the Pi, `scripts/install_pi.sh` installs the analysis stack by default). The
paths are relative to the repository root.

```bash
python experiments/data/check_subject.py s03
python experiments/data/eval_trajectory_quality.py --subject s01,s02 --out-dir /tmp/tq
```

- Sessions are not part of the repository. They are searched in `--data-dir`,
  `$JTSMM_DATA_DIR`, `<repo>/data/pilot_study/jtsmm_data` and `~/jtsmm_data`, in this order
  (`biomech.paths.resolve_data_dir`). `check_subject.py` also looks in `<data-dir>/tmp` and
  one level of sub-folders.
- `--subject` matches participants exactly (`s03`, several separated by commas), so `s1` does
  not match `s10`.
- The figure scripts take the latest motion take per participant. `--take first` selects the
  pre-specified first take of
  [an01 §2](../../docs/analysis/an01_cohort_and_quality.md#2-inclusion-and-repeated-takes).

## Notes on the scripts

- Sessions are found with `biomech.cohort.discover_sessions` (well-named folders only).
- Cycles are time-normalized with `biomech.kinematics.cycles.time_normalize`. A cycle whose
  first or last sample is untracked gets NaN edges, so `eval_trajectory_quality.py` drops it
  from the curve average.
- `run_jts_plots.py` needs `plotly` and `kaleido` for its last step
  (`jts.plotly_visualization`). Neither is part of `biomech[plot,stats]`.

## See also

Up: [`experiments/`](../README.md). Sessions and stages:
[`software/biomech/`](../../software/biomech/README.md).

<!-- docs-reviewed: 2026-12-17 -->
