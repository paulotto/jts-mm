<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# Data checks and pilot figures

Quick checks and figures for single participants. Use them right after a recording to see whether a take is
plausible. No script writes into a session folder.

## Check a new recording

1. Activate the Python environment with `jtsmm`, `jts` and `biomech` (on the Pi, `scripts/install_pi.sh` sets it up).
2. Run the check from the repository root. It needs the motion takes and the MVC take (maximum contractions) of the
   participant.

   ```bash
   python experiments/data/check_subject.py s03
   ```

3. Read the list of PASS, WARN and FAIL. The exit code is 0 without a FAIL, 1 with a FAIL and 2 when no take was found.

It checks electrode impedance, EMG, jaw trajectory and IMU of every motion take.

## All scripts

| Script | What it shows | Output below the results root |
|---|---|---|
| `check_subject.py` | the check above | terminal |
| `eval_trajectory_quality.py` | scatter at rest, valid frames, fit error and repeatability of the jaw path | `data/trajectory_quality/trajectory_quality.json`, `.md` |
| `preview_imu_rotation.py` | head rotation from the cameras against the IMU, 3D jaw path | `data/imu_rotation_preview/<subject>.png` |
| `plot_mp_in_hp_all.py` | path of the jaw array, one panel per participant | `data/trajectory_quality/mp_in_hp_all_subjects.png` |
| `plot_tmj_subjects.py [session ...]` | path of both condyles | `data/<subject>/tmj/tmj_left_right.png` |
| `run_jts_plots.py <session>` | EMG plots, JTS analysis and 3D path of one take | `data/<subject>/jts/` |

The results root is `$BIOMECH_RESULTS_DIR`, else `~/experiments`.

## Good to know

- Sessions are searched as described in
  [Running an evaluation script](../README.md#running-an-evaluation-script). `check_subject.py` also looks into
  `<data-dir>/tmp` and one level of sub-folders.
- The figure scripts use the latest take of a participant. `--take first` selects the first one, as in the dataset
  study ([`an01`](../../docs/analysis/an01_cohort_and_quality.md#2-inclusion-and-repeated-takes)).
- `run_jts_plots.py` also needs `plotly` and `kaleido`. JTS is the analysis package of the first-generation system
  (`jaw-tracking-system`).

## See also

[`experiments/`](../README.md), [`software/biomech/`](../../software/biomech/README.md),
[names of the arrays](../../docs/README.md#naming-and-the-hardware-stack).

<!-- docs-reviewed: 2026-12-30 -->
