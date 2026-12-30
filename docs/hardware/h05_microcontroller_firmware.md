<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# h05 — Microcontroller and firmware (design note)

The reference for the RP2350A on the HAT and its production firmware. It holds the pin map, the
USB record format, the host commands, the PIO programs, the build and flash steps and the known
timing issues of the IMU stamps. Read it before you change the firmware, the pin map or the host
decoder. How a sample travels from the sensor to the file (cores, rings, USB pipes,
back-pressure) is in the [sensor pipeline note](h05_sensor_pipeline_architecture.md). The
schematic is walked through in [`h05_mcu_schematic_build_guide.md`](h05_mcu_schematic_build_guide.md),
SWD flashing in [`h08`](h08_rp2350_flashing.md).

## At a glance

| Item | As built (board revision 0.0.1) |
|------|---------------------------------|
| Microcontroller | RP2350A (QFN-60) `U_MCU1`, 150 MHz, 12 MHz crystal `Y1`, 16 MiB QSPI flash `U_FLASH1` (W25Q128JVP) |
| Firmware | [`firmware/jtsmm/`](../../firmware/jtsmm/README.md), version 1.2.0 in the source. The recordings of both studies used 1.0.0 (§12) |
| Time base | `t_master_us`, the 64-bit hardware timer of the RP2350A with a 1 µs tick, microseconds since boot |
| Cores | sensor core (physical core 1) reads sEMG and IMUs. Comms core (physical core 0) runs USB, commands, the panel and the trigger and LED-flash interrupts. No RTOS |
| Link to the Pi | USB Full Speed on `J_USB1`. Binary records go over a vendor bulk endpoint (0x83), the CDC serial port carries text only |
| sEMG | ADS1299 on SPI0 at 4 MHz, data-ready polled by the sensor core, 4 kHz |
| IMUs | two BNO085. Jaw (MTA, mandibular tracking array) on I2C0, head (CRA, cranial reference array) on I2C1 through `U_MUX1` channel 0. 400 kHz, each read stamped at the interrupt edge |
| Camera trigger | PIO program `trigger_gen` on GPIO13, 40 Hz with a 12 ms low time in the recordings |

The canonical GPIO map in code is
[`firmware/jtsmm/include/jtsmm/pins.h`](../../firmware/jtsmm/include/jtsmm/pins.h). It must match §1.1.

## 1. Why RP2350A

| Feature | Why it matters here |
|---------|---------------------|
| Two Cortex-M33 cores at 150 MHz | One core collects the sensor data, the other serves USB. No RTOS is needed |
| 520 KB SRAM | The rings take about 144 KB (§5). The whole firmware uses about 222 KB of static RAM |
| 12 PIO state machines | Exact GPIO timing for the camera trigger and the WS2812 LED without CPU load |
| 64-bit hardware timer, 1 µs tick | Direct source of `t_master_us`, no software counter |
| 2 SPI, 2 I2C | SPI0 for the ADS1299, one I2C controller per IMU. There is no third I2C controller, so a third IMU needs the mux (§1.1.2) |
| USB 1.1 device (12 Mbit/s) | About 1 MB/s of payload against about 220 kB/s needed (§5) |
| pico-sdk, TinyUSB, Raspberry Pi Debug Probe | Free, maintained and well documented |
| Price | about 1.3 EUR ([catalog](../04_component_catalog.md) H-IC-05) |

The RP2350 core supply (DVDD, 1.1 V) comes from an on-chip switching regulator with the external
3.3 µH inductor `L2` ([`h05_mcu_schematic_build_guide.md`](h05_mcu_schematic_build_guide.md),
[`h07`](h07_power_grounding_safety.md) §1). The chip sits directly on the HAT, not as a Pico 2
module, so the SPI lines to the ADS1299 stay short. A Pico 2 runs the same firmware and served as
the development board.

### 1.1 RP2350A pin map (canonical)

This table is the single source of truth for the RP2350A pins. [`h03`](h03_emg_frontend.md) §8 and
[`h04`](h04_imu_subsystem.md) §4 repeat subsets. If they disagree, this table wins. Package pin
numbers are those of the QFN-60.

| Function | Peripheral | GPIO | Dir. | On the board |
|----------|-----------|------|------|--------------|
| sEMG MISO | SPI0 RX | 0 | in | ADS1299 DOUT via `R18` (22 Ω) |
| sEMG SCLK | SPI0 SCK | 2 | out | via `R19` (22 Ω), 4 MHz (`mcu.platform.spi0.hz`), at most 8 MHz |
| sEMG MOSI | SPI0 TX | 3 | out | ADS1299 DIN via `R20` (22 Ω) |
| sEMG /CS | GPIO | 5 | out | via `R61` (22 Ω), pulled up by `R21` (10 kΩ to +3V3D) |
| sEMG /DRDY | GPIO, polled | 6 | in | data-ready, no pull, no interrupt (§2) |
| sEMG /RESET | GPIO | 7 | out | pulled up by `R22` (10 kΩ) |
| sEMG /PWDN | GPIO | 8 | out | pulled up by `R23` (10 kΩ) |
| sEMG START | GPIO | 9 | out | no pull |
| IMU MTA SDA / SCL | I2C0 | 20 / 21 | bidir / out | `J_IMU_MTA1` pins 3 / 4, pull-ups `R42` / `R46` (2.2 kΩ), 400 kHz |
| IMU CRA SDA / SCL | I2C1 | 18 / 19 | bidir / out | to `U_MUX1` upstream side, pull-ups `R48` / `R49` (2.2 kΩ). Channel 0 goes to `J_IMU_CRA1`, channel 1 to `J_IMU_DP1` |
| IMU MTA INT | GPIO IRQ | 16 | in | `J_IMU_MTA1` pin 5 |
| IMU CRA INT | GPIO IRQ | 17 | in | `J_IMU_CRA1` pin 5 |
| IMU nRST (shared) | GPIO | 22 | out | pin 6 of all three IMU connectors, pulled up by `R50` (10 kΩ) |
| IMU DP INT | GPIO | 12 | in | `J_IMU_DP1` pin 5. Wired, not used by the firmware (§1.1.2) |
| I2C mux RESET | GPIO | 23 | out | `U_MUX1` RESET, pulled up by `R47` (10 kΩ). Wired, not driven by the firmware |
| Camera trigger `TRIG_PIO` | PIO `trigger_gen` | 13 | out | to `U_CSI_1` (cameras, `J_TRIG_CSI1/2` via `R57`–`R60`), `U_TP_1` (`TP_TRIG1` via `R55`), `LED_TRIG1` via `R52`, `TP_TRIG_PIO1` ([trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md)) |
| Sync LED `SYNC_LED_PIO` | GPIO, timer | 14 | out | not connected on the board. The firmware still toggles it (§4.3) |
| Heartbeat LED | GPIO | 15 | out | `LED_HB1` (green) via `R41` (470 Ω) |
| Capture LED | GPIO | 24 | out | `LED_CAP1` (blue) from +5V_IN via `R27` (470 Ω), switched by `Q1` (AO3400A, gate resistor `R56` 100 Ω). Lit while sEMG streams |
| Fault LED | GPIO | 25 | out | `LED_FAULT1` (red) via `R24` (470 Ω). SOS on a hard fault |
| IMU activity LEDs | GPIO | 26 / 27 / 28 | out | `LED_MTA1`, `LED_CRA1`, `LED_DP1` (green) via `R43`–`R45` (470 Ω) |
| sEMG lead-off LED | GPIO | 29 | out | `LED_EMG_LO1` (yellow) via `R28` (470 Ω), lit on any lead-off bit |
| User RGB LED | PIO `ws2812` | 4 | out | `LED_USER1` (WS2812B-2020) via `R25` (220 Ω), §4.4 |
| USER button 1 / 2 | GPIO | 10 / 11 | in | `SW_USER1` / `SW_USER2` via `R26` / `R40` (1 kΩ), internal pull-up, active low |
| unused | | 1 | | not connected |
| USB D+ / D− | USB_DP / USB_DM | pins 52 / 51 | | `J_USB1` via `R36` / `R35` (27 Ω) and the ESD array `U_USB_ESD1` (USBLC6-2SC6) |
| USB and OTP supply | USB_OTP_VDD | pin 53 | power | +3V3D. USB VBUS only reaches `U_USB_ESD1` and `C49` and powers nothing |
| SWD | SWCLK / SWDIO | pins 24 / 25 | | `J_SWD1` pin 2 / 3, pin 1 DGND ([`h08`](h08_rp2350_flashing.md) §2) |
| QSPI flash | QSPI | dedicated | | `U_FLASH1`, BOOTSEL button `SW_BOOTSEL1` on QSPI_SS |
| Reset | RUN | pin 26 | | `SW_RESET1` |
| Crystal | XIN / XOUT | dedicated | | `Y1` 12 MHz, `R53` (1 kΩ) on XOUT |

