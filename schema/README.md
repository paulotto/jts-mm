<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# schema/

This folder defines the settings file of JTS-MM. The recorder and the firmware both follow it, so a key
means the same on both sides. To change a setting you do not need this folder, only
[`s08`](../docs/software/s08_runtime_configuration.md), which explains every key.

## Contents

| File in `schema/v1/` | Content |
|---|---|
| `jtsmm.schema.json` | allowed keys and values, used by the check |
| `jtsmm.schema.yaml` | the same with explanations and defaults, for people |
| `config_coverage.yaml` | where each key is used. The tests need an entry for every key |
| `optical.schema.yaml` | outline of `software/optical/etc/optical.yaml` |
| `mcu_config.h.in` | template for C code, optional |
| `golden/` | example data that recorder and firmware must both read correctly |
| `profiles/` | presets, used only by `jtsmm doctor imu-rates --preset` |

| Used by | Where |
|---|---|
| recorder | [`software/jtsmm/jtsmm/config/`](../software/jtsmm/jtsmm/config/) checks the file against the schema |
| firmware | [`config.h`](../firmware/jtsmm/include/jtsmm/config.h) and `config_json.c`, kept equal by hand |
| tests | `test_config_json_roundtrip.py` and the firmware tests `test_config_*` |

## How to use

```bash
jtsmm config init                     # write ~/jtsmm.yaml from the template
jtsmm config validate                 # check, prints the file it loaded
```

The template is [`jtsmm.yaml`](../software/jtsmm/etc/jtsmm.yaml). Which file a command loads is explained in
[`s08`](../docs/software/s08_runtime_configuration.md#which-file-is-loaded).

**To add a key**, enter it in the schema, in `config_coverage.yaml` and in the template. If the HAT needs it,
add it to the firmware too. Then run `python scripts/sync_config_template.py --check`.

A normal installation without a checkout carries a copy of the schema and the template inside the package.

## See also

Up: [repository overview](../README.md). Recorder: [`software/jtsmm/`](../software/jtsmm/README.md).
Firmware: [`firmware/jtsmm/`](../firmware/jtsmm/README.md).

<!-- docs-reviewed: 2026-12-30 -->
