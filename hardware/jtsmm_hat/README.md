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
(two in use), two trigger outputs for the cameras, a USB-C link to the Pi, the HAT+ ID EEPROM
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
| `eeprom/` | HAT+ ID EEPROM sources (`*.txt`) and images (`*.eep`), for boards with vertical (`_vert`) or horizontal (`_hori`) sEMG pins. Board revision 0.0.1 has vertical pins: use `_vert` |
| `plot/` | renders of the first layout revision (the current renders are in `docs/media/`) |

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
  `production/positions_correct.csv`.
- **Parts by hand.** The parts without an LCSC number in `production/bom.csv` are bought
  separately and soldered by hand. These are the Pi header socket `J1` (Samtec
  HLE-120-02) and the sEMG pin headers `J_EMG_P1`, `J_EMG_N1` and `J_EMG_DRL1`. For the sEMG
  headers the LCSC column names the header series `PPH1-06-UA`, which is not an order number.
  The headers bought are in [`../bom/bom.yaml`](../bom/bom.yaml). The test points are bare pads.
- **I2C switch.** `U_MUX1` is an NXP PCA9546APW,118 (LCSC C149507). The schematic symbol and
  the value column of `production/bom.csv` read `TCA9546APW`, the pin-compatible part of TI.

## Assemble and test

1. Solder the hand parts and inspect the board.
2. Before the first power-up, check the rails against the checklist of
   [`h02` §11](../../docs/hardware/h02_custom_hat_shield.md#11-design-review-checklist) and
   [`h07`](../../docs/hardware/h07_power_grounding_safety.md). The board has no reverse-polarity
   protection.
3. Program the ID EEPROM ([`h02_hat_plus_eeprom_flashing.md`](../../docs/hardware/h02_hat_plus_eeprom_flashing.md)).
4. Flash the firmware over SWD or UF2 ([`h08_rp2350_flashing.md`](../../docs/hardware/h08_rp2350_flashing.md),
   [`firmware/jtsmm/`](../../firmware/jtsmm/README.md)) and run its bench commands (`info`,
   `selftest`, `ads_status`).
5. On the Pi (with the recorder software installed, [`software/jtsmm/`](../../software/jtsmm/README.md)), run the host checks and the sEMG check with shorted inputs: connect all twelve sEMG pins and the DRL pin together with jumper wires, so every channel sees zero input and the check shows the noise of the board alone.

```bash
jtsmm doctor --mcu-selftest        # host pre-flight and the firmware self-test
jtsmm emg check --no-impedance     # lead-off, baseline noise and line frequency per channel
scripts/hil/run_bench_hw.sh        # hardware bench matrix (needs JTSMM_HW_REQUIRED=1)
```

The bench values of the recorded board are in [`../bench/tables/`](../bench/tables/).

## See also

Up: [`hardware/`](../README.md). Next: [`firmware/jtsmm/`](../../firmware/jtsmm/README.md),
[`docs/hardware/`](../../docs/README.md#hardware-hardware). Changes planned for the next board
revision: [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md).
