<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->
<!-- docs-reviewed: 2026-12-30 -->

# Writing rules and README template

How the pages in [`docs/`](README.md) and the READMEs are written, for anyone who adds or changes
one. The template for a new README is at the end.

## Writing rules for all docs

### The reader

Readers must find it easy to set up the hardware and software, and to understand the theory behind
everything. Write for someone who has the repository but not the history of the project.

- A setup page can be followed from start to end without guessing. It says what is needed before the
  first step, gives one action per step with the exact command or part, and says what the reader
  sees when it worked.
- A method page first says in a few plain sentences which question the method answers and how. Then
  come the formula with its symbols, the meaning of the result and the cases in which it fails.
- A term is explained where it first appears, or linked to the page that explains it.

**Formulas.** GitHub changes some TeX before it draws it, although the PDF looks right.

- Put a displayed formula into a code block with the language `math`. Inside a list, use
  `$\displaystyle ...$` in a paragraph of its own, because GitHub shows math blocks in lists as code.
- In running text, keep a formula on one line and use named commands, such as `\thinspace`, `\lbrace`,
  `\Vert`, `\ast`, `\lt`. GitHub removes the backslash in front of punctuation, so `\,` becomes a comma.
  Several indices after a closing brace can turn into italics. Write `\mathbf p_1`, not `\mathbf{p}_1`.
- Write `\mathrm{median}`, not `\operatorname`. Start the next line with `\\`, do not end a line with it.

The docs tests check these rules.

### The page

| Element | Rule |
|---|---|
| Title | `<code> — <title in sentence case>`, for example `s05 — IMU processing`. Pages with the same code name their kind in parentheses |
| Opening | one to three sentences on what the page is for and who needs it |
| At a glance | a short table or list, at most ten rows |
| Body | what exists and how to use it, then the reasons, then options that were not built |
| Code names | functions and files in one closing table, not in the headings or the running text |
| End | the section "See also" |

- **Length.** A page has at most about 2500 words, a method page at most 6000. A paragraph has at
  most 80 words, a sentence at most 30, a table cell at most 25.
- **Callouts.** `> [!WARNING]` for danger to people or hardware, `> [!NOTE]` and `> [!TIP]` for the
  rest. At most three per page.
- **Bold.** For the key term of a table row or list item, not for emphasis in the text. The docs check
  notes a page with more than 30 bold phrases per 1000 words.
- **Sentences.** Plain English, no em dashes outside the title, no semicolons, no colon that
  introduces an explanation.

### The facts

- **One place for each fact.** The other pages link it. The trigger level is in
  [`h06` cables](hardware/h06_trigger_cable_assembly.md), the connector pins are in the
  [build guide](hardware/h00_build_guide.md), the configuration keys in
  [`s08`](software/s08_runtime_configuration.md) and the time base in
  [`h06` sync](hardware/h06_synchronization.md).
- **Result values** come from the paper exports. The name of the macro follows the value in a comment,
  which `biomech check-docs` compares, for example `108 ms<!-- \numLeadOpenFirst -->`.
- **Names.** Parts have the name printed on the board, such as `R57`. Analysis steps have plain names. A
  short code such as `C2` follows once in parentheses where a paper uses it, and the
  [glossary](analysis/README.md#glossary) explains it.
- **Plans** belong in [`IMPROVEMENTS.md`](../IMPROVEMENTS.md).
- **Records** such as change logs, frozen analysis plans and dated reports are not revised.

## README rules

- **Length.** 40 to 120 lines. Details belong in [`docs/`](README.md), and the README links
  them.
- **Order.** Title, one sentence on the purpose, a figure if one helps, the contents table,
  how to use it (one code block), links up and down.
- **Facts.** Every path, command and number must exist in the repository. Snapshot names are
  not typed into a README, because they move with the pins of the paper sets
  (`snapshot:` in `experiments/*/paper_*.yaml`).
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
