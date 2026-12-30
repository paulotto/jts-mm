<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Marker size trade-off

The empirical basis for the 30 mm tags (`markers.detector.tag_size_mm` in `software/optical/etc/optical.yaml`).
It measures the triangulation detection rate and the pose jitter over tag sizes at near, mid
and far working distance. PnP is left out, because
[`pnp_vs_triangulation`](../pnp_vs_triangulation/README.md) already compared the methods.

## Recordings

A plate carries ArUco tags of 20, 30, 40, 50 and 60 mm (ids 2 to 6, measured sizes in
`study.yaml`). Record one take per distance with `optical track --persist-frames`, with the
`experiment:` block of `optical.yaml` set to

```yaml
experiment: {name: marker_plate_run1, folder: 5_1_2_marker_size_tradeoff, condition: near}
```

```bash
optical track --persist-frames                    # uses experiment.condition
optical track --persist-frames --condition mid
optical track --persist-frames --condition far
```

Each leaf stores snapshots of `calibration_bundle.h5` and `optical.yaml` from capture time,
which `eval_marker_size.py` uses.

## How to use

Run from any directory with the venv that has `software/optical` installed (helpers
`optical.evaluation.recordings`, tracker
`optical.tracking.tracker.load_tracker_for_recording`). The path is relative to the repository
root.

```bash
python experiments/system_checks/marker_size_tradeoff/eval_marker_size.py
```

Options: `--study`, `--recordings` (default
`~/experiments/5_1_2_marker_size_tradeoff/recordings`), `--conditions`, `--max-frames`,
`--output`. The report `~/experiments/5_1_2_marker_size_tradeoff/results/marker_size.json`
holds the triangulation detection rate and the translation and rotation jitter per size and
distance.

## See also

Up: [`experiments/`](../../README.md). Tags and arrays:
[`docs/optical/01_marker_setup.md`](../../../docs/optical/01_marker_setup.md).

<!-- docs-reviewed: 2026-12-17 -->
