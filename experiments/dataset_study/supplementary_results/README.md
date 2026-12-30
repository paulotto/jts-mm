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
snapshot `r25a`). Claim labels and the analysis plan are in
[`../analysis_plan.md`](../analysis_plan.md), later changes in
[`../change_log.md`](../change_log.md).

## Data snapshot

Every item was computed from one frozen snapshot of the processed data.

- snapshot `r25a` (store `reporting_population`)
- analysis code hash `c3f48cd492fe27e4`
- bundle file `bundle_r25a.h5`
- checksum of the content (sha256 over the bundle's manifest, which lists the sha256 of
  every table, and its provenance) `f5b4b69ef4592c464b592db515277a3bb2475b3694f35603ef9a205862a17a21`
- checksum of the bundle file (sha256) `d0af54f81c01debc883a5927cabb3064ee7c7b833cfc6606fe8483b169ee15bc`

The data set is not part of this release
([data availability](../../../docs/analysis/README.md#data-availability)). A copy of the bundle
can be checked against these values with
`biomech bundle --config experiments/dataset_study/study.yaml --verify <file>` (from the
repository root).

## See also

Up: [`dataset_study/`](../README.md). The results of the systems paper:
[`jtsmm_validation/supplementary_results/`](../../jtsmm_validation/supplementary_results/README.md).
