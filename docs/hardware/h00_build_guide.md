<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h00 — Build guide

This guide takes you from the parts to the first recording. Follow the sections in order. Each
one says what you need, what to do and how to see that it worked. You do not have to know the project
beforehand. The products named here are those of the recordings, and equivalent parts work as well.

## The build in eleven steps

| Step | What you do | It works when |
|---|---|---|
| [1](#1-get-the-parts) | get the parts | everything on the list is there |
| [2](#2-hat) | order the board, solder two kinds of connectors | no short, supply voltages in range |
| [3](#3-raspberry-pi-stack-and-power) | stack it on the Raspberry Pi, install the software | the Pi boots with the recorder |
| [4](#4-firmware), [5](#5-first-check-of-the-semg-front-end) | flash the firmware, check the muscle channels | version reported, noise below 1 µV |
| [6](#6-cameras) | mount and wire the cameras | one frame per trigger pulse |
| [7](#7-printed-parts), [8](#8-imu-cables-and-imus), [9](#9-semg-cables) | print the arrays, make the IMU and electrode cables | both IMUs report, every electrode has contact |
| [10](#10-calibrate), [11](#11-record) | calibrate, then record | the integrity check passes |

**What you end up with.** A Raspberry Pi 5 carries the JTS-MM board (HAT), which triggers two
cameras. The participant wears a jaw array on the lower teeth and a head array on a strap, each
with an inertial sensor (IMU). Six channels record muscle activity (surface EMG, sEMG). A pointer
marks the landmarks. Each recording becomes one HDF5 file. The
[naming table](../README.md#naming-and-the-hardware-stack) explains the short names in the files.

If you want to know how the measurement works before you build, read the
[introduction to the theory](../05_theory.md).

**Skills.** Fine soldering, crimping of 0.1″ Dupont and JST-SH contacts, 3-D printing and typing
commands in a Linux terminal.

**Tools for the whole build.**

- soldering station with hot air, wire stripper, heat-shrink tube
- crimp tools for JST-SH and Dupont contacts
- multimeter and a bench supply for 5 V
- Raspberry Pi Debug Probe (in the bill of materials) for the first flash
- 3-D printer, with two colours for the tags if possible, and a small drill
- printed ChArUco board for the camera calibration
- a computer on the same network as the Pi
- an oscilloscope is optional, for checks of the trigger

If a check fails, look into the [troubleshooting page](../operations/op03_troubleshooting.md). The
sections below link the matching entry.

## 1. Get the parts

The bill of materials [`hardware/bom/bom.yaml`](../../hardware/bom/bom.yaml) lists one complete
system with prices of late 2025 and early 2026.

| | Cost |
|---|---|
| Without optional items | about 884 EUR |
| With the SSD, its M.2 HAT+, the stacking extension and the board's ID memory | about 936 EUR |

Decide two things before you order.

1. **Cameras.** They decide the trigger level of the board and the trigger cables (§2).
2. **SSD or microSD card.** The recordings used an SSD. The stacking extension that comes with it
   also gives access to the 3.3 V pins that the NPN trigger cables need (§6).

The transistor and resistor of the NPN trigger cables are not on the list. They cost a few cents.

## 2. HAT

The factory places all small parts. You solder only the Pi socket and the three sEMG headers.

**You need** the board files, the Pi socket `J1`, 2.54 mm pin headers (two with 6 pins, one with 1
pin), a soldering iron, a multimeter and a bench supply.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/hat_connectors_dark.png">
<img src="../media/assembly/hat_connectors.png" alt="Top side of the HAT with every connector of the build labelled: sEMG headers, DRL pin, IMU sockets, trigger sockets, SWD, USB-C, BOOTSEL, AGND test pad" width="100%">
</picture>

*Connector map of the HAT, top side. All later steps refer to it.*

1. **Choose the trigger level.** The camera outputs give about 1.8 V. Pick one row.

   | Camera | Board | Trigger cable |
   |---|---|---|
   | Raspberry Pi Global Shutter Camera (1.8 V) | as designed | plain |
   | InnoMaker IMX296 (3.3 to 5 V), as in the recordings | as designed | with NPN switch, its 3.3 V lead needs the stacking extension (§3) |
   | InnoMaker IMX296 (3.3 to 5 V), simpler cables | changed to 3.3 V outputs | plain |

   For 3.3 V outputs, edit `production/bom.csv` before the order. Give the line `R57, R59` a 0 Ω
   0603 resistor of the LCSC catalogue and delete the line `R58, R60`. On a finished board, bridge
   `R57` and `R59` and remove `R58` and `R60`.
2. **Order the board** with factory assembly
   ([files and settings](../../hardware/jtsmm_hat/README.md#order)).
3. **Solder the Pi socket** `J1` (Samtec HLE-120-02). The Pi's pins enter it from below, so no pin
   header goes on the HAT.
4. **Solder the sEMG headers** `J_EMG_P1`, `J_EMG_N1` and `J_EMG_DRL1`. Right-angle (90°) headers,
   as in the recordings, let the cables leave flat. Upright headers work as well.
5. **Check for shorts** with a multimeter before the first power-up. Against `TP_DGND_PWR1`,
   `TP_5VIN1` reads 1 kΩ or more and `TP_3V3D1` shows no short (0 Ω).
6. **Power the board once** from a bench supply
   ([`h02`](h02_custom_hat_shield.md#12-bring-up-bench-script) §12 step 3).

**Check:** all four power LEDs light (the one for 6.5 V is dimmer), and the test pads read these
voltages against `TP_DGND_PWR1`.

| Test pad | Voltage |
|---|---|
| `TP_5VIN1` | 4.8 to 5.2 V |
| `TP_3V3D1` | 3.135 to 3.465 V |
| `TP_5VA1` (against `TP_AGND1`) | 4.75 to 5.25 V |

**If not,** switch off at once and look for solder bridges and swapped supply wires. The
[pad map](h02_custom_hat_shield.md#61-debug-access-leds-vs-test-pads) shows which part makes which
voltage.

> [!WARNING]
> The board has no reverse-polarity protection. Swapped supply wires can damage it.

## 3. Raspberry Pi stack and power

**You need** the Pi 5 with active cooler, the HAT, M2.5 standoffs, a short USB-A to USB-C data cable,
a power supply, a microSD card or an SSD, and a computer with the Raspberry Pi Imager.

1. **Stack.** From bottom to top come the Raspberry Pi 5, its active cooler and the JTS-MM HAT.
   Fix the HAT with M2.5 standoffs that let the pins sit fully in `J1` without bending the board.
2. **SSD (optional).** The M.2 HAT+ with the SSD goes between the Pi and the HAT. Replace the
   short header of its kit by a 13.3 mm GPIO stacking extension with **square** 0.64 mm pins. The
   extension of the recordings (BerryBase RPI-CGST-133) has thin rectangular pins and made
   intermittent contact ([`h02`](h02_custom_hat_shield.md#1151-stacking-pins-below-j1) §11.5.1).
3. **USB.** Connect the HAT's USB-C socket `J_USB1` to a USB port of the Pi with a short cable.
   It carries only data. The HAT gets its power from the Pi header.
4. **Power.** On the bench, use the Raspberry Pi 27 W USB-C supply. For sessions with
   participants, use a battery that gives the Pi 5 V at 5 A. The recordings used a 150 W USB-C
   power bank and a 5 V / 5 A power module (Geekworm).
5. **Operating system.** Install Raspberry Pi OS (64-bit) on the SSD or the microSD card. The
   recordings used the Lite release of 2026-06-18 (Debian 13 "Trixie"). Set the user name (these pages
   use `pi`), the password, the Wi-Fi and SSH in the Raspberry Pi Imager.
6. **Log in** from your computer with `ssh pi@<address of the Pi>`, not as root. After the installation
   and a reboot the address is `jtsmm.local`.
7. **Install the recorder.** Put in the name and password of your Wi-Fi. For bench work over a network
   cable, leave out the `export` line and add `--skip-wifi` to the last one.

   ```bash
   sudo apt update && sudo apt install -y git
   git clone https://github.com/paulotto/jts-mm.git && cd jts-mm
   export JTSMM_WIFI_SSID='<network>' JTSMM_WIFI_PSK='<password>'
   ./scripts/install_pi.sh
   ```

8. **Choose the settings file** once for all logins. The installer wrote it to `~/jtsmm.yaml`.
   A further run of the installer writes it new and keeps your changed file as `~/jtsmm.yaml.<date>`.

   ```bash
   echo 'export JTSMM_CONFIG=~/jtsmm.yaml' >> ~/.bashrc && source ~/.bashrc
   ```

9. **Reboot** with `sudo reboot`.

**Check:** after the reboot, `source ~/jtsmm/venv/bin/activate` and `jtsmm --help` list the commands of
the recorder. The [install page](../software/s01_pi5_software_stack.md) §9 explains each step. The
installer also gives the Pi's USB ports their full current with supplies that cannot announce 5 A.

> [!WARNING]
> With a participant connected, run on battery only and connect no mains-powered device. The
> sEMG inputs are not galvanically isolated ([`h07`](h07_power_grounding_safety.md) §3).

**Writing the system to the SSD.** The easiest way is a USB adapter for M.2 drives and the Imager
on a desktop computer. Without an adapter, boot from the microSD card and run the two commands
below, then remove the card. We have not tried this route. It skips the Imager's settings, so
create the user at the first boot with a screen and a keyboard
([`s01`](../software/s01_pi5_software_stack.md) §9).

```bash
sudo apt install -y rpi-imager
sudo rpi-imager --cli <image.img.xz> /dev/nvme0n1
```

**Without the SSD**, the sessions go to the microSD card or a USB drive. Before the first
participant, make a test recording of full session length and check it with
`jtsmm integrity check --strict <session_dir>`.

**ID memory (optional).** The chip `U1` lets Raspberry Pi OS identify the board. The recorder does
not need it. The factory fits it unless you delete its line in `production/bom.csv`. To program it,
follow the [EEPROM page](h02_hat_plus_eeprom_flashing.md).

## 4. Firmware

The microcontroller on the HAT needs the JTS-MM firmware. You flash it once per board.

**You need** the Debug Probe with its JST-to-JST cable and a USB cable. The commands run on the Pi
itself, with the probe in one of its USB ports.

1. **Power the HAT.** It sits on the switched-on Pi.
2. **Adapt the probe cable.** `J_SWD1` has ground on pin 1 and SWCLK on pin 2, the cable the other way
   round. Swap these two contacts in one plug of the cable
   ([`h08`](h08_rp2350_flashing.md#2-three-pins-vs-ten-pins-do-not-confuse-them) §2).
3. **Connect the probe** to `J_SWD1` and to the USB port.
4. **Install the build tools** (once).

   ```bash
   sudo apt install -y cmake build-essential gcc-arm-none-eabi \
       libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib
   git clone --branch 2.2.0 https://github.com/raspberrypi/pico-sdk.git ~/pico/pico-sdk
   git -C ~/pico/pico-sdk submodule update --init
   ```

5. **Build and flash** from the folder `jts-mm`.

   ```bash
   export PICO_SDK_PATH=~/pico/pico-sdk
   cmake -S firmware/jtsmm -B firmware/jtsmm/build -DPICO_PLATFORM=rp2350
   cmake --build firmware/jtsmm/build -j"$(nproc)"
   ./scripts/install_openocd.sh   # once, the flashing tool
   ./scripts/flash_swd.sh
   ```

6. **Unplug the probe and reboot** the Pi.

**Check:** the heartbeat LED `LED_HB1` blinks. With the recorder environment active
(`source ~/jtsmm/venv/bin/activate`), `jtsmm info` reports the firmware version, currently 1.2.0. The
firmware self-test expects the IMUs, so it follows in §8.

> [!TIP]
> All `jtsmm` commands of this guide need the recorder environment. Activate it again after every login.

**If not,** see [`h08`](h08_rp2350_flashing.md#62-flash-to-the-hat) §6.2 when the flash fails, and
[`op03`](../operations/op03_troubleshooting.md#1-boot--enumeration-issues) §1 when the HAT does not
answer.

## 5. First check of the sEMG front end

This check shows the noise of the board alone, before any electrode is involved. **You need** jumper
wires with 2.54 mm sockets.

1. Switch the Pi off. Connect all twelve sEMG pins and the DRL pin together with jumper wires.
2. Switch the Pi on and run `jtsmm emg check --no-impedance`.
3. Switch the Pi off and remove the jumpers.

**Check:** every channel shows less than about 1 µV RMS and no peak at the mains frequency. The
board of the recordings gave a median of 0.5 µV
([table](../../hardware/bench/tables/emg_noise_channels.csv)). A worse channel points to a fault
in its input parts or solder joints. Noise on all channels at once often comes from the power supply
([`op03`](../operations/op03_troubleshooting.md#2-emg-quality-issues) §2).

## 6. Cameras

You need two global-shutter camera modules with the Sony IMX296 sensor and an external trigger
input. [`h01`](h01_camera_subsystem.md) §3.1 compares the modules. **You also need** two lenses, two
camera cables, two holders on a firm base and the parts of the
[trigger cables](h06_trigger_cable_assembly.md).

<p>
<img src="../media/assembly/photo_cameras.webp" alt="The recorder of the recordings: two cameras with 6 mm lenses in metal holders on a wooden base, the Pi stack with the HAT between them, camera cables" width="80%">
</p>

*The recorder of the recordings, with the cameras in two-axis holders and the Pi stack between them.*

1. **Connect** each camera to one of the Pi's two camera ports, with the Pi switched off. The
   cable needs the narrow 22-pin plug at the Pi end. The recordings used 500 mm cables (RPI-CC-SM-50) and 6 mm CS-mount lenses
   (CLENS-6WW).
2. **Mount** the cameras in rigid holders in front of the participant, about 0.45 m apart and
   about 600 mm from the face ([`opt01`](../optical/01_marker_setup.md) §1). The recordings used
   BerryBase BBG-CAM-H holders on a wooden board. The cameras must not move between the
   calibration and the end of a session.
3. **Make the trigger cables** ([instructions](h06_trigger_cable_assembly.md)) and plug them into
   `J_TRIG_CSI1` and `J_TRIG_CSI2`. The type follows from your choice in §2.
4. **Connect the 3.3 V leads** (NPN cables only) to pin 1 of the Pi header for camera 1 and to
   pin 17 for camera 2. The HAT covers the header, so these pins are free only on the stacking
   extension of §3. [Other ways](h06_trigger_cable_assembly.md#connecting-and-testing) to 3.3 V
   are on the cable page.
5. **Switch on the trigger mode** of the camera driver. Repeat this after every boot. `jtsmm doctor`
   reports when it is missing. The rates in `~/jtsmm.yaml` already match (40 Hz).

   ```bash
   echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode
   ```

6. **Focus** the lenses on the face distance in the live view (`jtsmm view`) and lock them. A Pi
   without a screen shows the view in a
   [browser on a laptop](../operations/op05_remote_viewer.md). Each 30 mm tag should span at least
   about 60 pixels in a full-resolution frame, which is 30 pixels in the half-resolution image
   used for the tag detection.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_trigger_dark.png">
<img src="../media/assembly/wiring_trigger.png" alt="Wiring of a camera trigger cable" width="100%">
</picture>

*Plain trigger cable, for a 1.8 V camera input or a HAT with 3.3 V outputs.*

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_trigger_npn_dark.png">
<img src="../media/assembly/wiring_trigger_npn.png" alt="Alternative trigger cable with an NPN switch and a 3.3 V lead from the Raspberry Pi header, for cameras whose trigger input needs 3.3 V" width="100%">
</picture>

*Trigger cable with NPN switch, as built for the InnoMaker cameras of the recordings.*

**Check:** make a short test recording, then check the session folder that it prints. The recorder stops
when an IMU does not answer, so do this check after §8. To do it now, set `mcu.imu_mta.enabled` and
`mcu.imu_cra.enabled` to `false` in `~/jtsmm.yaml` until then.

```bash
jtsmm record --duration 10 --no-optical-track --no-use-experiment-plan --no-emg-check
jtsmm integrity check <session_dir>
```

The options switch off what is not ready yet (tag tracking, operator steps, electrode check). The
integrity check compares the frames with the trigger pulses. Both cameras should show one frame
per pulse.

**If not,** `rpicam-hello --list-cameras` shows whether the Pi finds both cameras. Missing frames
usually mean that the trigger mode is off, the trigger cable is miswired or its level is wrong
([`op03`](../operations/op03_troubleshooting.md#4-camera-issues) §4).

## 7. Printed parts

**You need** a 3-D printer, the filaments below, a 2BA dart adapter with a steel dart point, a 2 cm
hook-and-loop strap and a small drill.

1. **Print** the versions of the dataset study
   ([list and files](../../hardware/mechanical/README.md#which-version-to-print)). These are the
   teeth attachment, the jaw array (mouth marker), the head array (head marker), the pointer
   (calibration tool) and the pivot cup (CT calibrater).

   | Part | Material | Used in the recordings |
   |---|---|---|
   | Teeth attachment | approved for contact with the mouth | PETG |
   | Arrays and pointer | biocompatible for skin contact and stiff | PLA |

2. **Tags.** Each array and the pointer carry two ArUco tags (`DICT_4X4_50`, 30 mm). They are part
   of the print, white with black cells from a second filament. The IDs are in
   [`opt01`](../optical/01_marker_setup.md). Without a two-colour printer, print paper tags with
   `optical markers --ids …` at exactly 30 mm and glue them flat into the seats.
3. **Pointer tip.** A printed tip is not sharp enough. Screw the male end of a brass 2BA dart
   adapter (6 mm diameter, 12.7 mm long) into the pointer, then a steel dart point into its female
   end.
4. **Head strap.** Pull a 2 cm hook-and-loop strap through the head array. It must close around
   the head.
5. **IMU seats.** Hold an IMU board in the seat of each array, mark its four corner holes and
   drill them through the print. Two cable ties will pass there.

**Check:** each tag measures 30 mm and lies flat, and the arrays do not bend by hand.

<p>
<img src="../media/assembly/pointer_tip_assembly.webp" alt="Animation: the brass 2BA adapter is screwed with its male end into the pointer tip, then the male thread of the steel dart point into the adapter's female end" width="49%">
<img src="../media/assembly/photo_pointer.webp" alt="The pointer of the recordings with its dart point at the tip" width="49%">
</p>

*Pointer tip with adapter and dart point (animation), and the pointer of the systems study.*

<p>
<img src="../media/assembly/head_array_assembly.webp" alt="Animation: the breakout is held in the seat of the head array by two cable ties through its corner holes, and the hook-and-loop strap is pulled through the slot" width="49%">
<img src="../media/assembly/photo_head_array.webp" alt="The head array of the systems study with its IMU and the hook-and-loop strap" width="49%">
</p>

*Head array with IMU and strap (animation), and the head array of the systems study, which also has sockets for reflective markers.*

## 8. IMU cables and IMUs

Each array carries one IMU board (BNO085 breakout) on its own cable. **You need** the parts of the
[IMU cable page](h04_imu_cable_assembly.md) and four cable ties. Switch the Pi off before you plug
anything in.

1. **Make the two cables** ([instructions](h04_imu_cable_assembly.md)). Solder one end to the IMU
   board and crimp the JST-SH plug on the other.
2. **Fix each IMU** in its seat with two cable ties. Each tie goes through the two holes along one
   edge of the board and the drilled holes behind them.
3. **Fix the cable** to the array, so a pull does not reach the solder joints.
4. **Plug in** the jaw IMU at `J_IMU_MTA1` and the head IMU at `J_IMU_CRA1`.

<p>
<img src="../media/assembly/jaw_array_assembly.webp" alt="Animation: the jaw array slides into the teeth attachment, the breakout with its soldered cable into the IMU seat, and two cable ties go through its corner holes and the drilled seat" width="49%">
<img src="../media/assembly/photo_imu_jaw.webp" alt="The BNO085 breakout in the IMU seat of the jaw array with its soldered cable" width="49%">
</p>

*Jaw array with teeth attachment, IMU and cable ties (animation), and the jaw array of the systems study.*

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_imu_dark.png">
<img src="../media/assembly/wiring_imu.png" alt="Wiring of an IMU cable" width="100%">
</picture>

*Wiring of an IMU cable.*

**Check:** switch the Pi on and set the trigger mode of the cameras again (§6), because `jtsmm doctor`
checks it too. Then `jtsmm doctor --mcu-selftest` prints no line with `error:`, and
`jtsmm doctor imu-rates` shows a rate (`meas`) for both IMUs.

**If not,** a missing or miswired IMU delivers no data. Check the cable with a multimeter as on the
cable page, then see [`op03`](../operations/op03_troubleshooting.md#3-imu-issues) §3.

> [!NOTE]
> `imu-rates` ends with `case: FAIL` also on a healthy device, because the orientation arrives about 9 to
> 10 % slower than requested. The BNO085 behaves this way above 200 Hz
> ([`h05`](h05_microcontroller_firmware.md) §12.1). The wiring is fine when the only notes are
> `rate off by` and `drop%` is below 0.5.

## 9. sEMG cables

**You need** the parts of the [sEMG cable page](h03_emg_cable_assembly.md) and electrodes for the check.
Switch the Pi off before you plug anything in.

1. **Make** three shielded 2-channel cables, the lead of the bias electrode (DRL) and the shield
   wire ([instructions](h03_emg_cable_assembly.md)).
2. **Plug** the signal sockets onto `J_EMG_P1` and `J_EMG_N1` and the DRL lead onto `J_EMG_DRL1`.
3. **Plug** the shield wire into the free IMU connector `J_IMU_DP1`.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_emg_dark.png">
<img src="../media/assembly/wiring_emg.png" alt="Wiring of the sEMG cables, the DRL lead and the shield wire" width="100%">
</picture>

*Wiring of the sEMG cables, the DRL lead and the shield wire.*

<p>
<img src="../media/assembly/photo_emg_cable_ends.webp" alt="The sEMG cable set of the recordings laid out on a table: three grey shielded cables with the electrode snaps, labelled by muscle and side, at one end, and at the other end the Dupont sockets and the blue shield wire with its white JST plug" width="33%">
<img src="../media/assembly/photo_hat_cables.webp" alt="The HAT on the Raspberry Pi with the sEMG cables plugged in: the block of Dupont sockets on the two sEMG headers, the white DRL lead beside it and the blue shield wire in the third IMU connector" width="64%">
</p>

*The cables of the recordings, and the HAT with the signal sockets, the DRL lead (white) and the shield wire (blue).*

> [!WARNING]
> Read the [safety rules](../operations/op04_emg_study_safety_sop.md) before you put electrodes on
> anyone, also on yourself. Run the Pi from the battery, reach it over Wi-Fi only, and connect no
> other cable to it.

**Check:** place electrodes on your own forearm or face. `jtsmm emg check` then prints one line per channel and `overall: PASS`.

**If not,** a channel without contact points to a loose electrode, snap or socket. Strong mains noise
points to the DRL electrode or the shield wire
([`op03`](../operations/op03_troubleshooting.md#2-emg-quality-issues) §2).

## 10. Calibrate

Calibration tells the software where the cameras are, where the pointer ends and how each IMU sits in
its array. **You need** a printed ChArUco board, the pivot cup and the finished arrays. Calibrate in
this order before the first recording. The linked pages give the steps.

| | What | Repeat when | How |
|---|---|---|---|
| 1 | **Cameras**, each one and the pair, with a ChArUco board | a camera was moved or refocused (the recordings did it before each session) | [`cv01`](../calibration_validation/cv01_camera_calibration.md) |
| 2 | **Pointer tip**, by turning it in the pivot cup | the tip was refitted | [recorder README](../../software/jtsmm/README.md#ct-tip-pivot-calibration) |
| 3 | **IMU mounting**, the rotation of each IMU in its array | an IMU was remounted | [`cv02`](../calibration_validation/cv02_imu_calibration.md), [recorder README](../../software/jtsmm/README.md#imu-mounting-calibration-hand-eye) |

**Check:** each calibration prints its error. Repeat it when the error is above the limit.

| Calibration | Limit |
|---|---|
| Cameras | reprojection error below 0.5 pixels |
| Pointer tip | at most 5 mm RMS |
| IMU mounting | at most 3° RMS |

## 11. Record

1. **Read the safety rules** for sessions with participants
   ([`op04`](../operations/op04_emg_study_safety_sop.md)).
2. **Follow the session checklist** ([`op01`](../operations/op01_setup_checklist.md)).
3. **Prepare the participant** ([`op02`](../operations/op02_subject_preparation.md)). This covers
   the skin, the 13 electrodes, the teeth attachment (fixed with dental bite-registration
   material), the head array and the landmarks.
4. **Record** the tasks.

**Check:** `jtsmm integrity check <session_dir>` passes for the session.

## Known limitations of this build

[`IMPROVEMENTS.md`](../../IMPROVEMENTS.md) lists what the next version changes. These points
matter while you build.

- The debug connector has another pin order than the Debug Probe cable (§4).
- sEMG channels 2, 4 and 6 have swapped inputs, so their raw signal has the opposite sign
  ([`h03`](h03_emg_frontend.md#2-channel-assignments) §2).
- The sEMG headers have no ground pin for the shields and no footprint for right-angle pins.
- The trigger level is fixed at 1.8 V, and the board has no power input of its own.
- The IMU seats have no holes for the cable ties yet.
- The sockets for reflective markers lie close to a line. This matters only with a Qualisys system.

## See also

- [`02` bill of materials](../02_components_bom.md)
- [`h02` HAT design](h02_custom_hat_shield.md)
- [`s01` Pi software](../software/s01_pi5_software_stack.md)
- [`op01` setup checklist](../operations/op01_setup_checklist.md)
- [`hardware/README.md`](../../hardware/README.md)

<!-- docs-reviewed: 2026-12-30 -->
