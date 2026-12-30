<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: MIT
-->

# Marker size trade-off

How large must a tag be? A large tag is found more reliably and gives a steadier pose, but it makes the array on the jaw heavy and bulky. This
check measured both for five sizes at three distances. It is the basis of the 30 mm tags.

## Record

You need the calibrated cameras, the connected HAT and a plate with ArUco tags of 20, 30, 40, 50 and 60 mm (IDs 2 to 6). Enter their measured sizes in
`study.yaml`.

1. Set the experiment in `software/optical/etc/optical.yaml`.

   ```yaml
   experiment: {name: marker_plate_run1, folder: 5_1_2_marker_size_tradeoff, condition: near}
   ```

2. Record the plate near, at mid distance and far away.

   ```bash
   optical track --persist-frames --condition near
   optical track --persist-frames --condition mid
   optical track --persist-frames --condition far
   ```

Each recording keeps a copy of the camera calibration and the configuration. The evaluation uses these copies.

## Evaluate

You need a Python environment with `software/optical`. Run from the repository root.

```bash
python experiments/system_checks/marker_size_tradeoff/eval_marker_size.py
```

The result is `~/experiments/5_1_2_marker_size_tradeoff/results/marker_size.json`. For each size and distance it holds the share of frames in which
the tag was triangulated and the jitter of position and rotation. Options are `--study`, `--recordings`, `--conditions`, `--max-frames` and
`--output`.

## See also

[`experiments/`](../../README.md), [`opt01` tags and arrays](../../../docs/optical/01_marker_setup.md),
[one camera against two](../pnp_vs_triangulation/README.md).

<!-- docs-reviewed: 2026-12-30 -->