There is no GPS pulse-per-second input. Time sync between the Pi and the microcontroller uses the
USB `pps` command (§3.3, [`s06`](../software/s06_time_synchronization.md)).

### 1.1.1 Pin mux rationale (SPI0 EMG and GPIO budget)

Each RP2350 peripheral function is available only on some GPIOs (datasheet, GPIO bank 0 function
table). SPI0 can use MISO on GPIO0/4/16/20, SCK on GPIO2/6/18/22, MOSI on GPIO3/7/19/23 and CS on
GPIO1/5/17/21. The map takes GPIO0, 2, 3 and 5 because they sit next to the sEMG sheet. The
firmware drives /CS as a plain GPIO. DRDY, RESET, PWDN and START need no alternate function and
are grouped on GPIO6 to 9. GPIO4 then carries the RGB LED.

The HAT+ ID pins (ID_SD and ID_SC) are GPIO0 and GPIO1 of the Raspberry Pi, on header pins 27 and
28. They go to the HAT EEPROM ([`h02_hat_plus_schematic_build_guide.md`](h02_hat_plus_schematic_build_guide.md))
and have nothing to do with the GPIO numbers of the RP2350A.

The 22 Ω series resistors `R18`, `R19`, `R20` and `R61` damp ringing on the SPI lines
([`h05_mcu_schematic_build_guide.md`](h05_mcu_schematic_build_guide.md) Step 4).

The RP2350A has two I2C controllers. Each IMU gets its own bus at 400 kHz (about 40 kB/s usable),
which is ample for one BNO085. A third IMU has to share I2C1 through `U_MUX1` (§1.1.2).

The Pi link is the dedicated USB pins, not I2C or SPI on the 40-pin header.

### 1.1.2 Optional digitizing-pointer (DP) IMU

The digitizing pointer (DP) is the marker-carrying pointer used to digitize dental landmarks. It is
tracked optically. A third BNO085 on its handle would log the pointer attitude on the same time
base as a cross-check. This is not implemented.

On the board:

- `U_MUX1` (PCA9546APW, symbol value TCA9546APW) is fitted on I2C1 at address 0x70. Channel 0 goes
  to `J_IMU_CRA1`, channel 1 to `J_IMU_DP1`, channels 2 and 3 are not connected. Its RESET is on
  GPIO23 with the pull-up `R47`. There is no bypass, so the head IMU always runs through the mux.
- `J_IMU_DP1` and `LED_DP1` are fitted. `J_IMU_DP1` pin 5 goes to GPIO12. Its pin 7 carries the
  sEMG cable shields to AGND ([`h04`](h04_imu_subsystem.md)).

In the firmware the head IMU selects mux channel 0 once at start-up and at each stream start. The
channel latches, so no read writes the mux. The firmware never selects channel 1 and does not use
GPIO12 or GPIO23. The record types `0x17` to `0x19` (`IMU_DP_QUAT`, `IMU_DP_RAW`,
`IMU_DP_LIN_ACCEL`) exist only in the host decoder and are reserved (§3.2).

### 1.1.3 Production DMA hot path (`firmware/jtsmm`)

| Term | Meaning |
|------|---------|
| Master clock | `t_master_us`, carried by every USB record ([`01_architecture.md`](../01_architecture.md) §4) |
| sEMG sample epoch | falling edge of the ADS1299 /DRDY, paced by the ADS1299's own oscillator |
| IMU sample epoch | falling edge of the BNO085 /INT for each report |

- **sEMG.** The sensor core polls /DRDY on GPIO6, takes `t_master_us` at the falling edge and starts
  an SPI0 DMA read of the RDATA command and 27 bytes (3 status bytes, 8 channels of 24 bit) in
  `spi_dma.c`. On completion it pushes an `EMG_BLOCK` into the sEMG ring. At 4 MHz the 28-byte
  transfer takes about 56 µs, inside the 250 µs period at 4 kHz.
- **IMU, default (`sync.mode: int_driven`).** /INT on GPIO16 (MTA) or GPIO17 (CRA) latches the edge
  time. The sensor core then starts an I2C DMA read of the SHTP packet (SHTP is the packet format
  of the BNO085) on that IMU's bus in `i2c_dma.c`. Both I2C buses run in parallel with the SPI0
  DMA.
