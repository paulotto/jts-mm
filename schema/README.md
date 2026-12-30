<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: MIT
-->

# schema/

The configuration contract shared by the recorder software and the firmware. Every runtime
configuration key of JTS-MM is defined here once.

## Contents

```
schema/v1/
├── jtsmm.schema.json       JSON Schema, used for validation
├── jtsmm.schema.yaml       field documentation and defaults, for people
├── mcu_config.h.in         C struct template (optional code generation)
├── config_coverage.yaml    every tunable key and where it is consumed
├── optical.schema.yaml     field outline of software/optical/etc/optical.yaml
├── golden/                 mcu_apply_template.json (MCU apply payload), frames.json
└── profiles/               composable profile fragments
    ├── platform_default.yaml
    ├── emg_acquisition.yaml
    ├── imu_kinematics_default.yaml
    └── trigger_imx296_dual_csi.yaml
```

| Consumer | How it uses the schema |
|---|---|
| Recorder | `software/jtsmm/jtsmm/config/` loads the YAML and validates it against `jtsmm.schema.json`. The profile fragments are merged only by `jtsmm doctor imu-rates --preset`, never on load. |
| Firmware | `firmware/jtsmm/include/jtsmm/config.h` mirrors the MCU part as C structs, kept in sync by hand. `config_json.c` parses the apply payload. |
| Tests | `software/jtsmm/tests/test_config_json_roundtrip.py` and the firmware tests `test_config_apply*.c`, `test_config_json.c` check host and firmware against the files in `golden/`. A schema key without an entry in `config_coverage.yaml` fails the coverage test. |

## How to use

The operator template is [`software/jtsmm/etc/jtsmm.yaml`](../software/jtsmm/etc/jtsmm.yaml).
Which file a command loads, and the recommended own copy `~/jtsmm.yaml` with `JTSMM_CONFIG` set
in `~/.bashrc`, are described in
[`s08`](../docs/software/s08_runtime_configuration.md#which-file-is-loaded).

```bash
jtsmm config init                     # write ~/jtsmm.yaml from the template
jtsmm config validate                 # strict check, prints the file it loaded
```

A regular (non-editable) install cannot see this directory. The build hook of
`software/jtsmm/setup.py` therefore copies `schema/v1/` and the template into `jtsmm/_data/`.
The loader prefers the checkout copy. Nothing under `_data/` is committed.

## See also

Up: [repository overview](../README.md). Keys and profiles:
[`s08` runtime configuration](../docs/software/s08_runtime_configuration.md). Recorder:
[`software/jtsmm/`](../software/jtsmm/README.md). Firmware:
[`firmware/jtsmm/`](../firmware/jtsmm/README.md).

<!-- docs-reviewed: 2026-12-17 -->
