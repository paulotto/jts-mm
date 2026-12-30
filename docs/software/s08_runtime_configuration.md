<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s08 — Runtime configuration (schema v1)

Every setting of a JTS-MM recording comes from one YAML file. This page lists every key, its
default, the allowed values and who reads it. Other pages link here instead of repeating keys.

## At a glance

| Item | As built |
|------|----------|
| Template | [`software/jtsmm/etc/jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml), one file with every tunable key written out |
| File loaded | `--config PATH`, else `$JTSMM_CONFIG`, else the template in a checkout ([below](#which-file-is-loaded)) |
| Schema | [`schema/v1/jtsmm.schema.json`](../../schema/v1/jtsmm.schema.json), checked strictly on every load ([`strict.py`](../../software/jtsmm/jtsmm/config/strict.py)) |
| Cross checks | [`validate.py`](../../software/jtsmm/jtsmm/config/validate.py) |
| To the microcontroller | `config apply <JSON>` over USB ([`mcu_apply.py`](../../software/jtsmm/jtsmm/config/mcu_apply.py)), parsed by [`config_json.c`](../../firmware/jtsmm/src/runtime/config_json.c) |
| Stored in the session | the configuration with the CLI overrides applied as `jtsmm.yaml` and the given file as `jtsmm.operator.yaml` in the session folder ([`s07`](s07_visualization_storage.md) §2). The `config_hash` attribute of `/meta` is the SHA-256 of the applied configuration as canonical JSON ([`hash.py`](../../software/jtsmm/jtsmm/config/hash.py)), not of a file |
| Recorded values | sEMG 4000 SPS, gain 6, viewer mains removal `track`. IMUs game rotation vector 390 Hz requested (about 355 Hz delivered) and accelerometer 250 Hz, gyroscope and magnetometer off. Cameras 40 Hz, 12 ms trigger low time |

Precedence for a single value is CLI flag, then environment variable, then `jtsmm.yaml`, then
the fallback in the code.

## Which file is loaded

A command without `--config` takes the first of these that exists
([`loader.py`](../../software/jtsmm/jtsmm/config/loader.py) `default_config_path`):

1. `$JTSMM_CONFIG`, if that file exists.
2. In a repository checkout (editable install, as made by `scripts/install_pi.sh`),
   `software/jtsmm/etc/jtsmm.yaml`, the file under version control.
3. Only in a wheel install without a checkout: `~/jtsmm.yaml`, then `/etc/jtsmm.yaml`, then the
   packaged template with a one-line warning.

The installer writes `~/jtsmm.yaml`, and `jtsmm config init` copies the template there (or to
`$JTSMM_CONFIG`, or `--dest`). In a checkout that copy is **not** loaded unless `JTSMM_CONFIG`
points at it or the command gets `--config ~/jtsmm.yaml`.

**Recommended setup.** Keep the settings of your study in your own copy `~/jtsmm.yaml` and
leave the template in the checkout unchanged, so that `git pull` updates it cleanly. Make every
login on the Pi load the copy, once:

```bash
echo 'export JTSMM_CONFIG=~/jtsmm.yaml' >> ~/.bashrc   # read by every new SSH login
source ~/.bashrc
jtsmm config validate                                  # prints OK and the file it loaded
```

An `export` typed into one terminal holds only for that terminal. A new SSH login without the
line in `~/.bashrc` falls back to the template. The other pages assume this setup, so their
commands carry no `--config`. `jtsmm config validate` and `jtsmm config audit` print the path of
the file they loaded, which is the quick check at the start of a session
([`op01`](../operations/op01_setup_checklist.md) §1). Each take keeps the file it was given as
`jtsmm.operator.yaml` in its folder ([`s07`](s07_visualization_storage.md) §2).

After each `git pull`, compare the copy with the template
(`diff ~/jtsmm.yaml software/jtsmm/etc/jtsmm.yaml`) and carry new keys and changed defaults
over. Strict validation refuses a copy that lacks a new required key, but it accepts an outdated
value. An old copy with the `kinematics_default` IMU profile would have recorded without the
raw accelerometer ([`cv02` §7.2](../calibration_validation/cv02_imu_calibration.md)).

Relative paths in the file (`optical_config`, `ct_tip_calibration`, `imu_mounting_calibration`,
the recordings folders, `data_dir`) resolve against the checkout when their first part exists
there (`software/...`), else against the folder of the loaded file, never the working
directory. `~` is expanded.

## Load pipeline

```mermaid
flowchart LR
  YAML[jtsmm.yaml] --> Load[config.load]
  Load --> Strict[validate_strict]
  Strict --> Validate[validate_config]
  Validate --> Registry[config/registry.py]
  Registry --> Host[capture record view emg_check]
  Registry --> ApplyMCU["config apply JSON"]
  ApplyMCU --> FW[firmware/jtsmm RAM config]
  Validate --> Hash[config_hash SHA-256]
  Hash --> HDF5["/meta config_hash"]
```

Every `load()` and `apply_mcu()` checks strictly by default. The order is YAML parse, JSON
Schema, completeness of the required keys, rejection of unknown keys, then the cross checks of
`validate.py`. The cross checks run only when the schema passes, because they assume its types.
`host.schema.relaxed_unknown_keys: true` turns unknown keys into warnings.
`jtsmm config validate --no-strict` does the same and also skips completeness. Run
`jtsmm config validate` or `jtsmm config audit --strict` before a session
([`op06`](../operations/op06_config_hardware_validation.md)).

The microcontroller applies the blocks in the order `platform`, `emg`, `imu_mta`, `imu_cra`,
`trigger` (`config_apply.c`). It refuses the whole apply on a value it cannot honour, and the
host rejects the same values first. `mcu.platform` owns bus speeds, IRQ priorities and ring
sizes. The device blocks own chip settings only.

## Top-level keys

| Key | Sent to the MCU | Purpose |
|-----|-----------------|---------|
| `schema_version` | yes | must be `1` |
| `hat` | no | serial port, firmware version range |
| `mcu` | yes | blocks owned by the RP2350 |
| `host` | never | cameras, storage, capture and record tuning, integrity gates, viewer |
| `session` | no | duration, protocol plan, calibration files, `/meta` defaults |

## `jtsmm config` CLI

| Command | Purpose |
|---------|---------|
| `jtsmm config show` | print the loaded YAML after validation. `--mcu-json` prints only the MCU payload |
| `jtsmm config validate` | exit 1 on errors. `--no-strict` as above |
| `jtsmm config audit` | coverage report: `MISSING_YAML` (required key absent), `MISSING_WIRE` (no host consumer, or not in the MCU payload), `MISSING_FW` (key `config_json.c` does not parse), `DEFAULT` (optional key absent, fine). `--strict` exits 1 on any gap, `--json` for machines |
| `jtsmm config init` | copy the template to `$JTSMM_CONFIG` or `~/jtsmm.yaml` if missing. `--dest`, `--force` |
| `jtsmm config apply` | send the MCU blocks over USB. `--dry-run` prints the line, `--persist` also saves on the MCU |

CI gate: `python scripts/sync_config_template.py --check` (the template passes strict
validation and lists every schema key, live or commented out).

## Profiles are labels

`profile:` keys in `mcu.*` are labels. The host sends every value explicitly, including each IMU
slot's `reports` map. The firmware switches a block to `custom` as soon as it gets an explicit
EMG rate, trigger rate or report list. Changing only `profile:` therefore changes nothing. The
profile fragments in [`schema/v1/profiles/`](../../schema/v1/profiles/) and the presets in
[`catalog.py`](../../software/jtsmm/jtsmm/config/catalog.py) are merged only by
`jtsmm doctor imu-rates --preset` (`resolve_profiles`), never when a config is loaded.

The firmware's own presets matter only after a boot without a host apply. They match the host
presets except IMU `raw_only` (SH-2 default 100 Hz instead of 400 Hz). `datasheet_motion` has no
firmware preset. An enabled IMU slot must list 1 to 8 enabled reports, otherwise validation
fails, because the MCU would fall back to its own preset.

---

## `hat` (host link)

| Key | Type | Default | Notes |
|-----|------|---------|-------|
| `serial_port` | string | `/dev/jtsmm_hat` | udev symlink ([`s01`](s01_pi5_software_stack.md) §4) |
| `firmware_version` | string | `>=1.0.0,<2.0.0` | PEP 440 range. The preflight of `jtsmm doctor` and `jtsmm record` fails outside it |

---

## `mcu.platform`

Fragment for `--preset` only: [`platform_default.yaml`](../../schema/v1/profiles/platform_default.yaml).

| Key | Default | Allowed | Applied | Notes |
|-----|---------|---------|---------|-------|
| `profile` | `default` | `default`, `custom` | label | anything else is refused |
| `system.cpu_mhz` | 150 | 150 | fixed | no reclocking |
| `system.xosc_hz` | 12000000 (commented out) | 12000000 | fixed | board crystal, optional key |
| `spi0.hz` | 4000000 | 500000 to 4000000 | yes | sEMG stream SPI clock |
| `spi0.cfg_hz` | 500000 (commented out) | 100000 to 8000000 | yes | sEMG register-access SPI clock, optional key |
| `i2c.hz` | 400000 | 100000, 400000 | yes | both IMU buses |
| `pio.trigger.clock_hz` | 1000000 | 1000000 | fixed | one PIO tick is 1 µs |
| `buffers.emg_ring` | 98304 | bytes | yes | divided by the 48 B sEMG slot, capped at 2048 slots (0.5 s at 4 kHz). `config dump` multiplies back |
| `buffers.imu_ring` | 16384 | bytes | yes | per IMU slot, 256 B slots, capped at 64 |
| `buffers.event_ring` | 8192 | bytes | yes | 256 B slots (32), capped at 64 |
| `irq.emg` | 0 | 0 | fixed | sEMG is polled on core 1 |
| `irq.imu` | 1 | 1 | fixed | IMUs are polled on core 1 |
| `irq.trigger` | 2 | 0 to 3 | yes | trigger PIO IRQ priority |

"Fixed" means the firmware and `validate.py` refuse any other value.

---

## `mcu.emg`

Fragment for `--preset` only: [`emg_acquisition.yaml`](../../schema/v1/profiles/emg_acquisition.yaml).

| Key | Default | Allowed | Notes |
|-----|---------|---------|-------|
| `profile` | `acquisition` | see presets below | label |
| `enabled` | true (commented out) | bool | false = no sEMG stream (the host skips `ads_start`, the firmware refuses it) |
| `sample_rate_sps` | 4000 | 250, 500, 1000, 2000, 4000 | the firmware refuses higher rates. Why 4000 is below |
| `default_gain` | 6 | 1, 2, 4, 6, 8, 12, 24 | PGA gain of CH1 to CH6 ([`h03`](../hardware/h03_emg_frontend.md) §3) |
| `stream_channels` | 6 | 6 | every sEMG block carries 8 channels, nothing reads the key |
| `active_channels` | all six (commented out) | list of 1 to 6 | channels kept powered, the rest are powered down (sent as the `pd_channels` mask) |
| `bias.enabled` | true | bool | DRL drive |
| `bias.channels` | `active_channels`, else all six (commented out) | list of 1 to 6 | channels feeding the DRL average, must be among `active_channels` |
| `bias.ch7_readback` | false (commented out) | false | not implemented |
| `leadoff.enabled` | true | bool | lead-off detection available |
| `leadoff.during_recording` | true | bool | DC comparator stays on while recording and viewing ([`h03`](../hardware/h03_emg_frontend.md) §6). When false, the firmware switches the LOFF registers off and the viewer shows n/a |
| `leadoff.ac_tone` | false | bool | false = DC comparator, true = 31.25 Hz AC tone (31.2 Hz in the data sheet). Must stay false while `during_recording` is true (the tone lies in the sEMG band) |
| `leadoff.current_na` | 6 | 6, 24 | ADS1299 lead-off current. The µA settings saturate the PGA |
| `leadoff.probe_drl` | false (commented out) | bool | DRL saturation probe, set by `jtsmm emg check` itself |
| `test_signal.enabled` | false | bool | bench only, internal test signal |
| `test_signal.amplitude_mv` | 0 (commented out) | 0 | 0 = the ADS1299 default test signal |

`jtsmm emg impedance` and `jtsmm emg check` switch the AC tone on themselves, in their own
sessions, so they report a true AC impedance whatever is set here. No recording injects the
tone.

**Why 4000 SPS.** The sinc³ filter of the ADS1299 is down 0.7 dB at 500 Hz (2.7 dB at
2000 SPS) and rejects the first alias by 51 dB (31 dB), at the same in-band noise density. The
cost against 2000 SPS is twice the USB load and file size (about 18 MB per minute of sEMG), an
MCU ring of 0.5 s and a 250 µs read deadline per sample. Bench test on 2026-09-25 with both IMUs
and both cameras: 274 s, 8 samples lost (0.0007 %), largest sample step 430 µs.

**Overrides for one session.** `jtsmm record` and `jtsmm view` accept `--gain`,
`--bias-drive/--no-bias-drive`, `--bias-channels`, `--active-channels` and
`--leadoff/--no-leadoff` (`apply_emg_overrides` in
[`overrides.py`](../../software/jtsmm/jtsmm/config/overrides.py)), checked against the same
allowed values. Gain 6 is the production value, chosen over 24 for headroom against electrode
offset and motion artefacts on the DC-coupled front end ([`h03`](../hardware/h03_emg_frontend.md)
§3). Use `--gain 24` only for controlled low-motion takes. `--no-leadoff` gives a take free of
any injected current.

**Presets** (what `resolve_profiles` fills in):

| Profile | `sample_rate_sps` | Lead-off while recording | Use |
|---------|-------------------|--------------------------|-----|
| `acquisition` | 4000 | on (DC) | default for recordings |
| `high_rate` | 4000 | on (DC) | same as `acquisition` |
| `bench` | 250 | on (DC) | electrode check |
| `noise_characterization` | 4000 | off | amplifier noise floor |
| `custom` | explicit | explicit | |

Channel names (CH1 to CH8, written into every session): `masseter_r`, `temporalis_r`,
`digastric_r`, `digastric_l`, `masseter_l`, `temporalis_l`, `bias_debug`, `drl`
([`catalog.FULL_CHANNEL_NAMES`](../../software/jtsmm/jtsmm/config/catalog.py)).

---

## `mcu.imu_mta` / `mcu.imu_cra`

Two independent slots with the same keys. `imu_mta` is the IMU on the mandibular tracking array
(jaw), `imu_cra` the one on the cranial reference array (head). Fragment for `--preset` only:
[`imu_kinematics_default.yaml`](../../schema/v1/profiles/imu_kinematics_default.yaml).

| Key | Default | Notes |
|-----|---------|-------|
| `enabled` | true | false switches the slot off |
| `profile` | `kinematics_accel` | `fused_only`, `raw_only`, `kinematics_accel`, `kinematics_default`, `datasheet_motion`, `all`, `custom`. A label: the enabled `reports` run, and a mismatch warns |
| `fusion.primary` | `game_rotation_vector` | `game_rotation_vector`, `rotation_vector`, `geomagnetic_rotation_vector`, `gyro_integrated_rotation_vector`. Must name the one enabled fusion report |
| `fusion.rate_hz` | 390 | must equal that report's `rate_hz` |
| `sync.mode` | `int_driven` | `int_driven` or `emg_drdy_divisor` (below) |
| `sync.decimation_factor` | computed (commented out) | 1 to 255, `emg_drdy_divisor` only. Without it the firmware takes sEMG rate / IMU rate |
| `dynamic_calibration.accel`, `.gyro`, `.mag` | true | BNO085 motion-engine dynamic calibration, sent on every apply and after a reset. On in every recording so far, keep it for additions to that dataset. New studies calibrate, save with `imu_savecal` and set all three false ([`cv02` §7.2](../calibration_validation/cv02_imu_calibration.md)). A missing key means on |
| `reports.<name>.enabled` | see the template | the set the MCU runs, 1 to 8 per enabled slot |
| `reports.<name>.rate_hz` | per report | at most the catalog maximum (table below) |

**Why 390 Hz.** Alone, the game rotation vector tops out near 398 Hz, so a request of 390 Hz is
always met. Next to the 250 Hz accelerometer the sensor hub skips fusion slots. It then
delivers about 355 Hz (352 to 359 Hz) with mixed 2.5 and 5 ms intervals, and the accelerometer
232 to 244 Hz. Nothing is lost (no SH-2 sequence gaps), and the integrity check allows a fusion
report 12 % below its request (`IMU_RATE_TOL`). The dataset requested 390 Hz, so keep it for
additions to that dataset. For uniform 5 ms intervals in a new study, set `fusion.rate_hz` and
`reports.game_rotation_vector.rate_hz` to 200
([`h05`](../hardware/h05_microcontroller_firmware.md) §12.1).

**Sync modes** ([`h04`](../hardware/h04_imu_subsystem.md) §6.2):

| `sync.mode` | Firmware path | Constraint |
|-------------|---------------|------------|
| `int_driven` | BNO085 interrupt starts the I2C DMA read | default, any rate |
| `emg_drdy_divisor` | every Nth sEMG data-ready edge starts the read | sEMG rate must be a multiple of every enabled report rate |

### Reports

`mcu.imu_<slot>.reports` maps each BNO085 output to `{enabled, rate_hz}`. Each output can run at
its own rate. The firmware sends one tagged record per report, so the streams need not share a
rate. On `config apply` the firmware disables every report of the old set before it enables the
new one. Record layouts are in [`h05`](../hardware/h05_microcontroller_firmware.md) §3.2 and
[`s05`](s05_imu_processing.md) §1. Raw vectors are int16 Q-point counts, converted on the host
([`units.py`](../../software/jtsmm/jtsmm/imu/units.py)).

| Datasheet name | `reports` key | SH-2 id | Wire record | Host units | Max Hz |
|----------------|---------------|---------|-------------|-----------|--------|
| Accelerometer | `accelerometer` | 0x01 | `RAW` (int16 Q8) | m/s² | 500 |
| Gyroscope | `gyroscope` | 0x02 | `RAW` (int16 Q9) | rad/s | 400 |
| Magnetometer | `magnetometer` | 0x03 | `RAW` (int16 Q4) | µT | 100 |
| Linear acceleration | `linear_acceleration` | 0x04 | `LIN_ACCEL` (f32) | m/s² | 400 |
| Rotation vector | `rotation_vector` | 0x05 | `QUAT` (f32) | quaternion | 400 |
| Game rotation vector | `game_rotation_vector` | 0x08 | `QUAT` (f32) | quaternion | 400 |
| Geomagnetic rotation vector | `geomagnetic_rotation_vector` | 0x09 | `QUAT` (f32) | quaternion | 400 |
| Gyro-integrated rotation vector | `gyro_integrated_rotation_vector` | 0x2A | `QUAT` (f32) | quaternion | 1000, only under `profile: all` or `custom` |

The template also lists `gravity`, `raw_accelerometer`, `arvr_stabilized_rotation_vector` and
`arvr_stabilized_game_rotation_vector`, all disabled. The firmware does not implement them, so
validation rejects them when enabled.

**Presets** (`IMU_PROFILE_REPORTS`). They fill the `reports` map only under
`jtsmm doctor imu-rates --preset`. In a loaded configuration the preset name is a label, and a
`reports` map that differs from it gets a warning ([Profiles are labels](#profiles-are-labels)).

| Preset | Reports (Hz requested) | Use |
|--------|------------------------|-----|
| `kinematics_accel` | game rotation vector 390, accelerometer 250 | default. The accelerometer keeps gravity, so the analysis chooses the orientation for removing it instead of the BNO085's own tilt estimate (error about 2.5°, about 0.4 m/s²). Which step uses which orientation: [`s05`](s05_imu_processing.md) §3.1 |
| `kinematics_default` | game rotation vector 390, linear acceleration 250 (about 350 and 220 delivered) | live translation estimate in the viewer without optical tracking |
| `fused_only` | the `fusion.primary` quaternion at `fusion.rate_hz` | orientation only, lowest bus load |
| `raw_only` | accelerometer 400, gyroscope 400 (magnetometer listed, off) | offline fusion of raw data |
| `datasheet_motion` | accelerometer 400, gyroscope 400, magnetometer 100, linear acceleration 200, no fusion | host only |
| `all` | accelerometer, gyroscope, magnetometer, linear acceleration at catalog rates, plus the `fusion.primary` quaternion | debugging |
| `custom` | the explicit `reports` map | anything else |

**Throughput per sensor.** The two IMUs sit on separate I2C buses (400 kHz each) and do not
compete. Alone, each report reaches its maximum (game rotation vector about 398, gyroscope about
399, accelerometer about 500, magnetometer 100 Hz). Combined, the hub favours the fusion report
and rounds every report to its own interval, at about 740 reports/s in total (not verified
here). Both kinematics presets therefore ask for their 3-axis acceleration report
(accelerometer or linear acceleration) at 250 Hz (4 ms). At 200 Hz (5 ms) linear acceleration
collapses to about 120 Hz next to the fusion report. Adding the gyroscope at
400 Hz throttles all three to about 331, 331 and 79 Hz.

**Measured rates.** `jtsmm doctor imu-rates` applies a preset (`--preset`, `--slot`), records,
and reports measured against requested rates and losses per stream
([`s05`](s05_imu_processing.md) §1). Offline: `python -m jtsmm.tools.imu_rate_report session.h5`.
A pass means only that the request was delivered. `--sweep` requests the one non-fusion report
(or `--sweep-report NAME`) at several rates (`--sweep-rates`, default 100 to 500 Hz) and marks
the best request that keeps the fusion report at 85 % or more of its request
(`--min-fusion-hz`) without losses. A rate below the granted one without SH-2 sequence gaps is
the sensor's choice. Gaps mean reports lost between the BNO085 and the MCU. `--report` keeps the
full `imu_status` per case, `--no-emg` runs without sEMG load. The last request stays applied
until the next `config apply`, which every `jtsmm record` does.

---

## `mcu.trigger`

Fragment for `--preset` only (the firmware boot preset, 30 Hz and 12 ms):
[`trigger_imx296_dual_csi.yaml`](../../schema/v1/profiles/trigger_imx296_dual_csi.yaml).
Timing and wiring of the trigger are in [`h06`](../hardware/h06_synchronization.md) §3.

| Key | Default | Allowed | Notes |
|-----|---------|---------|-------|
| `enabled` | true | bool | false is an error while cameras use `trigger.source: mcu` |
| `profile` | `imx296_dual_csi` | `imx296_dual_csi`, `imx296_high_fps`, `bench_scope`, `track_a_led`, `custom` | label ([`h06`](../hardware/h06_synchronization.md) §3.4) |
| `rate_hz` | 40 | 1 to 200 | must equal every `host.cameras.list[].trigger.expect_rate_hz`. 40 Hz in every recording |
| `pulse.width_us` | 12000 | 1 to period − 1 (period = 1e6 / `rate_hz`) | IMX296 low time, sets the exposure |
| `pulse.polarity` | `imx296_fast` | `imx296_fast`, `active_high` | check with a scope ([`h06`](../hardware/h06_synchronization.md) §3.5) |
| `outputs.csi1`, `.csi2`, `.scope` | true | true | hard-wired fan-out, the firmware refuses false |
| `outputs.sync_led` | false | false | the trigger never drives the sync LED |
| `start_on` | `stream_start` | `stream_start` | not sent to the MCU. `jtsmm record` starts the trigger once the cameras stream |

Firmware presets: `imx296_dual_csi` 30 Hz / 12 ms, `imx296_high_fps` 100 Hz / 2 ms,
`bench_scope` 10 Hz / 1 ms, `track_a_led` 30 Hz / 200 µs. The host copy of `bench_scope` in
`catalog.py` also sets `outputs.csi1` and `.csi2` false, which validation and the firmware
refuse. It works only when the outputs are given explicitly as true, which the template does
and which overrides the preset.

The exposure must fit the pulse (IMX296 fast trigger margin):

```text
exposure_us ≤ pulse.width_us + 14.26
```

---

## `host` (Pi-only)

Never part of `config apply`.

### `host.cameras`

Applied by [`capture_cam.py`](../../software/jtsmm/jtsmm/capture/capture_cam.py) through
picamera2 controls during `jtsmm record`.

| Key | Default | Notes |
|-----|---------|-------|
| `track` | `B` | `B` = CSI cameras triggered by the HAT. `A` (webcams with LED sync) is not built |
| `marker_detector` | `apriltag` | fixed label with no reader. Tags are set in `software/optical/etc/optical.yaml` (ArUco `DICT_4X4_50`, [`s03`](s03_camera_pipeline.md)) |
| `list[].id` | `cam0`, `cam1` | HDF5 group name, unique |
| `list[].device` | `csi0`, `csi1` | picamera2 index (`csiN` or integer), unique |
| `list[].resolution` | `[1456, 1088]` | IMX296 full frame |
| `list[].format` | `YUV420` | also `RGB888`, `XBGR8888`, `BGR888` |
| `list[].buffer_count` | 6 | 2 to 16 picamera2 buffers. 6 is about 150 ms of slack at 40 Hz |
| `list[].exposure_us` | 12000 | `ExposureTime`. At most `pulse.width_us + 14.26` and below the frame period |
| `list[].gain` | 1.0 | `AnalogueGain`, 1 to 16 |
| `list[].ae_enable` | false | true warns, because auto exposure fights the trigger |
| `list[].awb_enable` | false | with false, `awb_gains` apply |
| `list[].awb_gains` | `[2.3, 2.3]` | `ColourGains` [red, blue] |
| `list[].sharpness` | 1.0 | 0 to 16 |
| `list[].brightness` | 0.0 | −1 to 1 |
| `list[].contrast` | 1.0 | 0 to 32 |
| `list[].saturation` | 1.0 | 0 to 32 |
| `list[].noise_reduction_mode` | `high_quality` | `off`, `fast` (schema default), `high_quality` |
| `list[].trigger.source` | `mcu` | only value |
| `list[].trigger.expect_rate_hz` | 40 | equals `mcu.trigger.rate_hz`. Also sets `FrameDurationLimits` |

With `trigger_mode=1` of the `imx296` driver the trigger low time sets the integration time.
Keep `exposure_us` matched to `pulse.width_us` and `ae_enable: false`.

### `host.paths`

| Key | Default | Notes |
|-----|---------|-------|
| `paths.data_dir` | `~/jtsmm_data` | session output folder. `JTSMM_DATA_DIR` overrides, `scripts/build_install.sh --data-dir` sets it |
| `storage.base_dir` | not set | deprecated alias. Alone it warns and is used. Next to a different `paths.data_dir` it is an error |

### `host.capture`

Capture timing ([`registry.py`](../../software/jtsmm/jtsmm/config/registry.py),
[`supervisor.py`](../../software/jtsmm/jtsmm/capture/supervisor.py)). Each key has an
environment override.

| Key | Default | Environment | Effect |
|-----|---------|-------------|--------|
| `settle_ms` | 500 | `JTSMM_SETTLE_MS` | USB drain after the stream start |
| `stream_restart` | true | `JTSMM_STREAM_RESTART` | stop and restart the MCU streams after settling |
| `native_prefer` | true | `JTSMM_NATIVE` | false picks the Python HDF5 writer. `JTSMM_NATIVE=0` disables the native extension, and a real recording then refuses to start |
| `trigger_after_cameras` | true | `JTSMM_TRIGGER_AFTER_CAMERAS` | start the trigger once picamera2 streams, so frame pairing starts at pulse 1 |
| `pps_samples` | 8 | `JTSMM_PPS_SAMPLES` | `pps` handshakes at take start and end (0 = off) |
| `camera_pps_anchor` | true | `JTSMM_CAMERA_PPS_ANCHOR` | anchor each camera's first frame on the trigger nearest its mapped sensor time stamp |
| `camera_delta_tracking` | true | `JTSMM_CAMERA_DELTA_TRACKING` | advance the trigger cursor by the elapsed frame periods, so dropped frames do not shift labels |

### `host.record`

Gates of `jtsmm record` ([`record.py`](../../software/jtsmm/jtsmm/cli/record.py)).

| Key | Default | Notes |
|-----|---------|-------|
| `abort_on_error` | true | false (or `--no-abort`) lets the quality gates report and the run continue ([below](#letting-a-run-finish-regardless)) |
| `emg_check.enabled` | true | sEMG check before the take |
| `emg_check.block_on_contact_failure` | true | abort on unusable contact (stuck at full scale or \|Z\| > 50 kΩ). `--force-emg-check` overrides |
| `preflight.enabled` | true | doctor preflight before capture |
| `integrity.enabled` | true | integrity check after the take (sEMG, IMUs, cameras, and `/optical` when tracking was on) |
| `mcu_apply.enabled` | true | send the MCU config before capture |

### Letting a run finish regardless

Two keys soften the gates for a session that must not be interrupted. Both default to strict.
`host.record.abort_on_error: false` (or `jtsmm record --no-abort`) lets the quality gates
(preflight errors, the sEMG contact check, the integrity verdict) report and the run continue.
`host.integrity.errors_as_warnings: true` turns integrity errors into warnings, so no session is
`RESULT: FAIL` and `jtsmm integrity` exits 0, also when run later on the file.

These still stop the run, because they leave no usable recording:

- a failed MCU config restore after the sEMG check (the ADC would stay in its 250 SPS probe
  configuration),
- a malformed or unloadable experiment plan,
- bad CLI usage (for example `--mvc` with `--experiment-plan`),
- an exception from the capture itself.

**Demotion is never silent.** With `errors_as_warnings: true` the report starts with a banner,
keeps every original message behind a `would-fail:` prefix, appends
`[N error(s) demoted by errors_as_warnings]` to the verdict line and stores the originals in
`summary["errors_as_warnings"]["demoted"]`, which goes into `integrity.json`. With `--no-abort`
the errors are still printed and recorded. Only the exit code changes. The recording itself is
safe either way, because the check reads the closed HDF5 file.

### `host.integrity.thresholds`

What the check after a take calls a failure rather than a warning. These are policy, not
physics. A study with another tolerance sets them here instead of changing
[`integrity/checker.py`](../../software/jtsmm/jtsmm/integrity/checker.py). They are read from
the closed file, so they cannot affect sampling, only the verdict and the exit code
(`jtsmm record` exits 2 on an integrity error). `host.record.integrity.enabled` decides whether
the check runs at all.

| Key | Default | Grade | Notes |
|-----|---------|-------|-------|
| `emg_gap_warn_periods` / `emg_gap_err_periods` | 2.5 / 4.0 | warn / err | sEMG continuity, in sample periods |
| `emg_loss_warn_frac` / `emg_loss_err_frac` | 0.0005 / 0.005 | warn / err | sEMG samples missing (exact from `/emg/seq`), also budgets `tx_drops_emg` |
| `emg_missed_drdy_warn_frac` / `emg_missed_drdy_err_frac` | 0.001 / 0.02 | warn / err | conversions the ADC made but the firmware never read |
| `imu_ring_drop_err_frac` | 0.005 | err | IMU samples lost (ring overflow, SH-2 sequence gaps, USB `tx_drops_imu`, time stamp gaps) |
| `imu_gap_warn_periods` | 4.0 | warn | gap = step above this times the stream's median step. Error when the longest exceeds `stream_end_gap_err_s` or the loss exceeds `imu_ring_drop_err_frac` |
| `stream_end_gap_err_s` | 0.5 | err | a stream stopped before the others |
| `stream_start_lag_warn_s` / `stream_start_lag_err_s` | 2.0 / 10.0 | warn / err | a stream joined late |
| `camera_coverage_min_frac` | 0.95 | err | frames present against trigger pulses in the camera's own id span |
| `camera_trailing_gap_warn_s` / `camera_trailing_gap_err_s` | 0.25 / 0.5 | warn / err | camera stopped before the trigger did |
| `sync_residual_warn_us` / `sync_residual_err_us` | 1000 / 50000 | warn / err | RMS of the frame labels against a linear sensor time stamp fit over the take |
| `assign_frames_warn` / `assign_frames_err` | 1.5 / 3.0 | warn / err | constant frame to trigger offset. 3 frames are 75 ms at 40 Hz |
| `assign_spread_frames_warn` / `assign_spread_frames_err` | 1.0 / 3.0 | warn / err | offset not constant, pairing slipped during the take |
| `assign_drift_warn_us_per_s` / `assign_drift_err_us_per_s` | 50 / 500 | warn / err | trigger stamps drift against the camera clock |
| `assign_offset_dev_frames_warn` / `assign_offset_dev_frames_err` | 0.25 / 0.5 | warn / err | median residual minus the expected trigger to sensor latency, in periods. Catches a one-frame pairing error. Only a warning when the Pi clock slewed by 200 ppm or more or the `pps` fit is weak |
| `anchor_refined_frames_err` | 300 | warn / err | frames labelled before a correction of the anchor during the take (always warned, error above this) |

Every `*_err_*` must be at or beyond its `*_warn_*` partner. An inverted pair, NaN, infinite or
negative value falls back to the defaults, and the report says so.

Precedence: the config passed explicitly (`jtsmm record` passes the one it recorded with,
`jtsmm integrity check --config X` passes X), then the config stored in the session, then the
defaults. Nothing is read from the machine running the check. The source used is written to
`report.summary["thresholds"]["source"]` and `["source_path"]`. `--verify-config-hash` also
fails when the session was not recorded with X. `errors_as_warnings` follows the same order.

`IMU_RATE_TOL` and `SAMPLES_UV_ABS_TOL_UV` are not configurable. They describe how the BNO085
and the ADS1299 behave, not a policy.

### `host.emg_check`

Phase lengths of `jtsmm emg check` ([`check.py`](../../software/jtsmm/jtsmm/emg/check.py)).
`line_hz` is also the mains frequency at which the live viewer starts its mains removal
([`s04`](s04_emg_signal_processing.md)). `jtsmm replay` takes the value stored with the session.

| Key | Default |
|-----|---------|
| `line_hz` | 50.0 |
| `settle_ms` | 400 |
| `leadoff.duration_s` | 5.0 |
| `noise.duration_s` | 5.0 |
| `impedance.enabled` | true |
| `impedance.duration_s` | 2.0 |
| `drl_isolation.duration_s` | 2.0 |

### `host.emg_filter`

| Key | Default | Notes |
|-----|---------|-------|
| `mains_mode` | `track` | mains removal in the viewer and plots: `track`, `notch` or `off` ([`s09`](s09_mains_removal.md)) |
| `enabled`, `notch_hz`, `highpass_hz`, `lowpass_hz` | not set | deprecated, no effect. Validation rejects them when they look effective |

### `host.viewer`

Live web viewer during `jtsmm record` (FastAPI and WebSocket). Remote access:
[`op05`](../operations/op05_remote_viewer.md).

| Key | Default | Notes |
|-----|---------|-------|
| `enabled` | true | `--no-viewer` switches it off for one take |
| `bind_host` | `0.0.0.0` | `--viewer-host` overrides |
| `port` | 8770 | `--viewer-port` overrides |

### `host.schema`

| Key | Default | Notes |
|-----|---------|-------|
| `relaxed_unknown_keys` | false | true turns unknown keys into warnings |

---

## `session`

| Key | Default | Notes |
|-----|---------|-------|
| `mode` | `acquisition` | `acquisition`, `bench`, `calibration`. Written to `/meta` |
| `duration_s` | null | length of a timed take. With an experiment plan only an explicit value counts, as a safety timeout |
| `default_duration_s` | 10.0 | used when `duration_s` is null and no plan is walked |
| `subject_id` | null | to `/meta/subject_id`, a pseudonymized id only ([`s07`](s07_visualization_storage.md) §4) |
| `protocol` | null | to `/meta/protocol` |
| `meta` | `{}` | extra string attributes to `/meta/<key>`. Reserved names (`config_hash`, `mcu_config_json`, ...) are errors |
| `optical_track` | true | tag tracking into `/optical` during the take. `--optical-track/--no-optical-track` |
| `optical_track_hz` | null | null detects every stereo pair. 20 or 10 detect every 2nd or 4th pair at 40 Hz. Camera time stamps stay at the trigger rate. Pointer tip and IMU mounting calibration ignore it |
| `optical_config` | `software/optical/etc/optical.yaml` | tags, camera calibration, tracker |
| `ct_calibration` | false | pivot calibration of the pointer (CT) tip before the take. `--ct-calibration/--no-ct-calibration`. Standalone: `jtsmm ct-calibrate` |
| `ct_calibration_n_poses` | 20 | SPACE poses for the tip fit (3 to 200) |
| `ct_tip_calibration` | `software/optical/etc/ct_tip_calibration.json` | written by a tip calibration, read when `ct_calibration` is false |
| `persist_ct_calibration` | false | keep the poses and frames of a tip calibration under `ct_calibration_recordings_dir` |
| `ct_calibration_recordings_dir` | `~/experiments/5_2_1_pivot_calibration_repeatability/recordings` | run folders `{slug}_{timestamp}`, optional `{experiment_name}` |
| `persist_imu_calibration` | true | copy each IMU mounting take (`session.h5`, `imu_mounting.json`) under `imu_calibration_recordings_dir`. The measurement sessions do not contain the take, so analyses read the mounting from this archive. `jtsmm imu calibrate --no-persist-imu-calibration` skips it |
| `imu_mounting_calibration` | `software/jtsmm/etc/imu_mounting_calibration.json` | stable mounting rotation per IMU. `jtsmm imu calibrate` merges every accepted fit (a rejected fit never replaces a good one). Every session gets it after the take as `/calibration/imu_*/mounting_transform` |
| `imu_calibration_recordings_dir` | `~/experiments/5_2_2_imu_optical_handeye/recordings` | as for the tip runs |
| `use_experiment_plan` | true | walk the SPACE phases of `session.experiment`. `--use-experiment-plan/--no-use-experiment-plan`. `--experiment-plan PATH` switches it on. Not with `--mvc` |
| `experiment` | `{name, description, phases}` | inline motion plan (same shape as `experiment:` in `optical.yaml`). The landmark calibration is inserted before the motion phases |
| `experiment_plan` | null | path to a plan (JSON or `optical.yaml`), wins over `session.experiment` |
| `mvc` | false | separate sEMG-only MVC take (`mvc_opening`, then `mvc_closing`). `--mvc/--no-mvc` |
| `write_jts_config` | true | JTS sidecar from the phase intervals when a motion plan is walked |

`jtsmm record --subject`, `--protocol` and `--meta KEY=VALUE` override the YAML.

Without a plan, `jtsmm record` captures for `duration_s` (or `default_duration_s`) and writes no
`/events` or `/phases`. With a plan, SPACE starts and ends each phase, and `--duration` or a
non-null `duration_s` is only a safety timeout. `jtsmm record --mvc` walks the two MVC phases
the same way.

---

## Cross-subsystem validation (`validate.py`)

A configuration is reported when it shows one of these conditions.

| Condition | Severity |
|-----------|----------|
| `mcu.emg.sample_rate_sps` or `mcu.emg.default_gain` outside its allowed set, `mcu.emg.leadoff.current_na` other than 6 or 24 | error |
| `mcu.emg.bias.channels` or `mcu.emg.active_channels` empty or outside CH1 to CH6, a bias channel that is not active | error (bias channels with bias off: warn) |
| `mcu.emg.sample_rate_sps` ≥ 2000 with `mcu.platform.spi0.hz` < 2 MHz | error |
| `mcu.emg.profile: bench` without test signal | warn |
| `mcu.emg.leadoff.during_recording` and `mcu.emg.leadoff.ac_tone` both true | warn |
| Platform ring estimate (`emg_ring` + 2 × `imu_ring` + `event_ring`) above about 400 KB | error |
| IMU report not implemented by the firmware (`gravity`, `raw_accelerometer`, `arvr_*`) or above its catalog rate | error |
| `gyro_integrated_rotation_vector` outside `profile: all` and `custom` | error |
| Enabled IMU slot with no enabled report or with more than 8 | error |
| Enabled reports differ from the preset named in `profile` | warn |
| `fusion.primary` not implemented by the firmware or not the one enabled fusion report, `fusion.rate_hz` not equal to its rate | error |
| More than one fusion report in a slot | error (warn under `custom`) |
| `geomagnetic_rotation_vector` without `magnetometer` | warn |
| USB bytes of a slot's reports above 40 kB/s | error under `profile: all`, else warn |
| `mcu.imu_*.sync.mode: emg_drdy_divisor` with an sEMG rate that is not a multiple of a report rate | error |
| `mcu.trigger.profile` unknown to the firmware | error |
| `mcu.trigger.pulse.width_us` not below the trigger period (the firmware would silently use half the period as the width) | error |
| `mcu.trigger.enabled: false` while cameras use `trigger.source: mcu` | error |
| `mcu.trigger.rate_hz` different from a `host.cameras.list[].trigger.expect_rate_hz` | error |
| Camera `id` or `device` used twice (`csi0` is `0`) | error |
| `exposure_us` above `pulse.width_us + 14.26` or not below the frame period, `gain` outside 1 to 16, unknown `format`, `noise_reduction_mode` or `awb_gains` | error |
| Track B with `ae_enable: true` | warn |
| `host.storage.base_dir` set and different from `host.paths.data_dir` | error (alone: warn, still used) |
| `host.emg_filter.enabled: true`, or `notch_hz`, `highpass_hz` or `lowpass_hz` present | error |
| Fixed key (marked "fixed" or with one allowed value above) at another value, any `mcu.*.custom` block | error |

---

## MCU apply JSON (example)

One line over USB-CDC, built from the template (`jtsmm config show --mcu-json` prints it in
full). Disabled reports and `start_on` are left out, `active_channels` and `bias.channels` are
sent as bit masks.

```text
config apply {"schema_version":1,"platform":{"profile":"default","spi0":{"hz":4000000},...},"emg":{"profile":"acquisition","sample_rate_sps":4000,...},"imu_mta":{"profile":"kinematics_accel","fusion":{"primary":"game_rotation_vector","rate_hz":390},"reports":{...}},"imu_cra":{...},"trigger":{"profile":"imx296_dual_csi","rate_hz":40,"pulse":{"width_us":12000,...},...}}
```

C struct mirror: [`firmware/jtsmm/include/jtsmm/config.h`](../../firmware/jtsmm/include/jtsmm/config.h).

---

## Changing the camera rate (example)

Edit the explicit keys. A `profile:` change alone does nothing, and `custom:` blocks are
rejected.

```yaml
mcu:
  trigger:
    rate_hz: 100
    pulse: { width_us: 2000, polarity: imx296_fast }   # < 1e6 / 100 = 10000
host:
  cameras:
    list:   # for each camera:
      - { ..., exposure_us: 2000, trigger: { source: mcu, expect_rate_hz: 100 } }
```

`jtsmm config validate` checks width < period, `expect_rate_hz == rate_hz` and
`exposure_us ≤ width_us + 14.26`.

---

## Not implemented

- Track A (webcams synchronized by the sync LED). `host.cameras.track: A` and the `track_a_led`
  trigger preset exist, but there is no host capture or LED fit for them
  ([`h06`](../hardware/h06_synchronization.md) §4).
- `mcu.emg.bias.ch7_readback: true`, an adjustable `test_signal.amplitude_mv`, and the BNO085
  reports `gravity`, `raw_accelerometer` and the AR/VR rotation vectors.

## See also

| Topic | Doc |
|-------|-----|
| Pi install and udev | [`s01`](s01_pi5_software_stack.md) |
| HDF5 output | [`s02`](s02_data_pipeline.md) §8 |
| IMU profiles and sync | [`h04`](../hardware/h04_imu_subsystem.md) §6 |
| MCU DMA and commands | [`h05`](../hardware/h05_microcontroller_firmware.md) |
| Trigger and camera alignment | [`h06`](../hardware/h06_synchronization.md) |
| Config and hardware check before a session | [`op06`](../operations/op06_config_hardware_validation.md) |

<!-- docs-reviewed: 2026-12-17 -->
