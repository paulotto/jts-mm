<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h06 — Synchronization (design note)

How all streams of a JTS-MM recording end up on one time base, and how well that works. Read it
before you change the trigger, the firmware time stamps or the clock fit on the Pi. The circuit
of the trigger is in the [trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md), the
host software in [`s06`](../software/s06_time_synchronization.md).

The rule: there is one master clock, the hardware timer of the RP2350A. Every record carries
`t_master_us`, microseconds since the microcontroller booted (64 bit, so it never wraps). All
other clocks are mapped onto it.

## At a glance

| Stream | Clock source | How it reaches `t_master_us` | Achieved |
|--------|--------------|------------------------------|----------|
| sEMG (ADS1299) | ADC oscillator | firmware stamps each data-ready edge | interval SD about 9.5 µs, P99.9 about 55 µs, max about 130 µs |
| IMUs (2× BNO085) | sensor-hub clock | firmware stamps each interrupt edge | edge latency at most 0.85 ms (h05 §12.1) |
| Cameras (2× IMX296) | trigger pulse from the RP2350A | each frame gets the time of its trigger pulse | residual 4.6 µs RMS (2.4 to 9.3 µs per camera stream), at most 66 µs inside the tasks |
| Pi clock | Linux `CLOCK_MONOTONIC` | handshakes at take start and end, affine fit | used for events, phases and the camera pairing |

The camera numbers are from the 13 adults of the dataset ([`an20`](../analysis/an20_acquisition_quality.md) §2).
The sEMG numbers are from the comparison takes of the systems paper.

Two words used below:

- **Hardware synchronization:** a shared electrical signal or a stamp taken by the
  microcontroller at a sensor edge. sEMG, IMUs and the triggered cameras are synchronized this
  way.
- **Software synchronization:** a device keeps its own clock and the Pi maps its time stamps
  afterwards. Only the Pi clock itself is handled this way in the built system.

## 1. Architecture

