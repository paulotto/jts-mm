<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# op06 — Checking a configuration on the hardware

Checks that the recorder configuration `jtsmm.yaml` is complete, strictly validated and applied
to the HAT, run on a Pi with the HAT on the bench. Run them after a change of the configuration
schema, the firmware or the recorder.

The steps below edit the configuration file in effect and restore it afterwards.
`jtsmm config validate` prints which file that is, and
[`s08`](../software/s08_runtime_configuration.md#which-file-is-loaded) describes how it is
chosen. Every `jtsmm record` in the table runs with
`--no-optical-track --no-use-experiment-plan --no-emg-check`, as the
[test recording](../../README.md#recorder-and-firmware) does. Without these options the template
tracks the tags, walks the protocol plan (the duration is then only a safety timeout) and stops
at the sEMG contact check when no electrodes are on the skin.

| Step | Command | Pass criteria |
|------|---------|---------------|
| H1 | `jtsmm config audit --strict` | exit 0 on the file in effect |
| H1b | Remove one required key from the file → `jtsmm record --duration 5` | fails with `missing required key: ...` before capture |
| H1c | Add `host.unknown_key: 1` → `jtsmm config validate` | fails with `unknown key not in schema` |
| H2 | `jtsmm config validate` | no hard errors |
| H3 | Change `host.capture.settle_ms: 300` → `jtsmm record --duration 20` | capture succeeds (timing observable in logs) |
| H4 | Change `mcu.emg.default_gain: 8` → `jtsmm config apply` → `jtsmm record --duration 10` | gain in HDF5 `/meta/mcu_config_json` matches |
| H5 | `host.viewer.enabled: true` + laptop browser | live plots during H4 |
| H6 | `scripts/hil/run_bench_hw.sh` + `JTSMM_HW_REQUIRED=1` | integrity pass |
| H7 | Change `mcu.trigger.rate_hz` + matching `host.cameras.list[].trigger.expect_rate_hz` → record 30s | `jtsmm doctor` + integrity pass |
| H8 | `host.emg_check.leadoff.duration_s: 3` → `jtsmm emg check` | leadoff phase ~3s |
| H9 | Set `session.subject_id` + `session.protocol` in YAML only → `jtsmm record --duration 10` | `/meta/subject_id` and `/meta/protocol` in HDF5 match YAML (no CLI flags) |

`scripts/hil/run_bench_hw.sh` runs **config audit --strict** before the optional soak capture.
The script numbers its own steps, so its H8 is this audit and not step H8 of the table.

Deprecated environment overrides (last resort only): `JTSMM_SETTLE_MS`, `JTSMM_STREAM_RESTART`,
`JTSMM_NATIVE`. `JTSMM_DATA_DIR` is a supported override of the session folder
([`s07` §2](../software/s07_visualization_storage.md#2-storage-layout-on-disk)).

## See also

[`s08` configuration](../software/s08_runtime_configuration.md), [`op01` setup checklist](op01_setup_checklist.md), [`firmware/jtsmm/README.md`](../../firmware/jtsmm/README.md) (bench verification).

<!-- docs-reviewed: 2026-12-17 -->
