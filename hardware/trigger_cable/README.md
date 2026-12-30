<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Camera trigger cable with NPN switch (KiCad schematic)

This folder holds the schematic of the trigger cable for cameras that need 3.3 to 5 V at their
trigger input, such as the InnoMaker cameras of the recordings. How to build the cable is in
[`h06` cables](../../docs/hardware/h06_trigger_cable_assembly.md).

![Schematic of the trigger cable with the NPN switch and, for reference, the trigger input inside the camera](trigger_cable.png)

**The idea.** The HAT gives only about 1.8 V, which is too low for the optocoupler in the camera. A
small NPN transistor in the cable acts as a switch. The weak signal of the HAT opens and closes it,
and the switch passes the 3.3 V of the Raspberry Pi header through the trigger input of the camera.

**When you do not need it.** A plain twisted pair is enough for a camera that takes 1.8 V logic, or for
a HAT with 3.3 V trigger outputs (`R57` and `R59` bridged, `R58` and `R60` removed).

## Parts of the cable

| Ref | Part |
|---|---|
| `J_TRIG_CSI1` | plug at the HAT, JST SHR-02V-S-B (cable 2: `J_TRIG_CSI2`) |
| `R1` | base resistor, 470 Ω |
| `Q1` | NPN transistor, 2N3904, BC547B or MMBT3904 |
| `J3_CAM` | plug at the camera, pin 1 Trig+, pin 2 Trig− |
| `J_3V3` | lead to 3.3 V, pin 1 of the Raspberry Pi header (cable 2: pin 17) |

The right box of the schematic shows the trigger input inside the camera, for reference only.

## Contents

| File | What it is |
|---|---|
| [`trigger_cable.kicad_sch`](trigger_cable.kicad_sch), [`trigger_cable.kicad_pro`](trigger_cable.kicad_pro) | KiCad 10 schematic of cable 1 |
| [`trigger_cable.pdf`](trigger_cable.pdf) | the schematic as PDF, with notes on the parts |
| [`trigger_cable.png`](trigger_cable.png) | the drawing of the PDF, for the docs |

## Export after an edit

The rules check must report 0 violations.

```bash
cd hardware/trigger_cable
kicad-cli sch erc trigger_cable.kicad_sch
kicad-cli sch export pdf -o trigger_cable.pdf trigger_cable.kicad_sch
pdftoppm -r 200 -x 160 -y 330 -W 1800 -H 510 -png -singlefile trigger_cable.pdf trigger_cable
```

## See also

Up: [`hardware/`](../README.md). Next: [build the cable](../../docs/hardware/h06_trigger_cable_assembly.md),
[trigger circuit on the HAT](../../docs/hardware/h06_trigger_io_schematic_build_guide.md),
[synchronization](../../docs/hardware/h06_synchronization.md).

<!-- docs-reviewed: 2026-12-30 -->
