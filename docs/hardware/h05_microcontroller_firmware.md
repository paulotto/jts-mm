<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h05 — Microcontroller and firmware (design note)

One microcontroller on the HAT reads sEMG and both IMUs, triggers the cameras and puts one
clock on everything. This page is the reference for its pins, the USB protocol, the
commands and the known limits of the IMU time stamps. Read it before you change the
firmware, the wiring or the decoder on the Pi.

## At a glance

| Item | As built (board revision 0.0.1) |
|------|---------------------------------|
| Microcontroller | RP2350A (`U_MCU1`), two cores at 150 MHz, 16 MiB flash |
| Firmware | [`firmware/jtsmm/`](../../firmware/jtsmm/README.md), version 1.2.0. The recordings used 1.0.0 |
| Time base | `t_master_us`, microseconds since boot, 64 bit |
| sEMG | ADS1299 on SPI0 at 4 MHz, 4 kHz sampling |
| IMUs | two BNO085 on two I2C buses at 400 kHz, one for the jaw, one for the head |
| Camera trigger | GPIO13, 40 Hz with 12 ms low time in the recordings |
| Link to the Pi | USB Full Speed. Binary records and text commands on separate channels |

How a sample travels from the sensor to the file is in the
[sensor pipeline note](h05_sensor_pipeline_architecture.md).

## 1. The microcontroller

**Why a microcontroller at all?** The Raspberry Pi runs Linux, which can pause any program for some
milliseconds. A sample stamped on the Pi would get a wrong time, and the studies compare muscle
activity and movement on a scale of tens of milliseconds. The microcontroller does nothing but serve
the sensors, so it can stamp a sample right when it is taken.

The RP2350A has two cores, a 64-bit hardware timer with a 1 µs tick, 520 KB SRAM and programmable
I/O blocks (PIO). One core collects the sensor data, the other serves USB, and the PIO makes the
camera trigger with exact timing. A Raspberry Pi Pico 2 runs the same firmware and served as the
development board.

### 1.1 RP2350A pin map (canonical)

This table wins if another page disagrees. It must match
[`pins.h`](../../firmware/jtsmm/include/jtsmm/pins.h). MTA is the marker array with the IMU at
the jaw (mandibular tracking array), CRA the one at the head (cranial reference array). DP is a planned pointer IMU.

| Function | GPIO | Dir. | On the board |
|----------|------|------|--------------|
| sEMG MISO (SPI0) | 0 | in | ADS1299 DOUT via `R18` (22 Ω) |
| sEMG SCLK (SPI0) | 2 | out | via `R19` (22 Ω), 4 MHz, at most 8 MHz |
| sEMG MOSI (SPI0) | 3 | out | ADS1299 DIN via `R20` (22 Ω) |
| sEMG /CS | 5 | out | via `R61` (22 Ω), pull-up `R21` (10 kΩ) |
| sEMG /DRDY | 6 | in | data-ready, polled, no pull |
| sEMG /RESET | 7 | out | pull-up `R22` (10 kΩ) |
| sEMG /PWDN | 8 | out | pull-up `R23` (10 kΩ) |
| sEMG START | 9 | out | no pull |
| IMU MTA SDA, SCL (I2C0) | 20, 21 | bidir | `J_IMU_MTA1` pins 3, 4, pull-ups `R42`, `R46` (2.2 kΩ) |
| IMU CRA SDA, SCL (I2C1) | 18, 19 | bidir | to the mux `U_MUX1`, pull-ups `R48`, `R49` (2.2 kΩ) |
| IMU MTA INT | 16 | in | `J_IMU_MTA1` pin 5 |
| IMU CRA INT | 17 | in | `J_IMU_CRA1` pin 5 |
| IMU DP INT | 12 | in | `J_IMU_DP1` pin 5, not used by the firmware |
| IMU reset, shared | 22 | out | pin 6 of all IMU connectors, pull-up `R50` (10 kΩ) |
| I2C mux reset | 23 | out | pull-up `R47` (10 kΩ), not driven by the firmware |
| Camera trigger `TRIG_PIO` | 13 | out | buffers `U_CSI_1` and `U_TP_1`, `LED_TRIG1` ([trigger sheet](h06_trigger_io_schematic_build_guide.md)) |
| Sync LED `SYNC_LED_PIO` | 14 | out | not connected on the board (§4.3) |
| Heartbeat LED | 15 | out | `LED_HB1` (green) via `R41` (470 Ω) |
| Capture LED | 24 | out | `LED_CAP1` (blue), switched by `Q1` |
| Fault LED | 25 | out | `LED_FAULT1` (red) via `R24` (470 Ω) |
| IMU activity LEDs | 26, 27, 28 | out | `LED_MTA1`, `LED_CRA1`, `LED_DP1` via `R43` to `R45` (470 Ω) |
| sEMG lead-off LED | 29 | out | `LED_EMG_LO1` (yellow) via `R28` (470 Ω) |
| User RGB LED (PIO) | 4 | out | `LED_USER1` via `R25` (220 Ω) |
| USER buttons 1, 2 | 10, 11 | in | `SW_USER1`, `SW_USER2` via `R26`, `R40` (1 kΩ), internal pull-up, active low |
| Unused | 1 | | not connected |

