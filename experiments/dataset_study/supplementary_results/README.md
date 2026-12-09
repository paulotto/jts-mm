<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Supplementary results of the requirements paper (JNER)

This folder holds the figures and tables that the paper states in one sentence each and cites
from the public release. `scripts/paper/build_supplementary_results.py` generates every file
from the paper export, so nothing here is edited by hand.

| File | Content |
|---|---|
| `index.csv` | One row per item with `item` (the paper's label), `figure` (PDF), `data` (CSV), `kind`, `claim`, `sources` and `shows`. `claim` is the paper's claim label, and "methods" marks a quality check of the methods with its analysis-plan entry. `sources` names the store tables of the analysis pipeline. |
| `<item>.pdf` | The figure or table with its full caption. The line under the caption names the store tables, the snapshot and the code version it was exported from. |
| `<item>.csv` | The data behind it. The first line is a provenance comment (`#`). Figures are in long format (`panel`, `series`, `kind`, `x`, `y`, ...), tables as printed. A file above 5 MB is stored as `<item>.csv.zip` with the CSV as its only member. |
| `workspaceEnvelope.csv` | A data file without a figure (`figure` empty in the index), with the coordinates as the paper cites them. |

The population is the 13 adult participants (pseudonymized P1 to P13, store `reporting_population`,
snapshot `r23a`). Claim labels and the analysis plan are in
[`../analysis_plan.md`](../analysis_plan.md), later changes in
[`../change_log.md`](../change_log.md).

## Data snapshot

Every item was computed from one frozen snapshot of the processed data.

- snapshot `r23a` (store `reporting_population`)
- analysis code hash `e3c5d58c8adfb7a5`
- bundle file `bundle_r23a.h5`
- checksum of the content (sha256 over the bundle's manifest, which lists the sha256 of
  every table, and its provenance) `70469c743d99439e553043db43b33b2ffd9beea9d43b950da09eb2695dbfc414`
- checksum of the bundle file (sha256) `aaa572be7d957fa84de379f3a120c927c23ff65efc427bb9da6f7c6d18fd993f`

The data set is not part of this release. The bundle comes with the data, which are available
from the authors on request (see the top README). A copy of the bundle can be checked against
these values with `biomech bundle --config experiments/dataset_study/study.yaml --verify <file>`
(from the repository root).
