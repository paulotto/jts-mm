<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# runtime/

This folder keeps the clock, passes the data to USB and handles settings and commands.

| File | Role |
|---|---|
| `timebase.c` | the master clock `t_master_us` |
| `ringbuf.c` | ring buffers between the two cores |
| `host_link.c` | packs the records with a checksum and decides what is sent first |
| `usb_service.c` | USB and the text commands |
| `config_apply.c`, `config_json.c`, `config_flash.c` | apply, read and store the settings |
| `capture_session.c` | start and stop of a capture |
| `cmd_parser.c` | the text commands |

## See also

Up: [`firmware/jtsmm/`](../../README.md). Build and tests: [Build](../../README.md#build),
[Tests](../../README.md#tests), [`tests/`](../../tests/README.md).

<!-- docs-reviewed: 2026-12-30 -->
