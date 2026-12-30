<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Camera trigger cable with NPN switch (KiCad schematic)

The InnoMaker IMX296 cameras of the recordings take their trigger on an optocoupler input that
needs 3.3 to 5 V. The HAT (board revision 0.0.1) gives about 1.8 V on `J_TRIG_CSI1` and
`J_TRIG_CSI2`, the level of the Raspberry Pi Global Shutter Camera. For the recordings, each
trigger cable therefore got a small NPN transistor that switches the 3.3 V of the Raspberry Pi
header through the camera's trigger input. This folder holds the schematic of that cable.

![Schematic of the trigger cable with the NPN switch and, for reference, the trigger input inside the camera](trigger_cable.png)

## Contents

| File | What it is |
|---|---|
| [`trigger_cable.kicad_sch`](trigger_cable.kicad_sch), [`trigger_cable.kicad_pro`](trigger_cable.kicad_pro) | KiCad 10 schematic of cable 1. Cable 2 is the same with `J_TRIG_CSI2` and header pin 17. |
| [`trigger_cable.pdf`](trigger_cable.pdf) | The schematic as PDF, with the notes on the parts. |
| [`trigger_cable.png`](trigger_cable.png) | The drawing part of the PDF, for the docs. |

The cable has the HAT plug `J_TRIG_CSI1`, the base resistor `R1` (470 Ω), the NPN transistor
`Q1` and a lead `J_3V3` to pin 1 (3V3) of the Raspberry Pi header, reached on the stacking
extension below the HAT. The right box shows the trigger input of the camera board as its
manual draws it (connector `J3`, series resistor `R4`, optocoupler `A2`, pull-down `R5` on the
sensor's trigger pin FSIN). It is not part of the cable and is excluded from the bill of
materials. Parts, wiring and assembly steps are in the
[trigger cable assembly page](../../docs/hardware/h06_trigger_cable_assembly.md).

The cable is not needed with a HAT whose trigger outputs give 3.3 V (`R57` and `R59` bridged,
`R58` and `R60` removed) or with a camera whose trigger input takes 1.8 V logic. Then a plain
twisted pair connects the HAT to the camera.

## How to use

After an edit in KiCad, run the electrical rules check (0 violations on 2026-12-17) and export
the PDF and the image again:

```bash
cd hardware/trigger_cable
kicad-cli sch erc trigger_cable.kicad_sch
kicad-cli sch export pdf -o trigger_cable.pdf trigger_cable.kicad_sch
pdftoppm -r 200 -x 160 -y 330 -W 1800 -H 510 -png -singlefile trigger_cable.pdf trigger_cable
```

## Not implemented

A jumper per trigger output to choose 1.8 V or 3.3 V on the HAT, planned for the next board
revision ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

## See also

Up: [`hardware/`](../README.md). Next: [trigger cable assembly](../../docs/hardware/h06_trigger_cable_assembly.md),
[trigger I/O walkthrough](../../docs/hardware/h06_trigger_io_schematic_build_guide.md),
[synchronization](../../docs/hardware/h06_synchronization.md).

<!-- docs-reviewed: 2026-12-17 -->