USB, SWD, the flash, the crystal and the reset have their own package pins without a GPIO
number. They are listed in the [MCU sheet walkthrough](h05_mcu_schematic_build_guide.md).

### 1.1.1 Rules for changing pins

- SPI0 is available only on some GPIOs (MISO on 0, 4, 16 or 20). The map takes the pins next to the
  sEMG part of the board.
- There are only two I2C controllers, one per IMU. A third IMU has to share I2C1 through the mux.
- GPIO0 and GPIO1 of the Raspberry Pi read the HAT EEPROM. They are not GPIO0 and GPIO1 of the
  RP2350A.

### 1.1.2 Prepared but not used: a pointer IMU

The board is ready for a third BNO085 on the handle of the digitizing pointer, which marks
dental landmarks and is tracked optically today. The mux `U_MUX1` (PCA9546APW, address 0x70)
connects channel 0 to the head IMU and channel 1 to `J_IMU_DP1`. The firmware selects channel 0
at start-up and at each stream start and never uses channel 1, GPIO12 or GPIO23. The record types
`0x17` to `0x19` are reserved for it.

### 1.1.3 How the sensors are read

| Sensor | Time stamp | Read |
|--------|-----------|------|
| sEMG | falling edge of /DRDY, polled by the sensor core | SPI DMA, 28 bytes, about 56 µs of the 250 µs period |
| IMU, `int_driven` (default) | falling edge of the IMU's INT line | I2C DMA, both buses in parallel |
| IMU, `emg_drdy_divisor` | every Nth sEMG data-ready edge | I2C DMA. The sEMG rate must be a multiple of the IMU rate |

DMA (direct memory access) copies the bytes without the CPU. PIO is used only for the trigger and
the RGB LED, not for I2C. All recordings used `int_driven`
([`s08`](../software/s08_runtime_configuration.md)).

## 2. Task model

Each core runs one loop, and neither ever waits for the other:

| Core | Work | Limits |
|------|------|--------|
| Sensor core (physical core 1) | sEMG, IMUs, lead-off status once per second | never touches USB |
| Comms core (physical core 0) | USB, commands, panel, trigger interrupt, watchdog | never touches a sensor bus while it streams |

Ring buffers pass the records from the sensor core to the comms core. If a DMA transfer hangs, the
sensor core aborts it and goes on, so one broken bus cannot stop the other sensors. Loops, rings
and priorities are explained in the
[pipeline note](h05_sensor_pipeline_architecture.md).

## 3. USB protocol

The HAT appears as one USB device with two channels. Binary records use the vendor bulk endpoint
0x83. Commands, replies and log lines are text on a serial port (CDC).

### 3.1 Frame format

```text
+--------+--------+--------+--------+
| 0x55   | 0xAA   | TYPE   | LEN    |
+--------+--------+--------+--------+
|  T_MASTER_US (8 bytes, LE)        |
+--------+--------+--------+--------+
|  PAYLOAD (LEN bytes)              |
+--------+--------+--------+--------+
|  CRC16 (2 bytes, LE)              |
+--------+--------+--------+--------+
```

