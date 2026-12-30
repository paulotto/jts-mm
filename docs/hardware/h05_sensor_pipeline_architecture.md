<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# h05 — Sensor pipeline: dual core, DMA and USB (design note)

This page explains how a sample gets from an electrode or an IMU to the recording file
`session.h5`, and why no sample is lost or stamped late on the way. Read it before you change the
firmware loops, the buffers or the capture on the Pi, or when a recording reports dropped samples.
Pins, record format and commands are in the
[firmware reference](h05_microcontroller_firmware.md).

## At a glance

| Item | As built |
|------|----------|
| Cores | the sensor core reads sEMG and IMUs, the comms core talks to the Pi |
| Reads | direct memory access (DMA), without waiting |
| Between the cores | ring buffers. The sEMG ring holds about 0.5 s |
| To the Pi | USB Full Speed, about 220 kB/s of about 1 MB/s |
| When the Pi is too slow | sEMG waits first, IMUs and triggers go on |
| On the Pi | a C++ reader writes every record to the file |

## 1. The problem and the idea

At 4 kHz a new sEMG sample is ready every 250 µs, and it is lost if it is not read before the next
one. At the same time two IMUs deliver reports, the cameras need trigger pulses, and the Pi reads
USB data only when Linux lets it. If one of these had to wait for another, samples would be lost.

The pipeline separates the fast work from the slow work:

- One core does nothing but read sensors. It never touches USB.
- The other core sends the data. It may be slow for a moment without any harm.
- A buffer between them holds the data until the Pi has time.

| Term | Meaning |
|------|---------|
| `t_master_us` | the master clock, microseconds since the microcontroller started. Every record carries it |
| DRDY, INT | lines on which the ADS1299 (sEMG) and the BNO085 (IMU) signal that new data are ready |
| DMA | direct memory access. Hardware copies bytes between a sensor bus and memory without the core |
| Ring buffer | a fixed memory block that one side fills and the other side empties, over and over |
| PIO | programmable I/O. Small hardware programs that switch pins with exact timing |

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

1. The ADS1299 finishes a conversion and pulls DRDY low.
2. The sensor core sees the edge, takes `t_master_us` and starts a DMA read. It fetches 27 bytes, 3
   status bytes and 8 channels of 24 bit.
3. When the read is done, the sensor core puts the sample into the sEMG ring.
4. The comms core takes it out, adds the sync word and a checksum and sends it over USB.
5. The Pi checks the checksum and appends the sample to `/emg` in `session.h5`.

IMU reports take the same path over I2C. Trigger events start in the PIO program and enter their own
ring.

## 3. Dual-core model (and the core-naming trap)

Each core runs one endless loop. There is no operating system.

| Role | Physical core | Does | Never does |
|------|---------------|------|------------|
| Sensor core, [`sensor_core.c`](../../firmware/jtsmm/src/app/sensor_core.c) | core 1 | reads sEMG and IMUs, fills their rings | touch USB, wait for anything |
| Comms core, [`comms_core.c`](../../firmware/jtsmm/src/app/comms_core.c) | core 0 | USB, commands, panel, trigger events, empties all rings | touch the sensor buses while they stream |

The naming trap is that the sensor core does the first step but is core 1. The chip always starts on
core 0, and that core starts core 1. The files are therefore named after the role, not the number.

**Sensor core.** Each pass checks the sEMG twelve times and then the IMUs, because the sEMG has the
higher rate. Every check returns at once, either with a finished transfer or without.

```c
// sensor_core.c, simplified
for (unsigned i = 0; i < 12u; i++) { spi_dma_service(); ads1299_drdy_service(); }  // sEMG first
imu_stream_poll_service(); i2c_dma_service();                                       // then the IMUs
```

**Comms core.** Each pass serves USB, empties the rings and handles one command. Once per second it
sends `HEARTBEAT` and `STATS` and checks the health of the sensors (§6).

## 4. SPSC rings

SPSC means single producer, single consumer. Only one side ever writes a ring and only one side ever
reads it. Then no lock is needed, and no core can block the other.

The writer first stores the record and then moves the write position. A memory barrier (`__dmb()`)
keeps this order, so the reader never sees a position before the data behind it are complete. The
reader does the same with the read position. The interrupts and the main loop that write the event
ring all run on the comms core. Writing an event masks interrupts, so they cannot disturb each
other.

