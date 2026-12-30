<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# JTS-MM HAT (KiCad project)

The custom Raspberry Pi 5 HAT+ of JTS-MM, board revision 0.0.1, as a KiCad 10 project with its
fabrication files.

<p>
<img src="../../docs/media/hat_top.png" alt="Top side of the HAT (KiCad 3-D render)" width="49%">
<img src="../../docs/media/hat_bottom.png" alt="Bottom side of the HAT (KiCad 3-D render)" width="49%">
</p>

The board carries the ADS1299 sEMG front end (six channels and the bias drive), the RP2350A
microcontroller with its QSPI flash and the camera-trigger buffers, three 7-pin IMU connectors
(two for the IMUs, pin 7 of the third carries the shield of the sEMG cables), two trigger outputs for the cameras, a USB-C link to the Pi, the HAT+ ID EEPROM
and the power tree (boost converter and low-noise LDO for the analog 5 V, LDO for the digital
3.3 V). The design rules and the reasons behind them are in
[`h02_custom_hat_shield.md`](../../docs/hardware/h02_custom_hat_shield.md), one build guide per
schematic sheet is listed in [`docs/README.md`](../../docs/README.md#hardware-hardware).

## Contents

| Path | What it is |
|---|---|
| `jtsmm_hat.kicad_pro`, `jtsmm_hat.kicad_sch`, `jtsmm_hat.kicad_pcb` | the project, the top-level schematic and the 4-layer board |
| `sheets/` | schematic sheets `power`, `mcu`, `emg`, `imu_connectors`, `trigger_io`, `hat_plus` |
| `libs/`, `fp-lib-table`, `sym-lib-table` | project symbols and footprints, loaded relative to the project |
| [`../jtsmm_hat_schematics.pdf`](../jtsmm_hat_schematics.pdf) | the schematic as PDF |
| `production/` | Gerber and drill files (`JTS-MM_EMG_IMU_HAT_0.0.1.zip`), assembly BOM with LCSC part numbers (`bom.csv`), placement (`positions_correct.csv`), `designators.csv`, `netlist.ipc` |
| `positions.csv` | placement in KiCad's own format (the factory file is `production/positions_correct.csv`) |
| `fabrication-toolkit-options.json` | settings of the KiCad Fabrication Toolkit plugin that wrote `production/` |
| `eeprom/` | HAT+ ID EEPROM sources (`*.txt`) and images (`*.eep`), for boards with vertical (`_vert`) or horizontal (`_hori`) sEMG pins. The board of the recordings has right-angle headers in the vertical footprints and carries `_hori` |
| `plot/` | renders of board revision 0.0.1 from KiCad (the renders used in the docs are in `docs/media/`) |

Manufacturer 3D models (`*.stp`, `*.step` in `libs/`) are not in the public release because of
the vendors' redistribution terms.

## Open

Install KiCad 10 and open `jtsmm_hat.kicad_pro`. The footprint and symbol tables point into
`libs/` through `${KIPRJMOD}`, so no global library setup is needed.

```bash
kicad hardware/jtsmm_hat/jtsmm_hat.kicad_pro
```

## Order

- **PCB.** Upload `production/JTS-MM_EMG_IMU_HAT_0.0.1.zip`. The design assumes 4 layers,
  1.6 mm FR4 and ENIG ([`h02` §10](../../docs/hardware/h02_custom_hat_shield.md#10-manufacturing)).
  The bill of materials of the papers prices an order of five boards at JLCPCB
  ([`../bom/bom.yaml`](../bom/bom.yaml), group `hat_fab`).
- **Assembly.** For factory assembly upload `production/bom.csv` and
  `production/positions_correct.csv`. The factory also fits the ID EEPROM `U1`. Delete its line
  from `bom.csv` to leave it out.
- **Trigger level.** The camera outputs give about 1.8 V. For cameras that need 3.3 V at their
  trigger input (the InnoMaker modules of the recordings) without the NPN trigger cables, give
  the line `R57, R59` in `bom.csv` a 0 Ω 0603 resistor and delete the line `R58, R60`
  ([`h00` §2](../../docs/hardware/h00_build_guide.md#2-hat)).
- **Parts by hand.** The parts without an LCSC number in `production/bom.csv` are bought
  separately and soldered by hand. These are the Pi header socket `J1` (Samtec
  HLE-120-02) and the sEMG pin headers `J_EMG_P1`, `J_EMG_N1` and `J_EMG_DRL1`. For the sEMG
  headers the LCSC column names the header series `PPH1-06-UA`, which is not an order number,
  so leave these lines unselected in the parts check of the assembly order. The board of the
  recordings carries right-angle (90°) 2.54 mm headers in the vertical footprints, so the pins
  point sideways ([`h00` §2](../../docs/hardware/h00_build_guide.md#2-hat)). The test points are
  bare pads.
- **I2C switch.** `U_MUX1` is an NXP PCA9546APW,118 (LCSC C149507). The schematic symbol and
  the value column of `production/bom.csv` read `TCA9546APW`, the pin-compatible part of TI.

## Assemble and test

1. Solder the hand parts and inspect the board.
2. Before the first power-up, measure the rails against ground and power the board once from
   a bench supply ([`h02` §12](../../docs/hardware/h02_custom_hat_shield.md#12-bring-up-bench-script)
   steps 2 and 3, ranges in
   [`h07` §6](../../docs/hardware/h07_power_grounding_safety.md#6-acceptance-criteria-power-and-grounding)).
   The board has no reverse-polarity protection.
3. Optional: program the ID EEPROM, which lets Raspberry Pi OS identify the board. The recorder
   does not need it ([`h02_hat_plus_eeprom_flashing.md`](../../docs/hardware/h02_hat_plus_eeprom_flashing.md)).
4. Flash the firmware over SWD or UF2 ([`h08_rp2350_flashing.md`](../../docs/hardware/h08_rp2350_flashing.md),
   [`firmware/jtsmm/`](../../firmware/jtsmm/README.md)) and run its bench commands (`info`,
   `ads_status`). The firmware self-test (`selftest`) expects the IMUs, so run it after they
   are connected ([`h00` §8](../../docs/hardware/h00_build_guide.md#8-imu-cables-and-imus)).
5. On the Pi (with the recorder software installed, [`software/jtsmm/`](../../software/jtsmm/README.md)), run the host checks and the sEMG check with shorted inputs: connect all twelve sEMG pins and the DRL pin together with jumper wires, so every channel sees zero input and the check shows the noise of the board alone.

```bash
jtsmm doctor                       # host pre-flight (add --mcu-selftest once the IMUs are connected)
jtsmm emg check --no-impedance     # lead-off, baseline noise and line frequency per channel
scripts/hil/run_bench_hw.sh        # hardware bench matrix (JTSMM_HW_REQUIRED=1 makes a missing HAT a failure instead of a skip)
```

The bench values of the recorded board are in [`../bench/tables/`](../bench/tables/).

## See also

Up: [`hardware/`](../README.md). Next: [`firmware/jtsmm/`](../../firmware/jtsmm/README.md),
[`docs/hardware/`](../../docs/README.md#hardware-hardware). Changes planned for the next board
revision: [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md).
