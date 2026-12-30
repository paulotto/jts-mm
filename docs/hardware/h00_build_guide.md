<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h00 — Build guide

This guide takes you from the parts to the first recording, in the order that works. It
describes the system as it was built for the recordings of both studies and names the products
used there; equivalent parts work as well, and the steps say what matters when you choose them.
Each step names what you need, what to do, and how to check it, and links the detailed page
where there is one. The
design notes `h01` to `h11` explain why the parts are as they are; you do not need them to
build.

**What you end up with.** A Raspberry Pi 5 with the JTS-MM HAT on top, two
global-shutter cameras triggered by the HAT, a jaw array on a teeth attachment and a head array
on a strap, each with an IMU, a pointer for the landmarks, six sEMG channels with a bias
electrode, and the recorder software that writes everything into one HDF5 file per session.
The [naming table](../README.md#naming-and-the-hardware-stack) lists the abbreviations
(MTA = jaw array, CRA = head array, CT = pointer).

**Skills and tools.** Fine soldering, crimping of 0.1″ Dupont and JST-SH contacts, and 3-D
printing (two colours for the printed tags, or paper tags instead). The tools are listed in
[`02`](../02_components_bom.md#4-lab-equipment-not-priced) §4. The Raspberry Pi Debug Probe for
the first flash is in the bill of materials.

## 1. Get the parts

The bill of materials [`hardware/bom/bom.yaml`](../../hardware/bom/bom.yaml) lists one system
as recorded, in groups (Pi with power and storage, HAT fabrication, HAT parts, sEMG, IMUs,
cameras, filament, cables, consumables), with prices of late 2025 and early 2026 and, where known,
the shop. Items marked `optional: true` (the SSD with its M.2 HAT+ and the 13.3 mm GPIO stacking
extension, the HAT's ID EEPROM) are not needed for recording. Without the extension, though,
the NPN trigger cables of §6 have no free 3.3 V pin (§2). The NPN switch of the camera trigger cables (§6) is not listed,
it costs a few cents. The total is about 884 EUR (about 936 EUR with the optional items). The products used
are also summarized in [`04_component_catalog.md`](../04_component_catalog.md) §6.1.

## 2. HAT

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/hat_connectors_dark.png">
<img src="../media/assembly/hat_connectors.png" alt="Top side of the HAT with every connector of the build labelled: sEMG headers, DRL pin, IMU sockets, trigger sockets, SWD, USB-C, BOOTSEL, AGND test pad" width="100%">
</picture>

*The connectors of the build on the HAT's top side, with pin 1 and the pin facts checked against the board file ([`hat_connectors.svg`](../media/assembly/hat_connectors.svg), made by [`scripts/media/hat_connectors.py`](../../scripts/media/hat_connectors.py)). The later steps refer to it.*


1. **Order** the board from the fabrication files, with factory assembly of the SMD parts
   ([`hardware/jtsmm_hat/README.md`](../../hardware/jtsmm_hat/README.md#order)).
   **Choose the cameras first.** The camera trigger outputs give about 1.8 V, right for the
   Raspberry Pi Global Shutter Camera. The InnoMaker modules of the recordings need 3.3 to 5 V
   at their trigger input
   ([`h06_trigger_cable_assembly.md`](h06_trigger_cable_assembly.md)). For them, choose one of
   two ways.
   - **3.3 V outputs, plain cables.** Before the order, edit `production/bom.csv`. Give the line
     of `R57, R59` (1.5 kΩ) a 0 Ω 0603 resistor of the LCSC catalogue and delete the line of
     `R58, R60` (1.8 kΩ), so the factory leaves these two out. On a delivered board, bridge
     `R57` / `R59` and remove `R58` / `R60` by hand instead.
   - **Board as it is, NPN cables.** Build the trigger cables with the NPN switch of §6, as the
     recordings did. Their 3.3 V lead plugs onto pins 1 and 17 of the Pi header, which the HAT
     covers. These pins are free only on the stacking extension of the SSD option (§3). Without
     the extension, the lead needs a soldered wire to the HAT's test pad `TP_3V3D1` (not tried).
2. **Solder by hand** the Pi header socket `J1` (Samtec HLE-120-02, a bottom-entry socket: the
   Pi's pins enter from below, so no pin header goes on the HAT) and the three sEMG pin headers
   `J_EMG_P1`, `J_EMG_N1`, `J_EMG_DRL1`. The board of the recordings has a right-angle (90°)
   2.54 mm pin header soldered into each of these vertical footprints, so the pins point
   sideways and the cables leave the board flat (photos in §9). Upright headers work as well.
   The choice decides the image of the ID EEPROM (§3).
3. **Check** the board before the first power-up, with a multimeter: `TP_5VIN1` reads 1 kΩ or
   more against `TP_DGND_PWR1`, and `TP_3V3D1` shows no short (0 Ω) against it. Then power the board once from a bench
   supply ([`h02`](h02_custom_hat_shield.md#12-bring-up-bench-script) §12 step 3). The rail ranges
   are in [`h07`](h07_power_grounding_safety.md#6-acceptance-criteria-power-and-grounding) §6.
   The board has no reverse-polarity protection.

## 3. Raspberry Pi stack and power

1. **Stack.** Raspberry Pi 5 with its active cooler, then the JTS-MM HAT on the Pi's GPIO pins,
   fixed with M2.5 standoffs. Choose standoffs that let the pins sit fully in `J1` without
   bending the HAT. With the M.2 HAT+ in between, the HAT sits about 14 mm above the Pi, which
   leaves room for the active cooler ([`h02`](h02_custom_hat_shield.md) §2).
   - **SSD (optional).** The recordings stored the sessions on an NVMe SSD on the Raspberry Pi
     M.2 HAT+, between the Pi and the JTS-MM HAT. With it, replace the short header of the
     M.2 HAT+ kit by a 13.3 mm GPIO stacking extension with square 0.64 mm pins. The HAT's
     socket (Samtec HLE) is made for square posts. The recordings used a BerryBase
     RPI-CGST-133, whose thin rectangular pins made intermittent contact on the bench
     ([`h02`](h02_custom_hat_shield.md) §11.5.1); it is not the best choice. A poor contact
     showed on the ID bus: `sudo i2cdetect -y 0` (after `sudo dtoverlay i2c0`) no longer found
     the HAT's ID EEPROM at 0x50, and `dmesg` reported `SDA stuck at low`
     ([EEPROM troubleshooting](h02_hat_plus_eeprom_flashing.md#4-troubleshooting)). Without the SSD, the sessions go to the microSD
     card or a USB drive; make one test recording of the full session length and check it with
     `jtsmm integrity check --strict <session_dir>` before the first participant.
2. **USB.** Connect the HAT's USB-C socket `J_USB1` to a USB port of the Pi with a short cable.
   The HAT streams all its data over this link; its power comes from the Pi header. The
   recordings used a 6-inch USB-A to USB-C cable.
3. **Power.** On the bench, the Raspberry Pi 27 W USB-C supply. **With a participant, battery
   only:** the recordings ran the Pi from a 150 W USB-C power bank through a 5 V / 5 A power
   module (Geekworm), with no mains-powered device connected. Any battery supply works that
   delivers 5 V at 5 A to the Pi. A supply without USB power delivery cannot tell the Pi that it
   delivers 5 A, so the Pi would limit its USB ports. The installer therefore sets
   `usb_max_current_enable=1` in `/boot/firmware/config.txt`
   ([`s01`](../software/s01_pi5_software_stack.md) §5). The sEMG front end is not galvanically
   isolated ([`h07`](h07_power_grounding_safety.md) §3).
4. **Operating system and recorder.** Install Raspberry Pi OS (64-bit; the recordings used the
   Lite release of 2026-06-18, Debian 13 "Trixie") and boot it from the
   NVMe drive, or from the microSD card without one. To put the system on the NVMe drive, write
   it with Raspberry Pi Imager on a desktop computer through a USB adapter for M.2 drives.
   Imager's window sets the user name and enables SSH, and the Lite system has no desktop to
   run it. Without an adapter, boot from the microSD card, run
   `sudo apt install -y rpi-imager` and `sudo rpi-imager --cli <image.img.xz> /dev/nvme0n1`, then
   remove the card (not tried on this build). This route skips Imager's settings, so set up the user at the first boot
   with a screen and keyboard ([`s01`](../software/s01_pi5_software_stack.md) §9). Then install the recorder with
   [`scripts/install_pi.sh`](../../scripts/install_pi.sh) (commands in the
   [README](../../README.md#recorder-and-firmware)). The installer also builds
   the native capture backend, the compiled C++ part of the recorder that reads the HAT's USB
   stream ([`software/jtsmm/README.md`](../../software/jtsmm/README.md#native-capture-backend)).
5. **ID EEPROM (optional).** The EEPROM lets Raspberry Pi OS identify the board as a HAT+; the
   recorder does not need it. `U1` has an LCSC number in `production/bom.csv`, so the factory
   fits it unless you delete its line before the order. Programming it is the optional step.
   To use it, write the `_hori` image for right-angle sEMG headers, as on the board of the
   recordings, or the `_vert` image for upright ones
   ([`h02_hat_plus_eeprom_flashing.md`](h02_hat_plus_eeprom_flashing.md)).

## 4. Firmware

Build the RP2350 firmware and flash it, the first time over SWD with the Raspberry Pi Debug
Probe ([`firmware/jtsmm/README.md`](../../firmware/jtsmm/README.md#build),
[`h08_rp2350_flashing.md`](h08_rp2350_flashing.md)). The HAT takes its power from the Pi
header, so it sits on the powered Pi (or gets 5 V from a bench supply on header pins 2 and 4,
[`h02`](h02_custom_hat_shield.md#12-bring-up-bench-script) §12).
**Mind the SWD pin order:** the probe's JST cable needs two contacts swapped
([`h08`](h08_rp2350_flashing.md#2-three-pins-vs-ten-pins-do-not-confuse-them) §2).

**Check:** after a reboot and `source ~/jtsmm/venv/bin/activate`, `jtsmm info` reports the
firmware version (current 1.2.0, bench-tested on the HAT with both IMUs). The self-test of the
firmware expects the IMUs, so run it after §8.

## 5. First check of the sEMG front end

Connect all twelve sEMG pins and the DRL pin together with jumper wires and run
`jtsmm emg check --no-impedance`. With the inputs shorted, every channel shows the noise of the
board alone. The recorded board gave a median of 0.5 µV RMS on all six channels and no line
peak ([`emg_noise_channels.csv`](../../hardware/bench/tables/emg_noise_channels.csv)). A
channel above about 1 µV RMS (the noise floor of [`h02`](h02_custom_hat_shield.md) §12 step 9)
or with a line peak points to a fault in its input network or its solder joints. Remove the
jumpers afterwards.

## 6. Cameras

1. **Cameras.** Two global-shutter camera modules with the Sony IMX296 sensor and an external
   trigger input, for example the InnoMaker modules of the recordings (trigger on two header
   pins, optocoupler input for 3.3 to 5 V) or the Raspberry Pi Global Shutter Camera (trigger
   on solder pads, 1.8 V, needs a small board change, [`h01`](h01_camera_subsystem.md) §3.1). The recorder uses the `imx296` driver
   of Raspberry Pi OS. The recordings used 6 mm wide-angle CS-mount lenses (CLENS-6WW); choose
   the focal length for your camera distance. Connect each camera to one of the Pi 5's two
   camera ports with a camera cable that has the narrow 22-pin plug at the Pi end (recordings:
   500 mm standard-to-mini cables, RPI-CC-SM-50).
2. **Mounts.** Any rigid holder that can aim the camera works. The recordings used two metal
   holders with two-axis rotation (BerryBase BBG-CAM-H) on a wooden board. Place both cameras
   in front of the participant, about 0.45 m
   apart (`expected_baseline_mm` in [`optical.yaml`](../../software/optical/etc/optical.yaml)),
   both looking at the face from about 600 mm
   ([`01_marker_setup.md`](../optical/01_marker_setup.md) §1), close enough that each 30 mm tag spans at least about 30 pixels
   in the 728 × 544 image that the tag detection uses (half the sensor resolution, so about
   60 pixels in a full-resolution frame). The stands must not move between the calibration and the end of a
   session.
3. **Trigger cables.** Make and connect the two twisted-pair trigger cables
   ([`h06_trigger_cable_assembly.md`](h06_trigger_cable_assembly.md)). For cameras with a
   3.3 to 5 V trigger input on a HAT with the 1.8 V outputs (the InnoMaker modules of the
   recordings), each cable gets an NPN switch and a lead to a 3.3 V pin of the Pi header (pin 1
   for camera 1, pin 17 for camera 2; second sketch below, schematic in
   [`hardware/trigger_cable/`](../../hardware/trigger_cable/README.md)). The HAT covers the
   header, so these pins are free only on the stacking extension of the SSD option (§3). Other
   ways to the 3.3 V level are on the
   [cable page](h06_trigger_cable_assembly.md#connecting-and-testing).
4. **Trigger mode and focus.** Enable the external trigger of the camera driver and set the
   rates ([IMX296 trigger checklist](../../firmware/jtsmm/README.md#imx296-trigger-checklist)).
   The trigger mode is lost at reboot and has to be set again after every boot (`jtsmm doctor`
   reports when it is missing).
   Focus the lenses on the face distance in the live view (`jtsmm view`) and lock them. On a
   Pi without a screen, the live view opens in the browser of a laptop
   ([`op05_remote_viewer.md`](../operations/op05_remote_viewer.md)).

<p>
<img src="../media/assembly/photo_cameras.webp" alt="The recorder of the recordings: two cameras with 6 mm lenses in metal holders on a wooden base, the Pi stack with the HAT between them, camera cables" width="80%">
</p>

*The recorder as used for the recordings: cameras in two-axis holders on a wooden base, the Pi stack with the HAT in the middle.*

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_trigger_dark.png">
<img src="../media/assembly/wiring_trigger.png" alt="Wiring of a camera trigger cable" width="100%">
</picture>

*Plain trigger cable, for a 1.8 V camera input or a HAT with 3.3 V outputs
([`h06_trigger_cable_assembly.md`](h06_trigger_cable_assembly.md)).*

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_trigger_npn_dark.png">
<img src="../media/assembly/wiring_trigger_npn.png" alt="Alternative trigger cable with an NPN switch and a 3.3 V lead from the Raspberry Pi header, for cameras whose trigger input needs 3.3 V" width="100%">
</picture>

*Alternative: trigger cable with NPN switch, as built for the InnoMaker cameras of the
recordings ([`h06_trigger_cable_assembly.md`](h06_trigger_cable_assembly.md)).*

**Check:** `jtsmm view` shows both cameras. Make a short test recording,
`jtsmm record --duration 10 --no-optical-track --no-use-experiment-plan --no-emg-check`. The
first two options switch off what needs the camera calibration of §10 (tag tracking) and the
operator's protocol steps. The third skips the sEMG contact check, which stops a recording
when no electrodes are on the skin. Then `jtsmm integrity check <session_dir>` (the folder the
recording printed) compares the frames of each camera with the trigger pulses in its span and
fails when frames are missing. Both cameras should show one frame per pulse.

## 7. Printed parts

1. **Print** the dataset-study versions of the parts (the build without Qualisys) from
   [`hardware/mechanical/`](../../hardware/mechanical/README.md#which-version-to-print) (its
   list "Which version to print"): teeth attachment, jaw array (mouth marker), head array (head marker), pointer, and the
   pivot cup for the tip calibration of the pointer (CT calibrater).
   Use a filament that is biocompatible for skin contact, and for the teeth attachment one that
   is approved for contact with the mouth. The recordings used PETG for the teeth attachment and
   PLA for the arrays and the pointer; other filament types work if they are biocompatible and
   stiff enough (the arrays must not bend).
2. **ArUco tags.** The tags are part of the print: two per array and two on the pointer,
   printed in white with the black cells in a second, black filament (`DICT_4X4_50`,
   30 mm, IDs in
   [`01_marker_setup.md`](../optical/01_marker_setup.md)). Without a two-colour printer, print
   paper tags with `optical markers --ids …` at exactly 30 mm and glue them flat into the tag
   seats.
3. **Pointer tip.** A printed tip is not sharp enough. As in the first-generation JTS, it carries
   a steel dart point on a brass 2BA thread adapter (both darts accessories). The adapter
   (6 mm diameter, 12.7 mm long) has a male 2BA thread at one end and a female one at the
   other: screw its male end into the bore of the pointer's tip, then the male thread of the
   dart point into its female end.
4. **Head strap.** Thread a 2 cm hook-and-loop strap through the head array, long enough to
   close around the head.
5. **IMU seats.** The breakout has a mounting hole in each corner. Put it into the IMU seat of
   the jaw or head array, mark the four holes on the seat and drill them through the printed
   part, so two cable ties can pass (the holes are not yet in the CAD,
   [`IMPROVEMENTS.md`](../../IMPROVEMENTS.md)).

<p>
<img src="../media/assembly/pointer_tip_assembly.webp" alt="Animation: the brass 2BA adapter is screwed with its male end into the pointer tip, then the male thread of the steel dart point into the adapter's female end" width="49%">
<img src="../media/assembly/photo_pointer.webp" alt="The pointer of the recordings with its dart point at the tip" width="49%">
</p>

*Pointer tip: the 2BA adapter and the dart point (animation, [`assembly_scene.py`](../../scripts/media/assembly_scene.py)), and the pointer of the systems study.*

<p>
<img src="../media/assembly/head_array_assembly.webp" alt="Animation: the breakout is held in the seat of the head array by two cable ties through its corner holes, and the hook-and-loop strap is pulled through the slot" width="49%">
<img src="../media/assembly/photo_head_array.webp" alt="The head array of the systems study with its IMU and the hook-and-loop strap" width="49%">
</p>

*Head array with its IMU, two cable ties and strap (animation), and the head array of the systems study, which has sockets for reflective markers as well.*

## 8. IMU cables and IMUs

Solder the two IMU cables to the BNO085 breakouts and crimp the JST-SH plug at the HAT end
([`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md)). Fix each breakout in its seat with two
cable ties, each through the two mounting holes along one edge of the board and the holes
drilled in the seat behind them, and fix the cable to the array so a pull does not reach
the solder joints. Plug the jaw-array IMU into `J_IMU_MTA1` and the head-array IMU into
`J_IMU_CRA1`.

<p>
<img src="../media/assembly/jaw_array_assembly.webp" alt="Animation: the jaw array slides into the teeth attachment, the breakout with its soldered cable into the IMU seat, and two cable ties go through its corner holes and the drilled seat" width="49%">
<img src="../media/assembly/photo_imu_jaw.webp" alt="The BNO085 breakout in the IMU seat of the jaw array with its soldered cable" width="49%">
</p>

*Jaw array: teeth attachment, breakout and its two cable ties (animation), and the jaw array of the systems study with its IMU.*

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_imu_dark.png">
<img src="../media/assembly/wiring_imu.png" alt="Wiring of an IMU cable" width="100%">
</picture>

*IMU cable ([`h04_imu_cable_assembly.md`](h04_imu_cable_assembly.md)).*

**Check:** `jtsmm doctor imu-rates` receives the reports of both IMUs. With the 390 Hz
orientation rate of the template, the BNO085 delivers fewer reports (the delivered rate of the
recordings is in [`an04`](../analysis/an04_imu_processing.md#1-what-was-recorded) §1), and the
tool then reports the rate as about 9 to 10 % low. This is how the sensor behaves above 200 Hz
([`h05`](h05_microcontroller_firmware.md) §12.1), not a wiring fault. A missing or miswired IMU
delivers no data. With both IMUs connected, `jtsmm doctor --mcu-selftest` now passes as well.

## 9. sEMG cables

Make the three shielded 2-channel cables, the DRL lead and the shield wire, and plug them into
the HAT ([`h03_emg_cable_assembly.md`](h03_emg_cable_assembly.md)). The shield wire goes into
the free IMU connector `J_IMU_DP1`.

<picture>
<source media="(prefers-color-scheme: dark)" srcset="../media/assembly/wiring_emg_dark.png">
<img src="../media/assembly/wiring_emg.png" alt="Wiring of the sEMG cables, the DRL lead and the shield wire" width="100%">
</picture>

*sEMG cables, DRL lead and shield wire ([`h03_emg_cable_assembly.md`](h03_emg_cable_assembly.md)).*

<p>
<img src="../media/assembly/photo_emg_cable_ends.webp" alt="The sEMG cable set of the recordings laid out on a table: three grey shielded cables with the electrode snaps, labelled by muscle and side, at one end, and at the other end the Dupont sockets and the blue shield wire with its white JST plug" width="33%">
<img src="../media/assembly/photo_hat_cables.webp" alt="The HAT on the Raspberry Pi with the sEMG cables plugged in: the block of Dupont sockets on the two sEMG headers, the white DRL lead beside it and the blue shield wire in the third IMU connector" width="64%">
</p>

*The sEMG cables of the recordings, and the HAT with the sockets on `J_EMG_P1` / `J_EMG_N1`,
the DRL lead (white) on `J_EMG_DRL1` and the shield wire (blue) in `J_IMU_DP1`. More views:
[`h03_emg_cable_assembly.md`](h03_emg_cable_assembly.md).*

**Check:** with electrodes on your own forearm or face, `jtsmm emg check` reports contact on
every electrode and plausible noise on every channel.

## 10. Calibrate

Before the first recording, in this order. Recalibrate the cameras whenever one was moved or
refocused (the recordings recalibrated before each session, [`cv01`](../calibration_validation/cv01_camera_calibration.md)),
the pointer tip after it was refitted, and the IMU mounting after an IMU was remounted.

1. **Cameras:** intrinsics and the stereo pair with a ChArUco board
   ([`cv01_camera_calibration.md`](../calibration_validation/cv01_camera_calibration.md)).
2. **Pointer tip:** pivot calibration in the pivot cup
   ([`software/jtsmm/README.md`](../../software/jtsmm/README.md#ct-tip-pivot-calibration)).
3. **IMU mounting:** the rotation of each IMU in its array, from a short recording with the
   cameras ([`cv02_imu_calibration.md`](../calibration_validation/cv02_imu_calibration.md),
   [`software/jtsmm/README.md`](../../software/jtsmm/README.md#imu-mounting-calibration-hand-eye)).
   Repeat it whenever an IMU was re-mounted.

## 11. Record

Follow the session checklist [`op01_setup_checklist.md`](../operations/op01_setup_checklist.md)
and the participant preparation [`op02_subject_preparation.md`](../operations/op02_subject_preparation.md):
skin preparation and electrodes (13 per session), the teeth attachment fixed with dental
bite-registration material, the head array on its strap, the landmarks with the pointer, then
the tasks. Electrical safety rules for sessions with participants are in
[`op04_emg_study_safety_sop.md`](../operations/op04_emg_study_safety_sop.md).

## Known limitations of this build

[`IMPROVEMENTS.md`](../../IMPROVEMENTS.md) lists what the next board revision and the next
prints change: the SWD pin order, the crossed inputs of sEMG channels 2, 4 and 6, an `AGND`
pin for the sEMG shields, right-angle sEMG headers with their own footprint, a power input of its own, the camera trigger
level, the IMU mounting holes and the spacing of the reflective-marker sockets.

## See also

[`02` bill of materials](../02_components_bom.md), [`h02` HAT design](h02_custom_hat_shield.md), [`s01` Pi software](../software/s01_pi5_software_stack.md), [`op01` setup checklist](../operations/op01_setup_checklist.md), [`hardware/README.md`](../../hardware/README.md).

<!-- docs-reviewed: 2026-12-17 -->