| Ring | Slots | Slot size | Holds |
|------|------------------|-----------|----------------|
| `RING_EMG` | 2048 | 48 B | about 0.5 s of sEMG at 4 kHz |
| `RING_IMU_MTA`, `RING_IMU_CRA` | 64 each | 256 B | orientation and acceleration of one IMU |
| `RING_EVENTS` | 32 | 256 B | triggers, LED flashes, buttons |

- The rings take about 144 KB of the 520 KB memory. Their size in bytes is set under
  `mcu.platform.buffers`.
- A slot holds an 11-byte header and the payload. A ring of N slots holds N − 1 records, because an
  empty slot tells full from empty.
- A full ring refuses the newest record and counts a drop.
- Open the USB connection before you start sEMG by hand. Opening it takes up to about 1.5 s, longer
  than the ring lasts. `jtsmm record` does this in the right order.

## 5. USB composite device: two pipes, one cable

The HAT shows up on the Pi as one USB device with two independent channels:

| Channel | Endpoints | Carries | On the Pi |
|------|-----------|---------|-----------|
| Serial port (CDC) | 0x81 notify, 0x02 out, 0x82 in | text: commands, replies, log lines | `/dev/jtsmm_hat` or `/dev/ttyACM0` |
| Vendor bulk | 0x83 in, 0x03 out (unused) | all binary records | C++ reader with libusb |

Text and data are separate because a log line in the middle of the binary stream would damage a
record. Without text in the stream the Pi can also fetch large blocks (16 KB) at once.

