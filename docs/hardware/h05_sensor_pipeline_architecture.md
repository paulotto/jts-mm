<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# h05 — Sensor pipeline: dual core, DMA and USB (design note)

How a sample gets from an electrode or an IMU to `session.h5`. The page covers the split between
the two cores, the DMA engines, the lock-free rings, the two USB pipes and the back-pressure policy
that keeps sEMG and both IMUs streaming together. Read it before you change the firmware loops,
the rings or the host capture. Pin map, record format and commands are in
[`h05_microcontroller_firmware.md`](h05_microcontroller_firmware.md).

## At a glance

| Item | As built |
|------|----------|
| Cores | sensor core (physical core 1) writes the sEMG and IMU records. Comms core (physical core 0) writes the trigger, LED-flash and button events and is the only reader of the rings. No RTOS |
| sEMG read | /DRDY polled 12 times per sensor-loop pass, SPI0 DMA of 28 bytes (about 56 µs at 4 MHz) |
| IMU read | INT edge latched, I2C DMA on I2C0 (jaw) and I2C1 through `U_MUX1` channel 0 (head) |
| Rings | four rings with one reader each. sEMG 2048 slots (about 0.5 s at 4 kHz), IMU 64 each, events 32 |
| USB | binary records on vendor bulk IN 0x83, text on CDC. About 220 kB/s of the about 1 MB/s of USB Full Speed |
| Back-pressure | IMU and events are drained before sEMG, and the last 8192 B of the TX FIFO are closed to sEMG |
| Host | native C++/libusb bulk capture for every real recording |

## 1. Glossary

| Term | Meaning in this system |
|------|------------------------|
| `t_master_us` | The master clock. The 64-bit hardware timer of the RP2350A in microseconds since boot. Every record carries it |
| DRDY | Data-ready. The ADS1299 (sEMG front end) pulls /DRDY low when a new 8-channel sample is ready. It paces the sEMG |
| SHTP | Sensor Hub Transport Protocol, the packet format of the BNO085 on I2C. Each report arrives as one SHTP packet |
| INT | The BNO085 /INT line, low when a packet is ready. It paces the IMU reads |
| DMA | Direct memory access. A hardware engine that moves bytes between a peripheral and RAM without the CPU |
| DREQ | Data request, the handshake that paces a DMA transfer from the peripheral side |
| SPSC ring | Single-producer, single-consumer ring buffer. One writer and one reader, so it needs memory barriers but no lock |
| CDC | USB Communications Device Class, a virtual serial port (`/dev/ttyACM0`). Carries text |
| Vendor bulk | A raw USB bulk endpoint on a vendor-specific interface. Carries the binary records |
| `missed_drdy` | Counter of sEMG conversions the sensor core could not read. Real sample loss. Healthy is about 0 per second |
| ring drop | Counter (`emg_drops`, `imu_*_drops`) of records refused because a ring was full. The comms core did not drain fast enough |
| `tx_drop` | Counter of frames lost at the USB boundary. The host did not read the bulk pipe fast enough, or no host was attached |

The three loss counters answer three questions. `missed_drdy` means the sensor core could not read
the chip, a ring drop means the comms core did not drain, and `tx_drop` means the host did not
read. A bad bench run is diagnosed by asking which counter moved.

## 2. End-to-end data flow

```mermaid
flowchart LR
  subgraph mcu [RP2350 - jtsmm HAT]
    direction LR
    ads[ADS1299 EMG] -- DRDY + SPI0 --> sdma[SPI DMA 27 B]
    bno1[BNO085 MTA] -- INT + I2C0 --> idma[I2C DMA SHTP]
    bno2[BNO085 CRA] -- INT + I2C1 via U_MUX1 --> idma
    pio[PIO trigger_gen] --> ev[TRIGGER_EVENT]
    sdma --> sc[[sensor core - producer]]
    idma --> sc
    ev -- push on comms core --> rings
    sc -- push --> rings[("SPSC rings<br/>EMG / IMU_MTA / IMU_CRA / EVENTS")]
    rings -- pop --> cc[[comms core - consumer]]
    cc -- framed records --> bulkep[USB vendor bulk IN 0x83]
    cdcep[USB CDC] -. text + commands .- cc
  end
  bulkep -- 0x55AA frames --> host[Host: native bulk capture -> parser -> HDF5]
  cdcep -. pyserial .- host
  host --> disk[(session.h5)]
```

One sEMG sample on its way:

