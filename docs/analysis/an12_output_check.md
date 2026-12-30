<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# an12 — Output check

One command checks everything a study produced before it goes into a paper. It looks for outdated
results, wrong numbers, unreadable figures, faulty videos and private data. Run it after every new
analysis run and before every paper export.

## 1. Run the check

1. Compute the results first ([quick start](README.md#1-quick-start-the-recorded-data-of-the-dataset-study)).
   The figure checks need LuaLaTeX, and the video checks need ffprobe.
2. Start the check.

   ```bash
   biomech check-outputs --config experiments/dataset_study/study.yaml
   ```

3. Open `data/analysis/icorr2027/check/report.html`. Every item is marked pass, warn, fail or skip
   with a short reason. The folder also has contact sheets, which show all figures in small for a
   quick look.
4. Fix every *fail* and read every *warn*. The command ends with exit code 1 while anything fails.

`make -C experiments/dataset_study check-all` does the same.

| Option | Effect |
|---|---|
| `--no-figures` | skip figures, coverage of the results, reader text and export integrity |
| `--no-pgf`, `--no-videos` | skip the LaTeX export or the videos |
| `--snapshot NAME` | check a frozen copy of the results |
| `--variant NAME` | check the results of a sensitivity run |
| `-j N` | number of parallel workers |

> [!NOTE]
> Without the manuscripts the area `recompute` always fails, so the exit code is 1. The manuscripts
> are not in the repository. All other areas work without them.

## 2. What is checked

| Area | It fails when |
|---|---|
| `coverage` | a stage is missing or out of date for a participant |
| `numbers` | two tables disagree on cycles, or a value is more than 5 % outside its plausible range |
| `figures` | a plot does not build, text overlaps, or a figure is too wide for the page |
| `views` | a stored table or column appears in no plot or table |
| `text` | a paper item shows an internal code or a raw column name |
| `n` | a number of participants is impossible or differs from the data (§3) |
| `integrity` | an exported file was edited or no longer matches the results |
| `recompute` | an independent calculation gives another value for a number in a manuscript |
| `figures-prose` | a figure or table prints a number with another rounding than the text |
| `videos` | the format, length or time code of a video is wrong |
| `docs` | a link or anchor in the documentation is broken |
| `privacy` | recorded data are tracked by git, or a participant id appears in a plot |

**Which results are read.** The first four areas read the results of the study, or the ones chosen
with `--snapshot`. The areas for the papers, from `text` to `integrity` and `figures-prose`, read the
results that belong to the paper. For the dataset papers this is the snapshot with the 13 adults
(D35).

## 3. Number of participants

A wrong n is easy to miss, so it is checked in every caption and every number of the text.

| Source | Largest allowed n |
|---|---|
| Dataset papers | 13 adults |
| Full analysis, quoted for comparison | 14 participants |
| Validation study | 2 participants |

The n of a caption must also equal the participants shown in the figure. It may be smaller than the
number in the source table, when only a part of the data was usable. A caption about one person must
name that person first.

## 4. Independent recompute

The area `recompute` answers whether the numbers of a paper really follow from the stored results. An
error in the export code would repeat itself in every figure and stay unnoticed. A second script with
separate code therefore computes the numbers of a manuscript again, from the stored values per
participant. Run it right before the check.

```bash
python scripts/audit_recompute/recompute_used.py --paper jner --strict
```

The names of the papers are `jner`, `icorr` and `sensors`. The script reads the manuscripts from the
folder in `$JTSMM_PAPER_ROOT`. A missing or outdated result file counts as a failure.

## 5. Related commands

| Command | Use |
|---|---|
| `biomech verify-export DIR` | compare one export folder with the results |
| `biomech check-paper TEX_DIR --export DIR` | check that a manuscript uses only exported numbers and captions |
| `biomech check-docs` | compare the numbers in the documentation with the results |

`check-paper` also fails when the exports come from different groups of participants ("MIXED
POPULATION").

## 6. When you add a result

A new stored table fails the check until it is declared in `etc/tables.yaml` with a title and a
caption. A column that is left out on purpose needs an entry with a reason in
`check/coverage_exempt.yaml`. Units and plausible ranges belong in `etc/catalog.yaml`. The full steps
are in [an08](an08_results_api_and_export.md).

## Where it is in the code

| Step | File in `software/biomech/biomech/check/` |
|---|---|
| All areas and the report | `outputs.py` |
| Unused tables and columns | `coverage.py` |
| Export folders and snapshots | `integrity.py` |
| Reader text | `text.py` |
| Manuscripts, documentation | `paper.py`, `docs.py` |

The tests in `software/biomech/tests/` (`test_check_outputs.py`, `test_r7_integrity.py`) damage one
output of each kind and require the check to find it.

## See also

- [an08](an08_results_api_and_export.md) stored results, export and command list
- [an13](an13_paper_views_and_dashboards.md) figures and tables of the papers
- [an07](an07_statistics.md) reporting population
- [Glossary of codes](README.md#glossary)

<!-- docs-reviewed: 2026-12-30 -->