- **IMU, option (`sync.mode: emg_drdy_divisor`).** When the IMU rate divides the sEMG rate (for
  example 1000 Hz sEMG and 250 Hz IMU, divisor 4), every Nth data-ready edge starts the I2C read.
  The host rejects a non-integer divisor. Not used in the recordings
  ([`s08`](../software/s08_runtime_configuration.md)).
- **PIO.** `trigger_gen` on GPIO13 and the WS2812 driver on GPIO4. The BNO085 stays on hardware
  I2C with DMA.

The firmware polls DMA transfers in two super-loops. It does not run an interrupt handler per
sample. The Pico SDK fixes the physical cores. `main()` always runs on core 0 and
`multicore_launch_core1()` starts core 1:

| Role | File | Physical core | Work |
|------|------|---------------|------|
| Sensor core (producer) | `sensor_core.c` | core 1 | polls /DRDY, starts and services the SPI and I2C DMA, polls lead-off. Only writer of the sEMG and IMU rings |
| Comms core (consumer) | `comms_core.c` | core 0 | drains the rings to the USB vendor bulk endpoint, parses CDC commands and `config apply`, runs the panel, sends `HEARTBEAT` and `STATS` once per second, runs the sensor watchdog. Its trigger and LED-flash interrupts and the panel buttons are the only writers of the event ring |

The sEMG and IMU rings are single-producer, single-consumer queues with memory barriers (`__dmb()`)
and no mutex. The event ring masks interrupts while it copies an event in. The CPU copies records into and out of them. Details are in the
[pipeline note](h05_sensor_pipeline_architecture.md) §3 and §4.

## 2. Task model

Two cores, no RTOS, one super-loop per core (§1.1.3).

**Sensor core** (`sensor_core_poll()`, physical core 1). Each pass:

- Serves the sEMG twelve times (`spi_dma_service()` and `ads1299_drdy_service()`). A pending SPI
  transfer that does not finish within 2 ms is aborted and re-armed.
- Starts and completes the non-blocking I2C DMA reads of both IMUs and pushes the reports into the
  per-slot IMU rings. A stuck transfer is aborted after max(8 ms, 2 × wire time + 2 ms), so one
  hung bus cannot block the other IMU.
- Polls the ADS1299 lead-off status once per second, only while the SPI DMA is idle, so a register
  read never collides with an sEMG frame.

This core never touches USB and never blocks on I/O.

**Comms core** (`comms_core.c`, physical core 0). Each pass pumps USB (`tud_task()`), drains the
rings twice to the vendor bulk endpoint (IMU and events before sEMG, see the back-pressure policy in
the [pipeline note](h05_sensor_pipeline_architecture.md) §6) and handles one CDC command or one
`config apply` step. Once per second it sends `HEARTBEAT` and `STATS` and runs the sensor watchdog.
If an IMU slot's ring push count stays flat for 3 s while it streams, the comms core calls
`imu_slot_recover()` (I2C DMA abort, SHTP soft reset, reports re-enabled). It retries every 10 s,
at most 6 times.

The sEMG and IMU rings need no lock because each has exactly one producer and one consumer. The
event ring is written and read on the comms core ([pipeline note](h05_sensor_pipeline_architecture.md) §3).

## 3. USB protocol

The firmware enumerates as a composite device. Binary records go to the vendor bulk IN endpoint
0x83. The CDC serial port carries text only (commands, replies, log lines). Why the two pipes are
separate is in the [pipeline note](h05_sensor_pipeline_architecture.md) §5.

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

- `0x55 0xAA` is the sync word. The host resyncs at the next occurrence after a framing error.
- `TYPE` is the record type (§3.2), `LEN` the payload length (0 to 240 bytes).
- `T_MASTER_US` is a little-endian `uint64`, microseconds since boot. `CMD_ACK` and `LOG` send 0.
- `CRC16` is CRC-16/CCITT (polynomial 0x1021, initial value 0xFFFF) over `TYPE`, `LEN`,
  `T_MASTER_US` and the payload, not over the sync word.

The largest frame is 4 + 8 + 240 + 2 = 254 bytes. The firmware writes a frame only when the whole
frame fits into the TX FIFO, so the host never sees a partial frame.

### 3.2 Record types

Firmware: [`records.h`](../../firmware/jtsmm/include/jtsmm/records.h). Host:
[`protocol/types.py`](../../software/jtsmm/jtsmm/protocol/types.py) and
[`protocol/records.py`](../../software/jtsmm/jtsmm/protocol/records.py).

| Code | Name | LEN | Payload |
|------|------|-----|---------|
| 0x10 | `EMG_BLOCK` | 31 | ADS1299 status (3 B), 8 channels of 24 bit (24 B), `uint32` `seq`. `seq` counts conversions, +1 each, and also advances for conversions the firmware knows it lost. A gap on the host is therefore the total loss after the ADC. Wraps at 2³². Firmware before 2026-09 sent 27 B without `seq` |
| 0x11 | `IMU_MTA_QUAT` | 17/18 | `uint8` report id, 4 × `float32` w, x, y, z, optional `uint8` accuracy (0 unreliable to 3 high) |
| 0x12 | `IMU_MTA_RAW` | 7/8 | `uint8` sensor id (1 accel, 2 gyro, 3 mag), 3 × `int16`, optional `uint8` accuracy |
| 0x13 | `IMU_MTA_LIN_ACCEL` | 12/13 | 3 × `float32` linear acceleration in m/s², optional `uint8` accuracy. Not recorded in the studies |
| 0x14–0x16 | `IMU_CRA_*` | as 0x11–0x13 | head IMU, same shapes |
| 0x17–0x19 | `IMU_DP_*` | | reserved for the pointer IMU (§1.1.2), host decoder only, not sent |
| 0x20 | `TRIGGER_EVENT` | 12 | 4 × `uint8` flags, `uint64` `trigger_id`. `flags[0]` is the stamp source (1 PIO interrupt at the exposure-start edge, 2 software timer, 0 firmware before 2026-09). `flags[1]` is set when the timer fallback is engaged. The header time is the exposure-start edge for `imx296_fast` (the exposure end for the other polarity, [`h06`](h06_synchronization.md) §3.1) |
| 0x21 | `LED_FLASH_EVENT` | 4 | `uint32` `flash_id`. The header time is the LED-on edge (§4.3) |
| 0x22 | `BUTTON_EVENT` | 5 | `uint8` button id, `uint8` pressed, 3 reserved bytes. Only `SW_USER1` (id 1) sends it, on the press edge |
| 0x30 | `HEARTBEAT` | 16 | `uint32` TX bytes, `uint32` `missed_drdy`, `uint64` fingerprint of the applied configuration. Once per second |
| 0x40 | `PPS_REPLY` | 8 | `uint64` echoed id of the host's `pps` request |
| 0x50 | `ADS_STATUS` | | reserved, not sent. Lead-off bits travel in the `EMG_BLOCK` status bytes |
| 0x51 | `STATS` | 240 | 60 × `uint32` counters, once per second and on `stats`. The host decodes by count (firmware 1.0.0 sends 36, older firmware 28). Field list below |
| 0x70 | `LOG` | 0–240 | ASCII log line (also printed on the CDC port) |
| 0xE0 | `CMD_ACK` | 1 | 1 success, 0 failure |

