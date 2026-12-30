<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Planned improvements

Changes planned for the next versions of the hardware, the firmware and the analysis software.
None of them affects the recordings or the results published so far. The current board works
as documented, and these points make it easier to build, wire and use. Reference designators
are those of the HAT's KiCad project in [`hardware/jtsmm_hat/`](hardware/jtsmm_hat/README.md)
(board revision 0.0.1).

## HAT, next board revision

| Change | Why | Where on the board |
|---|---|---|
| **Keep only the two camera trigger outputs** | The trigger line drives a second buffer that only feeds a test output. The two camera outputs are all the system needs. | `U_TP_1` with `R55` and `TP_TRIG1` can go. `U_CSI_1` drives `J_TRIG_CSI1` and `J_TRIG_CSI2` |
| **Jumper for a 1.8 V or 3.3 V trigger level** | The camera outputs are divided to 1.8 V, the level of the Raspberry Pi Global Shutter Camera. The InnoMaker IMX296 cameras of the recordings take the trigger on an optocoupler input for 3.3 to 5 V, so the recordings needed trigger cables with an NPN switch and a 3.3 V lead from the Pi header ([trigger cables](docs/hardware/h06_trigger_cable_assembly.md)). A jumper per output makes these plain cables again. | Per output, a jumper or solder bridge across `R57` / `R59` (1.5 kΩ) that also disconnects `R58` / `R60` (1.8 kΩ) for 3.3 V. On board revision 0.0.1 the same by hand: bridge `R57` / `R59`, remove `R58` / `R60` |
| **One or two AGND pins at the sEMG connector** | The shielded electrode cables need a ground for their shields. The sEMG headers have none, so the recordings took the shields through a separate wire to pin 7 (`AGND`) of the free IMU connector `J_IMU_DP1` ([sEMG cables](docs/hardware/h03_emg_cable_assembly.md)). | Next to `J_EMG_P1` / `J_EMG_N1` |
| **Footprint for right-angle sEMG headers** | The footprint is that of a vertical pin header, which suits the cables badly. The board of the recordings carries right-angle (90°) 2.54 mm headers in these vertical footprints, so the pins point sideways and the cables leave flat (as in the photos). A footprint made for right-angle headers places them as intended. | `J_EMG_P1`, `J_EMG_N1`, `J_EMG_DRL1` |
| **Inputs of channels 2, 4 and 6 the right way round** | On the even channels the resistor arrays cross the two inputs: pin k of `J_EMG_P1` reaches the inverting input `INkN` of the ADS1299 and pin k of `J_EMG_N1` the non-inverting input `INkP` (channels 1, 3 and 5 are straight). The header nets are named the other way round. The raw signal of the even channels therefore has the opposite sign. This did not affect the recordings, whose analyses use amplitudes and the same wiring in all sessions, but both headers should carry one input type each. | `RN1`, `RN2`, `RN3`: swap the nets on their pins 3 and 4 (or 5 and 6), so `J_EMG_P1` pins 2, 4, 6 reach `IN2P`, `IN4P`, `IN6P` |
| **SWD pin order of the Raspberry Pi Debug Probe** | `J_SWD1` has ground on pin 1 and SWCLK on pin 2, while the Raspberry Pi Debug Probe's 3-pin cable has SWCLK on pin 1 and ground on pin 2, so the cable has to be adapted. Swap the two pins. | `J_SWD1` (pin 1 DGND, pin 2 SWCLK, pin 3 SWDIO) |
| **Brighter power-good LED of the 6.5 V boost converter** | This LED is clearly dimmer than the other power LEDs. It hangs on the converter's power-good pull-up (15 kΩ from 5 V), so only about 0.2 mA flows. A smaller pull-up within the rating of the power-good pin, or a transistor, makes it as bright as the others. | `LED_6V5D_PG1`, `R33` (15 kΩ), `R34` (470 Ω), `U_BOOST1` |
| **Pins for an external supply** | Dedicated 5 V, 3.3 V, DGND and AGND pins let the board run from a supply other than the Raspberry Pi, for bench work and other hosts. | New header |
| **A stacking header that fits the socket** | The HAT's Pi socket (Samtec HLE) takes square 0.64 mm posts. With the M.2 HAT+ in between, the recordings used a 13.3 mm stacking extension with thin rectangular pins (BerryBase RPI-CGST-133), which made intermittent contact on the bench. Name a square-pin extension in the documentation, or choose a socket that also grips rectangular pins. | `J1` |
| **More vias in the exposed pad of the RP2350A** | The board has 4 vias in the exposed ground pad of `U_MCU1`. The layout checklist asked for at least 9 (its source is not recorded). More vias lower the ground impedance and the temperature of the chip. | `U_MCU1` exposed pad ([`h10` layout](docs/hardware/h10_kicad_pcb_layout_guide.md)) |
| **Net classes and labels that match the board** | The USB net-class patterns (`USB_DP`, `USB_DM`) match no net, because the nets are called `/mcu/USB1-*`, and the Eco1 layer still names the old `R_GND_TIE` instead of `NT_GND_TIE1`. Neither changes the copper. | Board setup, Eco1 layer |
| **Schematic field texts** | Some description fields do not match the circuit: `C64`/`C65` ("+3V3 pad", they sit on DVDD), `C32` ("NR pin filter", it is the feed-forward capacitor of the boost converter), `R5` ("EMG input series R", it is in the bias lead), and the value `TCA9546APW` of `U_MUX1`, whose fitted part is the NXP PCA9546APW. | Schematic fields ([`h10` review](docs/hardware/h10_schematic_logical_review.md)) |

