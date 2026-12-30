<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# runtime/

Time base, ring buffers, the USB host link, the configuration apply and the bench command line.

| File | Role |
|---|---|
| `timebase.c` | the master clock `t_master_us` |
| `ringbuf.c` | single-producer, single-consumer rings between the cores |
| `host_link.c` | framing of the records for USB (with CRC) and the transmit policy |
| `usb_service.c` | TinyUSB init, poll and sleep, CDC text in and out |
| `config_apply.c`, `config_json.c`, `config_flash.c` | apply, parse and dump, and flash storage of the configuration |
| `capture_session.c` | start and stop of a capture |
| `cmd_parser.c` | the CDC bench commands |

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-17 -->
