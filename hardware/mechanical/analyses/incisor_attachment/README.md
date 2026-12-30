<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Incisor attachment analysis (2026-09-22)

How can a part hold on the lower front teeth? This analysis measured a scan of a lower dental arch
([`teeth_02.stl`](../../scan/teeth_02.stl)). Its two results shaped version 5 of the teeth attachment
and led to the [molar-clamp study](../molar_clamp_concepts/README.md).

## Results

**Flat jaws slip off.** A lower incisor is a wedge, 2.1 mm thick at the edge and 6.6 mm at the base.
Its outer face is tilted by 3°, its inner face by 33°. Jaws that squeeze it push the part up and off
the tooth, unless the friction coefficient reaches tan 33° = 0.65. A stop on the biting edge and a pad
that lies on the 33° slope solve this.

![Section of a lower incisor as a wedge, the push-off force of flat jaws, and the stop with the angled pad](stop_and_pad_explained.png)

**Straight wings do not follow the arch.** A wing past the canine must be curved.

| Reach of a straight wing to each side | Gap to the front teeth at the midline |
|---|---|
| 8 mm | 1.3 mm |
| 13 mm | 2.9 mm |
| 19 mm | 9.4 mm |

![The lower arch from above with a straight wing and its distance to the teeth](arch_vs_wings.png)

The figures also show screw positions that were considered then. The final part has no screws. It holds
by its clamping fit and glue
([`h11` §2](../../../../docs/hardware/h11_mechanical_parts.md#2-teeth-attachment-design-history)).

## Contents

| File | What it is |
|---|---|
| [`stop_and_pad_explained.png`](stop_and_pad_explained.png) | section of the incisor, slip-off force, stop and pad |
| [`arch_vs_wings.png`](arch_vs_wings.png) | the arch from above with a straight wing |
| [`design_review_2026-09-22.svg`](design_review_2026-09-22.svg) | review notes on the design (Inkscape) |

The script of the two PNG files was not kept. To change them, make them again from the scan with the
helpers in `../molar_clamp_concepts/scripts/common.py`.

## See also

Up: [`hardware/mechanical/`](../../README.md). Next: [molar-clamp concepts](../molar_clamp_concepts/README.md),
[design of the parts](../../../../docs/hardware/h11_mechanical_parts.md).

<!-- docs-reviewed: 2026-12-30 -->