| Field | Meaning |
|-------|---------|
| `0x55 0xAA` | sync word. The host searches for it after an error |
| `TYPE` | record type (§3.2) |
| `LEN` | payload length, 0 to 240 bytes |
| `T_MASTER_US` | time stamp, little-endian `uint64`. 0 in `CMD_ACK` and `LOG` |
| `CRC16` | CRC-16/CCITT, polynomial 0x1021, initial value 0xFFFF, over everything between sync word and CRC |

The largest frame has 254 bytes. The firmware writes only whole frames.

### 3.2 Record types

| Code | Name | LEN | Payload |
|------|------|-----|---------|
| 0x10 | `EMG_BLOCK` | 31 | status (3 B), 8 channels of 24 bit (24 B), `uint32` `seq` |
| 0x11 | `IMU_MTA_QUAT` | 17/18 | `uint8` report id, 4 × `float32` w, x, y, z, optional `uint8` accuracy |
| 0x12 | `IMU_MTA_RAW` | 7/8 | `uint8` sensor id (1 accel, 2 gyro, 3 mag), 3 × `int16`, optional `uint8` accuracy |
| 0x13 | `IMU_MTA_LIN_ACCEL` | 12/13 | 3 × `float32` in m/s², optional `uint8` accuracy. Not recorded in the studies |
| 0x14 to 0x16 | `IMU_CRA_*` | as above | the same three for the head IMU |
| 0x17 to 0x19 | `IMU_DP_*` | | reserved for the pointer IMU, not sent |
| 0x20 | `TRIGGER_EVENT` | 12 | 4 × `uint8` flags, `uint64` `trigger_id` |
| 0x21 | `LED_FLASH_EVENT` | 4 | `uint32` `flash_id`, stamped at the LED-on edge |
| 0x22 | `BUTTON_EVENT` | 5 | `uint8` button id, `uint8` pressed, 3 reserved bytes. Only `SW_USER1` sends it |
| 0x30 | `HEARTBEAT` | 16 | `uint32` TX bytes, `uint32` `missed_drdy`, `uint64` configuration fingerprint. Once per second |
| 0x40 | `PPS_REPLY` | 8 | `uint64` echoed id of the `pps` command |
| 0x50 | `ADS_STATUS` | | reserved, not sent |
| 0x51 | `STATS` | 240 | 60 × `uint32` counters, once per second |
| 0x70 | `LOG` | 0 to 240 | ASCII log line |
| 0xE0 | `CMD_ACK` | 1 | 1 success, 0 failure |

Rules for the decoder:

- **`seq`** counts sEMG conversions and also advances for conversions the firmware knows it lost.
  A gap is therefore the total loss after the ADC. It wraps at 2³². Firmware before 2026-09 sent
  27 bytes without `seq`.
- **Accuracy** runs from 0 (unreliable) to 3 (high).
- **`TRIGGER_EVENT`** carries the time of the exposure-start edge (with the polarity
  `imx296_fast`). `flags[0]` is the source of the
  stamp (1 interrupt at the edge, 2 timer, 0 firmware before 2026-09), `flags[1]` is 1 when the
  timer had to take over ([`h06`](h06_synchronization.md) §3.1).
- **`STATS`** is decoded by its length. Firmware 1.0.0 sends 36 fields, older versions 28. New
  fields are only ever appended.

The names and the order of the 60 `STATS` counters are in `STATS_FIELDS` of
[`records.py`](../../software/jtsmm/jtsmm/protocol/records.py). Ring `drops` are losses inside the
microcontroller, `tx_drops` are frames lost at the USB boundary. The `tx_drops` counters restart with
each sEMG stream.

### 3.3 Host → MCU commands

Commands are text lines on the serial port. `jtsmm record` and `jtsmm config` send them for you.
You need them by hand only on the bench. An unknown line answers `unknown: <line>`.

**Configuration**