Each record travels in a frame with a sync word, type, length, time stamp and a CRC checksum. The
format is in the [firmware reference §3](h05_microcontroller_firmware.md#3-usb-protocol).

## 6. Concurrency, DMA, and back-pressure

### No transfer may block

The sEMG read and both IMU reads run at the same time on their own buses. The sensor core only starts
them and asks later whether they are done. A transfer that hangs is aborted, after 2 ms for sEMG and
after at least 8 ms for an IMU.

### What happens when the Pi is too slow

USB data pile up when the Pi does not fetch them in time. Then something has to wait, and the
firmware decides what. sEMG yields first, because its ring is deep and holds 0.5 s. The IMU and
trigger rings are drained first, and the last 8192 B of the USB buffer are closed to sEMG. The IMUs
and triggers so keep flowing while sEMG waits in its ring.

Data are lost only when a ring overflows. Three counters tell you where:

| Counter that rises | Meaning | Look at |
|--------------------|---------|---------|
| `missed_drdy` | the sensor core came too late for an sEMG sample | load on the sensor core, stuck IMU bus |
| `emg_drops`, `imu_*_drops` | a ring was full | the Pi or its USB did not keep up |
| `tx_drops` | a frame was lost at the USB boundary | nobody was reading, or a log line found no space |

What to do is in [`op03` §5b](../operations/op03_troubleshooting.md#5b-capture-drops--integrity---strict-failures).

### On the Pi

Every real recording uses the C++ reader in
[`software/jtsmm/native/`](../../software/jtsmm/native/) and stops if it was not built. A Python
reader exists for `--mock` and tests only. The file is written by the C++ writer, or by the Python
writer when optical tracking, a CT calibration or an experiment plan is active. Both write the same
layout.

### Limits checked after a recording

`jtsmm integrity check <session_dir> --strict` compares each recording with these limits. With
`--strict` a warning also fails the check.

| Stream | Warning | Error |
|--------|-------|------|
| sEMG samples lost | above 0.05 % | above 0.5 % |
| sEMG gap | above 2.5 sample periods | above 4 periods |
| sEMG `missed_drdy` | above 0.1 % | above 2 % |
| IMU samples lost, per IMU | | above 0.5 % |
| IMU orientation rate | more than 12 % off the request | |

About 355 Hz instead of the requested 390 Hz is normal for the BNO085
([firmware §12.1](h05_microcontroller_firmware.md#121-backward-imu-stamps-known-limitation-edge-latch-fixed-in-firmware-120)).
The limits can be changed under `integrity.thresholds` in
[`jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml). The checks of the optical tracking are in
[`s02`](../software/s02_data_pipeline.md).

### Sensor watchdog

Once per second the comms core checks whether sEMG samples are missed and whether both IMUs still
deliver. For lasting sEMG loss it lights the fault LED and sends a log line. An IMU that is silent
for 3 s is restarted. The other streams keep running.

## 7. Bench expectations (measured at sign-off)

These numbers are what a healthy rig reaches:

| Test | sEMG | Result |
|------|------|--------|
| 274 s on the Pi, both IMUs and both cameras | 4 kHz (default) | 8 samples lost (0.0007 %), largest step 430 µs |
| the same rig | 2 kHz | 1 sample lost, largest step 657 µs |
| 10 s on the bench, two IMUs, no electrodes | 2 kHz | about 19,000 blocks, `missed_drdy` about 0.2 % |
| 10 s on the bench | 1 kHz | about 9,500 blocks, `missed_drdy` 0 |

The sensor loop runs at about 200 kHz and the comms loop at about 156 kHz (`sensor_loop_hz` and
`comms_loop_hz` in `STATS`). `scripts/hil/run_bench_hw.sh` repeats the bench test.

## 8. Rate-selection guide

Use the default of 4 kHz for recordings.

| sEMG rate | Profile | Use |
|-----------|---------|-----|
| 4 kHz | `acquisition`, `high_rate` | recordings |
| 4 kHz | `noise_characterization` | amplifier noise, lead-off detection off |
| 2 kHz | override of `sample_rate_sps` | former default, twice the time to read a sample |
| 1 kHz | override | comparison with older data |
| 250 to 500 Hz | `bench` or override | quick tests |

The firmware rejects 8 and 16 kHz.

### Why 4 kHz, and does more help?

The energy of surface sEMG lies between about 20 and 450 Hz
([`s04`](../software/s04_emg_signal_processing.md)). By the sampling theorem 1 kHz would be enough to
represent it. The reason for 4 kHz is the digital filter inside the ADS1299. It
starts to damp the signal well below half the sampling rate. It also has to suppress interference
above that point, which would otherwise fold back into the sEMG band (aliasing).

| ADS1299 filter (sinc³) | 2 kHz | 4 kHz |
|------------------------|-------|-------|
| Signal at 500 Hz | −2.7 dB | −0.7 dB |
| Suppression of the first alias | 31 dB | 51 dB |
| Noise at gain 6 | 0.66 µVrms over 524 Hz | 0.93 µVrms over 1048 Hz, the same per hertz |

The price is twice the data (about 18 MB per minute in the file), half the time in the ring and a
read deadline of 250 µs. Higher rates bring nothing for chewing, because envelopes and onsets change
over tens of milliseconds.

### Limits of each layer

| Layer | Practical maximum | Limit |
|-------|-------------------|-------|
| Physiology | 1 to 2 kHz | useful band 20 to 450 Hz |
| ADS1299 | 16 kHz | the firmware allows at most 4 kHz |
| SPI at 4 MHz | about 4 to 8 kHz | one read takes about 56 µs |
| Sensor core | 4 kHz shown | §7 |
| USB Full Speed | about 8 to 12 kHz, sEMG alone | about 1 MB/s |
| Python reader | about 2 kHz | tests only |

## 9. Where it is in the code

| Topic | File |
|---------|------|
| Sensor core loop | [`src/app/sensor_core.c`](../../firmware/jtsmm/src/app/sensor_core.c) |
| Comms core loop, watchdog | [`src/app/comms_core.c`](../../firmware/jtsmm/src/app/comms_core.c) |
| Rings | [`src/runtime/ringbuf.c`](../../firmware/jtsmm/src/runtime/ringbuf.c) |
| Framing, drain order, USB reserve | [`src/runtime/host_link.c`](../../firmware/jtsmm/src/runtime/host_link.c) |
| DMA reads | [`spi_dma.c`](../../firmware/jtsmm/src/platform/spi_dma.c), [`i2c_dma.c`](../../firmware/jtsmm/src/platform/i2c_dma.c) |
| USB device | [`src/platform/usb/`](../../firmware/jtsmm/src/platform/usb/) |
| Reader on the Pi | [`software/jtsmm/native/`](../../software/jtsmm/native/) |
| Limits | [`integrity/checker.py`](../../software/jtsmm/jtsmm/integrity/checker.py) |

## See also

- [Firmware reference](h05_microcontroller_firmware.md), pins, records, commands, known issues
- [`h06` synchronization](h06_synchronization.md), one clock for all streams
- [`s02` data pipeline](../software/s02_data_pipeline.md), capture on the Pi and file layout
- [`01` architecture](../01_architecture.md), the whole system

<!-- docs-reviewed: 2026-12-30 -->
