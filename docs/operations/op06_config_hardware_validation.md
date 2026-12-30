<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# op06 — Checking a configuration on the hardware

These bench tests show that the recorder reads its configuration file correctly, rejects mistakes, and
applies the settings to the HAT. Run them after a change of the configuration schema, the firmware or the
recorder. They are not needed before a normal session.

## 1. Before you start

You need the Pi with the HAT and both cameras on the bench, and no electrodes on a person.

1. Log in to the Pi and activate the environment.

   ```bash
   ssh pi@jtsmm.local
   source ~/jtsmm/venv/bin/activate
   ```

2. Find the configuration file in use. The command prints its path.

   ```bash
   jtsmm config validate
   ```

3. Make a copy of this file. The tests change it, and you restore it at the end.

   ```bash
   cp <file> <file>.bak
   ```

The old environment variables `JTSMM_SETTLE_MS`, `JTSMM_STREAM_RESTART` and `JTSMM_NATIVE` override
settings and are deprecated. Make sure that they are not set.

Add these options to every `jtsmm record` below. Without them the template tracks tags, walks through the
protocol, and stops because no electrodes are connected.

```bash
--no-optical-track --no-use-experiment-plan --no-emg-check
```

## 2. The file is checked

| Test | Do | Expected |
|------|----|----------|
| H1 | `jtsmm config audit --strict` | ends without error |
| H1b | remove one required key, `jtsmm record --duration 5` | stops with `missing required key: ...` before the recording |
| H1c | add `host.unknown_key: 1`, `jtsmm config validate` | stops with `unknown key not in schema` |
| H2 | restore the file, `jtsmm config validate` | prints `OK` |

## 3. The settings are applied

Change one value per test, run the command and compare.

| Test | Change | Run | Expected |
|------|--------|-----|----------|
| H3 | `host.capture.settle_ms: 300` | `jtsmm record --duration 20` | recording succeeds |
| H4 | `mcu.emg.default_gain: 8` | `jtsmm config apply`, `jtsmm record --duration 10` | gain in `/meta/mcu_config_json` is 8 |
| H5 | `host.viewer.enabled: true` | open the viewer on the laptop during H4 | live curves |
| H7 | trigger rate in both places | `jtsmm record --duration 30`, `jtsmm doctor` | integrity check and doctor pass |
| H8 | `host.emg_check.leadoff.duration_s: 3` | `jtsmm emg check` | contact test takes about 3 s |
| H9 | `session.subject_id` and `session.protocol` | `jtsmm record --duration 10` | both values in `/meta` |

The two places of the trigger rate are `mcu.trigger.rate_hz` and
`host.cameras.list[].trigger.expect_rate_hz`.

## 4. The whole chain

Test H6 runs the bench script. It checks firmware, sensors and streams, records for 10 s, and runs the strict
integrity check and the strict audit. Both IMUs must be connected. It passed when the last line is
`=== bench-hw PASS ===`.

```bash
JTSMM_HW_REQUIRED=1 JTSMM_SKIP_FLASH=1 ./scripts/hil/run_bench_hw.sh
```

Without `JTSMM_SKIP_FLASH=1`, the script first flashes the firmware you built, if there is one and the debug
probe is connected. The script numbers its own steps, and these numbers differ from the tests of this page.

## 5. Afterwards

Restore the configuration at the end and check it.

```bash
cp <file>.bak <file> && jtsmm config validate
```

If a test fails, look up the message in [`op03`](op03_troubleshooting.md).

## See also

- [`s08` configuration](../software/s08_runtime_configuration.md)
- [`op01` setup checklist](op01_setup_checklist.md)
- [Firmware bench tests](../../firmware/jtsmm/README.md)

<!-- docs-reviewed: 2026-12-30 -->