1. The ADS1299 finishes a conversion and pulls /DRDY low.
2. The sensor core sees the edge, takes `t_master_us` and starts an SPI DMA read of the RDATA
   command and 27 bytes (3 status bytes, 8 channels of 24 bit).
3. When the DMA is done, the sensor core wraps the bytes in an `EMG_BLOCK` record and pushes it
   into the sEMG ring.
4. The comms core pops the record, frames it (`0x55 0xAA … CRC16`) and writes it to the vendor
   bulk IN endpoint.
5. On the Pi the native capture drains the bulk pipe, checks the CRC, decodes the payload and the
   writer appends it to `/emg` in `session.h5`.

IMU reports take the same path over I2C. Trigger events start in a PIO state machine, and the
comms core pushes them into the event ring from the PIO interrupt. All share the rings and the
bulk pipe.

## 3. Dual-core model (and the core-naming trap)

The firmware runs one super-loop per physical core and no RTOS:

| Role | Source file | Physical core | Does | Never does |
|------|-------------|---------------|------|------------|
| Sensor core (producer) | [`src/app/sensor_core.c`](../../firmware/jtsmm/src/app/sensor_core.c) | core 1 | ADS1299 SPI, IMU I2C. Only writer of the sEMG and IMU rings | touch USB, block on I/O |
| Comms core (consumer) | [`src/app/comms_core.c`](../../firmware/jtsmm/src/app/comms_core.c) | core 0 | USB (bulk and CDC), commands, configuration, panel, heartbeat, trigger and LED-flash interrupts. Only writer of the event ring, only reader of all rings | touch the sensor buses while they stream |

### Physical-core mapping

The file names give the role, not the core number. The Pico SDK fixes the mapping:

| Role | Entry | `get_core_num()` | SDK name |
|------|-------|------------------|----------|
| Sensor producer | `sensor_core_entry`, started by `multicore_launch_core1()` | 1 | core 1 (launched core) |
| Comms consumer | `comms_core_main`, called from `main()` | 0 | core 0 (boot core) |

`main()` always runs on core 0 and `multicore_launch_core1()` always starts core 1. The files were
renamed from `core0.c` and `core1.c` so that the name matches the role. The SDK calls keep their
numbers.

### Sensor core loop

```c
// firmware/jtsmm/src/app/sensor_core.c, simplified
void sensor_core_poll(void) {
    for (unsigned i = 0; i < 12u; i++) { spi_dma_service(); ads1299_drdy_service(); }  // sEMG first
    imu_stream_poll_service(); i2c_dma_service();                                       // then IMU
    /* lead-off status once per second, only when the SPI DMA is idle */
}
```

sEMG is served twelve times per pass before the IMUs because of its higher rate. Nothing blocks.
Each `*_service()` call either advances a DMA state machine or returns.

### Comms core loop

Each pass pumps USB (`tud_task()`), drains the rings twice and handles one CDC command or one
configuration step. Once per second it sends `HEARTBEAT` and `STATS` and runs the sensor watchdog
(§6).

### Inter-core hand-off

The rings are the only shared mutable state on the hot path. Each sEMG and IMU ring has one
producer on the sensor core and one consumer on the comms core, so a data memory barrier
(`__dmb()`) around the head and tail updates replaces a mutex (§4). The event ring stays on the
comms core. The trigger and LED-flash interrupts and the panel button write it, and the drain
reads it. `ringbuf_push()` masks interrupts around the slot copy of an event, so an interrupt
cannot overwrite a slot that the main loop is still writing.

## 4. SPSC rings

The rings are in [`src/runtime/ringbuf.c`](../../firmware/jtsmm/src/runtime/ringbuf.c). Each has
its own backing store. The depth is set by `mcu.platform.buffers` in bytes and divided by the slot
size. The CPU copies records into and out of the slots (`memcpy`), no DMA is involved.

| Ring | Slots (template) | Slot size | Why this depth |
|------|------------------|-----------|----------------|
| `RING_EMG` | 2048 | 48 B | High volume (4 kHz). About 0.5 s at 4 kHz absorbs host stalls. Open USB before `ads_start`, because a libusb start of about 1.5 s would overflow it |
| `RING_IMU_MTA` | 64 | 256 B | about 355 Hz, drains quickly |
| `RING_IMU_CRA` | 64 | 256 B | the same |
| `RING_EVENTS` | 32 (store for 64) | 256 B | triggers (40 Hz in the recordings), LED-flash and button events |

