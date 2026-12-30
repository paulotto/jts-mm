<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# s01 — Pi 5 software stack and installation

This document specifies the operating system, system services, Python environment, and the few real-time settings the Pi 5 needs to acquire EMG, IMU, and cameras concurrently without dropping data.

## 1. Operating system

- **Raspberry Pi OS 64-bit (Lite, no desktop)** is the baseline. The recorder of both studies ran the release of 2026-06-18 (Debian 13 "Trixie", Python 3.13, kernel 6.18).
  - 64-bit is required for libcamera + picamera2 + NumPy on Pi 5.
  - The Lite edition (no desktop) keeps the system clean. The live viewer runs in the browser of the operator's laptop, which reaches the Pi over Wi-Fi ([`op04`](../operations/op04_emg_study_safety_sop.md) E1).
- Kernel: stock Pi OS kernel (6.18 on the recorder of the studies) — not PREEMPT-RT. The capture threads of the native backend ask for `SCHED_FIFO` and run at normal priority when the system refuses (§6). The time stamps come from the HAT, so scheduling jitter on the Pi does not move them.
- Boot device: the NVMe SSD on the Raspberry Pi M.2 HAT+ where one is fitted (root + `/home`, as in the recordings), else the microSD card, which then also holds the sessions ([`h00`](../hardware/h00_build_guide.md) §3).
- Filesystem: ext4 with the default mount options of Raspberry Pi OS. No script changes them.

## 2. System services

Installed and enabled:

| Service | Purpose | Notes |
|---------|---------|-------|
| `systemd-timesyncd` | NTP for absolute wall clock | Left as Raspberry Pi OS installs it. It adjusts the wall clock for human-readable timestamps, not `CLOCK_MONOTONIC`, which the recorder uses |
| `ssh` | Remote operator access | Mandatory; the system runs headless |
| `udev` | Stable `/dev/jtsmm_hat` symlink for the HAT USB | See §4.1 |

Disabled / removed:

| Service | Why removed |
|---------|------------|
| Bluetooth | RF interference risk, unused |
| Wi-Fi during a bench take (optional) | RF noise near the sEMG front end. On the bench over Ethernet, `pi_wifi disable --duration 3h` switches Wi-Fi off for the recording window ([`op05`](../operations/op05_remote_viewer.md)). With electrodes on a participant Wi-Fi stays on, because it is then the only link to the Pi ([`op04`](../operations/op04_emg_study_safety_sop.md) E1) |

## 3. Python environment

- **Python 3.11 or newer**, the Python of the operating system (3.11 on Bookworm, 3.13 on Trixie). The packages themselves need 3.10 or newer.
- Plain `python3 -m venv --system-site-packages` at `~/jtsmm/venv` (so apt `picamera2` is visible); packages installed with pip by `scripts/build_install.sh`.

### 3.1 Core dependencies

Authoritative list: [`software/jtsmm/pyproject.toml`](../../software/jtsmm/pyproject.toml).

| Package | Purpose | Min version |
|---------|---------|-------------|
| `numpy`, `h5py` | numerics, HDF5 I/O | 1.24 / 3.8 |
| `pyserial`, `pyusb` | USB-CDC commands, vendor bulk | 3.5 / 1.2 |
| `pyyaml`, `jsonschema`, `click` | config, validation, CLI | 6.0 / 4.0 / 8.0 |
| extra `native` | `pybind11` for the C++/libusb/libhdf5 extension | 2.11 |
| extra `cameras` / `optical` | `picamera2` (apt), `opencv-python` | 0.3 / 4.8 |
| extra `viewer` | `fastapi`, `uvicorn`, `msgpack`, `Pillow` | — |

### 3.2 Optional dependencies

| Package | Purpose |
|---------|---------|
| `ros-jazzy-*` (Pi OS does not ship ROS) | If the lab wants ROS 2 integration, ROS 2 Jazzy on Ubuntu 24.04 (Noble) is the supported target; install via the Ubuntu Pi image rather than Pi OS |
| `jupyterlab` | analysis notebooks |
| `pandas` | analysis convenience |
| `matplotlib` | offline plots |

### 3.2.1 Offline analysis stack (`--analysis`)

