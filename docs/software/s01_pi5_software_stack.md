<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# s01 — Pi 5 software stack and installation

This page sets up the Raspberry Pi 5 of the recorder, from the empty boot drive to the first test
recording. It also lists what the installer changes on the system and how to update it later.
To install now, go straight to [§9](#9-install-procedure).

## At a glance

| Part | What the recorder uses |
|---|---|
| Operating system | Raspberry Pi OS 64-bit Lite, standard kernel |
| Boot drive | NVMe SSD on the M.2 HAT+, else the microSD card |
| Python | 3.11 or newer, in the virtual environment `~/jtsmm/venv` |
| Installer | `scripts/install_pi.sh`, run as the operator |
| Settings of a study | `~/jtsmm.yaml`, selected by `$JTSMM_CONFIG` |
| Recordings | `~/jtsmm_data/` |
| Check before a session | `jtsmm doctor` |

## 1. Operating system

The recorder runs a stock Raspberry Pi OS 64-bit Lite. Both studies used the release of 2026-06-18
(Debian 13 "Trixie", Python 3.13, kernel 6.18).

- The 64-bit version is required for libcamera and picamera2.
- Lite has no desktop. The live viewer runs in the browser of the operator's laptop.
- The boot drive holds the system and the recordings ([`h00`](../hardware/h00_build_guide.md) §3).
  It uses ext4 with the default mount options.

## 2. System services

The Pi runs without a screen, so SSH is the way in.

| Service | State | Why |
|---|---|---|
| `ssh` | on | operator access |
| `systemd-timesyncd` | on, unchanged | sets the wall clock only. The time stamps do not use it |
| `udev` rule | installed | fixed device name of the HAT (§4) |
| Bluetooth | off | unused, possible radio interference |
| Wi-Fi | on | the only link to the Pi while electrodes are on a participant |

> [!WARNING]
> With electrodes on a participant the laptop reaches the Pi over Wi-Fi only
> ([`op04`](../operations/op04_emg_study_safety_sop.md) E1).

For bench work over Ethernet, `pi_wifi disable --duration 3h` switches Wi-Fi off for a while
([`op05`](../operations/op05_remote_viewer.md)).

## 3. Python environment

The virtual environment sees the system packages, because picamera2 comes from apt.

| Package | Purpose | Minimum version |
|---|---|---|
| `numpy`, `h5py` | numerics, HDF5 files | 1.24, 3.8 |
| `pyserial`, `pyusb` | commands and data over USB | 3.5, 1.2 |
| `pyyaml`, `jsonschema`, `click` | configuration, checks, command line | 6.0, 4.0, 8.0 |
| `pybind11` (extra `native`) | build of the native reader | 2.11 |
| `picamera2` from apt, `opencv-python` | cameras and tag tracking | 0.3, 4.8 |
| `fastapi`, `uvicorn`, `msgpack`, `Pillow` | live viewer | none |

The binding list is [`software/jtsmm/pyproject.toml`](../../software/jtsmm/pyproject.toml).

> [!NOTE]
> The environment shares the numpy of apt with picamera2, and another version breaks both. Use the
> constraints file for every manual install:
> `pip install -c ~/jtsmm/pip-constraints.txt <package>`.

### 3.1 Analysis packages

The installer also adds the offline analysis, so the scripts in `experiments/` run on the Pi. Skip
it with `--no-analysis`. The jaw tracking system JTS is not installed, because only the JTS tools
of `jtsmm` need it. Add it with `pip install -e "software/jtsmm[jts]"`. JTS is licensed under
CC BY-NC-SA 4.0 (non-commercial use only).

The scripts look for sessions in `--data-dir`, then `$JTSMM_DATA_DIR`, then `data/pilot_study/jtsmm_data`
in the repository, then `~/jtsmm_data`. Results go to `--out-dir`, else
`$BIOMECH_RESULTS_DIR/<study>/results`, else `~/experiments/<study>/results`.

### 3.2 Native capture backend

A C++ module reads the USB stream of the HAT, and a real recording does not start without it. The
installer builds it and installs the system libraries it needs. For a manual build see the
[recorder README](../../software/jtsmm/README.md#native-capture-backend).

```bash
sudo apt install -y \
  python3 python3-venv python3-dev \
  build-essential cmake ninja-build pkg-config \
  libusb-1.0-0-dev libhdf5-dev libcap-dev \
  libcamera-dev libcamera-tools \
  python3-libcamera python3-picamera2
```

## 4. USB device name and permissions

A udev rule makes the HAT appear as `/dev/jtsmm_hat` and lets the operator read it without root.
The HAT has the USB vendor ID `0x2E8A` and product ID `0x0004`. The rule is
[`99-jtsmm.rules`](../../software/jtsmm/etc/udev/99-jtsmm.rules).

```
SUBSYSTEM=="tty", ATTRS{idVendor}=="2e8a", ATTRS{idProduct}=="0004", SYMLINK+="jtsmm_hat"
SUBSYSTEM=="usb", ATTRS{idVendor}=="2e8a", ATTRS{idProduct}=="0004", MODE="0666", GROUP="plugdev", TAG+="uaccess"
```

The installer adds the operator to the groups `dialout`, `plugdev` and `video`. The groups apply
after the next login.

## 5. Pi 5 power and CPU scaling

A weak supply is the most common cause of USB faults and a slow CPU.
`vcgencmd get_throttled` shows `0x0` when all is well. For other values see
[`op03`](../operations/op03_troubleshooting.md) §7.

### 5.1 PSU and USB current budget

Use the official 27 W supply (5.1 V, 5 A). If the Pi does not detect 5 A at boot, it limits all USB
devices together to 600 mA. Many 60 W chargers give only 3 A at 5 V and cause this limit.

| Setting | Where | Effect |
|---|---|---|
| `usb_max_current_enable=1` | `/boot/firmware/config.txt` | lifts the USB limit |
| `PSU_MAX_CURRENT=5000` | `sudo rpi-eeprom-config -e` | assumes 5 A without negotiation |

The installer sets the first one, because the power bank of the recordings has no USB power
delivery.

> [!WARNING]
> With these settings use only a supply that really delivers 5 A.

### 5.2 CPU frequency governor

The installer sets the governor `performance` permanently with the service
`jtsmm-cpu-governor`. The CPU then responds more evenly but draws more power when idle. Disable the
service to return to the default `ondemand`.

```bash
cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor   # current governor
```

### 5.3 Thermal and fan

With the official Active Cooler the fan curve is set in `/boot/firmware/config.txt`.
`fan_temp1` to `fan_temp3` set the higher steps. `pinctrl get FAN_PWM` shows the state of the fan.

```ini
dtparam=fan_temp0=55000
dtparam=fan_temp0_hyst=5000
dtparam=fan_temp0_speed=120
```

## 6. Real-time scheduling

The recorder needs no real-time kernel, because the HAT takes the time stamps. A delay on the Pi
does not move them.

`jtsmm record` is one process with several threads. The threads of the native reader ask for
`SCHED_FIFO` priorities 20, 15 and 10. Without the permission (`CAP_SYS_NICE` or an
`RLIMIT_RTPRIO` limit) they run at normal priority without a message.

## 7. Files on the Pi

The recorder runs from the repository checkout, so new code needs no reinstall.

```
<checkout>/software/jtsmm         recorder (with software/optical, software/biomech)
~/jtsmm/venv/                     Python environment
~/jtsmm/pip-constraints.txt       numpy version shared with picamera2
~/jtsmm.yaml                      settings of the study
~/jtsmm_data/                     one folder per recording
~/experiments/<study>/results/    results of the analysis scripts
```

## 8. Configuration file

One YAML file sets the HAT, the cameras and the session. Commands load the template
[`jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml) of the checkout unless `--config` or
`$JTSMM_CONFIG` names another file. Keep the settings of a study in `~/jtsmm.yaml` and point
`JTSMM_CONFIG` to it, as step 8 of §9 does. All keys are in [`s08`](s08_runtime_configuration.md).

## 9. Install procedure

These steps take you from an empty drive to the first test recording. The
[build guide](../hardware/h00_build_guide.md) §3 and §4 shows where they fit into the assembly of the
hardware.

**You need**

- the Raspberry Pi 5 with the HAT on its header, and a USB cable from `J_USB1` of the HAT to the Pi
  ([`h00`](../hardware/h00_build_guide.md) §3),
- the 27 W supply (§5.1),
- an NVMe SSD on the M.2 HAT+ or a microSD card, and a computer that can write to it,
- a network with internet access for the Pi, and the name and password of the Wi-Fi,
- a Raspberry Pi Debug Probe with its adapted cable ([`h08`](../hardware/h08_rp2350_flashing.md) §2),
- for the test recording, the two cameras and both IMUs connected.

**Install**

1. **Write the system.** Use Raspberry Pi Imager to write Raspberry Pi OS 64-bit Lite to the boot
   drive. In its settings, enter a user name, a password, the Wi-Fi and enable SSH. The pages use the
   user name `pi`. With another name, replace it in the `ssh` commands.
2. **Log in.** Start the Pi and connect from your computer with `ssh <user>@<address of the Pi>`. You
   see the prompt of the Pi. Stay this user, not root.
3. **Get the code.**

   ```bash
   sudo apt update && sudo apt install -y git
   git clone https://github.com/paulotto/jts-mm.git && cd jts-mm
   ```

4. **Run the installer.** It asks for your password when it needs it.

   ```bash
   export JTSMM_WIFI_SSID='<network>' JTSMM_WIFI_PSK='<password>'   # or ~/.jtsmm/wifi.env
   ./scripts/install_pi.sh
   ```

   At the end it prints `Install complete`. After an error, fix the cause and run it again.
   `--skip-wifi` leaves the Wi-Fi out for bench work over Ethernet, without electrodes. For Wi-Fi
   problems see [`op05`](../operations/op05_remote_viewer.md).

   Every run writes `~/jtsmm.yaml` new from the template. A file that you changed is kept next to it as
   `~/jtsmm.yaml.<date>`, and the end of the output tells how to use it again.
5. **Build the firmware** with the commands of the
   [firmware README](../../firmware/jtsmm/README.md#build). The result is
   `firmware/jtsmm/build/jtsmm.elf`.
6. **Flash the firmware.** Plug the Debug Probe into a USB port of the Pi and its cable into `J_SWD1`.
   Run `./scripts/install_openocd.sh` once, then `./scripts/flash_swd.sh`, both from the repository
   root. The script programs and verifies the board. For errors see
   [`h08`](../hardware/h08_rp2350_flashing.md) §6.
7. **Reboot** with `sudo reboot` and log in again. The Pi now has the name `jtsmm.local`.
   `ls /dev/jtsmm_hat` shows the HAT. If it is missing, see
   [`op03`](../operations/op03_troubleshooting.md) §1.
8. **Select the settings file.** Do this once.

   ```bash
   echo 'export JTSMM_CONFIG=~/jtsmm.yaml' >> ~/.bashrc && source ~/.bashrc
   ```

**Test**

1. **Start the Python environment.** Repeat this after every login.

   ```bash
   source ~/jtsmm/venv/bin/activate
   ```

2. **Switch the cameras to the external trigger.** Repeat this after every boot, because the setting is
   lost. Without it `jtsmm record` stops.

   ```bash
   echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode
   ```

3. **Check the settings.** `jtsmm config validate` prints OK and the path of `~/jtsmm.yaml`.
4. **Check the HAT.** `jtsmm info` prints the port and the firmware version.
5. **Check the system.** `jtsmm doctor` lists every check. Fix each error before you go on
   ([`op03`](../operations/op03_troubleshooting.md)).
6. **Record 10 seconds.**

   ```bash
   jtsmm record --duration 10 --no-optical-track --no-use-experiment-plan --no-emg-check
   ```

   The three `--no-…` options skip the tag tracking, which needs the camera calibration, the protocol
   and the electrode check. Without a HAT add `--mock`.
7. **Check the recording.** The recorder prints the session folder and the result of its check. The
   folder in `~/jtsmm_data` contains `session.h5`.

The next steps are the [camera calibration](../calibration_validation/cv01_camera_calibration.md), the
[IMU calibration](../calibration_validation/cv02_imu_calibration.md) and the
[checklist of a session](../operations/op01_setup_checklist.md).

**What the installer changes**

- system packages (§3.2) and the Python environment (§3),
- the USB rule and the groups of the operator (§4),
- the CPU governor (§5.2) and the USB current limit (§5.1),
- Bluetooth off, SSH on (§2),
- the host name `jtsmm`, a firewall that opens only SSH and the viewer port 8770, and the Wi-Fi,
- `~/jtsmm.yaml` from the template, with `~/jtsmm_data` for the recordings (`--data-dir` changes it).

## 10. Update procedure

Update before a session, never during one.

1. **System.** `sudo apt update && sudo apt upgrade`.
2. **Recorder.** `git pull` in the checkout. If the native code changed, run
   `software/jtsmm/native/build.sh --python ~/jtsmm/venv/bin/python`.
3. **Settings.** Compare `~/jtsmm.yaml` with the updated template
   ([`s08`](s08_runtime_configuration.md#which-file-is-loaded)).
4. **Firmware.** Build it and run `./scripts/flash_swd.sh`, or use the
   [UF2 file](../../firmware/jtsmm/README.md#flash).

> [!TIP]
> The pointer calibration and the board sizes of [`cv01`](../calibration_validation/cv01_camera_calibration.md)
> change two tracked files, `ct_tip_calibration.json` and `optical.yaml` in `software/optical/etc/`, which
> can stop `git pull`. Keep your changes with `git stash`, `git pull`, `git stash pop`.

## See also

[`op01` setup checklist](../operations/op01_setup_checklist.md),
[`op03` troubleshooting](../operations/op03_troubleshooting.md),
[`s02` data pipeline](s02_data_pipeline.md),
[`s08` runtime configuration](s08_runtime_configuration.md),
[firmware README](../../firmware/jtsmm/README.md).

<!-- docs-reviewed: 2026-12-30 -->
