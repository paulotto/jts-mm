<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# jtsmm firmware (RP2350 on the HAT)

The production firmware of the HAT. It owns the master clock, samples the sEMG (4 kHz by
default, profile `acquisition`) and the two BNO085 IMUs, drives the camera trigger with PIO,
and sends `0x55 0xAA` framed records to the Pi over a USB vendor bulk endpoint, with USB CDC
for text commands. Terms such as DRDY, PIO, SHTP and `pps` are explained in the
[docs index](../../docs/README.md#technical-terms).

| Resource | Where |
|---|---|
| Pipeline architecture (start here) | [`h05_sensor_pipeline_architecture.md`](../../docs/hardware/h05_sensor_pipeline_architecture.md) |
| Firmware specification | [`h05_microcontroller_firmware.md`](../../docs/hardware/h05_microcontroller_firmware.md) |
| Configuration contract | [`schema/v1/`](../../schema/v1/jtsmm.schema.json) |
| Host package | [`software/jtsmm/`](../../software/jtsmm/README.md) |
| C/C++ layout and API comments | [`s09_c_cpp_api_comments.md`](../../docs/software/s09_c_cpp_api_comments.md) (`doxygen Doxyfile` writes `doxygen/html/`) |

## Contents

Headers are in `include/jtsmm/<layer>/`, sources in `src/<layer>/`, and TinyUSB's
`tusb_config.h` is `include/tusb_config.h`.

| Layer | Sources | Responsibility |
|-------|---------|----------------|
| app | [`src/app/`](src/app/README.md) | boot, dual-core launch, `fault` (SOS, reset reason, optional watchdog), `selftest` |
| runtime | [`src/runtime/`](src/runtime/README.md) | timebase, ring buffer, host link, config apply, JSON and flash, capture session, command parser, USB service |
| platform | [`src/platform/`](src/platform/README.md) | platform config, SPI and I2C DMA, DMA and GPIO interrupts, `usb/` |
| drivers | [`src/drivers/`](src/drivers/README.md) | ADS1299 (with `ads1299_regs.h`), BNO085, IMU bus, trigger PIO and timing, LED flash, panel |
| domain | [`src/domain/`](src/domain/README.md) | EMG, IMU and trigger configuration and checks, IMU timing, BNO085 reports, defaults |
| pio | `pio/` | `trigger_gen`, `led_flash`, `ws2812` |
| tests | [`tests/`](tests/README.md) | host-compiled unit tests (ctest) |

A configuration is applied in the order `platform`, `emg`, `imu_mta`, `imu_cra`, `trigger`.

| Feature | Status |
|---------|--------|
| Dual-core split. The sensor core (`sensor_core.c`, physical core 1) is the only producer, the comms core (`comms_core.c`, physical core 0) the only USB consumer | implemented |
| PIO `trigger_gen` and `TRIGGER_EVENT` | implemented |
| Sync LED `flash on/off/once` and `LED_FLASH_EVENT` (GPIO14, timer-driven, `led_flash.pio` unused) | implemented |
| `config apply` JSON | full parse with cJSON (`config_json.c`) |
| `config dump` | the active configuration as JSON |
| `config save` / `config load` (flash) | implemented, save and erase are refused while streaming, while the trigger runs or while an apply is busy |
| Third IMU slot (DP, I2C mux channel 1) | not implemented. Two IMU slots (MTA, CRA), the driver selects the CRA channel of the I2C mux on the HAT |

## Version

Semantic versioning in `include/jtsmm/version.h`. `info` answers `<version>-prod`, each take
stores it as `/meta` `firmware_version`, and the host accepts `hat.firmware_version`
`>=1.0.0,<2.0.0`.

| Version | Date | Changes |
|---|---|---|
| 1.2.0 | 2026-11-20 | IMU INT-edge latch ([`h05`](../../docs/hardware/h05_microcontroller_firmware.md) §12.1). When a read completes with INT asserted, a later edge that arrived while one was pending replaces it, counted as `rescued`. The earlier edge was the finished packet's continuation edge, which the next packet got before, about 0.7 ms early, in 0.026 % of the reads. REC_STATS gains 24 per-slot IMU timestamp counters (read sources, spurious, header-dropped and rescued edges, SH-2 base delta of the last window as int32, clamped reports, largest edge latency). The host tables `STATS_FIELDS` / `kStatsFields` decode by count, so older firmware still parses. Built and host-tested 2026-11-20. Flashed and bench-tested on the HAT 2026-12-04 with both IMUs ([`scripts/bench/fw120_imu_bench.py`](../../scripts/bench/fw120_imu_bench.py), two 60-s takes, one with the jaw-IMU cable moved by hand): all stats fields decoded, no sequence gaps, IMU resets or I2C aborts, rate and 2.5/5 ms intervals unchanged, 0.2–0.3 % of the reads polled and 0.25–0.28 % rescued. A trace-level check that each rescued edge is the next packet's data-ready edge is still open |
| 1.1.0 | 2026-11-04 | BNO085 dynamic calibration as a per-sensor switch (`mcu.imu_*.dynamic_calibration`, default on, the behaviour of 1.0.0), applied on `config apply` and after a device reset, parsed and dumped. IMU watchdog: a full ring with rising drops (the host does not read the data endpoint, for example streams started from a serial terminal) is reported once as "ring full" and no longer resets healthy IMUs |
| 1.0.0 | 2026-07-17 | first production firmware (dual-core split, PIO trigger, `config apply` / `dump` / `save` / `load`, ADS1299 and dual BNO085 streaming). Later changes up to 2026-11-04 (IMU and trigger defaults) kept the version string |

The recordings of both studies were made with firmware 1.0.0 (`/meta` `firmware_version` =
`1.0.0-prod` in every session file recorded with the HAT).

## Build

Prerequisites are the Arm GNU toolchain (`arm-none-eabi-gcc` 12 or newer), CMake 3.13 or newer
and the pico-sdk with its submodules
([`h05` §7.1](../../docs/hardware/h05_microcontroller_firmware.md#71-prerequisites) for a missing compiler). Version 1.2.0 was built
with pico-sdk 2.2.0 and `arm-none-eabi-gcc` 13.2.1. On Raspberry Pi OS or Debian, once:

```bash
sudo apt update && sudo apt install -y git cmake build-essential gcc-arm-none-eabi libnewlib-arm-none-eabi libstdc++-arm-none-eabi-newlib
git clone --branch 2.2.0 https://github.com/raspberrypi/pico-sdk.git ~/pico/pico-sdk
git -C ~/pico/pico-sdk submodule update --init
```

Then, from the repository root:

```bash
export PICO_SDK_PATH=~/pico/pico-sdk
cd firmware/jtsmm
rm -rf build && mkdir build && cd build
cmake .. -DPICO_PLATFORM=rp2350          # PICO_BOARD=pico2 is set in CMakeLists.txt
cmake --build . -j"$(nproc)"             # writes build/jtsmm.uf2 (BOOTSEL) and build/jtsmm.elf (SWD)
```

## Flash

The HAT takes its power from the Raspberry Pi header and has no power input of its own, so
mount it on the Pi and switch the Pi on, or give it 5 V from a bench supply on header pins 2
and 4 ([`h02`](../../docs/hardware/h02_custom_hat_shield.md#12-bring-up-bench-script) §12). The
wiring is in [`h08_rp2350_flashing.md`](../../docs/hardware/h08_rp2350_flashing.md).

**SWD pin order.** The pin order of `J_SWD1` differs from the Debug Probe cable, so two
contacts of the cable are swapped
([`h08` §2](../../docs/hardware/h08_rp2350_flashing.md#2-three-pins-vs-ten-pins-do-not-confuse-them)).

**Which version.** A build of this checkout gives the current version (table above). The
recordings used 1.0.0. Version 1.2.0 is host-tested and bench-tested on the HAT with both IMUs
(2026-12-04, table above); the trace-level check of the rescued edges is open
([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#firmware)).

| Method | How |
|--------|------|
| UF2 | hold BOOTSEL, press and release the reset button `SW_RESET1` (or power-cycle the Pi), release BOOTSEL. The RP2350 appears as a USB drive labelled `RP2350`. Copy `jtsmm.uf2` to it (commands for Raspberry Pi OS Lite, which does not mount it by itself, in [`h08`](../../docs/hardware/h08_rp2350_flashing.md#62-flash-to-the-hat) §6.2). Plugging in USB-C alone does not reset the RP2350, because the HAT is powered from the Pi header |
| SWD | Debug Probe and `./scripts/flash_swd.sh` from the repository root. It needs the RP2350-aware OpenOCD ([`h08`](../../docs/hardware/h08_rp2350_flashing.md) §6.2, [`scripts/install_openocd.sh`](../../scripts/install_openocd.sh)) |

## Bench verification

Open the USB serial port of the HAT (`/dev/jtsmm_hat` or `/dev/ttyACM0`, 115200 baud) in a
terminal program, for example picocom (the installer does not install it,
`sudo apt install -y picocom`):

```bash
picocom -b 115200 --echo /dev/jtsmm_hat   # --echo, as the firmware does not echo. Quit with Ctrl-A Ctrl-X
```

Then send

```text
info
selftest
platform_status
ads_status
trig_status
```

`selftest` passes when the IMUs are connected. The streams can be started and stopped by hand
in the same terminal (after the stop the USER LED returns to green and the CAPTURE LED goes
off).

```text
ads_start
imu_stream mta on
imu_stream cra on
trig_start                  # or: trig_start 30 / trig_start 30 12000
trig_stop
imu_stream cra off
imu_stream mta off
ads_stop
```

For the check on the host, close the terminal program first. `jtsmm record` opens the port
itself, applies the configuration, starts the streams and stops them at the end.

```bash
source ~/jtsmm/venv/bin/activate   # the recorder installed by scripts/install_pi.sh
jtsmm record --duration 5 --port /dev/jtsmm_hat --no-optical-track --no-use-experiment-plan --no-emg-check
```

`--no-emg-check` skips the sEMG contact check, which stops a recording without electrodes on
the skin.

The trigger alone (no sEMG, no IMU) runs from the host with `jtsmm trigger [--rate 30]
[--width-us 12000]`, `--stop` and `--status`, or with the raw commands `trig_start`,
`trig_stop` and `trig_status`.

**Diagnostics.**
- `ads_drdy_watch` (after `ads_stop`) counts about 2000 DRDY edges per 500 ms at the default
  4 kHz.
- `platform_status` shows ring fill and drop counters (`tx_drops` resets on each `ads_start`
  when the sEMG was idle). `emg_guard` shows the state and counters of the sEMG framing guard.
- `imu_int_watch [ms]` (default 1000, at most 10000, no IMU needed, not while a stream runs)
  counts falling edges on the IMU INT pins GPIO16/17 through the edge interrupt
  (`irq_edges`) and by polling (`poll_falls`), with internal pull-ups. Tap INT to GND with a
  wire and expect `irq_edges ≥ poll_falls > 0`.
- The `ts:` lines of `imu_status` give the IMU timestamp source and statistics
  ([`h04`](../../docs/hardware/h04_imu_subsystem.md) §6.2).

`ads_status`, `ads_regs`, `imu_status`, `ads_drdy_watch` and `selftest` drive SPI0, I²C and
PIO, which the sensor core owns while streaming. During a stream they answer
`<cmd> REFUSED: …` unless `force` is appended (`ads_drdy_watch` and `selftest` still run while
an IMU streams, `selftest` also while the trigger runs). Run mid-stream, they slip the ADS1299
byte stream and corrupt sEMG frames (`frame_misalign`), so run `ads_stop` first
([`h05`](../../docs/hardware/h05_microcontroller_firmware.md) §3.3). While a `config apply`
runs, the start commands (`ads_start`, `trig_start`, `imu_stream <slot> on`, `imu_savecal`,
`imu_int_watch`, `selftest`) answer `<cmd> BUSY`. Stop commands are always accepted.
`selftest` must not call `imu_bus_hw_reset()` or `imu_bus_init()` after `config apply`,
because that clears the SHTP state of the BNO085.

### Configuration and panel

```bash
jtsmm config apply          # the loaded configuration, --config PATH for another file
```

In a checkout the loaded configuration is `software/jtsmm/etc/jtsmm.yaml` unless
`$JTSMM_CONFIG` names another file
([`s08`](../../docs/software/s08_runtime_configuration.md#which-file-is-loaded)).

```text
config apply {"schema_version":1,"platform":{"profile":"default"},"emg":{"profile":"acquisition"},"imu_mta":{"profile":"kinematics_accel"},"imu_cra":{"profile":"kinematics_accel"},"trigger":{"profile":"imx296_dual_csi"}}
led rgb 0 32 0          # green LED_USER (USER2 on GPIO11: colour cycle for about 15 s when idle)
trig_start              # rate and width from the applied config (40 Hz / 12 ms with etc/jtsmm.yaml,
                        #   30 Hz / 12 ms with the bare imx296_dual_csi profile or the boot preset)
trig_status             # running, trigger_id, stamp mode and fallback, pin_period_us, pulses vs events
trig_stamp pio|timer    # TRIGGER_EVENT timing from the PIO IRQ at the pulse edge (default) or the legacy timer
trig_comp on|off        # PIO cycle-overhead compensation (default on), off is the pin period before 2026-09
pps 1                   # replies PPS_REPLY{1} on the bulk stream (host clock handshake)
```

## IMX296 trigger checklist

Before the first camera capture ([`h06` §3.5](../../docs/hardware/h06_synchronization.md)):

1. Start the pulses with `jtsmm trigger` (stop with `jtsmm trigger --stop`). Optional, with an
   oscilloscope: on the test pad `TP_TRIG1` (or `TP_TRIG_PIO1`, the pin before the buffer)
   rate and polarity match the IMX296 fast trigger.
2. On the Pi, `echo 1 | sudo tee /sys/module/imx296/parameters/trigger_mode`. The setting is
   lost at reboot, so set it again after every boot. `jtsmm doctor` reports when it is missing.
3. Match `mcu.trigger.rate_hz` and `host.cameras.list[].trigger.expect_rate_hz` in the YAML.
4. Check that the trigger cables fit the cameras' trigger level: 1.8 V inputs (Raspberry Pi
   Global Shutter Camera) take the plain cable, 3.3 to 5 V inputs (InnoMaker IMX296) the cable
   with the NPN switch ([`h06` cables](../../docs/hardware/h06_trigger_cable_assembly.md)).

## Tests

Host-compiled unit tests (21 ctest targets) are described in [`tests/README.md`](tests/README.md).
[`scripts/hil/run_bench.sh`](../../scripts/hil/run_bench.sh) is the build smoke test and
`run_bench_hw.sh` the hardware matrix over J_USB1 (dual IMU, strict integrity, stream
teardown). The Debug Probe on J_SWD1 only flashes.

```bash
export JTSMM_HW_REQUIRED=1
./scripts/hil/run_bench_hw.sh
```

The script writes its takes to `/tmp/jtsmm_bench`.

One EMG_BLOCK carries one ADS1299 sample of all eight channels, so a 10 s capture at the
4 kHz default gives about 40k blocks (a dataset session recorded at 4 kHz holds 3999.8 blocks
per second). On a populated HAT (MTA and CRA, no electrodes) expect `record_summary` to show
EMG_BLOCK ≈ 40 000, IMU_MTA_QUAT ≥ 10, IMU_CRA_QUAT ≥ 10 and TRIGGER_EVENT ≈ 400 (40 Hz
template, 10 s). The script itself only fails below 100 blocks. Older bench numbers with a
2 kHz override: a 10 s capture with both IMUs requested at 390 Hz passed `integrity --strict` with
the native host backend, with about 19k sEMG blocks (`missed_drdy` about 0.2 %) and about 3.8k
quaternions per IMU slot. At a 1 kHz override expect about 9.5k blocks with `missed_drdy=0`. The template requests 390 Hz for the game rotation vector, the setting of the dataset. Above
200 Hz the BNO085 delivers fewer reports ([`h05`](../../docs/hardware/h05_microcontroller_firmware.md) §12.1,
delivered rate of the recordings in [`an04`](../../docs/analysis/an04_imu_processing.md#1-what-was-recorded) §1).

## See also

Up: [repository overview](../../README.md). Next: [`hardware/jtsmm_hat/`](../../hardware/jtsmm_hat/README.md),
[`software/jtsmm/`](../../software/jtsmm/README.md), [`docs/hardware/`](../../docs/README.md#firmware).