After these changes, update [`scripts/flash_swd.sh`](scripts/flash_swd.sh) (its help text names
the pin order of `J_SWD1`) and the build guides in [`docs/hardware/`](docs/hardware/).

## Printed parts

| Change | Why | Part |
|---|---|---|
| **Spread the reflective-marker sockets** | The three sockets for reflective markers lie close to a line, so a motion-capture system fixes the rotation about the long axis poorly. Spread them as far as the part allows, ideally with a fourth socket off the line. | Head and mouth markers, Qualisys + ArUco version ([known issues](hardware/mechanical/README.md#known-issues)) |
| **Holes for the IMU cable ties** | The IMU breakouts are held in their seats by two cable ties through the four corner holes of the board and four holes that were drilled by hand into the printed seat. Holes in the CAD make the mounting repeatable. | IMU seats of the head and mouth markers |
| **Fit map of the teeth attachment** | Contact and gap of each variant on the teeth scan are not computed. A fit map in `hardware/mechanical/tools/analyses.py` would compare the variants by how they sit. | Teeth attachment variants ([`hardware/mechanical/`](hardware/mechanical/README.md)) |

## Cameras and time base

**The camera stack does not tell which trigger exposed a frame.** The HAT stamps every trigger
edge on its master clock, but the camera stack of Raspberry Pi OS (the `imx296` kernel driver,
libcamera and Picamera2) delivers each frame only with a timestamp of the Pi's clock and no
trigger index. The recorder therefore assigns each frame to a trigger by counting the trigger
periods between successive frame timestamps, after anchoring the first frame on the trigger
closest to its timestamp ([`s06`](docs/software/s06_time_synchronization.md) §4.1). This is exact
in the recordings and under replayed faults far beyond them, but it relies on the timing of the
frames. A long burst of lost frames together with jitter of the timestamps can shift the
assignment by whole periods (the systems paper and its supplement give the limits). Ways to make
the assignment exact by construction:

| Option | What it takes | Remarks |
|---|---|---|
| **Frame counter from the CSI-2 receiver** | Check whether libcamera passes the V4L2 buffer sequence number of the receiver through to Picamera2, and record it | No hardware change. Gaps in the sequence show frames lost after the sensor, though not triggers the sensor missed |
| **Custom camera driver or libcamera pipeline handler** | A patched `imx296` driver (or pipeline handler) that reads a frame counter from the sensor, if its embedded data provides one, or stamps the frame-start interrupt and exposes it as metadata | Most direct software route; needs kernel or libcamera work that must be kept in step with Raspberry Pi OS updates |
| **Exposure signal back to the HAT** | A camera module with a strobe or flash output (or the sensor's sync output, where the module exposes it) wired to a free MCU input, so the firmware counts and stamps the real exposures | Exact on the hardware side; needs a module with such an output and a free GPIO on the next HAT revision |
| **Trigger index in the image** | The MCU blinks a binary code of the trigger index on an LED in the field of view (the firmware drives GPIO14 for a sync LED, but board revision 0.0.1 has no LED driver on it) | Works with any camera; costs image area and decoding time |
| **Industrial cameras with trigger counters** | USB3 or GigE cameras that report a trigger or frame ID in their metadata | Exact and documented, but more expensive and not on the Raspberry Pi CSI ports |

## Firmware

**Trace-level check of the 1.2.0 edge association.** Firmware 1.2.0 (edge-latch fix and IMU
timestamp counters) passed the bench test on the HAT with both IMUs
([`scripts/bench/fw120_imu_bench.py`](scripts/bench/fw120_imu_bench.py), 2026-12-04). It took
the rescued edge in 0.25–0.28 % of the reads, about ten times the wrong edges found in the trace
study (0.026 %). A per-read log (a trace build) with a logic-analyzer capture of INT would show
whether every rescue is a correction ([`h05`](docs/hardware/h05_microcontroller_firmware.md)
§12.1). The camera and sEMG paths under 1.2.0 still need a take on the full rig. The recordings
of both studies used firmware 1.0.0.

## Analysis software

**Restart of the orientation fusion from the last second of a rejected run.** The Kalman filter
of the IMU fusion ([`software/jtsmm/jtsmm/imu/fusion.py`](software/jtsmm/jtsmm/imu/fusion.py))
starts anew when a run of rejected optical orientations has lasted 1 s and its innovations agree
with each other. The spread is taken over the whole run. A run that begins while the pointer
covers the tags therefore cannot restart later, although the optics have recovered, and the
filter runs on the IMU alone until an orientation passes the gate. In the comparison takes this
happened in the rest phase of one participant, outside the evaluated movement tasks. Taking the
spread over the last second of the run removes it.

**Remote viewer behind a proxy.** The live viewer ([`op05`](docs/operations/op05_remote_viewer.md))
serves plain HTTP on port 8770 to the local network, without authentication (an SSH tunnel is
the fallback). Options for a shared network are HTTPS through an nginx or Caddy proxy (for example on port
8443, with a `/viewer` path prefix), an access token or basic authentication, and a separate
`jtsmm-viewer.service` that runs only `jtsmm view` and replay.

## See also

Up: [repository overview](README.md). The board as built:
[`hardware/jtsmm_hat/`](hardware/jtsmm_hat/README.md). Firmware:
[`h05`](docs/hardware/h05_microcontroller_firmware.md). Time base:
[`s06`](docs/software/s06_time_synchronization.md). Printed parts:
[`hardware/mechanical/`](hardware/mechanical/README.md).
