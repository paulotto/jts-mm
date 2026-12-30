<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Planned improvements

This list names what the next versions of the board, the printed parts, the firmware and the software
should do better. The current system works as documented. None of these points affects the recordings or
the published results.

## HAT, next board revision

All names are those of the KiCad project in [`hardware/jtsmm_hat/`](hardware/jtsmm_hat/README.md),
revision 0.0.1.

### Easier wiring

| Change | Why | Where |
|---|---|---|
| **Jumper for a 1.8 or 3.3 V trigger** | The outputs give 1.8 V. The InnoMaker cameras need 3.3 to 5 V and therefore a cable with an NPN switch ([trigger cables](docs/hardware/h06_trigger_cable_assembly.md)) | per output, bridge `R57` / `R59` (1.5 kΩ) and disconnect `R58` / `R60` (1.8 kΩ) |
| **Ground pins at the sEMG headers** | The cable shields now need a separate wire to `J_IMU_DP1` pin 7 ([sEMG cables](docs/hardware/h03_emg_cable_assembly.md)) | one or two `AGND` pins next to `J_EMG_P1` / `J_EMG_N1` |
| **Footprint for right-angle sEMG headers** | The cables should leave flat. The recorded board has right-angle headers in upright footprints | `J_EMG_P1`, `J_EMG_N1`, `J_EMG_DRL1` |
| **Pin order of the Debug Probe** | Its cable has SWCLK on pin 1 and ground on pin 2. The board has them the other way round | `J_SWD1`, swap pins 1 and 2 |
| **Better match of Pi socket and stacking header** | The socket needs square 0.64 mm pins. The flat pins of the 13.3 mm extension (BerryBase RPI-CGST-133) lost contact at times | `J1`, or name a square-pin extension in the docs |
| **Pins for an external supply** | The board could run without a Raspberry Pi | new header with 5 V, 3.3 V, `DGND`, `AGND` |

The 3.3 V trigger is possible on revision 0.0.1 by hand. Bridge `R57` and `R59` and remove `R58` and `R60`.

### Corrections and simplifications

| Change | Why | Where |
|---|---|---|
| **Same polarity on all sEMG channels** | On channels 2, 4 and 6 the two inputs are crossed, so the raw signal has the opposite sign. The analyses use amplitudes and are not affected | `RN1` to `RN3`, swap the nets on pins 3 and 4 (or 5 and 6). `J_EMG_P1` pins 2, 4, 6 then reach `IN2P`, `IN4P`, `IN6P` |
| **Only two trigger outputs** | A second buffer only feeds a test pad | remove `U_TP_1`, `R55`, `TP_TRIG1` |
| **Brighter 6.5 V light** | Only about 0.2 mA flows through it | `LED_6V5D_PG1`, `R33` (15 kΩ) smaller within the rating of the power-good pin of `U_BOOST1`, or a transistor |
| **More vias below the microcontroller** | There are 4, the layout checklist asks for at least 9. More vias lower ground impedance and temperature | exposed pad of `U_MCU1` |
| **Net classes and labels** | The USB net classes (`USB_DP`, `USB_DM`) match no net, because the nets are called `/mcu/USB1-*`. One label still says `R_GND_TIE` instead of `NT_GND_TIE1`. The copper is correct | board setup, Eco1 layer |
| **Texts of schematic fields** | Some do not match the circuit ([`h10` review](docs/hardware/h10_schematic_logical_review.md)) | `C32` (feed-forward capacitor), `C64` / `C65` (on DVDD), `R5` (in the bias lead), `U_MUX1` (fitted PCA9546APW) |

After these changes, update the pin order in [`scripts/flash_swd.sh`](scripts/flash_swd.sh) and the build
guides in [`docs/hardware/`](docs/hardware/).

## Printed parts

| Change | Why | Part |
|---|---|---|
| **Spread the sockets for reflective markers** | They lie almost on a line, so Qualisys measures the rotation about this line poorly. A fourth socket off the line would help | head and jaw array, Qualisys version ([known issues](hardware/mechanical/README.md#known-issues)) |
| **Holes for the IMU cable ties** | They are drilled by hand now | IMU seats |
| **Fit map of the teeth attachment** | It would show how well each variant sits on the teeth | `hardware/mechanical/tools/analyses.py` |

## Cameras and time base

**Goal.** The camera should tell by which trigger a frame was exposed. Now it only gives a time stamp of the
Pi. The recorder finds the trigger by counting the trigger periods between frames
([`s06`](docs/software/s06_time_synchronization.md)). This was exact in the recordings and in tests with
many injected faults. A long burst of lost frames with jittering time stamps could still shift it by whole periods.

| Option | What it takes | Limits |
|---|---|---|
| **Frame counter of the CSI-2 receiver** | record the sequence number, if libcamera passes it on | shows frames lost after the sensor, not triggers that the sensor missed |
| **Own camera driver** | a patched `imx296` driver or pipeline handler with a frame counter | must follow every update of Raspberry Pi OS |
| **Exposure signal to the HAT** | a camera with a strobe or sync output and a free microcontroller pin on the next board | exact, needs such a camera |
| **Trigger number as a blinking code in the image** | an LED in view and a driver for it, which revision 0.0.1 does not have (GPIO14) | works with any camera, costs image area |
| **Industrial cameras** | USB3 or GigE cameras that report the trigger number | exact, more expensive, not on the camera ports of the Pi |

## Firmware

**Closer check of the IMU time stamps in firmware 1.2.0.** This version corrects a rare wrong time stamp of an
IMU sample. On the bench ([`fw120_imu_bench.py`](scripts/bench/fw120_imu_bench.py)) it corrected 0.25 to 0.28 % of the samples, about ten times more than the 0.026 %
found wrong before. A log of every read together with a logic analyzer would show whether each correction is
right ([`h05`](docs/hardware/h05_microcontroller_firmware.md)). A take with cameras and sEMG under 1.2.0 is
also open. Both studies used firmware 1.0.0.

## Analysis software

**Faster recovery of the orientation fusion.** The filter restarts when the camera orientations have been
rejected for 1 s and agree with each other. A phase of bad orientations at the start of that time blocks the
restart. Checking only the last second would solve this. It happened once, in a rest phase outside the
evaluated tasks ([`fusion.py`](software/jtsmm/jtsmm/imu/fusion.py)).

**Safer remote viewer.** The live viewer sends plain HTTP on port 8770 without a login, and an SSH tunnel is the
safe way for now ([`op05`](docs/operations/op05_remote_viewer.md)). Planned are HTTPS through a proxy, an
access token and a separate service for viewing only.

## See also

[Repository overview](README.md), [`hardware/jtsmm_hat/`](hardware/jtsmm_hat/README.md),
[`h05` firmware](docs/hardware/h05_microcontroller_firmware.md),
[`s06` time synchronization](docs/software/s06_time_synchronization.md),
[`hardware/mechanical/`](hardware/mechanical/README.md).

<!-- docs-reviewed: 2026-12-30 -->
