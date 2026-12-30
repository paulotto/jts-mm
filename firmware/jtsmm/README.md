<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# jtsmm firmware (RP2350 on the HAT)

The program on the microcontroller of the HAT. It keeps the clock of the whole system, reads the sEMG
converter and the two IMUs, triggers the cameras and sends time-stamped records to the Raspberry Pi over
USB. This page shows how to build, flash and test it.

**Contents.** [Build](#build) · [Flash](#flash) · [Bench verification](#bench-verification) ·
[IMX296 trigger checklist](#imx296-trigger-checklist) · [Tests](#tests) · [Source code](#source-code) ·
[Versions](#versions)

## Build

You need a Raspberry Pi or Debian/Ubuntu computer with internet access and this repository.

1. **Install the tools**, once.

   ```bash
   sudo apt update && sudo apt install -y git cmake build-essential gcc-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib
   ```

2. **Get the pico-sdk**, once.

   ```bash
   git clone --branch 2.2.0 https://github.com/raspberrypi/pico-sdk.git ~/pico/pico-sdk
   git -C ~/pico/pico-sdk submodule update --init
   ```

3. **Build**, from the repository root.

   ```bash
   export PICO_SDK_PATH=~/pico/pico-sdk
   rm -rf firmware/jtsmm/build
   cmake -S firmware/jtsmm -B firmware/jtsmm/build -DPICO_PLATFORM=rp2350
   cmake --build firmware/jtsmm/build -j"$(nproc)"
   ```

**Check.** `firmware/jtsmm/build/` contains `jtsmm.elf` (for the Debug Probe) and `jtsmm.uf2` (for USB).
When the compiler is missing or too old, see
[`h05` §7.1](../../docs/hardware/h05_microcontroller_firmware.md#71-prerequisites). It needs
`arm-none-eabi-gcc` 12 or newer. Version 1.2.0 was built with 13.2.1.

## Flash

The first time you need a Raspberry Pi Debug Probe. Later updates also work over USB.

> [!WARNING]
> `J_SWD1` has another pin order than the cable of the Debug Probe. Swap two contacts of the cable first
> ([`h08` §2](../../docs/hardware/h08_rp2350_flashing.md#2-three-pins-vs-ten-pins-do-not-confuse-them)).

The HAT gets its power only from the header of the Pi. Put it on the Pi and switch the Pi on, or feed 5 V
from a bench supply into header pins 2 and 4 with ground on pin 6. The board has no reverse-polarity
protection ([`h02` §12](../../docs/hardware/h02_custom_hat_shield.md#12-bring-up-bench-script)).

**With the Debug Probe**

1. Plug the probe into a USB port of the computer with the build, and its cable into `J_SWD1`.
2. Run `./scripts/install_openocd.sh` once. The OpenOCD of the distribution is too old.
3. Run `./scripts/flash_swd.sh`. It programs, verifies and restarts the chip.

**Over USB**

1. Connect the USB-C socket of the HAT to the computer.
2. Hold `SW_BOOTSEL1`, press and release `SW_RESET1`, then release `SW_BOOTSEL1`.
3. A USB drive `RP2350` appears. Copy `firmware/jtsmm/build/jtsmm.uf2` to it. The chip restarts by itself.

Raspberry Pi OS Lite does not open the drive by itself. The commands for it, and help when flashing fails,
are in [`h08` §6.2](../../docs/hardware/h08_rp2350_flashing.md#62-flash-to-the-hat).

**Check.** `jtsmm info` prints the firmware version, currently `1.2.0-prod`.

## Bench verification

These tests show that the HAT works before you record.

**1. Self-test.** Open the serial port of the HAT. Leave the program with Ctrl-A Ctrl-X.

```bash
sudo apt install -y picocom                 # once
picocom -b 115200 --echo /dev/jtsmm_hat     # or /dev/ttyACM0
```

Type `selftest`. It passes when both IMUs are connected.

**2. Streams.** Start each stream by hand, then stop them in the same terminal. After the stop the USER LED
is green and the CAPTURE LED off.

```text
ads_start          ads_stop            sEMG
imu_stream mta on  imu_stream mta off  IMU on the jaw array
imu_stream cra on  imu_stream cra off  IMU on the head array
trig_start         trig_stop           camera trigger, also: trig_start 30 12000
```

`trig_start` without numbers uses the last settings, else 30 Hz and 12 ms.

**3. Recording.** Close the terminal program first, because only one program can use the port.

```bash
source ~/jtsmm/venv/bin/activate
jtsmm record --duration 5 --no-optical-track --no-use-experiment-plan --no-emg-check
```

The recorder sends its settings, records and prints the result of the data check. If a test fails, see
[`op03`](../../docs/operations/op03_troubleshooting.md).

### Commands for diagnosis

| Command | Shows |
|---|---|
| `info` | version and reason of the last restart |
| `platform_status` | fill level of the buffers, lost records |
| `ads_status`, `ads_regs`, `emg_guard` | state of the sEMG converter and its data stream |
| `ads_drdy_watch` | about 2000 samples in 500 ms at 4000 per second |
| `imu_status` | state and time stamps of the IMUs ([`h04`](../../docs/hardware/h04_imu_subsystem.md) §6.2) |
| `imu_int_watch [ms]` | signals on the IMU interrupt pins. Tap INT to GND to test a cable |
| `trig_status` | trigger rate, pulses and records |
| `trig_stamp pio\|timer` | source of the trigger times, `pio` is the default |
| `trig_comp on\|off` | correction of the trigger period, `on` is the default |
| `pps <id>` | one clock comparison |
| `led rgb 0 32 0` | colour of the USER LED |
| `config dump`, `config save`, `config load` | active settings, storage on the HAT (not while streaming) |

> [!NOTE]
> Stop the streams before you use the `ads_…`, `imu_status` and `selftest` commands. They need the same
> buses and would disturb the sEMG. The firmware refuses them while streaming
> ([`h05`](../../docs/hardware/h05_microcontroller_firmware.md) §3.3).

The settings of the HAT come from the YAML file of the recorder. `jtsmm config apply` sends them
([`s08`](../../docs/software/s08_runtime_configuration.md#which-file-is-loaded)).

## IMX296 trigger checklist

Do this before the first camera recording ([`h06` §3.5](../../docs/hardware/h06_synchronization.md)).

1. **Cable.** Cameras with a 1.8 V trigger input (Raspberry Pi Global Shutter Camera) take the plain
   cable. Cameras with 3.3 to 5 V (InnoMaker IMX296) take the cable with the NPN switch
   ([trigger cables](../../docs/hardware/h06_trigger_cable_assembly.md)).
2. **Camera driver.** Switch it to the external trigger. Repeat this after every boot.

   ```bash
   echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode
   ```

3. **Rates.** `mcu.trigger.rate_hz` and `expect_rate_hz` of both cameras are equal in the YAML file.
4. **Pulses.** Start them with `jtsmm trigger` and stop them with `jtsmm trigger --stop`. With an
   oscilloscope, check rate and polarity at the test pad `TP_TRIG1`.
5. **Check.** `jtsmm doctor` reports no error of the trigger mode.

## Tests

The unit tests run on a computer without a board ([`tests/`](tests/README.md)).

```bash
cmake -S firmware/jtsmm/tests -B firmware/jtsmm/tests/build
cmake --build firmware/jtsmm/tests/build
ctest --test-dir firmware/jtsmm/tests/build --output-on-failure
```

With a HAT and both IMUs, `run_bench_hw.sh` records test sessions into `/tmp/jtsmm_bench` and checks them.

```bash
JTSMM_HW_REQUIRED=1 ./scripts/hil/run_bench_hw.sh
```

In 10 s expect about 40000 sEMG blocks, one per sample, and about 400 trigger records at 40 Hz.

## Source code

Two processor cores share the work. One only reads the sensors, the other only talks to the Pi, so a slow
USB link never delays a sample
([architecture](../../docs/hardware/h05_sensor_pipeline_architecture.md)).

| Folder | Content |
|---|---|
| [`src/app/`](src/app/README.md) | start, the two cores, faults, self-test |
| [`src/runtime/`](src/runtime/README.md) | clock, buffers, USB link, settings, commands |
| [`src/platform/`](src/platform/README.md) | SPI, I2C, DMA, interrupts, USB |
| [`src/drivers/`](src/drivers/README.md) | sEMG converter, IMUs, trigger, LEDs |
| [`src/domain/`](src/domain/README.md) | settings of sEMG, IMUs and trigger |
| `pio/` | programs of the PIO units for trigger and LED |
| `include/jtsmm/` | headers |

Rules for the code are in [`s09`](../../docs/software/s09_c_cpp_api_comments.md). A third IMU is not
implemented.

## Versions

The recordings of both studies used 1.0.0. Each recording stores its version in `/meta`. The recorder accepts
`>=1.0.0,<2.0.0`.

| Version | Date | Changes |
|---|---|---|
| 1.2.0 | 2026-11-20 | more exact IMU time stamps in rare cases, counters for them |
| 1.1.0 | 2026-11-04 | switch for the self-calibration of the IMUs, watchdog tells a full buffer from a stalled IMU |
| 1.0.0 | 2026-07-17 | first production version |

**1.2.0 in detail.** In 0.026 % of the reads an IMU sample was stamped about 0.7 ms too early
([`h05`](../../docs/hardware/h05_microcontroller_firmware.md) §12.1). The new version corrects this. It was
tested on the HAT with both IMUs on 2026-12-04, without lost data and with unchanged rates. One check at
trace level is still open ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#firmware)).

## See also

Up: [repository overview](../../README.md). Next:
[firmware specification](../../docs/hardware/h05_microcontroller_firmware.md),
[`hardware/jtsmm_hat/`](../../hardware/jtsmm_hat/README.md),
[`software/jtsmm/`](../../software/jtsmm/README.md), [settings](../../schema/README.md).