A slot holds an 11-byte header (`t_master_us`, length, type) and the payload, rounded up to a
multiple of 8 bytes. sEMG records have 31-byte payloads, so the sEMG ring uses 48-byte slots for
payloads up to 32 bytes. A longer record is refused and counted as a drop. The other rings keep
256-byte slots for payloads up to 240 bytes. The backing stores take 2048 × 48 B + 3 × 64 × 256 B,
about 144 KB of the 520 KB SRAM. The consumer reads a slot through the view of `ringbuf_peek()`.

Earlier versions used one array of full 264-byte slots for every ring. The sEMG ring then held only
248 records (124 ms at 2 kHz). With compact slots it overflows only after about 1.2 s without a USB
reader at 2 kHz (measured on the HAT, 2026-09-25).

**Lock-free correctness.** `push` writes the slot, issues `__dmb()`, then advances `head`. `pop`
reads the slot, issues `__dmb()`, then advances `tail`. The consumer therefore never sees a new
`head` before the slot data behind it is written. A ring of N slots holds N − 1 records, because one
slot stays empty to tell full from empty.

## 5. USB composite device: two pipes, one cable

The firmware enumerates as a composite device with a CDC and a vendor interface
([`src/platform/usb/`](../../firmware/jtsmm/src/platform/usb/)):

| Pipe | Interface | Endpoints | Carries | Host side |
|------|-----------|-----------|---------|-----------|
| CDC (serial) | 0 and 1 | 0x81 notify, 0x02 out, 0x82 in | text: `config apply`, `info`, log lines, replies | `pyserial` (`/dev/ttyACM0`, udev name `/dev/jtsmm_hat`) |
| Vendor bulk | 2 | bulk IN 0x83 (OUT 0x03 unused by the host) | every framed `0x55 0xAA` record | native libusb capture |

**Why text and binary are split.** In the bring-up firmware both shared one CDC pipe. A log line in
the middle of the binary stream forced the parser to resync and usually cost a frame. On its own
bulk endpoint the record stream never contains text, and the host can pull large batches (16 KB
reads) per transfer.

The RP2350 USB is Full Speed only (12 Mbit/s, about 1 MB/s in practice). 4 kHz sEMG and two IMUs
use about 220 kB/s. The ceiling is one of the limits on higher sEMG rates (§8).

