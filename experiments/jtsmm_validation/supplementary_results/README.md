<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Supplementary results of the systems paper

This folder holds every result figure and table of the systems paper (IEEE Sensors Journal,
JTS-MM against the commercial references Qualisys and Delsys), main text and supplement,
with the data behind each one and every number macro of the paper.
`scripts/paper/build_supplementary_results.py` generates every file from the paper export, so
nothing here is edited by hand.

| File | Content |
|---|---|
| `index.csv` | One row per item with `item` (the paper's label), `figure` (PDF), `data` (CSV), `kind`, `paper` (place in the paper, `S` for the supplement), `sources` and `shows`. `sources` names the store tables of the analysis pipeline. |
| `<item>.pdf` | The figure or table with its full caption. The line under the caption names the store tables, the snapshot and the code version it was exported from. |
| `<item>.csv` | The data behind it. The first line is a provenance comment (`#`). Figures are in long format (`panel`, `series`, `kind`, `x`, `y`, ...), tables as printed. A file above 5 MB is stored as `<item>.csv.zip` with the CSV as its only member. |
| `numbers.csv` | Every number macro of the paper set (`\num<Key>` in the manuscript, which prints a subset), with the printed text, the unrounded value, the unit, the interval, n, and the source as store table, filter and column. |

Not in this folder are the setup photograph (Fig. 1), the architecture diagram (Fig. 2) and the
tables that the manuscript writes as text (Tables I, II and S1). The values in Table II are
macros of `numbers.csv`.

## Participant labels

The paper calls the two comparison participants T1 and T2, after their comparison take, so
that they are not read as P1 and P2 of the requirements paper (JNER). The analysis plan, the
change log and the configuration files of this study were written before that and call them
P1 and P2.
T1 is P1 (participant id `s10` in the paper set `../paper_systems.yaml`), and T2 is P2 (id `s14`).
Number macros keep the older form (`...POne` for T1, `...PTwo` for T2).

## Data snapshot

Every item was computed from one frozen snapshot of the processed data.

- snapshot `v19` (system validation study, two participants)
- analysis code hash `d57eab1ba049125e`
- bundle file `bundle_v19.h5`
- checksum of the content (sha256 over the bundle's manifest, which lists the sha256 of
  every table, and its provenance) `817a3bb722e1ae9b76e79baf50330d495040c615fa9d1967244a5c4a0d5db7fa`
- checksum of the bundle file (sha256) `d7cbf523757a2ea33f1aa6c7f738479d7680e4b55c6e167dbbf04d832d842b79`

The recordings are not part of this release. The bundle comes with the data, which are
available from the authors on request (see the top README). A copy of the bundle can be checked
against these values with
`biomech bundle --config experiments/jtsmm_validation/study.yaml --verify <file>` (from the
repository root). The analysis plan is
[`../analysis_plan.md`](../analysis_plan.md), later changes are in
[`../change_log.md`](../change_log.md).
