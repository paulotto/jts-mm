<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# Firmware unit tests

These tests check the logic of the firmware on a normal computer. They need no board.

## How to use

You need CMake and a C compiler. Run from the repository root.

```bash
cmake -S firmware/jtsmm/tests -B firmware/jtsmm/tests/build
cmake --build firmware/jtsmm/tests/build
ctest --test-dir firmware/jtsmm/tests/build --output-on-failure
```

The last command ends with `100% tests passed`. `scripts/hil/run_bench.sh` runs these tests too.

## Contents

| Test | What it checks |
|---|---|
| `test_host_link_crc` | checksum of the records (CRC-16/CCITT-FALSE) |
| `test_host_link_tx` | order of sending, and counting of lost records when USB is full |
| `test_ringbuf` | ring buffers at their limits |
| `test_config_json`, `test_config_json_keys` | every setting is read, written back, and used or refused |
| `test_config_apply` | wrong settings leave the running ones untouched |
| `test_config_apply_drivers` | each setting reaches the right driver call |
| `test_ads1299_registers` | settings become the right registers of the sEMG converter |
| `test_trigger_timing`, `test_trigger_config` | trigger pulses, counting of pulses, presets |
| `test_imu_timing`, `test_imu_timing_off` | time stamps of the IMU samples, with and without the interrupt method |
| `test_imu_watchdog` | restart of a stalled IMU, up to 6 tries |
| `test_i2c_dma_abort` | errors on the IMU bus are not lost between the cores |
| `test_fix_A_*`, `test_fix_B_*` | corrected faults of the sEMG and the IMU part |

Tests use `CHECK` from `check.h` and never `assert()`. The build switches asserts off, so such a test would
always pass.

## Golden payload

The settings tests read
[`mcu_apply_template.json`](../../../schema/v1/golden/mcu_apply_template.json), which is made from the
template [`jtsmm.yaml`](../../../software/jtsmm/etc/jtsmm.yaml). Make it again after every change of the
template:

```bash
python scripts/sync_config_template.py --sync-mcu-golden
```

## See also

Up: [`firmware/jtsmm/`](../README.md). Record format:
[`h05` §5](../../../docs/hardware/h05_sensor_pipeline_architecture.md#5-usb-composite-device-two-pipes-one-cable).

<!-- docs-reviewed: 2026-12-30 -->
