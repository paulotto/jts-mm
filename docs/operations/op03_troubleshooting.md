<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# op03 — Troubleshooting

Find the symptom in the headings below. Each table lists the causes, the most likely one first, with the
check that shows it and the fix. If you do not know where to start, run the first checks.

| What fails | Section |
|------------|---------|
| HAT not found, no data, lights | [1](#1-boot--enumeration-issues) |
| Muscle signals | [2](#2-emg-quality-issues) |
| Orientation of the IMUs | [3](#3-imu-issues) |
| Cameras and tags | [4](#4-camera-issues) |
| Times of the streams | [5](#5-sync-issues) |
| Integrity check fails, lost data | [5b](#5b-capture-drops--integrity---strict-failures) |
| Storage, Raspberry Pi | [6](#6-storage-and-file-issues), [7](#7-raspberry-pi-issues) |
| Where to measure on the board | [8](#8-test-points-on-the-board) |

> [!WARNING]
> Remove the electrodes from the participant before you measure on the board, connect a debug probe or use a
> mains-powered device ([`op04`](op04_emg_study_safety_sop.md)).

**First checks**, on the Pi:

```bash
jtsmm doctor                 # expected: no line with error:
jtsmm info                   # expected: firmware version
vcgencmd get_throttled       # expected: throttled=0x0
df -h ~/jtsmm_data           # expected: some GB free
```

Commands marked *HAT* below are typed into the serial terminal of the board, while no take runs.

```bash
picocom -b 115200 --echo /dev/jtsmm_hat
```

## 1. Boot / enumeration issues

### `/dev/jtsmm_hat` does not appear

| Cause | Check | Fix |
|-------|-------|-----|
| Charge-only USB cable | try a cable that carries data | replace the cable |
| No 5 V on the HAT | `LED_5VIN1` is off | seat the HAT on the Pi header |
| Device rule missing | `ls /etc/udev/rules.d/99-jtsmm.rules` | run `scripts/install_udev.sh` |
| Board hangs | `dmesg \| tail` shows USB errors | `sudo shutdown -h now`, wait 10 s, switch on |

### The HAT appears, but `jtsmm info` gives no answer

| Cause | Check | Fix |
|-------|-------|-----|
| No or broken firmware | `LED_HB1` does not blink, `TP_3V3D1` has 3.3 V | flash the firmware ([`h08`](../hardware/h08_rp2350_flashing.md)) |
| Firmware restarts again and again | `last reset:` in the answer of `info` (*HAT*) | flash the current firmware |

### `No jtsmm USB device` or `Could not claim vendor interface`

The signals use a second USB channel besides the serial port. `jtsmm info` can therefore work while a recording
fails.

| Cause | Check | Fix |
|-------|-------|-----|
| Another program holds the HAT | `pgrep -af jtsmm` lists it | stop it, for example `pkill -f "jtsmm record"` |
| No permission | `ls /etc/udev/rules.d/99-jtsmm.rules` | run `scripts/install_udev.sh`, plug the USB cable in again |
| USB library missing | `python -c "import usb.core"` fails | `sudo apt install libusb-1.0-0`, run the installer again |

### The user LED does not return to green after a recording

The LED is green when idle, amber when armed and red on a fault. While data streams, its colour is a mix.

| Colour | Meaning |
|--------|---------|
| green-cyan | sEMG streams |
| blue | an IMU streams |
| amber-brown | the camera trigger runs |
| extra amber | an electrode is loose |

| Cause | Check | Fix |
|-------|-------|-----|
| A stream still runs | `LED_CAP1` on (sEMG), or `imu_status` and `trig_status` (*HAT*) | type the four stop commands below (*HAT*) |
| Fault | LED red, `LED_FAULT1` on | run `jtsmm doctor` and follow its message |
| Old firmware | `jtsmm info` | flash the current firmware |

```text
trig_stop
imu_stream cra off
imu_stream mta off
ads_stop
```

## 2. EMG quality issues

**Why hum appears.** The mains field pushes a voltage of 50 Hz onto the whole body. The amplifier measures the
difference between two electrodes, so a voltage that is equal at both cancels.

Two things break this. If the two electrodes have different contact resistance, a part of the hum becomes a
difference and looks like signal. If the bias electrode (DRL), which pushes the body voltage back, has poor contact or too much to do, its amplifier
reaches its limit. The signals then change abruptly from clean to pure hum.

Good contact and battery supply remove the cause. A filter removes only what is left, because an amplifier at its
limit destroys the signal and does not just add hum to it.

### Strong 50 Hz hum

Work through the causes in this order. After each fix, run `jtsmm emg check`.

| Cause | Check | Fix |
|-------|-------|-----|
| Poor contact of the bias electrode | row `bias amp (DRL)`, continuity from `J_EMG_DRL1` to the electrode | prepare the forehead site again, fresh electrode |
| Pi on its mains supply | hum disappears on the power bank | use the power bank |
| Mains-powered laptop or monitor at the Pi | look at the cables of the Pi | unplug it, use Wi-Fi |
| Poor or unequal muscle contacts | `jtsmm emg impedance` above 10 kΩ or pair unequal | prepare the site again, wait 1 to 2 min |
| Mains cables, lamps, metal chair nearby | hum changes when the participant moves away | move the chair, cross power cables at 90° |
| Shield connected at both ends | continuity of the shield at the electrode end | ground the shield at the HAT only ([`h03`](../hardware/h03_emg_cable_assembly.md)) |
| Bias loop uses the wrong channels | `bias.enabled` and `bias.channels` | `true`, and all recorded channels |

A cable shield keeps the field away from the cable, but not from the body. The removal of the remaining hum in
software is explained in [`s09`](../software/s09_mains_removal.md).

### Clean with a laptop or debug probe connected, noisy on the Pi alone

| Cause | Check | Fix |
|-------|-------|-----|
| Leakage current of the Pi's mains supply | clean on the power bank | use the power bank and Wi-Fi only |

The small leakage of a mains supply moves the ground of the board at 50 Hz. A laptop or probe on the HAT carries
it to earth and hides the problem. In a bench test the hum rose from about 0.1 mV to about 18 mV without it.

> [!WARNING]
> Do not ground the circuit on purpose and do not connect the HAT to a laptop to remove hum. The HAT is not
> isolated, so this path runs through the participant.

### Noise bursts that touching the electrodes does not change

| Cause | Check | Fix |
|-------|-------|-----|
| Bias amplifier at its limit | strong hum in all channels, integrity check reports `mains interference dominates` | see *Strong 50 Hz hum* |
| A test command ran during the stream | log shows `FORCED` | run `ads_stop` first and never add `force` during a take |
| Bytes lost between amplifier chip and processor | viewer shows `FRAMING SLIP`, or `emg_guard` (*HAT*) counts up | keep `platform.spi0.hz` at 4 MHz or below, check the board |

Damaged samples are dropped, so the affected time appears as a gap. Data outside it are correct.

### One channel shows only noise and no muscle activity

| Cause | Check | Fix |
|-------|-------|-----|
| Electrode not on the muscle | feel the muscle while the participant contracts it | place it again ([`op02`](op02_subject_preparation.md#3-electrode-placement-with-landmarks)) |
| Wrong cable on the electrode | compare the labels with the channel table | swap the snaps |
| Dried electrode | expiry date of the box (about 12 months) | use a new box |

### A channel stays at its limit

| Cause | Check | Fix |
|-------|-------|-----|
| Electrode loose or cable not plugged in | `jtsmm emg check` fails this channel | fix the contact |
| Test tone left on | `leadoff.ac_tone` is `true` | set it to `false` for recordings |
| Signal too large for the gain | the curve clips only in strong contractions | lower `mcu.emg.default_gain` from 6 to 4 or 2 |

An open input is pushed to its limit on purpose, so that a lost electrode is seen.

### A channel is reported as loose although the contact looks good

| Cause | Check | Fix |
|-------|-------|-----|
| Broken cable | continuity with a multimeter | replace the cable |
| Wrong state of the amplifier chip | `ads_regs` (*HAT*) shows a value that differs from the expected one | `jtsmm config apply`, else switch the Pi off and on |

## 3. IMU issues

### Orientation frozen or no data

| Cause | Check | Fix |
|-------|-------|-----|
| Cable loose | plug at the HAT, solder joints at the sensor | fix the cable |
| Shield not connected | continuity from pin 7 at the HAT to the braid | build the cable as in [`h04`](../hardware/h04_imu_cable_assembly.md) |
| Sensor hangs | `imu_status` (*HAT*) shows no reports | switch the Pi off and on |
| Bus fault | `selftest` (*HAT*) does not find the IMU | check pull-ups and `nRST` ([`h04`](../hardware/h04_imu_subsystem.md)) |

### An IMU stops in the middle of a take

The firmware notices this after 3 s, writes `IMU WATCHDOG: ... stalled` into the log and tries to restart the
sensor six times. The integrity check reports that the stream ended early.

| Cause | Check | Fix |
|-------|-------|-----|
| Loose cable or power | `giving up; check cable/mux/power` in the log, `i2c_tx_aborts` in `imu_status` above 0 | fix the cable, repeat the take |
| Nobody reads the data | `ring full` in the log | stream with `jtsmm view` or `jtsmm record`, not from a serial terminal |
| Button `SW_USER1` pressed | `capture STOPPED from the panel` in the log | repeat the take |

### Orientation jumps

| Cause | Check | Fix |
|-------|-------|-----|
| Sign of the quaternion changes | all four numbers change sign at once | none needed. Both describe the same rotation, so make the signs continuous in your analysis |
| Update of the chip calibration | a small step after rest | for new studies, switch the calibration off during takes ([`cv02`](../calibration_validation/cv02_imu_calibration.md)) |

### Orientation drifts or differs from the cameras by a constant angle

| Cause | Check | Fix |
|-------|-------|-----|
| Wrong mounting calibration | constant offset above 5° | repeat it ([`cv02`](../calibration_validation/cv02_imu_calibration.md#6-mounting-transform-rotation-now-translation-later)) |
| Sensor not settled | `quat` in `imu_status` below `high` | rest the array for some seconds after switching on |
| Sensor warms up | drift in the first minutes | wait about 5 min |
| Magnetometer used near iron | report set in the configuration | use the game rotation vector, as in the template |

## 4. Camera issues

### Cameras do not start

| Cause | Check | Fix |
|-------|-------|-----|
| Another program holds the cameras | `pgrep -af "rpicam\|libcamera\|jtsmm"` | stop it |
| Ribbon cable not seated | `rpicam-hello --list-cameras` lists fewer than two | switch the Pi off, seat the cable |
| No permission | `groups` does not list `video` | `sudo usermod -aG video $USER`, log in again |

### No frames, or frames without a time (`NaN` in `t_master_us`)

The cameras take a picture only when the HAT sends a pulse. Without a pulse there is no frame, and without a matching
pulse a frame has no time.

| Cause | Check | Fix |
|-------|-------|-----|
| Cameras not in trigger mode (lost at each boot) | `cat /sys/module/imx296/parameters/trigger_mode` is not `1` | `echo 1 \| sudo tee /sys/module/imx296/parameters/trigger_mode` |
| No pulses | run `jtsmm trigger`, then `jtsmm trigger --status` shows `running=1` and `LED_TRIG1` lights | check the firmware with `jtsmm info`. Stop with `jtsmm trigger --stop` |
| Wrong trigger cable | see below | build the cable of your camera ([`h06`](../hardware/h06_trigger_cable_assembly.md)) |
| Camera board blocks the trigger (Raspberry Pi GS camera) | resistor R11 | follow the [camera guide](https://www.raspberrypi.com/documentation/accessories/global-shutter-camera.html) |
| Voltage at the camera wrong | about 1.8 V at `TP_CSI1` and `TP_CSI2` without cable | check R57 to R60 (1.5 kΩ and 1.8 kΩ) |

| Camera | Trigger cable |
|--------|---------------|
| InnoMaker, as in the recordings | cable with NPN transistor. The input needs 3.3 to 5 V, so its 3.3 V socket sits on Pi header pin 1 (cable 1) or pin 17 (cable 2) |
| Raspberry Pi Global Shutter Camera | plain two-wire cable, 1.8 V |

### Tags are not found or get lost

| Cause | Check | Fix |
|-------|-------|-----|
| Glare or little light | bright spots or dark tags in the live picture | add diffuse light from the sides |
| Tags covered by hair, hand or lips | live picture | move the camera or the participant |
| Tags too small in the picture | side below 30 px in the preview | move the cameras closer |
| Motion blur | tags lost only in fast movements | move slower, or shorten `mcu.trigger.pulse.width_us` (12 ms in the recordings) and add light |
| Wrong tag type | `markers.*.dictionary` in `optical.yaml` | `DICT_4X4_50` for the printed parts |
| Old camera calibration | tags found, but no position | calibrate again ([`cv01`](../calibration_validation/cv01_camera_calibration.md)) |

### Frame intervals are irregular (16 or 33 ms peaks)

| Cause | Check | Fix |
|-------|-------|-----|
| Another program uses the processor | `htop` | close it |
| Slow storage | session on an SD card | record to the NVMe drive |

## 5. Sync issues

The HAT numbers and stamps each trigger pulse. The recorder then assigns every frame to its pulse. If this assignment
is off by a frame, all positions are early or late by the same time, although each picture looks correct.

### `optical vs IMU timing offset`, or a warning about camera pairing

| Cause | Check | Fix |
|-------|-------|-----|
| Trigger started before the cameras | offset of several frames, `capture_order` in the sync report is not `sensors,cameras,trigger` | keep `trigger_after_cameras: true`, record again |
| Trigger clock drifts | drift above 50 µs/s, `trig_comp` (*HAT*) is `off` | switch it `on`, record again |
| Pulse interrupt silent | `TRIGGER STAMP FALLBACK` in the log | check `trig_status` (*HAT*), flash the current firmware |

An offset of up to about one frame (40 ms) in the check of cameras against IMU is only a warning, because exposure and
IMU filter add a delay. With a wrong assignment, the IMU mounting calibration also fails with 10 to 20° error. The true
times cannot be recovered, so record the take again.

### `clock_align` reports a residual above 1 ms

| Cause | Check | Fix |
|-------|-------|-----|
| Missing pulses | `trig_status` (*HAT*) during `jtsmm trigger` | see *No frames* in §4 |
| Lost frames | dropped frames in the summary of the take | close other programs |
| Camera cable damaged | the error follows the cable | replace it |

### The clock of the Pi does not match the HAT (scale far from 1)

| Cause | Check | Fix |
|-------|-------|-----|
| Time service adjusts the clock of the Pi | `timedatectl` shows an active service | `sudo systemctl stop systemd-timesyncd` during the takes |
| Too few clock checks | `pps[start]` or `pps[end]` shows fewer than 8 of 8 accepted | record at least 30 s, or update the firmware if it shows 0 of 8 |

## 5b. Capture drops / `integrity --strict` failures

Read the line `mcu_stats` at the end of the take. The counter that grew shows where data were lost.

| Counter | Meaning | Fix |
|---------|---------|-----|
| `missed_drdy` | the processor read the sEMG chip too late. A few per take are normal at 4 kHz | set `mcu.emg.sample_rate_sps: 2000` |
| `emg_drops` only | the Pi reads the USB data too slowly. The HAT gives up sEMG first to protect IMU and trigger | close other programs and USB devices, or use 2000 |
| `imu_*_drops` too | the USB link stalls | replace the USB cable, plug it directly into the Pi |
| `tx_drops` | no program was reading, or the USB buffer was full | same as `emg_drops` |

`WARNING: host capture queues overflowed` means that the Pi, and not the HAT, was too slow. Real recordings need the
compiled reader. If it is missing, run `scripts/install_pi.sh` again. It keeps your changed settings as
`~/jtsmm.yaml.<date>`, copy them back afterwards.

### IMU drop rate just above 0.5 %

| Cause | Check | Fix |
|-------|-------|-----|
| Request of 400 Hz, while the sensor delivers about 398 Hz | rate in `mcu.imu_mta` and `mcu.imu_cra` | request 390 Hz as in the template ([`s08`](../software/s08_runtime_configuration.md#mcuimu_mta--mcuimu_cra)) |

### Tracking quality below the limit

The check reports how often each body was found: `opt.HP` (head array), `opt.MP` (jaw array) and `opt.CT` (pointer).

| Message or value | Cause | Fix |
|------------------|-------|-----|
| Below 30 % for one body, or 5 % for both | light, glare, covered tags, old calibration | see *Tags are not found* in §4 |
| Phase below its limit | the body was out of view in this phase | repeat the take with the body in view |
| Rows for less than 20 % of the camera times | the tag detection is too slow | close other programs |
| Pose is not rigid, or jumps of 250 mm or more | wrong detection or exchanged arrays | check tag numbers and `tracker.pnp.max_reprojection_rms_px` in `optical.yaml` |
| `/optical/t_master_us is missing` | the tracker stopped, or there is no calibration bundle | calibrate the cameras, record again |

Limits per phase are 50 % for the body and the pointer in landmark phases, and 40 % for both arrays in movements. To see
the plots of a session, run this command.

```bash
python -m jtsmm.tools.eval_optical_session SESSION.h5 --strict
```

## 6. Storage and file issues

| Symptom | Cause and check | Fix |
|---------|-----------------|-----|
| Recording does not start or stops with "disk full" | `df -h ~/jtsmm_data` | copy old sessions to the lab storage, then delete them |
| Program crashed during a take | `jtsmm integrity check <session_dir>` | the file is written at least every second, so at most the last second is lost |
| No video file | expected | the recorder stores small preview images only |

## 7. Raspberry Pi issues

### The Pi slows down (`vcgencmd get_throttled` is not `0x0`)

| Cause | Check | Fix |
|-------|-------|-----|
| Weak supply | for example `0x50005` (undervoltage) | supply with 5 V at 5 A. On the bench use the 27 W supply ([`s01`](../software/s01_pi5_software_stack.md)) |
| Too hot | `vcgencmd measure_temp`, fan does not turn | seat the cooler, improve the airflow |
| Processor busy | `htop` | close other programs |

### The USB connection to the HAT drops at random

| Cause | Check | Fix |
|-------|-------|-----|
| Bad cable | try another one | replace it |
| HAT behind a hub or other USB devices | look at the cabling | plug it directly into the Pi |
| Supply of the HAT unstable | 5 V at `TP_5VIN1` | seat the HAT, check for shorts |

### `libcamera` crashes

| Cause | Check | Fix |
|-------|-------|-----|
| Versions do not fit together, often after an update | `apt list --installed \| grep libcamera` | update `python3-libcamera` and `python3-picamera2` together from the Raspberry Pi packages |

## 8. Test points on the board

The lights show quickly which part is alive. The test points allow an exact measurement with a multimeter (voltage) or an
oscilloscope (timing). The full list is in [`h02`](../hardware/h02_custom_hat_shield.md).

| Check | Measure at | Expected | Light |
|-------|------------|----------|-------|
| No short, before power | `TP_5VIN1` to `TP_DGND_PWR1` | no short (Ω) | |
| Supply rails | `TP_5VIN1`, `TP_3V3D1`, `TP_5VA1` against `TP_DGND_PWR1` | 5 V, 3.3 V, 5 V | `LED_5VIN1`, `LED_3V3D_OK1`, `LED_6V5D_PG1`, `LED_5VA_OK1` |
| Firmware runs | | | `LED_HB1` blinks |
| sEMG reference | `TP_VREFP1` against `TP_AGND1` | about 4.5 V | |
| sEMG chip runs | `TP_ADS_DRDY1` (scope) | pulses at 4 kHz | `LED_CAP1` |
| IMU bus, cable unplugged | pins 3 to 5 of `J_IMU_MTA1` or `J_IMU_CRA1` (logic analyzer) | activity | `LED_MTA1`, `LED_CRA1` |
| Trigger | `TP_TRIG_PIO1` against `TP_DGND_TRIG1` (scope) | about 3.3 V pulses | `LED_TRIG1` |
| Trigger at the cameras | `TP_CSI1`, `TP_CSI2` | about 1.8 V, or 1.1 V with the NPN cables | |

Use `TP_AGND1` as ground of the scope for the sEMG points. Do not probe the USB data lines.

## 9. Known limits

- The first 100 ms after the start of the sEMG can show a transient. Leave the first second out of an analysis.
- A USB 3 camera shares its bandwidth with the NVMe drive. Use two CSI cameras.

## 10. When nothing helps

1. Stop the recording with Ctrl-C. Do not pull cables.
2. Save the output of `jtsmm doctor` and `jtsmm info`.
3. Save the system log.

   ```bash
   journalctl --since "1 hour ago" --no-pager > debug.log
   ```

4. Take a photo of the setup without the participant, with all cables visible.
5. Open an issue at [the project page](https://github.com/paulotto/jts-mm/issues) with these files. Remove
   personal data first.

## See also

- [`op01` setup checklist](op01_setup_checklist.md)
- [`h02` HAT design](../hardware/h02_custom_hat_shield.md)
- [`s01` Pi software](../software/s01_pi5_software_stack.md)
- [`s09` mains removal](../software/s09_mains_removal.md)

<!-- docs-reviewed: 2026-12-30 -->