| Command | Effect |
|---------|--------|
| `config apply <json>` | checks the whole JSON, then stops all streams and applies it |
| `config init` | applies the factory defaults |
| `config dump` | prints the active configuration as JSON |
| `config save`, `config load`, `config erase` | store, apply or delete the configuration in flash |

A configuration that fails the check changes nothing. The reply is `config apply OK`,
`config apply FAIL (<reason>)` or `config apply BUSY`. At boot the stored configuration is applied.
If it fails, the factory defaults are used.

**Streams and trigger**

| Command | Effect |
|---------|--------|
| `ads_start`, `ads_stop` | start or stop sEMG |
| `imu_stream mta\|cra on\|off` | start or stop one IMU |
| `trig_start [rate_hz] [width_us]`, `trig_stop` | start or stop the trigger. 1 to 200 Hz, width below the period. Without arguments it uses the applied configuration |
| `trig_status` | state, `trigger_id`, period, stamped edge and counters |
| `trig_stamp [pio\|timer]` | source of the trigger stamp from the next start on, default `pio` |
| `trig_comp [on\|off]` | compensation of the PIO overhead, default on |
| `pps <id>` | clock handshake, answered by `PPS_REPLY` |
| `flash on [hz] [width_us]`, `flash off`, `flash once` | sync LED signal on GPIO14 (§4.3) |

**Status and bench tests**

