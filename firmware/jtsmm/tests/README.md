<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# Firmware unit tests

Unit tests of the firmware, compiled for the host and run with ctest. They need no board.

```bash
cmake -S firmware/jtsmm/tests -B firmware/jtsmm/tests/build
cmake --build firmware/jtsmm/tests/build
ctest --test-dir firmware/jtsmm/tests/build --output-on-failure
```

Everything builds with `-DNDEBUG`. Tests use `CHECK` (`check.h`, or the harnesses of the
`test_fix_A_*` and `test_fix_B_*` tests) and never `assert()`, so no test can pass because an
assert compiled out.

## Contents

| Test | Covers |
|------|--------|
| `test_host_link_crc` | CRC-16/CCITT-FALSE (polynomial 0x1021, start 0xFFFF) golden vectors |
| `test_host_link_tx` | TX policy against a stubbed vendor FIFO (`stubs/tusb_stub.c`): frame golden, records stay queued when the FIFO is full, EMG reserve, per-stream drop counters |
| `test_ringbuf` | capacity edges, FIFO order across wraps, peek/consume |
| `test_config_json` | golden payload parse, lossless dump → parse of every field, strict values, fixed-value keys, report lists |
| `test_config_json_keys` | every leaf of the golden payload is dumped back and either takes effect or is refused |
| `test_config_apply` | apply state machine with recording stubs (`stubs/apply_stubs.c`): a bad config leaves the running one untouched |
| `test_config_apply_drivers` | config plumbing: golden payload + one mutation, sent as `config apply` through the real CDC parser → the driver call that applies it (recording stubs `stubs/rec_drivers.c`), stream commands and capture start honour the enables, two-apply sequences |
| `test_ads1299_registers` | register level: payload → `config_json` → `emg_config_apply` → the real `ads1299.c` on a fake SPI0 with an ADS1299 register model (`ads_stubs/fake_ads1299.c`), CONFIG1-4, LOFF, CHnSET, BIAS_SENSP/N, LOFF_SENSP/N per setting, e.g. `--bias-channels 1,2` → BIAS_SENSP/N 0x03 |
| `test_trigger_timing` / `test_trigger_config` | PIO templates, start validation, counting of the edges that one PIO interrupt stands for, defaults and profiles |
| `test_fix_A_*` / `test_fix_B_*` | ADS1299 and sEMG, and IMU and BNO085 (I2C, SHTP, stream, recovery, apply) |
| `test_imu_watchdog` | IMU stall watchdog: trips after 3 s without data, retries every 10 s up to 6 times, then reports give-up every 10 s. Data flowing or a stopped stream restores the attempts. A full ring buffer (nobody reads the data) is reported once and never triggers a recovery |
| `test_i2c_dma_abort` | the real `i2c_dma.c` on register/DMA stubs: the sensor core's abort path clears the I2C TX-abort flag only for its own DMA read, so a NACKed write of the other core is not reported as successful |
| `test_imu_timing` / `test_imu_timing_off` | IMU sample timestamps: INT-edge latch state machine, SH-2 base delta / delay / rebase decoding, per-report record times, the sensor-core poll path against fakes. `_off` is built with both `IMU_TS_USE_*` switches 0 (poll time everywhere) |

## Golden payload

`test_config_json*` and `test_config_apply*` load the golden MCU apply JSON generated from
[`software/jtsmm/etc/jtsmm.yaml`](../../../software/jtsmm/etc/jtsmm.yaml) via
`build_mcu_apply_payload()` ([`schema/v1/golden/mcu_apply_template.json`](../../../schema/v1/golden/mcu_apply_template.json)).
Regenerate it after template changes:

```bash
python scripts/sync_config_template.py --sync-mcu-golden
```

`scripts/hil/run_bench.sh` runs these tests as well.

## See also

Up: [`firmware/jtsmm/`](../README.md). Record framing:
[`h05` §5](../../../docs/hardware/h05_sensor_pipeline_architecture.md#5-usb-composite-device-two-pipes-one-cable).

<!-- docs-reviewed: 2026-12-17 -->