The frame is `0x55 0xAA`, `TYPE`, `LEN`, 8-byte `t_master_us`, up to 240 bytes of payload and a
CRC-16/CCITT (0x1021, initial 0xFFFF) over everything after the sync word. The full format and the
record types are in [`h05_microcontroller_firmware.md` §3](h05_microcontroller_firmware.md#3-usb-protocol),
the code in [`records.h`](../../firmware/jtsmm/include/jtsmm/records.h) and
[`records.py`](../../software/jtsmm/jtsmm/protocol/records.py). The firmware tests share the CRC and
framing constants with the host so the two cannot drift.

## 6. Concurrency, DMA, and back-pressure

### What runs where

| Work | Mechanism | Engine |
|------|-----------|--------|
| sEMG sample read | asynchronous SPI DMA (dummy TX bytes, 27 B RX paced by DREQ) | SPI0 DMA, started by the sensor core |
| IMU SHTP read | non-blocking I2C DMA | I2C0 / I2C1 DMA, started by the sensor core |
| Camera trigger | PIO state machine | PIO, runs on its own |
| Ring drain and USB TX | polled loop | comms core |
| Commands and configuration | polled loop | comms core |

The sEMG and both IMU transfers overlap because they run on separate DMA channels and buses. The
sensor core only starts and polls them. Watchdogs abort stuck transfers so one bad read cannot
stall a stream. The SPI limit is 2 ms (`SPI_DMA_WEDGE_US`). The I2C limit is max(8 ms, 2 × wire
time + 2 ms) per transfer (`i2c_xfer_timeout_us`). At 400 kHz the 8 ms floor applies to
reads of up to about 130 bytes.

### The back-pressure policy (the important part)

When the host does not read the bulk pipe fast enough, the vendor TX FIFO fills and something has
to give. The rule is that sEMG yields first and IMU and triggers are protected. Two mechanisms in
[`host_link.c`](../../firmware/jtsmm/src/runtime/host_link.c) enforce it:

1. **Drain order.** `host_link_drain()` serves the rings in the order IMU MTA, IMU CRA, events,
   sEMG. The ring drained first gets FIFO space under pressure.
2. **FIFO reserve.** `HOST_LINK_CRITICAL_RESERVE` keeps the last 8192 B of the TX FIFO closed to
   `EMG_BLOCK` frames. IMU, trigger and stats frames may use the whole FIFO. So sEMG backs off while
   there is still room for the IMU streams.

A ring record is taken only when the FIFO can hold it. Otherwise it stays in the ring, and the deep
sEMG ring absorbs the stall. Loss happens only when a ring overflows (`*_drops` in `STATS`, counted
by the producer). `tx_drops` (split into `tx_drops_emg`, `tx_drops_imu`, `tx_drops_other`) counts
frames lost at the USB boundary. These are direct sends (logs, acks, stats) without FIFO space and
ring records discarded while no host is attached.

### Host read path (native)

Every real recording uses the C++/libusb asynchronous bulk capture
([`software/jtsmm/native/`](../../software/jtsmm/native/)) and fails without that build. The Python
`BulkReader` is for `--mock` and tests only. The file is written by the native HDF5 writer, except
when optical tracking, a CT calibration or an experiment plan is active. Then the Python
`Hdf5Writer` writes the same layout. With the template (optical tracking and the experiment plan
on), that is the Python writer.

### Integrity limits (`jtsmm integrity check --strict`)

Thresholds from `integrity.thresholds` in [`jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml) and
the fixed tolerances in [`integrity/checker.py`](../../software/jtsmm/jtsmm/integrity/checker.py):

| Stream | Limit | Note |
|--------|-------|------|
| sEMG loss | warning above 0.05 %, error above 0.5 % | exact from `/emg/seq` |
| sEMG gaps | warning above 2.5 periods, error above 4 periods | |
| sEMG `missed_drdy` | warning above 0.1 %, error above 2 % | |
| IMU loss (ring drops and sequence gaps) | error above 0.5 % | per IMU |
| IMU orientation rate | warning when more than 12 % off the requested rate | the BNO085 delivers about 355 Hz at 390 Hz requested ([firmware §12.1](h05_microcontroller_firmware.md#121-backward-imu-stamps-known-limitation-edge-latch-fixed-in-firmware-120)) |
| Optical `/optical` (when tracking) | lock, SE(3), drops | host only, [`s02` §8.5](../software/s02_data_pipeline.md) |

### Sensor-health watchdog

Once per second the comms core computes the change of `missed_drdy`. If it stays above a threshold
for several seconds, the firmware latches the fault LED and sends one `LOG`
(`watchdog: sustained missed_drdy`). When the rate recovers it clears the fault and logs that too.
If an IMU slot's push count stays unchanged for 3 s while it streams, the comms core calls
`imu_slot_recover()` (I2C DMA abort, SHTP soft reset, reports re-enabled). An `ads_start` from idle
calls `host_link_reset_tx_stats()`, so the `tx_drops` counters belong to one capture
(`usb_tx_bytes` keeps counting since boot). These watchdogs only report and recover. The streams
keep running.

## 7. Bench expectations (measured at sign-off)

Populated HAT (both IMUs, no electrodes), CDC and vendor bulk on `J_USB1`,
`scripts/hil/run_bench_hw.sh`, at the former default of 2 kHz sEMG:

| Metric | 2 kHz sEMG and two IMUs | Notes |
|--------|-------------------------|-------|
| sEMG blocks per 10 s | about 19 k (about 1900 Hz) | `missed_drdy` about 0.2 % |
| Quaternions per IMU per 10 s | about 3.8 k | both IMUs |
| `integrity --strict` | clean (native backend) | also clean over a 60 s soak |
| Sensor loop rate | about 200 kHz | `sensor_loop_hz` in `STATS` |
| Comms loop rate | about 156 kHz | `comms_loop_hz` |

The orientation rate the BNO085 delivers depends on the requested rate and on the other reports.
The later rate sweep found 352–359 Hz delivered for 250–400 Hz requested with the accelerometer on
([firmware §12.1](h05_microcontroller_firmware.md#121-backward-imu-stamps-known-limitation-edge-latch-fixed-in-firmware-120)).

At 4 kHz (the default, on the Pi with both IMUs and both cameras) a 274 s take lost 8 samples
(0.0007 %), each after one read about 1.7 periods late (IMU work on the sensor core). The worst
sample step was 430 µs (period 250 µs). The same rig at 2 kHz lost 1 sample (at start-up), worst
step 657 µs.

At 1 kHz (override `sample_rate_sps` or the `bench` profile): about 9.5 k sEMG blocks per 10 s,
`missed_drdy` = 0.

`high_rate` uses the same rate and path as `acquisition` (4 kHz). The pure-Python host path showed
occasional sEMG gaps already at 2 kHz, which is why recordings require the native path.

## 8. Rate-selection guide

| sEMG rate | Profile | Use | Status |
|-----------|---------|-----|--------|
| 250–500 Hz | `bench` or override | low power, smoke tests | supported |
| 1000 Hz | override | comparison with older data | supported |
| 2 kHz | override | former default, twice the read margin | validated, strict-clean with the native host |
| 4 kHz | `acquisition` | default for masticatory recordings | default since 2026-09-25. 8 samples lost in 274 s with IMUs and cameras (§7) |
| 4 kHz | `high_rate` | same as `acquisition` today | same path |
| 4 kHz | `noise_characterization` | amplifier noise (lead-off off) | supported. The firmware rejects 8 and 16 kSPS |

### Why 4 kHz, and does more help?

4 kHz instead of 2 kHz is about the sinc³ decimation filter of the ADS1299, not the sEMG band. At
4 kSPS it is −0.7 dB at 500 Hz (−2.7 dB at 2 kSPS) and rejects the first alias by 51 dB (31 dB), at
the same in-band noise density (gain 6: 0.93 µVrms over 1048 Hz against 0.66 µVrms over 524 Hz).
The cost is twice the USB and file volume (about 180 kB/s sEMG, about 18 MB/min HDF5), half the
ring time (about 0.5 s) and a 250 µs read deadline.

More than 4 kHz does not help masticatory recordings. Surface sEMG energy lies in 20–450 Hz
([`s04`](../software/s04_emg_signal_processing.md)), so 1 kHz already satisfies Nyquist. Envelope,
MAV, RMS and onset (TKEO) features gain little above 1–2 kHz because muscle activation is slow
(tens of ms). At 2 kHz there are already 40 samples per 50 Hz mains cycle, enough for notch and
comb filters. Rates up to 16 kSPS help only for amplifier noise characterization.

### Theoretical ceilings by layer

| Layer | Practical maximum | Limit |
|-------|-------------------|-------|
| Physiology and DSP | 1–2 kHz | useful band 20–450 Hz |
| ADS1299 | 16 kSPS | rejected by the firmware (at most 4 kSPS) |
| SPI and RDATA framing at 4 MHz | about 4–8 kHz | a 28-byte frame takes about 56 µs, the period at 16 kHz is 62.5 µs |
| Sensor core | 4 kHz shown | `missed_drdy` about 0 at 1 kHz, about 0.2 % at 2 kHz, 8 samples in 274 s at 4 kHz with IMUs and cameras |
| USB Full Speed | about 8–12 kHz sEMG alone | about 45 B per frame times the rate approaches 1 MB/s |
| Host, native | 4 kHz default | production path, asynchronous libusb and C++ parser |
| Host, Python | about 2 kHz | `--mock` and tests only |

## 9. Where to look in the code

| Concern | File |
|---------|------|
| Sensor core loop, DMA kicks, launch | [`src/app/sensor_core.c`](../../firmware/jtsmm/src/app/sensor_core.c) |
| Comms core loop, heartbeat, watchdog | [`src/app/comms_core.c`](../../firmware/jtsmm/src/app/comms_core.c) |
| SPSC rings | [`src/runtime/ringbuf.c`](../../firmware/jtsmm/src/runtime/ringbuf.c) |
| Framing, drain order, FIFO reserve | [`src/runtime/host_link.c`](../../firmware/jtsmm/src/runtime/host_link.c) |
| Asynchronous SPI DMA | [`src/platform/spi_dma.c`](../../firmware/jtsmm/src/platform/spi_dma.c) |
| I2C DMA | [`src/platform/i2c_dma.c`](../../firmware/jtsmm/src/platform/i2c_dma.c) |
| USB descriptors and TinyUSB setup | [`src/platform/usb/`](../../firmware/jtsmm/src/platform/usb/), [`include/tusb_config.h`](../../firmware/jtsmm/include/tusb_config.h) |
| Host bulk reader and parser | [`software/jtsmm/native/`](../../software/jtsmm/native/), [`capture/usb_bulk.py`](../../software/jtsmm/jtsmm/capture/usb_bulk.py), [`protocol/frame.py`](../../software/jtsmm/jtsmm/protocol/frame.py) |

## See also

[`h05_microcontroller_firmware.md`](h05_microcontroller_firmware.md) (pin map, records, commands,
known issues), [`s02_data_pipeline.md`](../software/s02_data_pipeline.md) (host capture and HDF5
layout), [`01_architecture.md`](../01_architecture.md) (system block diagram).

<!-- docs-reviewed: 2026-12-17 -->
