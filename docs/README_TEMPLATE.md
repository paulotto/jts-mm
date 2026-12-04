<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# README template

The common form of every README in this repository. Copy the block below into a new folder
and fill it in.

## Rules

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
