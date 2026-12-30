<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h06 — Synchronization (design note)

A muscle becomes active shortly before the jaw moves. To measure how long before, sEMG, IMUs and
cameras must share one time axis. This page explains how JTS-MM gets there, how exact it is, and how
to check the camera trigger before a recording. The circuit of the trigger is in the
[trigger sheet](h06_trigger_io_schematic_build_guide.md), the software on the Pi in
[`s06`](../software/s06_time_synchronization.md).

## At a glance

| Stream | How it gets its time | Achieved |
|--------|----------------------|----------|
| sEMG | stamped when a sample is ready | interval varies by about 9.5 µs (SD), at most about 130 µs |
| IMUs | stamped when a report is ready | stamp at most 0.85 ms after the signal |
| Cameras | time of the trigger pulse that started the exposure | 4.6 µs RMS, at most 66 µs inside the tasks |
| Raspberry Pi clock | mapped by a handshake over USB | used for events and phases |

The camera numbers come from the 13 adults of the dataset
([`an20`](../analysis/an20_acquisition_quality.md) §2), 2.4 to 9.3 µs per camera stream. The sEMG
numbers come from the comparison takes of the systems paper.

## 1. The idea: one master clock

Every device has its own clock, and no two clocks run at exactly the same speed. If each sensor used
its own, the streams would drift apart by an unknown amount. JTS-MM therefore has only one clock that
counts, the hardware timer of the microcontroller on the HAT. Its time is `t_master_us`, microseconds
since the microcontroller started.

There are two ways to bring a stream onto this clock:

- **Hardware synchronization.** An electrical signal marks the moment, and the microcontroller reads
  its clock at this signal. sEMG, IMUs and cameras work this way.
- **Software synchronization.** A device keeps its own clock, and its times are converted afterwards.
  Only the clock of the Raspberry Pi is handled this way.

