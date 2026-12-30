<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# README template and writing rules

The writing rules of every page in [`docs/`](README.md) and every README, and the common form
of a README. Copy the template block into a new folder and fill it in.

## Writing rules for all docs

- **Reader.** Write for someone who has the repository but not the history of the project. A
  page explains its own terms at first use, or links the page that does.
- **Page form.** Title, then one to three sentences on what the page is for and who needs it.
  An "At a glance" list or table where it helps, then the body: what was built and how it is
  used first, the design reasoning after it, and options that are not on the board or not in
  the code at the end, kept short. The last section is "See also".
- **Titles.** `<code> — <title in sentence case>`, for example `s05 — IMU processing`. The
  code is the start of the file name (`opt01` for `optical/01_…`). Pages that share a code
  name their kind in parentheses: `h06 — Camera trigger cables (assembly)`, `(design note)`,
  `(schematic walkthrough)`. The dash in the title is the only em dash on a page.
- **One place for each fact.** A fact is explained on one page, and the others link it: the
  trigger level in [`h06` cables](hardware/h06_trigger_cable_assembly.md), the connector
  pins in the connector map of [`h00`](hardware/h00_build_guide.md#2-hat), the configuration
  keys in [`s08`](software/s08_runtime_configuration.md), the time base in
  [`h06` sync](hardware/h06_synchronization.md), the result values in the `\num…` macros of
  the paper exports (checked by `biomech check-docs`).
- **Bold.** For warnings and for the key term of a table row, not for emphasis in running
  text. The docs check notes a page with more than 30 bold phrases per 1000 words.
- **Names.** Parts by their reference on the board (`R57`, `U_CSI_1`); the design-time names
  appear only in the mapping table of
  [`h06_trigger_io_schematic_build_guide.md`](hardware/h06_trigger_io_schematic_build_guide.md).
  Analysis steps, claims and changes by their plain name. A short code (`C2`, `VD13`, `J33`)
  follows once in parentheses where a paper, a supplement or a change log uses it, and the
  [glossary](analysis/README.md#glossary) explains it.
- **Plans.** Planned or not implemented features belong in
  [`IMPROVEMENTS.md`](../IMPROVEMENTS.md), not in the pages that describe what exists.
- **Records.** Change logs, frozen analysis plans and dated records describe their time and
  are not revised.

## README rules

- **Length.** 40 to 120 lines. Details belong in [`docs/`](README.md), and the README links
  them.
- **Order.** Title, one sentence on the purpose, a figure if one helps, the contents table,
  how to use it (one code block), links up and down.
- **Facts.** Every path, command and number must exist in the repository. Snapshot names are
  not typed into a README, because they move with the pins of the paper sets
  (`snapshot:` in `experiments/*/paper_*.yaml`).
- **Prose.** Plain English, short sentences, no em dashes, no semicolons, no colon that
  introduces an explanation.
- **Figures.** Only from [`docs/media/`](media/) or the folder itself, each made by a script
  ([`scripts/media/`](../scripts/media/README.md)), with alt text, and without participant faces.
- **Private lines.** A line that only makes sense in the working repository ends with
- **Links.** Relative links only. `pytest -q docs/tests` checks them and their anchors.

## Template

````markdown
<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: <year> <author>
SPDX-License-Identifier: CC-BY-4.0
-->

# <Folder name>

<One sentence: what this folder is for.>

![<alt text>](<relative path to docs/media/...>)

## Contents

| Path | What it is |
|---|---|
| `<file or folder>` | <one line> |

## How to use

```bash
<the one or two commands a reader runs first>
```

## See also

Up: [<parent>](../README.md). Next: [<related folder>](<path>/README.md),
[<design note>](<path to docs/...>).
````

## See also

Up: [`docs/`](README.md). Examples: [`hardware/`](../hardware/README.md),
[`software/`](../software/README.md), [`experiments/`](../experiments/README.md).