The clock tree is drawn in [`01_architecture.md` §3](../01_architecture.md#3-timing). The
microcontroller stamps the ADS1299 at its data-ready edge and both BNO085 at their interrupt
edge. A PIO state machine makes the camera trigger and reports every exposure-start edge to the Pi
as a `TRIGGER_EVENT` with a running `trigger_id`. The camera's `SensorTimestamp` and the Pi's
`CLOCK_MONOTONIC` are foreign clocks that the Pi maps.

### 1.1 Implementation status

| Piece | Status |
|-------|--------|
| `t_master_us` on sEMG, IMU and `TRIGGER_EVENT` records | built |
| PIO trigger `trigger_gen` with fan-out to both cameras | built. High and low time are loaded once per `trig_start` and reused every period |
| `TRIGGER_EVENT` stamp | taken in the PIO interrupt at the exposure-start edge (`flags[0]` = 1). A timer takes over only if the interrupt stays silent (`flags[0]` = 2), §3.1 |
| Camera rows (`t_master_us`, `SensorTimestamp`, `trigger_id`) | built. libcamera does not report the trigger id, so the Pi pairs the first frame with the trigger nearest its mapped `SensorTimestamp` and then follows the cadence ([`s06`](../software/s06_time_synchronization.md) §4.1) |
| Pi clock fit | built. 8 `pps` handshakes at take start and 8 at take end (`host.capture.pps_samples`). The final fit maps `/events` and `/phases` and anchors the camera pairing. Camera rows keep the trigger time |
| Stored video | none. Only preview JPEGs and the optical results are stored |
| Sync LED for webcams (Track A) | firmware only, no driver on the board and no detection on the Pi (§4) |

## 2. Timing budget per stream

| Stream | Mechanism | Design budget | Measured |
|--------|-----------|---------------|----------|
| sEMG | data-ready edge, polled by the sensor core (no interrupt) | below 100 µs | see At a glance. Late stamps happen when the loop serves the IMU bus. An interrupt latch is planned |
| IMU | interrupt edge | below 50 µs from the edge to the stamp | up to 0.85 ms edge latency. 0.026 % of the reads in a traced bench recording took a wrong edge (about one period off). A small share of the orientation intervals steps backwards, mostly from the sensor's own report timing ([h04 §6.2](h04_imu_subsystem.md#backward-imu-stamps)) |
| Cameras | hardware trigger | below 100 µs | 4.6 µs RMS (At a glance) |
| Pi clock | `pps` handshakes | below 1 ms | offset-only fit below 30 s of handshake span, free slope above |

## 3. Camera trigger path

### 3.1 Pulse generation

The PIO state machine `trigger_gen` drives GPIO13 (`TRIG_PIO`) with a 1 MHz PIO clock. The
recordings used 40 Hz with a 12 ms low time (template `software/jtsmm/etc/jtsmm.yaml`).

- **Edges** come from the PIO, so their placement is exact to the PIO clock.
- **Pulse width** is set by `mcu.trigger.pulse.width_us`. In the IMX296 fast trigger mode the
  low time is the exposure.
- **Stamp.** The PIO raises interrupt flag 0 on the instruction that makes the exposure-start
  edge (`irq set 0 side 0` in `trigger_gen.pio`), and `trigger_pio.c` reads `t_master_us()` in
  that interrupt. The stamp is a measurement of the edge. A timer with the same period runs as a
  watchdog: if the interrupt is silent for two periods, the timer stamps the rest of the run,
  fills in the missed ids and the firmware logs `TRIGGER STAMP FALLBACK`. `flags[0]` records the
  source (1 PIO interrupt, 2 timer, 0 firmware before 2026-09), `flags[1]` the fallback. The
  command `trig_stamp timer` selects the timer path for a comparison. `trig_status` shows both.
- **Period.** The PIO loop needs a few extra cycles per period. `trigger_timing.c` subtracts them,
  so the pin period equals `period_us` exactly (tested in
  `firmware/jtsmm/tests/test_trigger_timing.c`). Before 2026-09 this was missing. At 60 Hz the
  pin then ran 4 µs per frame slow, a full frame every 69 s. `trig_comp off` restores the old
  behaviour for a scope comparison on `TP_TRIG1`.
- **Lost edges.** One interrupt flag cannot count pulses. If an interrupt is served late, the
  next edge merges into it. The interrupt handler therefore counts edges against the pin
  schedule, `k = max(1, floor((t − ref + T/16) / T))`, and advances `trigger_id` by `k`. The Pi
  then sees a gap instead of pairing every later frame with the wrong id. `trig_status` shows
  `lost_edges`, and the log says `TRIGGER EDGES LOST`. The trigger interrupt has the highest
  priority on the communication core (`platform.irq.trigger`, NVIC 0x00 to 0x60, all others at
  0x80).
- **Which edge.** With `polarity: imx296_fast` the stamped edge is the start of the exposure.
  With `active_high` it is the end. `trig_status` prints `edge=…`.

**IMX296 fast trigger.** Exposure starts when the trigger input goes low and ends when it goes
high, so the exposure is the low time plus about 14.26 µs. The frame rate follows the pulse rate.
The mode is switched on with `echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode`, which
`jtsmm doctor` checks.

**Idle level.** Between runs the line rests at the inactive level of the polarity, high for
`imx296_fast`. The firmware sets it at boot, at `config apply` and at `trig_stop`, and every run
starts with the high phase, so no stray exposure-start edge appears. A `trig_stop` during the low
phase ends that exposure early: one short frame whose `TRIGGER_EVENT` already exists. The panel LED
shares the line, so it is lit while idle and blinks dark with the exposures. With the NPN cables of
the InnoMaker cameras the optocoupler in the camera is on while idle.

### 3.2 Fan-out

Two 74LVC2G241 buffers copy `TRIG_PIO` to three outputs:

| Output | Goes to | Notes |
|--------|---------|-------|
| `J_TRIG_CSI1` | camera 1 | divider 1.5 kΩ / 1.8 kΩ gives about 1.8 V |
| `J_TRIG_CSI2` | camera 2 | as camera 1 |
| `TP_TRIG1` | scope | 50 Ω series, about 3.3 V |

The fourth buffer output is not connected. Circuit and part names:
[trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md).

- **Camera inputs.** Camera boards label the pair XTR+ and XTR− (InnoMaker: Trig+ and Trig−).
  XTR− is the return, not a second input. The 1.8 V output suits the bare sensor input of the
  Raspberry Pi Global Shutter Camera. The InnoMaker IMX296 modules of the recordings have an
  optocoupler input for 3.3 to 5 V. Their cables switch the 3.3 V of the Pi header with an NPN
  transistor, which does not invert, so `polarity: imx296_fast` stays
  ([cable page](h06_trigger_cable_assembly.md)).
- **Skew.** Both camera outputs switch within 2 ns of each other. The NPN switch and the camera's
  optocoupler add a delay of a few microseconds per camera (data sheet values, not measured on the
  rig). It is constant for a given cable and camera, so it shifts the offset of §3.3 and adds no
  jitter.
- **Not used:** the XVS, XHS and MAS pins of some IMX296 boards. They are for sensor-to-sensor
  synchronization ([`h01`](h01_camera_subsystem.md) §3.1.1).

### 3.3 Camera reaction

In fast trigger mode each pulse gives one frame. The `SensorTimestamp` of libcamera is the
start-of-frame time on the Pi clock (`CLOCK_BOOTTIME`, equal to `CLOCK_MONOTONIC` on a Pi that does
not suspend). The offset between the trigger stamp and `SensorTimestamp` is constant for a rig.
The camera rows store the trigger time, so this offset does not enter the data.

### 3.4 Trigger profiles and host checks

The trigger settings live under `mcu.trigger` in the configuration file
([`s08`](../software/s08_runtime_configuration.md)). The firmware resolves them in
`firmware/jtsmm/src/domain/trigger_config.c`.

| Profile | `rate_hz` | `pulse.width_us` | Use |
|---------|-----------|------------------|-----|
| `imx296_dual_csi` | 30 | 12000 | both cameras. The template overrides the rate to 40 Hz |
| `imx296_high_fps` | 100 | 2000 | fast motion |
| `bench_scope` | 10 | 1000 | scope check |
| `track_a_led` | 30 | 200 | webcams with sync LED (not built, §4) |
| `custom` | explicit | explicit | full control |

All three outputs always pulse, because the buffer enables are tied on. The firmware refuses any
other `outputs` combination and `sync_led: true`.

Before a recording, `software/jtsmm/jtsmm/config/validate.py` checks that `mcu.trigger.rate_hz`
equals `expect_rate_hz` of every camera and that the camera exposure does not exceed the pulse
width plus 14.26 µs.

Order at the start of a take: `trigger_mode` set, `config apply`, sEMG and IMU streams and `pps`
handshakes, cameras streaming, then `trig_start` (`host.capture.trigger_after_cameras`, default
true), so the first frame pairs with pulse 1 ([`s06`](../software/s06_time_synchronization.md)).

For the trigger alone, without sEMG, IMU or a session, use `jtsmm trigger` (options `--rate`,
`--width-us`, `--stop`, `--status`). It sends only the trigger commands and no `config apply`.

### 3.5 Polarity check before the first recording

With a scope on `TP_TRIG1` and ground on `TP_DGND_TRIG1`:

1. Flash the firmware and apply the configuration (`jtsmm config apply`).
2. Start the trigger with `jtsmm trigger`.
3. Rate as configured (40 Hz with the template), low time 12 ms.
4. Before the start and after `trig_stop` the line is high, and the first edge after the start is
   the falling exposure-start edge one high phase later. A `trig_stop` during the low phase returns
   the line high without an extra falling edge.
5. On the Pi, `trigger_mode` is 1 (`jtsmm doctor`). The cameras deliver no frame while the
   trigger is idle.
6. In a short test recording, `trigger_id` increases by one per pulse and the frame count of each
   camera matches the trigger count to within one.

Firmware details: [`h05`](h05_microcontroller_firmware.md) §4.1 and
[`firmware/jtsmm/README.md`](../../firmware/jtsmm/README.md).

## 4. Sync LED for webcams (Track A, not built)

Webcams have no trigger input. The design for them is optical: the microcontroller flashes a
visible LED in the view of all cameras at known `t_master_us` times, and the Pi finds the flash in
the images and fits each camera clock to the master clock.

What exists: the firmware drives GPIO14 (`SYNC_LED_PIO`) from a timer and sends one
`LED_FLASH_EVENT` per flash with its `flash_id` (command `flash on`, profile `track_a_led`). What
does not exist: the LED driver and connector on the board (the `SYNC_LED_PIO` line ends at the
`mcu` sheet) and the flash detection and fit on the Pi.

Design notes for a later build:

- a white LED of 15 to 25 mA on a cable, switched by a small MOSFET, placed so that all cameras see
  it without covering the face tags;
- pulses of 200 µs to 2 ms at about 1 Hz, with a burst at the start of the take;
- detection by the summed brightness in a small image region around the LED;
- one pairing is only good to half a frame interval (8 ms at 60 frames per second), so the fit
  needs tens to hundreds of flashes to reach about 1 to 3 ms.

This LED is not an infrared ring for retroreflective markers. The tag tracking of JTS-MM needs no
infrared light ([`h07`](h07_power_grounding_safety.md) §1.2).

## 5. Clock fit on the Pi

For a foreign clock `k` the Pi fits

```text
t_master_us = a_k · t_local + b_k
```

sEMG and IMUs need no fit, because the firmware already stamps them.

| Mechanism | Status |
|-----------|--------|
| Pi clock from `pps` handshakes | built. The firmware answers each `pps` with a `PPS_REPLY` stamped on arrival; the Pi takes the midpoint of its send and receive times and drops round trips above 30 ms. Offset only below 30 s of span, free slope above |
| Camera frame to trigger | built. Exact id when available, otherwise the PPS-anchored first frame and cadence tracking |
| Fit of `SensorTimestamp` to trigger time | built as a diagnostic. The stored camera time is the trigger time |
| Webcam clocks from LED flashes | not built (§4) |

Code: [`software/jtsmm/jtsmm/sync/clock_align.py`](../../software/jtsmm/jtsmm/sync/clock_align.py).
Details: [`s06`](../software/s06_time_synchronization.md).

## 6. Validation

**Done.** The dataset paper and [`an20`](../analysis/an20_acquisition_quality.md) evaluate the time
base from the recordings themselves:

- the camera time base as the residual of each frame against a sliding fit of its own camera
  stream (4.6 µs RMS, §2);
- the lag between IMU and camera from the angular speed of the jaw array in both systems
  ([`an20`](../analysis/an20_acquisition_quality.md) §3);
- the sEMG stamp jitter from the comparison takes of the systems paper.

**Not done.** A scope measurement of the exposure itself was planned: scope on `TP_TRIG1` and on
an exposure-active pin of each camera, read out over SCPI, giving the delay from the trigger to the
exposure and its jitter. There is no tool for it in the repository. It would also measure the
delay of the NPN cables (§3.2).

## 7. Storage of the time base

`session.h5` stores every stream on `t_master_us` only. The data of the clock fit is kept for
checks in the group `/sync`:

- attribute `report_json`: the Pi clock fit (`pi_to_master` with `n_samples`, `mode`,
  `span_s`), the camera pairing, the start order (`capture_order`) and the counters;
- datasets under `/sync/drops`: for each camera with frames that found no trigger, the number of those frames (Python writer only).

The layout of the whole file is in [`s02`](../software/s02_data_pipeline.md) §8. Analysis code
needs no clock conversion. It indexes everything by `t_master_us`.

## 8. Failure modes

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| No camera frames, or frames without `t_master_us` | no trigger pulses reach the camera | scope on `TP_TRIG1` and `TP_CSI1`/`TP_CSI2`. Check the cable, `trigger_mode` and, for an InnoMaker camera, the NPN cable ([cable page](h06_trigger_cable_assembly.md)) |
| All camera rows shifted by a constant | the first frame paired with a wrong trigger | check `capture_order` in `report_json`. Keep `trigger_after_cameras: true` ([`s06`](../software/s06_time_synchronization.md) §4.1) |
| `TRIGGER EDGES LOST` in the log | trigger interrupt served too late | check `lost_edges` in `trig_status`. The gap is visible in `trigger_id` |
| `TRIGGER STAMP FALLBACK` in the log | the PIO interrupt stopped | the timer stamps the rest of the run (`flags[0]` = 2). Report it with the firmware log |
| Pi fit with `mode: offset_only` for a long take | fewer than two handshake passes | check that the firmware answers `pps` and that `pps_samples` is not 0 |
| Pi clock steps during a take | time synchronization of the system clock | the recorder uses the monotonic clock. A step of its rate shows as a short residual peak and is followed by the fit |

The 64-bit `t_master_us` (`firmware/jtsmm/src/runtime/timebase.c`) does not wrap in practice.

## 9. Possible extensions

- A GPS pulse-per-second input on a spare GPIO for absolute UTC time. The board has no such input,
  and there is no PIO program for it.
- PTP (IEEE 1588) on the Pi's Ethernet port, if a lab needs alignment with other equipment.
- The scope validation of §6.

## See also

[trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md),
[trigger cables](h06_trigger_cable_assembly.md),
[`s06` time synchronization](../software/s06_time_synchronization.md),
[`h05` firmware](h05_microcontroller_firmware.md),
[`an20` acquisition quality](../analysis/an20_acquisition_quality.md).

<!-- docs-reviewed: 2026-12-17 -->