`scripts/install_pi.sh` passes `--analysis` to `build_install.sh` (skip with
`--no-analysis`). It installs `jtsmm[analysis]` and `software/biomech[plot,stats]`
(scipy, pandas, matplotlib, spm1d, statsmodels, pingouin) so the evaluation scripts under
`experiments/` run on the rig. JTS (`jaw-tracking-system>=1.2.0` on PyPI) is not installed,
because `biomech` does not need it. Only the JTS tools of `jtsmm/tools/` use it. Add it with
`pip install -e "software/jtsmm[jts]"` if you need them. It is licensed under CC BY-NC-SA 4.0
(non-commercial use only). Every pip
install then uses `~/jtsmm/pip-constraints.txt` (`numpy==<apt version>`): the venv
shares apt's numpy (1.24 on Bookworm, 2.2 on Trixie) with `python3-picamera2`/`simplejpeg`,
and a dependency that pulls in another numpy would break them (seen on a Trixie
rig: a fixed `numpy<2` pulled numpy 1.26 into the venv and broke apt's scipy). Use the
same file for manual installs
(`pip install -c ~/jtsmm/pip-constraints.txt …`).

The scripts run from any directory with the venv's Python, e.g.
`python <repo checkout>/experiments/system_checks/emg_properties/eval_emg_properties.py`.
Sessions come from `--data-dir`, else `$JTSMM_DATA_DIR`, else `<repository>/data/pilot_study/jtsmm_data` when it exists, else `~/jtsmm_data`
(`biomech.paths.resolve_data_dir`); results go to `--out-dir`, else
`$BIOMECH_RESULTS_DIR/<study>/results`, else `~/experiments/<study>/results`.

### 3.3 Native libraries

"Native" means compiled code that runs directly on the CPU, as opposed to Python code run by the interpreter. The recorder's native capture backend is a C++ extension module (`jtsmm/native/_jtsmm_native`, built with CMake and pybind11 from [`software/jtsmm/native/`](../../software/jtsmm/native/)). It reads the HAT's USB stream with libusb (`NativeCapture`) and, for plain takes, writes the session file with libhdf5 (`NativeWriter`). Takes with tag tracking, the protocol steps of an experiment plan or the pointer calibration, which is how the studies recorded, use the Python writer, fed by the same native reader. It keeps several USB transfers in flight and parses outside Python's global interpreter lock. The former Python reader added jitter when it drained the USB transfers at 2 kHz and was removed ([`s02`](s02_data_pipeline.md), implementation status). A real recording does not start without it ([`software/jtsmm/README.md`](../../software/jtsmm/README.md#native-capture-backend)).

It and some Python packages need apt-installed system libraries; the install script (`scripts/install_pi.sh`) handles:

```
sudo apt install -y \
  python3 python3-venv python3-dev \
  build-essential cmake ninja-build pkg-config \
  libusb-1.0-0-dev libhdf5-dev libcap-dev \
  libcamera-dev libcamera-tools
# with --cameras (default in install_pi.sh): python3-libcamera python3-picamera2
```

## 4. USB device naming and udev

### 4.1 Stable device path for the HAT

The HAT enumerates as a composite USB device (CDC + vendor bulk; Vendor ID = `0x2E8A`, Product ID = `0x0004`). The udev rule in [`software/jtsmm/etc/udev/99-jtsmm.rules`](../../software/jtsmm/etc/udev/99-jtsmm.rules):

```
SUBSYSTEM=="tty", ATTRS{idVendor}=="2e8a", ATTRS{idProduct}=="0004", SYMLINK+="jtsmm_hat"
SUBSYSTEM=="usb", ATTRS{idVendor}=="2e8a", ATTRS{idProduct}=="0004", MODE="0666", GROUP="plugdev", TAG+="uaccess"
```

The second (usb-subsystem) rule gives libusb access to the vendor bulk interface without root.

This makes the HAT always reachable as `/dev/jtsmm_hat`, regardless of enumeration order.

### 4.2 Camera permissions

`libcamera` requires the user to be in the `video` group (default on Pi OS for the `pi` user). For non-default users (e.g. a dedicated `jtsmm` operator account), the install script adds them.

## 5. Pi 5 power and CPU scaling

Three independent layers affect how much power the Pi 5 can deliver to the stack (Pi + M.2 HAT+ + custom HAT + USB) and how the host CPU behaves under load.

### 5.1 PSU and USB current budget

Pi 5 negotiates USB PD and prefers 5 V @ 5 A (official 27 W USB-C PSU). That unlocks full SoC headroom and ~1.6 A on downstream USB. If 5 V/5 A is not detected at boot, USB peripherals are limited to 600 mA and USB boot may be disabled — a problem with NVMe HAT+, the HAT USB link, and bench SSDs even when the charger label says “60 W” (many only offer 5 V/3 A).

| Goal | Action |
|------|--------|
| Recommended | Official Raspberry Pi 27 W (5.1 V / 5 A) PSU |
| Assume 5 A without PD | `sudo rpi-eeprom-config -e` → add `PSU_MAX_CURRENT=5000` |
| Raise USB limit in OS | `/boot/firmware/config.txt`: `usb_max_current_enable=1`. The installer adds this line (`scripts/pi_tune.sh`), because the power bank of the recordings has no USB power delivery. Use only a supply that delivers 5 A |
| Health check | `vcgencmd get_throttled` → `0x0` is healthy |

See also [`op03`](../operations/op03_troubleshooting.md) §7 (throttling).

### 5.2 CPU frequency governor

Pi 5 (BCM2712, quad Cortex-A76) uses DVFS with coarse steps (~600 / 750 / 1000 / 1500 / up to 2.4 GHz). The default governor on Pi OS is `ondemand` (scales with load). The installer sets `performance` permanently with the service `jtsmm-cpu-governor`, for less scheduling jitter at a higher idle draw. To return to `ondemand`, disable that service.

```bash
# Current governor
cat /sys/devices/system/cpu/cpufreq/policy0/scaling_governor

# Max performance until reboot
echo performance | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor

# Minimum power until reboot
echo powersave | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor
```

Advanced tuning (`arm_freq`, `arm_freq_min`, `force_turbo`) lives in `/boot/firmware/config.txt`; see [Raspberry Pi frequency management](https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#frequency-management-and-thermal-control). `over_voltage` is largely deprecated on Pi 5.

### 5.3 Thermal and fan

With the official Active Cooler or case fan (JST-SH FAN_PWM header), tune curves in `/boot/firmware/config.txt`:

```ini
dtparam=fan_temp0=55000
dtparam=fan_temp0_hyst=5000
dtparam=fan_temp0_speed=120
```

(`fan_temp1` … `fan_temp3` for higher tiers.) Inspect fan state with `pinctrl get FAN_PWM`.

## 6. Real-time scheduling

`jtsmm record` runs as one process (no `chrt` or `taskset` pinning, no separate capture processes). The native USB capture runs in C++ threads inside that process. These threads ask for `SCHED_FIFO` priorities 20, 15 and 10 (`rt_priority.hpp`). Without `CAP_SYS_NICE` or an `RLIMIT_RTPRIO` limit for the user, Linux refuses, and the threads run at normal priority without a message.

### 6.1 Why no PREEMPT-RT

We considered PREEMPT-RT and concluded:

- Our timing budget is generous (>1 ms tolerable for the Pi side; the MCU handles the sub-ms work).
- PREEMPT-RT on Pi 5 is currently experimental; running it on production hardware adds support burden.
- A future v2 may add PREEMPT-RT if a real-time control loop demands it.

## 7. Project source layout

**Repository (development):** [`software/jtsmm/`](../../software/jtsmm/) — install with `pip install -e software/jtsmm` from the repo root.

**On-Pi install target** (`scripts/install_pi.sh`):

```
~/jtsmm/venv/                     # python3 -m venv --system-site-packages
~/jtsmm/pip-constraints.txt       # numpy==<apt version> (shared with picamera2)
<repo checkout>/software/jtsmm    # installed editable (+ software/optical)
<repo checkout>/software/biomech  # editable, --analysis (default), with JTS from PyPI
~/experiments/<study>/results/    # experiments/ script outputs ($BIOMECH_RESULTS_DIR)
~/jtsmm.yaml                      # operator config (jtsmm config init)
~/jtsmm_data/                     # session HDF5 (host.paths.data_dir)
```

`jtsmm/integrity/` (post-session checks) and `jtsmm/doctor/` (pre-flight) are implemented.

Config contract: [`schema/v1/`](../../schema/v1/jtsmm.schema.json).

## 8. Configuration file

One YAML file (schema v1) sets everything: `mcu.*` is sent to the firmware, `host.*` and `session.*` stay on the Pi. In a repository checkout, as made by the installer, commands without `--config` load the template [`software/jtsmm/etc/jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml). `$JTSMM_CONFIG` or `--config PATH` select another file. The installer also writes `~/jtsmm.yaml` (as `jtsmm config init` does), which a checkout loads only through `$JTSMM_CONFIG` or `--config`. The recommended setup keeps the settings of a study in that copy and sets `JTSMM_CONFIG` once in `~/.bashrc` ([`s08`](s08_runtime_configuration.md#which-file-is-loaded)). [`s08`](s08_runtime_configuration.md) also lists every key.

Excerpt (the real file lists every key explicitly; `profile:` values are labels):

```yaml
schema_version: 1

hat:
  serial_port: /dev/jtsmm_hat
  firmware_version: ">=1.0.0,<2.0.0"

mcu:
  platform:
    profile: default              # SPI 4 MHz, I2C 400 kHz, ring buffers
  emg:
    profile: acquisition          # template: 4000 SPS, gain 6, DC lead-off on
  imu_mta:
    profile: kinematics_accel
    fusion: { primary: game_rotation_vector, rate_hz: 390 }
  imu_cra:
    profile: kinematics_accel
    fusion: { primary: game_rotation_vector, rate_hz: 390 }
  trigger:
    profile: imx296_dual_csi      # preset 30 Hz / 12 ms
    rate_hz: 40                   # template (Oct 2026 pilot), pulse.width_us 12000

host:
  cameras:
    track: B
    marker_detector: apriltag
    list:
      - { id: cam0, device: csi0, resolution: [1456, 1088],
          exposure_us: 12000, gain: 1.0, ae_enable: false, awb_enable: false,
          awb_gains: [2.3, 2.3],
          trigger: { source: mcu, expect_rate_hz: 40 } }
      - { id: cam1, device: csi1, resolution: [1456, 1088],
          exposure_us: 12000, gain: 1.0, ae_enable: false, awb_enable: false,
          awb_gains: [2.3, 2.3],
          trigger: { source: mcu, expect_rate_hz: 40 } }
  paths:
    data_dir: ~/jtsmm_data

session:
  mode: acquisition
  duration_s: null
```

**CLI:** `jtsmm record` loads YAML → strict validation → `config apply` JSON to MCU → capture (profile fragments are not merged on load; see s08). Override keys via `--config` path; `jtsmm doctor` runs validation + serial probe.

**Resolution pipeline:** YAML → [`jtsmm.config.load`](../../software/jtsmm/jtsmm/config/__init__.py) → schema + cross-validation ([`strict.py`](../../software/jtsmm/jtsmm/config/strict.py), [`validate.py`](../../software/jtsmm/jtsmm/config/validate.py)) → `config_hash` in HDF5 `/meta`.

## 9. Install procedure

The [build guide](../hardware/h00_build_guide.md) §3 to §4 puts these steps in order with the hardware, and the top-level [README](../../README.md#recorder-and-firmware) has them as commands. `scripts/install_pi.sh` documents each step in detail.

1. Write Raspberry Pi OS 64-bit Lite (§1) to the boot drive, the NVMe SSD where one is fitted, else the microSD card. Raspberry Pi Imager can set the user name and enable SSH.
2. Boot, log in over SSH as the operator (not root), clone the repository and run the installer, which calls `sudo` itself for the privileged steps:
   ```bash
   sudo apt update && sudo apt install -y git
   git clone https://github.com/paulotto/jts-mm.git && cd jts-mm
   export JTSMM_WIFI_SSID='<network>' JTSMM_WIFI_PSK='<password>'   # or ~/.jtsmm/wifi.env, op05
   ./scripts/install_pi.sh
   ```
   The Wi-Fi profile is needed, because during a participant session the laptop reaches the Pi
   over Wi-Fi only ([`op04`](../operations/op04_emg_study_safety_sop.md) E1). `--skip-wifi`
   sets up an Ethernet-only rig for installing and bench work without electrodes.
   The installer:
   - Updates apt, installs the native dependencies in §3.3 and `python3-picamera2` / `python3-libcamera` (no pip wheels exist for libcamera).
   - Creates `~/jtsmm/venv` with `--system-site-packages` (so the apt picamera2 is visible) and installs `software/jtsmm` and `software/optical` editable — the rig runs from its checkout.
   - Installs the offline analysis stack (`jtsmm[analysis]`, JTS, `software/biomech[plot,stats]`, §3.2.1) under a `numpy==<apt version>` constraint; `--no-analysis` skips it.
   - Builds the native capture backend (§3.3), copies the udev rules (§4), adds the user to `dialout`/`plugdev`/`video`, sets the CPU governor (§5.2) and switches Bluetooth off (§2).
   - Sets the hostname `jtsmm` (`jtsmm.local`), the firewall (SSH and the viewer port 8770) and, without `--skip-wifi`, the Wi-Fi profiles ([`op05`](../operations/op05_remote_viewer.md)).
   - Writes `~/jtsmm.yaml` from the template with `host.paths.data_dir` = `~/jtsmm_data` (`--data-dir` to change).
3. Build and flash the HAT firmware with the Debug Probe on `J_SWD1` ([`firmware/jtsmm/README.md`](../../firmware/jtsmm/README.md#build), [`h08`](../hardware/h08_rp2350_flashing.md) §6). The HAT sits on the powered Pi.
4. Reboot. Plug in the HAT's USB link. `/dev/jtsmm_hat` should appear. Switch the cameras to the external trigger with `echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode`. The setting is lost at every reboot, so repeat it after each boot. Without it `jtsmm doctor` reports an error and `jtsmm record` stops in its preflight ([`h01`](../hardware/h01_camera_subsystem.md)).
5. `source ~/jtsmm/venv/bin/activate`, and once `echo 'export JTSMM_CONFIG=~/jtsmm.yaml' >> ~/.bashrc` so that every login loads the installer's copy (§8), then `jtsmm info` (firmware version), `jtsmm doctor` and `jtsmm record --duration 10 --no-optical-track --no-use-experiment-plan --no-emg-check` to confirm capture. The first two options switch off the tag tracking, which needs the camera calibration, and the protocol steps. The third skips the sEMG contact check, which stops a recording without electrodes on the skin. Use `--mock` without HAT hardware.

## 10. Update procedure

- Source code: `git pull` in the checkout (editable install). Rebuild the native capture backend (`software/jtsmm/native/build.sh --python ~/jtsmm/venv/bin/python`) if it changed. Then compare `~/jtsmm.yaml` with the updated template ([`s08`](s08_runtime_configuration.md#which-file-is-loaded)).
- Calibrations in the checkout: `jtsmm ct-calibrate` overwrites the tracked file `software/optical/etc/ct_tip_calibration.json`, and the IMU mounting calibration writes `software/jtsmm/etc/imu_mounting_calibration.json`, which is not tracked. `git pull` stops when the update changes a tracked file that you changed locally. Keep your tip calibration with `git stash`, `git pull`, `git stash pop`.
- **Firmware (build):** [`firmware/jtsmm/README.md`](../../firmware/jtsmm/README.md) — `firmware/jtsmm/build/`.
- **Firmware (flash):** `./scripts/flash_swd.sh` with a Raspberry Pi Debug Probe over 3-wire SWD ([`h08`](../hardware/h08_rp2350_flashing.md) §6), or the UF2 route of the [firmware README](../../firmware/jtsmm/README.md) (BOOTSEL held while the reset button `SW_RESET1` is pressed).
- OS: `sudo apt update && sudo apt upgrade` — always before a recording session, never during.

## 11. Health monitoring

`jtsmm doctor` runs live pre-flight checks (config, MCU serial probe, firmware version, IMX296 trigger mode, viewer port) and is the standard check before each session. `jtsmm record` prints `mcu_stats` (from `REC_STATS`) and writes `integrity.json` after each take.

## See also

[`00` overview](../00_overview.md),
[`op01` setup checklist](../operations/op01_setup_checklist.md),
[`s02` data pipeline](s02_data_pipeline.md),
[`s08` runtime configuration](s08_runtime_configuration.md),
[firmware README](../../firmware/jtsmm/README.md).

<!-- docs-reviewed: 2026-12-17 -->