`STATS` fields by index. The list is append-only and mirrored by `STATS_FIELDS` in
`protocol/records.py` and in the native host module.

| Index | Fields |
|-------|--------|
| 0–1 | `drdy_count`, `missed_drdy` |
| 2–9 | ring `push` and `drops` for sEMG, IMU MTA, IMU CRA and events |
| 10–13 | `usb_tx_bytes` (since boot), `sensor_loop_hz`, `comms_loop_hz`, `tx_drops` |
| 14–18 | `max_drdy_gap_us`, `imu_svc_max_us`, `leadoff_max_us`, `leadoff_count`, `poll_max_us` |
| 19–23 | `frame_misalign`, `emg_misalign_drops`, `misalign_max_streak`, `emg_resyncs`, `spi_wedges` |
| 24–27 | `trig_pio_events`, `trig_timer_events`, `imu_i2c_aborts`, `imu_cra_i2c_aborts` |
| 28–35 | `tx_drops_emg`, `tx_drops_imu`, `tx_drops_other`, `imu_mta_seq_gaps`, `imu_cra_seq_gaps`, `imu_mta_resets`, `imu_cra_resets`, `stats_seq` (1 for the first record after boot). Added 2026-09 |
| 36–47 | IMU MTA time stamp counters, added in 1.2.0: `ts_edge`, `ts_no_edge`, `ts_stale`, `ts_spurious`, `ts_hdr_drops`, `ts_rescued`, `ts_base_mean_us`, `ts_base_min_us`, `ts_base_max_us` (these three signed), `ts_clamp_late`, `ts_clamp_early`, `ts_lat_max_us`, each prefixed `imu_mta_` |
| 48–59 | the same 12 counters for IMU CRA, prefixed `imu_cra_` |

Ring `*_drops` are losses inside the microcontroller (ring full). `tx_drops*` are frames lost at
the USB boundary. They are reset when an sEMG stream starts from idle.

### 3.3 Host → MCU commands

Commands are text lines ending in `\n` on the CDC port ([`cmd_parser.c`](../../firmware/jtsmm/src/runtime/cmd_parser.c)).
A session starts with `config apply` (one JSON line). The other commands are for bench work and
debugging. An unknown line answers `unknown: <line>`.