| Command | Effect | Refused while |
|---------|--------|---------------|
| `info` | version and last reset reason | |
| `stats` | sends one `STATS` record | |
| `platform_status` | clocks, buses, buffers, drops | |
| `ads_status`, `ads_regs` | registers of the ADS1299 | sEMG streams |
| `ads_drdy_watch` | counts data-ready edges for 500 ms | sEMG or an IMU streams |
| `emg_guard [drop on\|off] [resync on\|off]` | shows or switches the check for misaligned sEMG frames, default on | |
| `imu_status` | state, bus rate, time stamp counters, calibration accuracy | sEMG streams |
| `imu_int_watch [ms]` | counts INT edges, default 1 s, at most 10 s | sEMG or an IMU streams |
| `imu_savecal` | stores the IMU calibration in each idle BNO085 ([`cv02`](../calibration_validation/cv02_imu_calibration.md#71-on-chip-bno085-dynamic-calibration) §7.1) | |
| `selftest` | initializes the ADS1299, both IMUs and the trigger. Passes only with both IMUs connected | sEMG, an IMU or the trigger runs |
| `led rgb <r> <g> <b>`, `led panel` | LED tests | |

`config save` and `config erase` are also refused while sEMG, an IMU or the trigger runs.

> [!WARNING]
> Append `force` to a refused command only on the bench. During a stream it disturbs the SPI
> transfer and fills the sEMG trace with full-scale noise (counted as `frame_misalign`).

The order of the commands in a recording is in [`h06`](h06_synchronization.md) §3.4.

On the panel, `SW_USER1` toggles a capture without the host and sends a `BUTTON_EVENT`.
`SW_USER2` starts a 15 s LED test when nothing streams.

### 3.4 ADS1299 power-up sequence (per SBAS499 §11.1)

/CS, /RESET and /PWDN are pulled up, so the ADS1299 wakes with its supplies. It runs on its own
2.048 MHz oscillator. The firmware then:

1. drives /CS, /RESET and /PWDN high and START low,
2. waits until 150 ms have passed since /PWDN went high. The data sheet asks for about 128 ms and
   VCAP1 above 1.1 V,
3. pulls /RESET low for 2 ms and waits 10 ms,
4. stops continuous reading (SDATAC), turns on the internal reference and waits 150 ms,
5. writes the registers and reads every one back. A mismatch fails `config apply`, and
   `ads_start` stays refused.

The bias amplifier drives the driven right leg electrode (DRL,
[`h03`](h03_emg_frontend.md) §5). Its registers:

| Register or field | Value | Reason |
|------------------|-------|--------|
| `CONFIG3` | `0xEC` with bias, `0xE0` without | internal 4.5 V reference, bias amplifier on |
| `CONFIG3.BIASREF_INT` | 1 | bias reference 2.5 V. With 0 the body would be driven to 0 V, because `BIASREF` is tied to AGND |
| `CONFIG3.BIAS_MEAS` | 0 | 1 only to measure BIAS on channel 7 at the bench |
| `CONFIG4` | `0x02` with lead-off, else `0x00` | lead-off comparators |
| `BIAS_SENSP`, `BIAS_SENSN`, `LOFF_SENSP`, `LOFF_SENSN` | channels 1 to 6 | channels 7 and 8 have no electrode |
| `CH7SET` | `0x81` | off, input shorted |
| `CH8SET` | `0x67` with bias, `0x60` for the DRL probe, else `0x81` | brings the DRL signal to channel 8 |

## 4. PIO programs

### 4.1 `trigger_gen`

This program makes the camera trigger on GPIO13 with a 1 MHz clock. At each start the firmware
loads two durations. The low phase is the exposure (`pulse.width_us`), the high phase is the rest of
the period. The firmware subtracts the instruction overhead, so the period on the pin is exact.

```asm
.wrap_target
    mov y, x             side 1   ; reload high, pin HIGH
pulse_high:
    jmp y--, pulse_high
    irq set 0            side 0   ; pin LOW + raise IRQ flag 0 (exposure start)
    mov y, isr                    ; reload low
delay_low:
    jmp y--, delay_low
.wrap
```

The interrupt fires on the edge that starts the exposure. There the firmware takes `t_master_us`,
advances `trigger_id` and sends the `TRIGGER_EVENT`. The timing is in
[`h06`](h06_synchronization.md) §3.

### 4.2 `pps_capture`

Not implemented. The board has no input for a GPS pulse per second. The `pps` command is a
clock handshake over USB ([`s06`](../software/s06_time_synchronization.md)).

### 4.3 `led_flash`

`flash on` drives a sync LED signal on GPIO14 for webcams without a trigger input (default 1 Hz,
200 µs). Each pulse sends a `LED_FLASH_EVENT`. A timer makes the pulses, the PIO program is
unused. On revision 0.0.1 the pin is not connected, so nothing lights
([`h06`](h06_synchronization.md) §4).

### 4.4 User RGB LED (`LED_USER1`)

One data pin sets any colour of the WS2812B-2020 LED (800 kHz, colour order GRB). It is green while idle, amber while armed and red on a fault. While streaming it mixes a colour from
the active streams. The brightness is at most about 25 %, to keep noise away from the sEMG inputs.

## 5. Data rates

The recordings need about 220 kB/s, a quarter of what USB Full Speed can carry (about 1 MB/s).

| Stream | Rate | Frame | Load |
|--------|------|-------|------|
| sEMG | 4 kHz | 45 B | 180 kB/s |
| Orientation, per IMU | 390 Hz requested, 350 to 399 Hz delivered | 32 B | about 11 kB/s |
| Acceleration, per IMU | 250 Hz requested, 241 to 256 Hz delivered | 22 B | about 5.5 kB/s |
| Trigger events | 40 Hz | 26 B | about 1 kB/s |

The size of the ring buffers is in the [pipeline note](h05_sensor_pipeline_architecture.md) §4.

## 6. MCU alternatives

| MCU | When to use it |
|-----|----------------|
| RP2350B | a revision needs more than 30 GPIO. Same chip in QFN-80, also two I2C controllers |
| RP2354A | flash inside the package. Same firmware |
| RP2040 | the earlier chip. Half the SRAM headroom, build platform `rp2040` |
| STM32F4, F7 | your lab needs ST tools. Partial rewrite |
| ESP32-S3 | not suitable. Its radio is too noisy next to the sEMG inputs |

## 7. Build and flash

The commands are in the [firmware README](../../firmware/jtsmm/README.md#build), the wiring of the
debug probe in [`h08`](h08_rp2350_flashing.md).

### 7.1 Prerequisites

You need the Arm GNU toolchain 12 or newer, CMake and the pico-sdk 2.2.0. Version 1.2.0 was built
with `arm-none-eabi-gcc` 13.2.1. Other versions of the SDK were not tested. If CMake reports
*Compiler 'arm-none-eabi-gcc' not found*, install the packages of the README or set
`PICO_TOOLCHAIN_PATH` to the `bin/` folder of an
[Arm GNU toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads).

### 7.2 Flash

Use SWD with the Debug Probe for the first flash or when USB is broken, and the UF2 copy over USB for
updates. Follow the steps in [`h08`](h08_rp2350_flashing.md). The HAT must get 5 V through the Pi
header, because neither the probe nor the USB cable powers it.

### 7.3 Verify

1. Connect `J_USB1` to the Pi with a USB-C data cable.
2. Open the serial port, `picocom -b 115200 --echo /dev/jtsmm_hat` (or `/dev/ttyACM0`).
3. Send `info`. The HAT answers `jtsmm 1.2.0-prod (RP2350 production)` and the last reset reason.
4. With both IMUs connected, send `selftest`. All tests show `[PASS]`, and the last line counts them.

More checks are under "Bench verification" in the
[firmware README](../../firmware/jtsmm/README.md#bench-verification).

## 8. Logging

The microcontroller stores no log. It sends messages as `LOG` records and prints them on the serial
port.

## 9. Failure handling

| Failure | What the firmware does |
|---------|------------------------|
| Host stops reading USB | keeps running. A full ring drops its newest record |
| sEMG conversions missed | counts them in `missed_drdy`. If it lasts, the fault LED lights and a `LOG` is sent |
| IMU stalls for 3 s | restarts that IMU, then every 10 s, at most 6 times |
| Command refused or failed | answers `REFUSED` or `FAIL` and `CMD_ACK` 0 |
| Hard fault | the fault LED blinks SOS until you reset the board |

The hardware watchdog is off, because it is not validated on the board. Build with
`-DJTSMM_WATCHDOG_MS=4000` to turn it on. `info` shows the reason of the last reset.

## 10. Source tree

```text
firmware/jtsmm/
├── CMakeLists.txt          target `jtsmm`
├── include/jtsmm/          pins.h, records.h, version.h, config.h, headers per layer
├── src/
│   ├── app/                main.c, sensor_core.c, comms_core.c, fault.c, selftest.c
│   ├── runtime/            timebase, ringbuf, host_link, config_apply, config_json, cmd_parser
│   ├── platform/           platform_config, spi_dma, i2c_dma, usb/
│   ├── drivers/            ads1299, bno085, imu_bus, trigger_pio, led_flash_pio, panel
│   └── domain/             emg_config, imu_config, imu_timing, trigger_config, bno085_reports
└── pio/                    trigger_gen, led_flash (unused), ws2812
```

The configuration format is defined in [`schema/v1/`](../../schema/v1/jtsmm.schema.json).

## 11. Versioning

`info` returns the version of `include/jtsmm/version.h`. Before each session `jtsmm record` compares
it with `hat.firmware_version` (`>=1.0.0,<2.0.0`) and stops if it does not fit.

## 12. Known issues

The IMUs are small computers of their own. The BNO085 samples its sensors, runs a fusion filter and
only then tells the microcontroller that a report is ready. The stamp is taken at this signal and
moved back by the delay that the BNO085 reports. What the BNO085 does not report, or reports
imprecisely, stays in the stamp. This explains most of both issues below.

Both issues concern the IMU time stamps. They are in all recordings of both studies, which used
firmware 1.0.0. sEMG and camera stamps are not affected.

### 12.1 Backward IMU stamps (known limitation, edge latch fixed in firmware 1.2.0)

About 0.5 % of the IMU intervals step backwards in time. The analysis sorts the samples
([`an04`](../analysis/an04_imu_processing.md) §2), and the effect on the jaw orientation is
negligible. The shares per study are in
[h04 §6.2](h04_imu_subsystem.md#backward-imu-stamps).

**Cause.** Most backward stamps come from the BNO085 itself, which reports its samples with
irregular timing above 200 Hz. The true sample times cannot be checked independently. A small part
came from the firmware. The IMU can raise its interrupt again for the rest of a packet, and
version 1.0.0 sometimes gave this early edge to the next packet.

| What | Measured |
|------|----------|
| Wrong edge used by firmware 1.0.0 | 6 of 22,857 reads (0.026 %), about 0.7 ms early |
| Reads stamped by polling instead of the edge | 0.6 to 1.0 %, at most 2.27 µs late |
| Largest backward step | 2.2 ms in the dataset, 0.76 ms in the comparison takes of the systems paper |
| Effect on the jaw orientation, 99.9th percentile | at most 0.02° |
| Effect at a single sample | at most 0.3° in the dataset, 0.2° in the comparison takes |

**Choose 200 Hz for new recordings.** A sweep with both IMUs, sEMG on and acceleration at 250 Hz
gave uniform stamps only up to 200 Hz:

| Orientation requested | Delivered | Stamps |
|-----------|-----------|--------|
| 100 Hz | 100 Hz | |
| 150 or 200 Hz | about 200 Hz | strictly increasing, 5.00 ms apart |
| 250 to 400 Hz | 352 to 359 Hz | mix of about 2.5 ms and 5 ms, some step backwards |

The dataset requested 390 Hz.

**Fix in 1.2.0.** The firmware now takes the later edge (counted as `rescued`) and reports 12
time stamp counters per IMU in `STATS`. A bench test on 2026-12-04 with two 60 s takes at 390 Hz
showed:

- no sequence gaps, resets or drops, even with the jaw cable moved by hand,
- 0.39 to 0.59 % backward stamps, so the part that comes from the BNO085 remains,
- 0.25 to 0.28 % rescued edges, about ten times the 0.026 % above. Not every rescue may be a
  correction. A check with a logic analyzer is open
  ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#firmware)). A rescued stamp moves by less than the
  largest edge latency (0.85 ms).

`jtsmm integrity check` reports the share per stream. A share far above 0.5 % points to a new
fault. These numbers hold for the BNO085 only. Another IMU model needs its own rate sweep.

### 12.2 Residual IMU latency (open)

The orientation of the jaw IMU lags the cameras by a few milliseconds, although the firmware
corrects for the delays that the BNO085 reports.

| Recording | Lag |
|-----------|-----|
| Dataset | a few milliseconds, constant within a take ([`an20`](../analysis/an20_acquisition_quality.md#3-imu-to-camera-lag-per-take-feeds-the-latency-chain-of-an05-2) §3) |
| Dataset, three takes of one day | much larger, cause not found |
| Two comparison takes of the systems paper | 3.4 ms<!-- \numImuCamLagPOne --> and 4.9 ms<!-- \numImuCamLagPTwo --> |

- **Likely cause.** The fusion filter inside the BNO085 has a delay that it does not report.
- **Effect.** A movement onset from the jaw IMU is late by the lag, so an sEMG lead is too long by
  the same amount. The primary dataset analysis does not correct this. A robustness analysis of the
  dataset paper removes the lag per take. The camera-free analysis uses only the IMUs, so a constant
  lag does not matter there.
- **Ways out, not decided.** Store the delays of each read in the session file, estimate the lag
  per take from the cameras, or measure a fixed latency per IMU on the bench.

## Where it is in the code

| Topic | File |
|-------|------|
| Pins, records | [`pins.h`](../../firmware/jtsmm/include/jtsmm/pins.h), [`records.h`](../../firmware/jtsmm/include/jtsmm/records.h) |
| Commands | [`cmd_parser.c`](../../firmware/jtsmm/src/runtime/cmd_parser.c) |
| Trigger | [`trigger_gen.pio`](../../firmware/jtsmm/pio/trigger_gen.pio), `trigger_pio.c`, `trigger_timing.c` |
| IMU stamps | `imu_config.c`, `imu_timing.c` |
| Decoder on the Pi | [`protocol/`](../../software/jtsmm/jtsmm/protocol/records.py) |

## See also

- [Sensor pipeline](h05_sensor_pipeline_architecture.md), from the sensor to the file
- [MCU sheet walkthrough](h05_mcu_schematic_build_guide.md), the circuit
- [`h08` flashing](h08_rp2350_flashing.md)
- [`h06` synchronization](h06_synchronization.md)
- [Firmware README](../../firmware/jtsmm/README.md)

<!-- docs-reviewed: 2026-12-30 -->