The clock tree is drawn in [`01_architecture.md` §3](../01_architecture.md#3-timing). A shorter
introduction is in the [theory page](../05_theory.md#1-one-clock-for-everything).

### 1.1 Implementation status

| Piece | Status |
|-------|--------|
| `t_master_us` on every sEMG, IMU and trigger record | built |
| One trigger for both cameras, stamped at the exposure start | built |
| Camera rows with `t_master_us`, `SensorTimestamp` and `trigger_id` | built. The Pi pairs each frame with its trigger ([`s06`](../software/s06_time_synchronization.md) §4.1) |
| Mapping of the Pi clock | built. It places `/events` and `/phases` and supports the pairing |
| Sync LED for webcams (Track A) | firmware only (§4) |

Videos are not stored, only preview images and the optical results.

## 2. Accuracy per stream

| Stream | Design goal | Measured | Limit |
|--------|-------------|----------|-------|
| sEMG | below 100 µs | SD 9.5 µs, P99.9 about 55 µs, max about 130 µs | the core may be busy with an IMU when a sample is ready |
| IMUs | below 50 µs from signal to stamp | up to 0.85 ms | the IMU's own report timing ([h04 §6.2](h04_imu_subsystem.md#backward-imu-stamps)) |
| Cameras | below 100 µs | 4.6 µs RMS | |
| Pi clock | below 1 ms | | round trip over USB (§5) |

The IMU limit concerns the stamp. The orientation itself also lags the cameras by a few
milliseconds, because the IMU filters its data
([`h05`](h05_microcontroller_firmware.md) §12.2).

## 3. Camera trigger path

The cameras do not run freely. For each frame the microcontroller sends a pulse, and both cameras
expose while the line is low. The frame time is then known, because the microcontroller made it.

### 3.1 Pulse generation

A small hardware program (PIO) in the microcontroller switches GPIO13 with a 1 MHz clock. The
processor is not involved, so nothing can delay an edge. In the recordings the rate was 40 Hz and the
line was low for 12 ms per pulse.

**Exposure.** The IMX296 sensor runs in its fast trigger mode. The exposure starts when the line goes
low and ends when it goes high:

```text
exposure time = low time + 14.26 µs
```

The low time is set by `mcu.trigger.pulse.width_us`. The frame rate follows the pulse rate.

**Time stamp.** The edge that starts the exposure raises an interrupt, in which the firmware reads
`t_master_us`. It sends the time and a running number as a `TRIGGER_EVENT`. This interrupt has the
highest priority on its core.

| Case | What happens |
|------|--------------|
| The interrupt comes late and an edge is missed | the firmware computes from the period how many edges passed and advances `trigger_id` by this number. The Pi sees a gap, and later frames keep the right number. Log: `TRIGGER EDGES LOST` |
| The interrupt is silent for two periods | a timer takes over the stamps for the rest of the run. Log: `TRIGGER STAMP FALLBACK` |

`flags[0]` of each event names the source of the stamp (1 interrupt, 2 timer, 0 firmware before
2026-09). The number of passed edges is

```text
k = max(1, floor((t − t_ref + T/16) / T))
```

with the current time `t`, the last expected edge `t_ref` and the period `T`.

**Polarity and idle level.** With `polarity: imx296_fast` the stamped edge is the start of the
exposure, with `active_high` its end. Between runs the line stays at the level at which the cameras
do not expose, high for `imx296_fast`. The LED `LED_TRIG1` hangs on the same line. It is lit while
idle and goes dark during each exposure. If you stop the trigger during an exposure, the last frame
is shorter.

**Exact period.** The firmware subtracts the few clock cycles that the program itself needs, so the
period on the pin is exact. Firmware before 2026-09 ran 4 µs per frame slow at 60 Hz.
`trig_comp off` restores this for a comparison.

### 3.2 Fan-out

Two buffer chips copy the pulse to both cameras and to a test pad:

| Output | Goes to | Level |
|--------|---------|-------|
| `J_TRIG_CSI1` | camera 1 | about 1.8 V (divider 1.5 kΩ / 1.8 kΩ) |
| `J_TRIG_CSI2` | camera 2 | about 1.8 V |
| `TP_TRIG1` | oscilloscope | about 3.3 V (50 Ω in series) |

- **Cable.** The 1.8 V fit the Raspberry Pi Global Shutter Camera. The InnoMaker cameras of the
  recordings need 3.3 to 5 V and a cable with a transistor switch
  ([trigger cables](h06_trigger_cable_assembly.md)). The switch does not invert the pulse.
- **Two wires per camera.** XTR− or Trig− is the return wire, not a second input. The pins XVS, XHS
  and MAS of some cameras are not used ([`h01`](h01_camera_subsystem.md) §3.1.1).
- **Delay.** Both outputs switch within 2 ns. Switch and camera input add a few microseconds
  (data sheet values, not measured on the rig). This delay is constant, so it adds no jitter.

### 3.3 Camera reaction

Each pulse gives one frame. The camera driver also reports a `SensorTimestamp`, the start of the frame
on the Pi clock. Its distance to the trigger is constant for a rig. The camera rows store the trigger
time, so this distance does not enter the data.

### 3.4 Trigger profiles and host checks

The settings are under `mcu.trigger` in the configuration file
([`s08`](../software/s08_runtime_configuration.md)).

| Profile | `rate_hz` | `pulse.width_us` | Use |
|---------|-----------|------------------|-----|
| `imx296_dual_csi` | 30 | 12000 | both cameras. The template sets the rate to 40 Hz |
| `imx296_high_fps` | 100 | 2000 | fast motion |
| `bench_scope` | 10 | 1000 | oscilloscope check |
| `track_a_led` | 30 | 200 | webcams with sync LED (not built, §4) |
| `custom` | explicit | explicit | full control |

All three outputs always pulse. The firmware refuses other `outputs` settings and `sync_led: true`.
Before a recording the software checks that `mcu.trigger.rate_hz` equals `expect_rate_hz` of every
camera and that the exposure set for the cameras fits the pulse.

The camera driver must be in trigger mode before a take (§3.5). `jtsmm record` then starts in this
order, so the first frame belongs to pulse 1:

1. The configuration is sent to the HAT (`config apply`).
2. sEMG and IMUs start.
3. Eight clock handshakes run (§5).
4. The cameras start and wait for pulses.
5. The trigger starts (`trig_start`).

At the end come eight more handshakes, then the trigger and the sensors stop. The option
`host.capture.trigger_after_cameras: false` starts the trigger before the cameras.

### 3.5 Polarity check before the first recording

You need the HAT on the powered Pi, the installed recorder and an oscilloscope.

1. Clip the probe to `TP_TRIG1` and its ground to `TP_DGND_TRIG1`. The line is high.
2. Run `jtsmm config apply`.
3. Run `jtsmm trigger`. The scope shows 40 pulses per second, each low for 12 ms (with the template).
   The first edge is a falling edge.
4. Run `jtsmm trigger --stop`. The line is high again.
5. Run `jtsmm doctor`. It reports the trigger mode of the camera driver. If it is off, run
   `echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode`. The setting is lost at every
   reboot.
6. Make a short test recording and run `jtsmm integrity check <session_dir>`. Each camera has as many
   frames as there were pulses, give or take one.

`jtsmm trigger` runs the trigger alone, without sEMG, IMUs or a session. Its options are `--rate`,
`--width-us` (only together with `--rate`), `--stop` and `--status`. If something is wrong, see §8.

## 4. Sync LED for webcams (Track A, not built)

A webcam has no trigger input. The idea for webcams is optical. An LED in view of all cameras flashes
at known times, the software finds the flash in the images and maps each camera clock to the master
clock.

The firmware part exists. It makes the signal on GPIO14 (`flash on`) and sends a `LED_FLASH_EVENT` per
flash. The LED driver on the board and the detection on the Pi do not exist. Notes for a later
build:

- Use a white LED of 15 to 25 mA on a cable with a small transistor. All cameras must see it, and it
  must not cover the tags.
- Flash for 200 µs to 2 ms about once per second, with a burst at the start.
- Detect the flash as added brightness in a small region around the LED.
- One flash gives the time only to half a frame interval, 8 ms at 60 frames per second. A fit over
  tens to hundreds of flashes should reach about 1 to 3 ms.

## 5. Clock fit on the Pi

Button presses, task phases and the camera driver use the clock of the Raspberry Pi. To place them on
the master clock, the Pi asks the microcontroller for the time. It notes its own time before and
after the question. The answer was given somewhere in between, so the middle is the best guess, and
the error is at most half the round trip.

```text
t_master_us = a · t_pi + b
```

`b` is the offset between the two clocks and `a` the ratio of their speeds. The Pi asks eight times at
the start and eight times at the end of a take (`host.capture.pps_samples`). Answers that took longer
than 30 ms are dropped.

- For a span above 30 s both `a` and `b` are fitted.
- For a shorter span only `b` is fitted, because the speed difference cannot be seen yet.

sEMG, IMUs and cameras do not need this fit. A second fit between `SensorTimestamp` and trigger time
serves as a check. The code is in
[`clock_align.py`](../../software/jtsmm/jtsmm/sync/clock_align.py), the details in
[`s06`](../software/s06_time_synchronization.md).

## 6. Validation

The accuracy was measured from the recordings themselves:

- **Cameras.** How far each frame time lies from a smooth line through its neighbours (4.6 µs RMS).
- **IMU against cameras.** Both see the same rotation of the jaw. The shift that aligns the two
  angular speeds is the lag ([`an20`](../analysis/an20_acquisition_quality.md) §3).
- **sEMG.** The variation of the interval between samples.

The delay from the trigger pulse to the exposure itself was not measured. It would need an
oscilloscope on `TP_TRIG1` and on a pin of the camera that shows the exposure.

## 7. Storage of the time base

`session.h5` stores every stream on `t_master_us`, so an analysis needs no conversion. The group
`/sync` keeps the data of the clock fit for checks:

- the attribute `report_json` with the Pi clock fit (`pi_to_master`), the camera pairing, the start
  order and the counters,
- `/sync/drops` with the number of frames without a trigger, per camera (Python writer only).

The file layout is in [`s02`](../software/s02_data_pipeline.md) §8.

## 8. Failure modes

| Symptom | Likely cause | What to do |
|---------|--------------|------------|
| No camera frames | no pulse reaches the camera | check `TP_TRIG1`, then `TP_CSI1` and `TP_CSI2`, the cable and the trigger mode ([cable page](h06_trigger_cable_assembly.md)) |
| Frames without `t_master_us` | no trigger was paired | the same checks, then [`op03`](../operations/op03_troubleshooting.md#4-camera-issues) |
| All camera rows shifted by a constant | first frame paired with a wrong pulse | keep `trigger_after_cameras: true`, check `capture_order` in `report_json` |
| `TRIGGER EDGES LOST` | interrupt served too late | see `lost_edges` in `trig_status`. The gap is visible in `trigger_id` |
| `TRIGGER STAMP FALLBACK` | the interrupt stopped | the timer stamps the rest of the run. Report it with the firmware log |
| Pi fit `offset_only` in a long take | handshakes missing | check that `pps_samples` is not 0 and that the firmware answers `pps` |
| Pi clock changes speed during a take | time service of the Pi | a short residual peak, followed by the fit. No action needed |

## 9. Possible extensions

- A GPS pulse input for absolute time. The board has none.
- Network time over Ethernet (PTP, IEEE 1588), to align with other lab equipment.
- The oscilloscope measurement of §6.

## See also

- [Trigger sheet](h06_trigger_io_schematic_build_guide.md), the circuit
- [Trigger cables](h06_trigger_cable_assembly.md)
- [`s06` time synchronization](../software/s06_time_synchronization.md), the software on the Pi
- [`h05` firmware](h05_microcontroller_firmware.md), records and commands
- [`an20` acquisition quality](../analysis/an20_acquisition_quality.md), measured accuracy

<!-- docs-reviewed: 2026-12-30 -->