| Command | Effect |
|---------|--------|
| `info` | Version string `jtsmm <version>-prod (RP2350 production)` and the last reset reason. `<version>` comes from `include/jtsmm/version.h` (§11) |
| `config apply <json>` | The main command. Parses and validates the whole JSON first. Only then are running streams (sEMG, IMU, trigger) stopped (logged), the sensor core parked and the configuration applied in the order platform, emg, imu_mta, imu_cra, trigger. Replies `CMD_ACK` and `config apply OK`, or `config apply FAIL (<reason>)`. A configuration that fails validation leaves the running one untouched. During an apply, `config apply`, `config init` and `config load` reply `config apply BUSY` |
| `config init` | The same path with factory defaults |
| `config dump` | Prints the resolved configuration as JSON. Every parsed key is written back, so it round-trips through `config save` and `config load` |
| `config save` / `config load` / `config erase` | Store, re-apply or delete the configuration in the last flash sector. Save and erase are refused while sEMG, IMU or trigger run. At boot a stored configuration that fails is replaced by the factory defaults (logged) |
| `stats` | Sends one `STATS` record now |
| `platform_status` | Clocks, buses, buffer fill, drops |
| `ads_status` | ADS1299 registers and SPI speeds. Refused while sEMG streams, `ads_status force` overrides |
| `ads_regs` | ID, CONFIG1 to 3, CH1SET, CH7SET, CH8SET, BIAS_SENSP/N with their expected values. Same rule as `ads_status` |
| `ads_drdy_watch` | Counts /DRDY edges for 500 ms in a busy loop. Refused while any stream runs, `force` overrides |
| `ads_start` / `ads_stop` | Start or stop the sEMG stream. `ads_start` is refused when `emg.enabled` is false. When sEMG was idle it resets the `tx_drops` counters |
| `emg_guard [drop on\|off] [resync on\|off]` | Shows or switches the sEMG framing guard and prints its counters. Both default on. Misaligned frames are dropped, and a lasting slip triggers an SPI/DMA and SDATAC resync |
| `imu_stream mta\|cra on\|off` | Start or stop the reports of one IMU |
| `imu_status` | Per-slot state, achieved I2C rate, read timing and the BNO085 calibration accuracy (`cal quat=… accel=… gyro=… mag=…`, 0 to 3). Refused while sEMG streams, `force` overrides |
| `imu_int_watch [ms]` | Counts IMU INT edges for 1 s (at most 10 s) in a busy loop, for a bench check without an IMU. Refused while any stream runs |
| `imu_savecal` | Stores the BNO085 dynamic calibration of each idle slot in its flash (SH-2 Save DCD) ([`cv02` §7.1](../calibration_validation/cv02_imu_calibration.md#71-on-chip-bno085-dynamic-calibration)). Whether the dynamic calibration runs during a take is the per-slot key `dynamic_calibration` (default on, [`cv02`](../calibration_validation/cv02_imu_calibration.md) §7.2) |
| `trig_start [rate_hz] [width_us]` / `trig_stop` | Start or stop the PIO trigger. Without arguments it uses the applied `mcu.trigger` settings (40 Hz with the template). Arguments override rate and pulse width for this start only, the polarity stays. Refused unless the rate is 1 to 200 Hz and 0 < width < period, and when `trigger.enabled` is false. Host wrapper `jtsmm trigger` (trigger only, no config apply, no sEMG or IMU) |
| `trig_status` | Running flag, `trigger_id`, stamp mode, compensation, `period_us` and `pin_period_us`, the stamped edge, and the counters `pio_pulses`, `timer_events`, `spurious_irq` |
| `trig_stamp [pio\|timer]` | How `TRIGGER_EVENT` is timed. `pio` (default) stamps in the PIO interrupt at the edge, `timer` is the legacy software timer. Applies at the next `trig_start`, back to `pio` after a power cycle |
| `trig_comp [on\|off]` | PIO overhead compensation, default on (pin period equals `period_us`). `off` gives the pre-2026-09 period `period_us + 5` for a scope comparison |
| `flash on [hz] [width_us]` / `flash off` / `flash once` | Sync LED pulse train on GPIO14 (default 1 Hz, 200 µs), stop, or a single pulse (§4.3) |
| `selftest` | Bench self-test ([`h03`](h03_emg_frontend.md) §13). Re-initializes the ADS1299, probes both IMUs and re-initializes the trigger PIO, so it is refused while sEMG, an IMU or the trigger run. `selftest force` overrides. Passes only with both IMUs connected |
| `led rgb <r> <g> <b>` | Bench colour of `LED_USER1` |
| `led panel` | Lights the panel LEDs in turn for about 4 s |
| `pps <id>` | Replies `PPS_REPLY{id}` stamped with `t_master_us` when the line is parsed. `jtsmm record` sends `host.capture.pps_samples` (default 8) at the start and the end of a take and fits Pi `CLOCK_MONOTONIC` to the master clock (`sync/report_json.pi_to_master`) |

**Bus ownership.** While sEMG streams, SPI0 and the IMU buses belong to the sensor core, with no
mutex. Commands that touch them (`ads_status`, `ads_regs`, `ads_drdy_watch`, `imu_status`,
`imu_int_watch`, `selftest`) refuse by default. Run mid-stream, they retime SPI0 and toggle /CS
during a DMA transfer, which slips the RDATA byte stream and fills the sEMG trace with full-scale
noise (counted as `frame_misalign`). Use `force` only on the bench. It logs a warning on the CDC
port and in the record stream. `config apply` is safe because it stops the sensor core first.

**Session sequence of `jtsmm record`** (since 2026-09). `config apply`, `ads_start`,
`imu_stream mta on`, `imu_stream cra on`, settle, `pps` × 8, cameras start, `trig_start` (so pulse 1
is the first camera frame, `host.capture.trigger_after_cameras: false` restores the old order),
record, `pps` × 8, `trig_stop`, `imu_stream … off`, `ads_stop`.

**Panel.** `SW_USER1` sends a `BUTTON_EVENT` and toggles a capture started from the panel (logged,
because a host recording cannot see it). `SW_USER2` starts a 15 s LED test when nothing streams. The
LEDs are updated by the comms core ([`h05_mcu_schematic_build_guide.md`](h05_mcu_schematic_build_guide.md) Step 6).

### 3.4 ADS1299 power-up sequence (per SBAS499 §11.1)

As built, /CS, /RESET and /PWDN are pulled up by `R21` to `R23`, so they are high from power-up and
the ADS1299 leaves power-down as soon as its supplies are up. START has no pull. The ADS1299 `CLK`
pin is not connected and `CLKSEL` is pulled high by `R10`, so the chip runs on its internal
2.048 MHz oscillator. The microcontroller supplies no clock.

`ads1299_init()` then:

1. Drives /CS, /RESET and /PWDN high and START low, and notes the time /PWDN went high.
2. Waits until at least 150 ms have passed since then before the first reset. The data sheet asks
   for tPOR (2¹⁸ tCLK, about 128 ms) and VCAP1 above 1.1 V. 150 ms is the typical time from
   power-up to /DRDY low (SBAS499C). VCAP1 carries 100 µF ([`h03`](h03_emg_frontend.md) §9).
3. Pulls /RESET low for 2 ms, releases it and waits 10 ms.
4. Sends SDATAC, enables the internal reference (CONFIG3) and waits 150 ms.
5. Programs the registers (gain, rate, bias and lead-off, table below).

ADS1299 bias and DRL targets (DRL is the driven right leg, the bias electrode,
[`h03`](h03_emg_frontend.md) §5):

| Register / field | Value | Reason |
|------------------|-------|--------|
| `CONFIG3.PD_REFBUF` | 1 | internal 4.5 V reference buffer on |
| `CONFIG3.PD_BIAS` | 1 | bias amplifier on. `CONFIG3 = 0xEC` with bias, `0xE0` without |
| `CONFIG3.BIASREF_INT` | 1 | internal (AVDD + AVSS)/2 = 2.5 V bias reference. The `BIASREF` pin is tied to AGND, so 0 (`0xE4`) would drive the body to 0 V (SBAS499C §10.1.3) |
| `CONFIG3.BIAS_MEAS` | 0 | 1 only to route BIAS to CH7 on the bench |
| `CONFIG3.BIAS_STAT` | read only | masked in every readback check |
| `CONFIG4.PD_LOFF_COMP` | 1 with lead-off | comparators on (`CONFIG4 = 0x02`), `0x00` with lead-off off |
| `LOFF_STATP/N` (0x12/0x13) | CH1–CH6 | only bits also set in `LOFF_SENSP/N` are published, never CH7 or CH8 |
| `BIAS_SENSP` / `BIAS_SENSN` | CH1–CH6 | CH7 and CH8 do not feed the bias |
| `CH7SET` | `0x81` | powered down, input shorted. No patient pin |
| `CH8SET.MUX` | 111 | routes the internal BIASIN to IN8N (DRL path, SBAS499 Fig. 33) |
| `CH8SET` | `0x67` bias on, `0x60` DRL probe, `0x81` otherwise | powered only when it carries the DRL or the `emg check` probe |

After programming, the firmware reads back every register it wrote (read-only bits masked). A
mismatch fails `config apply` with `ads init FAIL: reg 0x.. wrote 0x.. read 0x..`, and `ads_start`
stays refused until an init succeeds.

## 4. PIO programs

PIO drives the camera trigger (§4.1) and the RGB LED (§4.4). The sync LED is driven by a timer
(§4.3).

### 4.1 `trigger_gen`

Makes the camera trigger ([`pio/trigger_gen.pio`](../../firmware/jtsmm/pio/trigger_gen.pio)). The
PIO clock is 1 MHz. At each `trig_start` the CPU loads two templates, the low phase
(`pulse.width_us`, the IMX296 exposure) and the high phase (period minus width).
`trigger_timing.c` subtracts the fixed instruction overhead, so the pin period equals `period_us`.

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

`irq set 0` fires on the exposure-start edge. In that interrupt `trigger_pio.c` takes
`t_master_us`, increments `trigger_id` (an edge lost to a late interrupt still advances it) and
sends `TRIGGER_EVENT`. The line goes from `U_CSI_1` to both cameras and from `U_TP_1` to the scope
pad `TP_TRIG1` ([trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md)). Timing and
camera reaction are in [`h06`](h06_synchronization.md) §3.

### 4.2 `pps_capture`

Not implemented. There is no GPS pulse-per-second PIO program and no such input on the board. Do
not confuse it with the USB `pps <id>` command, which is a software time stamp handshake.

### 4.3 `led_flash`

Firmware for the sync LED of the webcam design (Track A, [`h06`](h06_synchronization.md) §4), which
is not built. GPIO14 (`SYNC_LED_PIO`) is not connected on revision 0.0.1, so the pulses go nowhere.
A `repeating_timer` sets the pin and a one-shot alarm clears it. `pio/led_flash.pio` exists but is
not used. `flash on [hz] [width_us]` starts a pulse train (default 1 Hz, 200 µs), `flash off` stops
it and `flash once` sends one pulse. Each pulse sends a `LED_FLASH_EVENT` with a running `flash_id`
and the LED-on edge time in the header.

### 4.4 User RGB LED (`LED_USER1`)

`LED_USER1` is a WS2812B-2020 addressable RGB LED ([catalog](../04_component_catalog.md) H-PAS-09)
on the top side. VDD is +5V_IN, DATA comes from GPIO4 through `R25` (220 Ω). One data pin gives
any colour, where discrete LEDs would need three PWM pins.

Firmware (`src/drivers/panel.c`, `pio/ws2812.pio`):

- PIO bitstream at 800 kHz, colour order GRB.
- Green while idle, amber while armed, red on a fault (as `LED_FAULT1`). While streaming, a colour
  mixed from the active streams (sEMG, IMU, trigger).
- All colours at about 25 % brightness, dimmer when several streams run. A dim LED keeps EMI away
  from the sEMG front end.
- `led rgb <r> <g> <b>` sets a bench colour.

## 5. Buffer sizing

Data rates with the recording template (`emg.profile: acquisition`, IMU profile `kinematics_accel`,
trigger 40 Hz). A frame is 14 bytes plus the payload.

| Stream | Rate | Bytes per frame | Bytes/s | Ring (default) |
|--------|------|-----------------|---------|----------------|
| sEMG | 4 kHz | 45 | 180 kB/s | `emg_ring` 98304 B = 2048 slots, about 0.5 s at 4 kHz |
| IMU orientation, per IMU | 390 Hz requested, about 355 Hz delivered (§12.1) | 32 | about 11 kB/s | `imu_ring` 16384 B = 64 slots per IMU |
| IMU accelerometer, per IMU | 250 Hz requested, 232–244 Hz delivered | 22 | about 5.5 kB/s | same |
| Trigger events | 40 Hz | 26 | about 1 kB/s | `event_ring` 8192 B = 32 slots |
| Heartbeat and stats | 1 Hz each | 30 and 254 | < 0.3 kB/s | sent directly |
| Total | | | about 220 kB/s | `mcu.platform.buffers` |

USB Full Speed carries about 1 MB/s, so the load is about a quarter. The rings take about 144 KB of
the 520 KB SRAM (2048 sEMG slots of 48 B, 3 × 64 slots of 256 B). Slot sizes and the
back-pressure policy are in the [pipeline note](h05_sensor_pipeline_architecture.md) §4 and §6.

## 6. MCU alternatives

| MCU | When to use it |
|-----|----------------|
| RP2350B | Same die in QFN-80 with 48 GPIO. Only if a revision needs more than 30 GPIO. No third I2C controller |
| RP2354A | RP2350A with 2 MB flash in the package, drops `U_FLASH1`. Same firmware |
| RP2040 | The earlier MCU. Two M0+ cores at 133 MHz, 264 KB SRAM, no core inductor. Same firmware with the `rp2040` platform, half the SRAM headroom |
| STM32F4 / F7 | If a lab requires ST tools or has STM32 code. Needs a partial rewrite |
| Teensy 4.x | Fast, but a module that is hard to place on a custom board |
| ESP32-S3 | Rejected. Its radio is too noisy next to a sub-µV sEMG front end |

## 7. Build and flash

Production firmware: [`firmware/jtsmm/README.md`](../../firmware/jtsmm/README.md). SWD wiring and
OpenOCD pitfalls: [`h08`](h08_rp2350_flashing.md) §6.

Build on a Linux PC, WSL or a Raspberry Pi. The firmware is cross-compiled for the RP2350A.

### 7.1 Prerequisites

The packages (Arm GNU toolchain, CMake) and the pico-sdk 2.2.0 with its submodules are
installed with the commands of the [firmware README](../../firmware/jtsmm/README.md#build).
`arm-none-eabi-gcc --version` should give 12.x or newer for the Cortex-M33. If CMake reports
*Compiler 'arm-none-eabi-gcc' not found*, install those packages or set `PICO_TOOLCHAIN_PATH`
to the `bin/` folder of an
[ARM GNU toolchain](https://developer.arm.com/downloads/-/arm-gnu-toolchain-downloads).

Firmware 1.2.0 was built with pico-sdk 2.2.0 and `arm-none-eabi-gcc` 13.2.1. Other versions of the
SDK 2 series were not tested.

### 7.2 Configure and build

The build commands are in the [firmware README](../../firmware/jtsmm/README.md#build).
`CMakeLists.txt` sets `PICO_BOARD=pico2`. The important flag is `PICO_PLATFORM=rp2350`. The
outputs are `build/jtsmm.uf2` (BOOTSEL copy) and `build/jtsmm.elf` (SWD).

### 7.3 Flash to the HAT

The HAT takes 5 V from the Pi header (the Pi, or a bench supply on pins 2 and 4,
[`h08`](h08_rp2350_flashing.md) §3). The Debug Probe does not supply +3V3D.

| Method | When | How |
|--------|------|-----|
| SWD (Debug Probe) | first flash, broken USB, debugging | `scripts/flash_swd.sh` ([`h08`](h08_rp2350_flashing.md) §3 to §6). The pin order of `J_SWD1` differs from the Debug Probe cable ([`h08`](h08_rp2350_flashing.md) §2) |
| UF2 (BOOTSEL) | updates once USB works | hold `SW_BOOTSEL1`, press and release `SW_RESET1` (or power-cycle the Pi), release `SW_BOOTSEL1`, copy `jtsmm.uf2` to the RP2350 drive |

The `openocd` of Debian and Ubuntu is too old for the RP2350. Use the Raspberry Pi build
([`h08`](h08_rp2350_flashing.md) §6.2).

### 7.4 Verify over USB

Connect `J_USB1` to the Pi, open the CDC port (`/dev/jtsmm_hat` or `/dev/ttyACM0`) in a serial
terminal and send `info`, then `selftest` with both IMUs connected. More checks are under
"Bench verification" in the [firmware README](../../firmware/jtsmm/README.md). There is no
over-the-air update.

## 8. Logging and diagnostics

The firmware sends `LOG` records at start-up, on configuration changes and on errors, and prints
the same lines on the CDC port. The Pi turns them into Python `logging` messages. The
microcontroller has no file system. Persistent logs are the Pi's job.

## 9. Failure handling

- **USB stall or disconnect.** The firmware keeps running. A full ring drops the newest record
  (`*_drops`), and without a host records are discarded at the USB boundary (`tx_drops*`). Both
  counters are in `STATS`.
- **Missed /DRDY.** Counted in `missed_drdy`. If it lasts, the fault LED latches and a `LOG`
  (`watchdog: sustained missed_drdy`) is sent. The ADS1299 is not restarted.
- **IMU error.** A CRC mismatch or an unexpected SHTP packet resets the SHTP transport. A stall of
  3 s starts `imu_slot_recover()` (§2).
- **Bad command.** An unknown line answers `unknown: <line>`. A refused or failed command answers
  `<cmd> FAIL` or `<cmd> REFUSED` and `CMD_ACK` 0.
- **Hard fault on either core.** `isr_hardfault` blinks SOS on `LED_FAULT1` until reset (RAM
  resident, no interrupts). No fault frame is saved.

The hardware watchdog is off by default because it is not validated on the board. Build with
`-DJTSMM_WATCHDOG_MS=4000` to enable it. The comms loop then feeds it only while core 1 also makes
progress (or is parked on purpose). `config apply`, flash writes, `selftest` and `imu_savecal`
stretch it to 15 s. Every boot prints `boot: last reset = …` (also in `info`). After a watchdog
reset this is sent as a `LOG` and the fault LED latches.

## 10. Source tree

```text
firmware/jtsmm/
├── CMakeLists.txt          target `jtsmm`
├── README.md
├── include/jtsmm/          pins.h, records.h, version.h, config.h, headers per layer
├── src/
│   ├── app/                main.c, sensor_core.c, comms_core.c, fault.c, selftest.c
│   ├── runtime/            timebase, ringbuf, host_link, config_apply, config_json, cmd_parser
│   ├── platform/           platform_config, spi_dma, i2c_dma, usb/
│   ├── drivers/            ads1299, bno085, imu_bus, trigger_pio, led_flash_pio, panel
│   └── domain/             emg_config, imu_config, imu_timing, trigger_config, bno085_reports
└── pio/                    trigger_gen, led_flash (unused), ws2812
```

Configuration contract: [`schema/v1/`](../../schema/v1/jtsmm.schema.json).

## 11. Versioning

The version is `MAJOR.MINOR.PATCH` in `include/jtsmm/version.h`. `info` returns `<version>-prod`
without a git hash. At session start the preflight of `jtsmm record` compares it with
`hat.firmware_version` (`>=1.0.0,<2.0.0` in `software/jtsmm/etc/jtsmm.yaml`). A version outside the
range is a preflight error and stops the recording unless the quality gate is switched off. This
catches an old firmware after a software update.

## 12. Known issues

The recordings of both studies were made with firmware 1.0.0 (session attribute
`/meta` `firmware_version` = `1.0.0-prod`). Firmware 1.2.0 is built, passes the host tests and
was bench-tested on the HAT with both IMUs on 2026-12-04 (`scripts/bench/fw120_imu_bench.py`,
§12.1).

### 12.1 Backward IMU stamps (known limitation, edge latch fixed in firmware 1.2.0)

**What.** Every IMU read is stamped with the BNO085 INT falling edge (h04, `imu_timing.h`). This
was the case in every recording of both studies. A packet is read in two steps (4-byte header,
then the whole packet again). After the header read the BNO085 can re-assert INT for the rest of
the same packet. `imu_dma_body_start()` clears the latch when the body read starts, but a
re-assertion just after that clear stays latched. In firmware 1.0.0, `imu_dma_complete()` drops
a latched edge only if INT is high again. When the next packet already pulls INT low, the stale
edge is kept and the next packet gets the earlier edge.

**How often.** A trace-level and logic-analyzer investigation of two high-rate recordings without
trace gaps found this edge mismatch in 6 of 22,857 reads (0.026 %). The chosen edge was about
0.7 ms early. Other findings of that investigation:

- 0.6–1.0 % of the reads fall back to a polled time (`no_edge`). The poll time was a median of
  0.61 µs (at most 2.27 µs) later than the physical edge, so this is negligible.
- The interrupt latency from the physical INT edge is a median of 0.25 µs (P99 7.9 µs). All 25
  reversals of a single-IMU capture remain when the stamps are recomputed from the physical
  edges.

**Backward stamps in the recordings.** The share of backward intervals per study and stream is
in [h04 §6.2](h04_imu_subsystem.md#backward-imu-stamps). A step goes back by up to
2.2 ms in the dataset sessions and by up to 0.76 ms in the two comparison takes of the systems
paper. The accelerometer streams also hold a few repeated stamps. The typical pattern around a
backward step is about 5.0 ms, −0.05 ms, 2.6 ms. One sample is stamped about one period late,
next to its successor. Stamps that are wrong without crossing their neighbour cannot be counted
from the files. Given the rare edge mismatch, most backward stamps come from the BNO085's own
report timing (the SH-2 delays used for back-dating, or its notification timing), not from the
edge latch. The underlying sample times cannot be verified independently. sEMG is not affected.
DRDY is polled with one pending stamp per conversion, and its stamps increase strictly with
±30 µs jitter.

**Requested orientation rate.** A sweep with both IMUs, sEMG on and the accelerometer at 250 Hz
(about 10 s per setting) gave:

- 100 Hz requested: 100 Hz delivered.
- 150 and 200 Hz: about 200 Hz delivered, 5.00 ms median interval, strictly increasing stamps.
- 250–400 Hz: 352–359 Hz delivered, with two interval clusters (about 70 % of the intervals at
  2–3 ms, about 12 % at 4.5–5.5 ms) and 29–38 non-increasing intervals per setting.

The dataset requested 390 Hz. For uniform orientation updates in new recordings with sEMG,
request 200 Hz.

**Effect on the analysis.** `jtsmm.imu.batch.sanitize_stream` sorts every IMU stream and drops
repeated stamps ([`an04`](../analysis/an04_imu_processing.md) §2), so no consumer sees backward
time. Sorting does not correct a wrong stamp. Against a version with every affected sample
removed, the jaw orientation on the 200 Hz analysis grid differs by at most 0.02° at the 99.9th
percentile of a session, and at a single sample by at most 0.3° in the dataset and 0.2° in the
comparison takes. The error scales with angular speed × about 2.5 ms, so it is smallest at
movement onsets. It does not explain the IMU lag of §12.2. Excluding the backward samples per
stream instead of sorting them changes the jaw orientation by at most 0.02° (P99.9) in the two
comparison takes of the systems paper. The dataset needs no re-recording and no re-run.

**Warnings in place.** The firmware build prints a `#pragma message` note (`imu_config.c`), and
the comment above `imu_dma_body_start()` describes the race. The session integrity check
(`jtsmm.integrity.checker._warn_imu_order`) reports the count, the share and the largest backward
step per IMU stream and names this section. A share far above 0.5 % points to a new fault.

**Fixed in firmware 1.2.0.**

- When a read completes with INT asserted, a later edge seen while one was pending replaces it
  (`imu_edge_latch_settle_after_read`, counted as `rescued`).
- `STATS` carries 12 time stamp counters per IMU slot (24 in all, §3.2), so every session stores
  them at start and end (`mcu_stats_start/end`). They count read sources, spurious,
  header-dropped and rescued edges, the SH-2 base delta (window mean, min, max), clamped reports
  and the largest edge latency.
- The fix is small in effect and does not remove the backward stamps that come from the BNO085.
- **Bench test on the HAT (2026-12-04).** Two 60-s takes at 390 Hz with both IMUs, the second
  with the jaw-IMU cable bent and its plug wiggled by hand the whole time (cameras off, cable
  shields not connected). Every 1.2.0 stats field decoded. There were no sequence gaps, IMU
  resets, I2C aborts or ring drops, and no gap above 10 ms. 351–357 Hz were delivered, with about
  70 % of the intervals at 2.5 ms and 12 % at 5 ms, as in the rate sweep above, and 0.39–0.59 %
  backward stamps (recordings in [h04 §6.2](h04_imu_subsystem.md#backward-imu-stamps)). Of the reads, 0.2–0.3 % were stamped by polling
  (`no_edge`, normal, see above) and 0.25–0.28 % took the rescued edge. That is about ten times
  the wrong edges of the trace study (0.026 %), so not every rescue may be a correction. A rescued
  stamp moves by less than the largest edge latency (0.85 ms). The per-take counters cannot tell
  which reads were right. A trace-level check (per-read log plus a logic-analyzer capture of INT)
  would ([`IMPROVEMENTS.md`](../../IMPROVEMENTS.md#firmware)).

**Scope.** The report timing and the rate sweep describe the BNO085 (SH-2 sensor hub) in this
configuration, not the time base. The firmware stamps every report at its INT edge for any
sensor. Another IMU model, for example one with a data-ready interrupt per sample or hardware
timestamps, may not show backward stamps or the rate of about 355 Hz. It needs its own rate
sweep before a rate is fixed. Only the BNO085 was tested.

### 12.2 Residual IMU latency (open)

**What.** Every IMU record is stamped with its INT edge and back-dated to the sample time with
the SH-2 base delta and the per-report delay (`imu_timing.h`, in every recording of both
studies). Even so, the jaw IMU's orientation lags the camera exposure centre. The
cross-correlation of the angular speeds of the IMU and the optics shows:

- dataset takes: a lag of a few milliseconds, constant within a take, and three takes of one
  recording day with a much larger lag while another take of the same day is regular. The
  values are in [`an20`](../analysis/an20_acquisition_quality.md#3-imu-to-camera-lag-per-take-feeds-the-latency-chain-of-an05-2)
  §3. Firmware, configuration (`int_driven`, 390 Hz game rotation vector) and the stored MCU
  counters are identical. The cause has not been found.
- the two comparison takes of the systems paper: `\numImuCamLagPOne` (3.4 ms) and
  `\numImuCamLagPTwo` (4.9 ms).

**Likely cause of the regular part.** The BNO085's own fusion latency (the game rotation
vector filter), which the per-report delay does not include. The outliers stay unexplained,
because the sessions recorded with firmware 1.0.0 store neither the base delta, nor the report
delays, nor the per-read timestamp source.

**Effect on the analysis.** The primary dataset analysis does not correct it. A mechanical onset
from the jaw IMU is late by the lag, so a measured sEMG lead is too long by the same amount. A
robustness analysis of the dataset paper removes the per-take lag. The camera-free analysis
(ICORR) uses only the IMUs and is not affected by a constant lag.

**Warnings in place.** The firmware build prints a `#pragma message` note (`imu_timing.c`), and
the header of `imu_timing.h` describes the issue. The session integrity check
(`jtsmm.integrity.checker._check_imu_slot`) states it once per session for the jaw IMU and names
this section.

**Options (not decided).**

1. Firmware. Store the base delta, the report delays and the timestamp source in the session
   file, to explain the outliers. Firmware 1.2.0 stores per-slot counters, including the SH-2
   base delta of a window, at the start and the end of a session, but not per read.
2. Analysis. Estimate the lag per take from the optics and shift the IMU stream before the
   timing analyses. This changes hashed code (a re-run). Primary use only in a new study, and
   for the existing papers as a sensitivity analysis.
3. Camera-free use. A fixed latency per IMU from a bench measurement with the cameras, applied
   at recording or in processing.

## See also

[sensor pipeline note](h05_sensor_pipeline_architecture.md),
[`h05_mcu_schematic_build_guide.md`](h05_mcu_schematic_build_guide.md),
[`h08` flashing](h08_rp2350_flashing.md),
[`h06` synchronization](h06_synchronization.md),
[trigger I/O walkthrough](h06_trigger_io_schematic_build_guide.md),
[`h04` IMU subsystem](h04_imu_subsystem.md),
[`s08` runtime configuration](../software/s08_runtime_configuration.md),
[firmware README](../../firmware/jtsmm/README.md).

<!-- docs-reviewed: 2026-12-17 -->
