<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# JTS-MM HAT (KiCad project)

The HAT is the circuit board of JTS-MM. It sits on a Raspberry Pi 5, measures six sEMG channels,
reads the two IMUs and triggers the cameras. This folder holds the KiCad 10 project and the files to
order it (board revision 0.0.1).

<p>
<img src="../../docs/media/hat_top.png" alt="Top side of the HAT (KiCad 3-D render)" width="49%">
<img src="../../docs/media/hat_bottom.png" alt="Bottom side of the HAT (KiCad 3-D render)" width="49%">
</p>

*Top side (left) and bottom side (right).*

How the board works is explained in [`h02`](../../docs/hardware/h02_custom_hat_shield.md).

## Order

**You need** an account at a board manufacturer with assembly (the boards of the recordings came from
JLCPCB) and the hand-soldered parts of the table below. The bill of materials prices an order of
five boards.

1. **Check the trigger level of your cameras.** The board gives about 1.8 V, which fits the Raspberry
   Pi Global Shutter Camera. InnoMaker cameras need 3.3 V. Either make the trigger cables with an NPN
   switch, or change two lines of `production/bom.csv` before the order. Give the line `R57, R59` a
   0 Ω 0603 resistor and delete the line `R58, R60`
   ([`h00` §2](../../docs/hardware/h00_build_guide.md#2-hat)).
2. **Upload the board files**, `production/JTS-MM_EMG_IMU_HAT_0.0.1.zip`. Choose 4 layers, 1.6 mm FR4
   and ENIG ([`h02` §10](../../docs/hardware/h02_custom_hat_shield.md#10-manufacturing)).
3. **Choose assembly on both sides** and upload `production/bom.csv` and
   `production/positions_correct.csv`.
4. **Check the part list.** Leave the lines of the sEMG headers (`PPH1-06-UA`) unselected, because
   this is a series name and not an order number. The mux `U_MUX1` shows as `TCA9546APW`, and the part
   ordered is the pin-compatible PCA9546APW (LCSC C149507).
5. **Buy the parts for hand soldering.**

| Part | Product | Pieces |
|---|---|---|
| `J1`, Pi socket | Samtec HLE-120-02-L-DV-BE-A | 1 |
| `J_EMG_P1`, `J_EMG_N1`, sEMG headers, 1 × 6 pins, 2.54 mm | Amphenol 77311-118-06LF | 2 |
| `J_EMG_DRL1`, DRL pin, 1 × 1 pin, 2.54 mm | Amphenol 77311-118-01LF | 1 |

The ID EEPROM `U1` is optional. Delete its line from `bom.csv` to leave it out. Prices are in
[`bom.yaml`](../bom/bom.yaml), group `hat_fab`.

## Assemble and test

The detailed steps with photos are in the [build guide](../../docs/hardware/h00_build_guide.md#2-hat).

> [!WARNING]
> The board has no reverse-polarity protection. Swapped supply wires can damage it.

1. **Solder** `J1` and the sEMG headers. The recordings used right-angle headers, so the pins point
   sideways.
2. **Inspect** the board for solder bridges.
3. **Measure for shorts** and power the board once from a 5 V bench supply
   ([`h02` §12](../../docs/hardware/h02_custom_hat_shield.md#12-bring-up-bench-script)). The four power
   LEDs light, and the voltages are in the
   [ranges of `h07` §6](../../docs/hardware/h07_power_grounding_safety.md#6-acceptance-criteria-power-and-grounding).
4. **Optional: program the ID EEPROM** ([`h02` EEPROM](../../docs/hardware/h02_hat_plus_eeprom_flashing.md)).
   The recorder does not need it.
5. **Flash the firmware** ([`h08`](../../docs/hardware/h08_rp2350_flashing.md)). The green LED
   `LED_HB1` blinks.
6. **Put the HAT on the Pi** and install the recorder
   ([`software/jtsmm/`](../../software/jtsmm/README.md)).
7. **Check the sEMG noise.** Connect all twelve sEMG pins and the DRL pin together with jumper wires
   and run the commands below. Each channel shows less than about 1 µV RMS.

```bash
jtsmm doctor                       # checks of the Pi (add --mcu-selftest once the IMUs are connected)
jtsmm emg check --no-impedance     # noise and line frequency per channel
```

If a step fails, see [`op03`](../../docs/operations/op03_troubleshooting.md). The values of the recorded
board are in [`../bench/tables/`](../bench/tables/). The full hardware test is
`scripts/hil/run_bench_hw.sh`.

## Open the project

Install KiCad 10 and open the project. It brings its own symbols and footprints.

```bash
kicad hardware/jtsmm_hat/jtsmm_hat.kicad_pro
```

## Contents

| Path | What it is |
|---|---|
| `jtsmm_hat.kicad_pro`, `.kicad_sch`, `.kicad_pcb` | project, top-level schematic, 4-layer board |
| `sheets/` | schematic sheets `power`, `mcu`, `emg`, `imu_connectors`, `trigger_io`, `hat_plus` |
| `libs/`, `fp-lib-table`, `sym-lib-table` | symbols and footprints of the project |
| [`../jtsmm_hat_schematics.pdf`](../jtsmm_hat_schematics.pdf) | schematic as PDF |
| `production/` | order files (Gerber, drill, BOM, placement, netlist) |
| `positions.csv` | placement in the format of KiCad, not for the order |
| `fabrication-toolkit-options.json` | settings of the KiCad plugin that wrote `production/` |
| `eeprom/` | contents of the ID EEPROM for upright (`_vert`) and right-angle (`_hori`) sEMG headers |
| `plot/` | renders of the board |

The 3D models of the manufacturers are not in the public release, because of the redistribution terms
of the vendors.

## See also

Up: [`hardware/`](../README.md). Next: [list of the schematic walkthroughs](../../docs/hardware/_schematic_build_guide_conventions.md),
[`firmware/jtsmm/`](../../firmware/jtsmm/README.md), [planned board changes](../../IMPROVEMENTS.md).

<!-- docs-reviewed: 2026-12-30 -->
