<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-FileCopyrightText: 2026 David Stebich
SPDX-License-Identifier: CC-BY-4.0
-->

# s08 — Runtime configuration (schema v1)

One YAML file sets everything a recording does. This page first shows how to make your own settings file,
then lists every key with its default and its allowed values. The template holds the values of the recordings.

## At a glance

| Part of the file | Sets | Sent to the HAT |
|---|---|---|
| `schema_version` | format of the file, always `1` | yes |
| [`hat`](#hat-host-link) | connection to the HAT | no |
| [`mcu`](#mcuplatform) | sEMG, IMUs, camera trigger | yes |
| [`host`](#host-pi-only) | cameras, folders, checks, viewer | no |
| [`session`](#session) | length, protocol, calibration files | no |

## Which file is loaded

A command takes the first of these files that exists.

1. The file given with `--config PATH`.
2. The file named by `$JTSMM_CONFIG`.
3. In a repository checkout, the template
   [`software/jtsmm/etc/jtsmm.yaml`](../../software/jtsmm/etc/jtsmm.yaml).
4. Without a checkout, `~/jtsmm.yaml`, then `/etc/jtsmm.yaml`, then the template of the package.

> [!NOTE]
> The installer writes `~/jtsmm.yaml`, but a checkout loads it only when `$JTSMM_CONFIG` or `--config`
> names it.

### Set up your own file

Keep your settings in `~/jtsmm.yaml` and leave the template unchanged. You need an installed recorder
([`s01`](s01_pi5_software_stack.md) §9).

1. If `~/jtsmm.yaml` does not exist, create it with `jtsmm config init`.
2. Make every login use it. Do this once.

   ```bash
   echo 'export JTSMM_CONFIG=~/jtsmm.yaml' >> ~/.bashrc && source ~/.bashrc
   ```

3. Change a value, for example with `nano ~/jtsmm.yaml`.
4. Run `jtsmm config validate`. It prints `OK` and the path of the file. If it prints another path,
   repeat step 2. If it prints errors, each one names the key to correct.

**After every `git pull`** compare your file with the template and take over new keys and values.

```bash
diff ~/jtsmm.yaml software/jtsmm/etc/jtsmm.yaml
```

> [!WARNING]
> The check finds missing keys but not outdated values. An old file with the IMU preset
> `kinematics_default`, for example, records without the raw acceleration.

### Rules for values

- **Order.** A command line option wins over an environment variable, which wins over the file.
- **Paths.** `~` works. A relative path starts at the checkout when its first folder exists there, else at
  the folder of the settings file.
- **Profiles are labels.** A `profile:` key is only a name. Change the values themselves.
- **Unknown keys** are errors.
- **Stored copy.** Each recording keeps the settings it used ([`s07`](s07_visualization_storage.md) §2) and
  their checksum (`config_hash` in `/meta`).

### Example: another camera rate

Three places have to agree, the trigger rate, the exposure and the expected rate of each camera.

```yaml
mcu:
  trigger:
    rate_hz: 100
    pulse: { width_us: 2000, polarity: imx296_fast }   # shorter than 1e6 / 100 = 10000
host:
  cameras:
    list:   # for each camera:
      - { ..., exposure_us: 2000, trigger: { source: mcu, expect_rate_hz: 100 } }
```

## `jtsmm config` CLI

| Command | Purpose |
|---|---|
| `jtsmm config init` | write the template to `$JTSMM_CONFIG` or `~/jtsmm.yaml`. `--dest`, `--force` |
| `jtsmm config validate` | check the file. `--no-strict` allows unknown and missing keys |
| `jtsmm config show` | print the file. `--mcu-json` prints only the part for the HAT |
| `jtsmm config audit` | show which keys are missing or have no effect. `--strict`, `--json` |
| `jtsmm config apply` | send the settings to the HAT. `--dry-run` only prints, `--persist` also saves them there |

`jtsmm record` sends the settings to the HAT before each recording. The HAT refuses the whole set when it
cannot honour one value.

---

## `hat` (host link)

| Key | Default | Notes |
|---|---|---|
| `serial_port` | `/dev/jtsmm_hat` | device name from the udev rule ([`s01`](s01_pi5_software_stack.md) §4) |
| `firmware_version` | `>=1.0.0,<2.0.0` | accepted versions. Others stop `jtsmm record` |

## `mcu.platform`

Clock rates and buffers of the HAT. Normally you change nothing here. "Fixed" means that only the default
is accepted.

| Key | Default | Allowed | Notes |
|---|---|---|---|
| `profile` | `default` | `default`, `custom` | label |
| `system.cpu_mhz` | 150 | fixed | processor clock |
| `system.xosc_hz` | 12000000 | fixed | crystal, optional key |
| `spi0.hz` | 4000000 | 500000 to 4000000 | clock of the sEMG data |
| `spi0.cfg_hz` | 500000 | 100000 to 8000000 | clock of the sEMG settings, optional key |
| `i2c.hz` | 400000 | 100000, 400000 | both IMU buses |
| `pio.trigger.clock_hz` | 1000000 | fixed | trigger resolution of 1 µs |
| `buffers.emg_ring` | 98304 | bytes | 48 bytes per sample, at most 2048 samples (0.5 s) |
| `buffers.imu_ring` | 16384 | bytes | per IMU, 256 bytes per record, at most 64 |
| `buffers.event_ring` | 8192 | bytes | 256 bytes per record, at most 64 |
| `irq.emg` | 0 | fixed | |
| `irq.imu` | 1 | fixed | |
| `irq.trigger` | 2 | 0 to 3 | interrupt priority of the trigger |

## `mcu.emg`

| Key | Default | Allowed | Notes |
|---|---|---|---|
| `profile` | `acquisition` | see presets | label |
| `enabled` | true | bool | false records no sEMG |
| `sample_rate_sps` | 4000 | 250, 500, 1000, 2000, 4000 | samples per second and channel |
| `default_gain` | 6 | 1, 2, 4, 6, 8, 12, 24 | gain of CH1 to CH6 |
| `stream_channels` | 6 | fixed | no effect, all 8 channels are always sent |
| `active_channels` | all six | list of 1 to 6 | the others are switched off |
| `bias.enabled` | true | bool | drive of the reference electrode (DRL) |
| `bias.channels` | active channels | list of 1 to 6 | channels averaged for the DRL, must be active |
| `bias.ch7_readback` | false | fixed | not implemented |
| `leadoff.enabled` | true | bool | detection of loose electrodes |
| `leadoff.during_recording` | true | bool | contact display also while recording |
| `leadoff.ac_tone` | false | bool | test tone of 31.25 Hz. Must stay false while recording |
| `leadoff.current_na` | 6 | 6, 24 | test current in nA |
| `leadoff.probe_drl` | false | bool | set by `jtsmm emg check` itself |
| `test_signal.enabled` | false | bool | internal test signal, bench only |
| `test_signal.amplitude_mv` | 0 | fixed | default test signal of the ADS1299 |

- **Rate.** At 4000 samples per second the filter of the converter weakens 500 Hz by only 0.7 dB and
  suppresses disturbances from above the band by 51 dB. At 2000 these values are 2.7 dB and 31 dB.
- **Gain.** Gain 6 leaves room for the electrode offset and for motion artifacts
  ([`h03`](../hardware/h03_emg_frontend.md) §3). Use 24 only for recordings with little motion.
- **Test tone.** It lies inside the sEMG band. `jtsmm emg check` and `jtsmm emg impedance` switch it on only
  for their own measurement.
- **One recording.** `jtsmm record` and `jtsmm view` accept `--gain`, `--bias-channels`,
  `--active-channels`, `--no-bias-drive` and `--no-leadoff`. The last one gives a recording without any
  test current.

| Preset | Rate | Lead-off while recording | Use |
|---|---|---|---|
| `acquisition`, `high_rate` | 4000 | on | recordings |
| `bench` | 250 | on | electrode check |
| `noise_characterization` | 4000 | off | noise of the amplifier |
| `custom` | your values | your values | |

## `mcu.imu_mta` / `mcu.imu_cra`

`imu_mta` is the IMU on the jaw array, `imu_cra` the one on the head array. Both have the same keys.

| Key | Default | Notes |
|---|---|---|
| `enabled` | true | false switches this IMU off |
| `profile` | `kinematics_accel` | label, see presets |
| `fusion.primary` | `game_rotation_vector` | orientation report, must be the only one enabled |
| `fusion.rate_hz` | 390 | must equal the rate of that report |
| `sync.mode` | `int_driven` | the IMU says when data are ready. Alternative `emg_drdy_divisor` |
| `sync.decimation_factor` | computed | 1 to 255, only for `emg_drdy_divisor` |
| `dynamic_calibration.accel`, `.gyro`, `.mag` | true | the chip calibrates itself while it runs |
| `reports.<name>.enabled` | see template | 1 to 8 reports per IMU |
| `reports.<name>.rate_hz` | per report | at most the maximum below |

- **Rate.** The recordings requested 390 Hz. Next to the acceleration the chip delivers 352 to 359 Hz on
  the bench, with uneven intervals ([`s05`](s05_imu_processing.md) §1). Keep 390 for additions to that
  dataset.
- **New studies.** For even steps of 5 ms set `fusion.rate_hz` and `reports.game_rotation_vector.rate_hz`
  to 200.
- **Calibration.** Keep `dynamic_calibration` on for additions to the dataset. New studies calibrate first,
  save the result on the chip and switch it off
  ([`cv02` §7.2](../calibration_validation/cv02_imu_calibration.md)).
- **`emg_drdy_divisor`** reads the IMU at every Nth sEMG sample. The sEMG rate must be a multiple of all
  report rates.

### Reports

| `reports` key | Unit in the file | Maximum in Hz |
|---|---|---|
| `accelerometer` | m/s², with gravity | 500 |
| `gyroscope` | rad/s | 400 |
| `magnetometer` | µT | 100 |
| `linear_acceleration` | m/s², without gravity | 400 |
| `rotation_vector` | quaternion | 400 |
| `game_rotation_vector` | quaternion | 400 |
| `geomagnetic_rotation_vector` | quaternion | 400 |
| `gyro_integrated_rotation_vector` | quaternion | 1000, only with `profile: all` or `custom` |

`gravity`, `raw_accelerometer`, `arvr_stabilized_rotation_vector` and
`arvr_stabilized_game_rotation_vector` are in the template but not implemented. Leave them off.

| Preset | Reports and requested rates in Hz | Use |
|---|---|---|
| `kinematics_accel` | game rotation vector 390, accelerometer 250 | default |
| `kinematics_default` | game rotation vector 390, linear acceleration 250 | live translation in the viewer |
| `fused_only` | the orientation report | lowest load |
| `raw_only` | accelerometer 400, gyroscope 400 | own fusion offline |
| `datasheet_motion` | accelerometer 400, gyroscope 400, magnetometer 100, linear acceleration 200 | test |
| `all` | all sensors and the orientation report | test |
| `custom` | your list | |

The reports of one IMU share its computing time. More reports make all of them slower. With a gyroscope at
400 Hz, for example, the three reports drop to about 331, 331 and 79 Hz. Test your own set before a study:

```bash
jtsmm doctor imu-rates --preset kinematics_accel --slot mta   # requested and delivered rates
```

`--sweep` tries several rates and marks the best. For a stored recording use
`python -m jtsmm.tools.imu_rate_report session.h5`.

## `mcu.trigger`

The trigger pulse starts each camera image, and its length is the exposure
([`h06`](../hardware/h06_synchronization.md) §3).

| Key | Default | Allowed | Notes |
|---|---|---|---|
| `enabled` | true | bool | must be true with triggered cameras |
| `profile` | `imx296_dual_csi` | see below | label |
| `rate_hz` | 40 | 1 to 200 | must equal `expect_rate_hz` of every camera |
| `pulse.width_us` | 12000 | below the period | exposure in µs |
| `pulse.polarity` | `imx296_fast` | `imx296_fast`, `active_high` | check with an oscilloscope |
| `outputs.csi1`, `.csi2`, `.scope` | true | fixed | wired together on the board |
| `outputs.sync_led` | false | fixed | |
| `start_on` | `stream_start` | fixed | the recorder starts the trigger after the cameras |

The camera setting must fit the pulse, `exposure_us` ≤ `pulse.width_us` + 14.26.

The HAT uses its own preset when it starts without settings from the Pi: `imx296_dual_csi` 30 Hz and
12 ms, `imx296_high_fps` 100 Hz and 2 ms, `bench_scope` 10 Hz and 1 ms, `track_a_led` 30 Hz and 200 µs.

---

## `host` (Pi-only)

### `host.cameras`

| Key | Default | Notes |
|---|---|---|
| `track` | `B` | cameras triggered by the HAT. `A` (webcams) is not built |
| `marker_detector` | `apriltag` | no effect. The tags are set in `optical.yaml` |
| `list[].id` | `cam0`, `cam1` | name in the file, unique |
| `list[].device` | `csi0`, `csi1` | camera port, unique |
| `list[].resolution` | `[1456, 1088]` | full image |
| `list[].format` | `YUV420` | or `RGB888`, `XBGR8888`, `BGR888` |
| `list[].buffer_count` | 6 | 2 to 16 images, 6 cover 150 ms at 40 Hz |
| `list[].exposure_us` | 12000 | keep equal to `pulse.width_us` |
| `list[].gain` | 1.0 | 1 to 16 |
| `list[].ae_enable` | false | keep false. Automatic exposure works against the trigger |
| `list[].awb_enable` | false | false uses `awb_gains` |
| `list[].awb_gains` | `[2.3, 2.3]` | red, blue |
| `list[].sharpness` | 1.0 | 0 to 16 |
| `list[].brightness` | 0.0 | −1 to 1 |
| `list[].contrast` | 1.0 | 0 to 32 |
| `list[].saturation` | 1.0 | 0 to 32 |
| `list[].noise_reduction_mode` | `high_quality` | or `off`, `fast` |
| `list[].trigger.source` | `mcu` | fixed |
| `list[].trigger.expect_rate_hz` | 40 | must equal `mcu.trigger.rate_hz` |

### `host.paths`

| Key | Default | Notes |
|---|---|---|
| `paths.data_dir` | `~/jtsmm_data` | folder of the recordings. `$JTSMM_DATA_DIR` wins |
| `storage.base_dir` | not set | old name of the same key, do not use |

### `host.capture`

Start and pairing of the data streams. The defaults are right for all recordings. Each key also has an
environment variable, `JTSMM_` and the key in capitals, except `JTSMM_NATIVE` for `native_prefer`.

| Key | Default | Effect |
|---|---|---|
| `settle_ms` | 500 | waiting time after the start of the streams |
| `stream_restart` | true | restarts the streams of the HAT after this time |
| `native_prefer` | true | false writes with the Python writer |
| `trigger_after_cameras` | true | the trigger starts when the cameras are ready |
| `pps_samples` | 8 | clock comparisons at start and end, 0 is off |
| `camera_pps_anchor` | true | pairs the first frame by time ([`s06`](s06_time_synchronization.md) §4.1) |
| `camera_delta_tracking` | true | keeps the pairing when a camera loses frames |

`JTSMM_NATIVE=0` switches the USB reader off, and a real recording then refuses to start.

### `host.record`

Checks before and after a recording.

| Key | Default | Notes |
|---|---|---|
| `abort_on_error` | true | false (or `--no-abort`) reports problems and continues |
| `emg_check.enabled` | true | electrode check before the recording |
| `emg_check.block_on_contact_failure` | true | stops when an electrode has no usable contact (above 50 kΩ) |
| `preflight.enabled` | true | system check before the recording |
| `integrity.enabled` | true | data check after the recording |
| `mcu_apply.enabled` | true | sends the settings to the HAT |

### Letting a run finish regardless

Some sessions must not be interrupted. Two keys then turn stops into reports.

| Key | Effect |
|---|---|
| `host.record.abort_on_error: false` | problems before and after the recording are printed, the run continues |
| `host.integrity.errors_as_warnings: true` | errors of the data check count as warnings |

The reports still show every problem, marked with `would-fail:`. A recording still stops when the settings
of the HAT cannot be restored after the electrode check, the protocol file is broken, options contradict
each other or the capture itself fails.

### `host.integrity.thresholds`

These limits decide when the data check gives a warning or an error. They never change the data. The first
value gives a warning, the second an error.

| Key | Default | What it limits |
|---|---|---|
| `emg_gap_warn_periods` / `emg_gap_err_periods` | 2.5 / 4.0 | gap in the sEMG, in sample periods |
| `emg_loss_warn_frac` / `emg_loss_err_frac` | 0.0005 / 0.005 | share of lost sEMG samples |
| `emg_missed_drdy_warn_frac` / `emg_missed_drdy_err_frac` | 0.001 / 0.02 | share of samples the HAT did not read |
| `imu_ring_drop_err_frac` | – / 0.005 | share of lost IMU samples |
| `imu_gap_warn_periods` | 4.0 / – | gap in an IMU stream, in median steps |
| `stream_end_gap_err_s` | – / 0.5 | a stream ended before the others, in s |
| `stream_start_lag_warn_s` / `stream_start_lag_err_s` | 2.0 / 10.0 | a stream started late, in s |
| `camera_coverage_min_frac` | – / 0.95 | share of trigger pulses with an image (minimum) |
| `camera_trailing_gap_warn_s` / `camera_trailing_gap_err_s` | 0.25 / 0.5 | a camera stopped before the trigger, in s |
| `sync_residual_warn_us` / `sync_residual_err_us` | 1000 / 50000 | spread of the frame times, in µs |
| `assign_frames_warn` / `assign_frames_err` | 1.5 / 3.0 | constant offset of the pairing, in frames |
| `assign_spread_frames_warn` / `assign_spread_frames_err` | 1.0 / 3.0 | changing offset of the pairing, in frames |
| `assign_drift_warn_us_per_s` / `assign_drift_err_us_per_s` | 50 / 500 | drift of trigger against camera |
| `assign_offset_dev_frames_warn` / `assign_offset_dev_frames_err` | 0.25 / 0.5 | deviation from the expected sensor delay, in frames |
| `anchor_refined_frames_err` | – / 300 | frames written before the pairing was corrected |

- An error limit must not be stricter than its warning limit. Otherwise the defaults are used.
- `jtsmm integrity check --config X` checks with the limits of X, else with those stored in the
  recording.
- A corrected pairing always gives at least a warning. A gap in an IMU stream becomes an error through
  `stream_end_gap_err_s` or `imu_ring_drop_err_frac`.

### `host.emg_check`

| Key | Default | Notes |
|---|---|---|
| `line_hz` | 50.0 | mains frequency, also the start value of the viewer. 60 in 60 Hz countries |
| `settle_ms` | 400 | waiting time before a measurement |
| `leadoff.duration_s` | 5.0 | contact test |
| `noise.duration_s` | 5.0 | noise test |
| `impedance.enabled` | true | impedance test |
| `impedance.duration_s` | 2.0 | |
| `drl_isolation.duration_s` | 2.0 | test of the reference electrode |

### `host.emg_filter`

| Key | Default | Notes |
|---|---|---|
| `mains_mode` | `track` | hum removal of the viewer, `track`, `notch` or `off` ([`s09`](s09_mains_removal.md)) |
| `enabled`, `notch_hz`, `highpass_hz`, `lowpass_hz` | not set | old keys, rejected |

### `host.viewer`

| Key | Default | Notes |
|---|---|---|
| `enabled` | true | `--no-viewer` switches it off once |
| `bind_host` | `0.0.0.0` | network address, `--viewer-host` |
| `port` | 8770 | `--viewer-port` |

### `host.schema`

| Key | Default | Notes |
|---|---|---|
| `relaxed_unknown_keys` | false | true turns unknown keys into warnings |

---

## `session`

**What is recorded**

| Key | Default | Notes |
|---|---|---|
| `mode` | `acquisition` | or `bench`, `calibration`. Stored in `/meta` |
| `duration_s` | null | length in s. With a protocol only a safety limit |
| `default_duration_s` | 10.0 | length without a protocol when `duration_s` is null |
| `subject_id` | null | participant code, never a name. `--subject` |
| `protocol` | null | name of the protocol. `--protocol` |
| `meta` | `{}` | own text fields in `/meta`. `--meta KEY=VALUE` |

**Protocol**

| Key | Default | Notes |
|---|---|---|
| `use_experiment_plan` | true | step through the phases with SPACE. `--no-use-experiment-plan` |
| `experiment` | see template | name, description and phases of the protocol |
| `experiment_plan` | null | protocol in another file, wins over `experiment` |
| `mvc` | false | recording of the reference contractions, sEMG and IMU only. `--mvc` |
| `write_jts_config` | true | writes the phase intervals for JTS |

The recorder adds the landmark steps before the motion phases. Do not combine `--mvc` with a
protocol.

**Tag tracking**

| Key | Default | Notes |
|---|---|---|
| `optical_track` | true | compute poses while recording. `--no-optical-track` |
| `optical_track_hz` | null | null tracks every pair. 20 or 10 track every 2nd or 4th |
| `optical_config` | `software/optical/etc/optical.yaml` | tags, camera calibration, tracker |

**Pointer calibration**

| Key | Default | Notes |
|---|---|---|
| `ct_calibration` | false | calibrate the pointer tip before the recording |
| `ct_calibration_n_poses` | 20 | number of poses, 3 to 200 |
| `ct_tip_calibration` | `software/optical/etc/ct_tip_calibration.json` | file with the tip position |
| `persist_ct_calibration` | false | also keep the poses and images |
| `ct_calibration_recordings_dir` | `~/experiments/5_2_1_pivot_calibration_repeatability/recordings` | folder for them |

**IMU calibration**

| Key | Default | Notes |
|---|---|---|
| `imu_mounting_calibration` | `software/jtsmm/etc/imu_mounting_calibration.json` | result, copied into every recording |
| `persist_imu_calibration` | true | keep a copy of each calibration recording |
| `imu_calibration_recordings_dir` | `~/experiments/5_2_2_imu_optical_handeye/recordings` | folder for the copies |

> [!NOTE]
> Leave `persist_imu_calibration` on. The analysis reads the mounting of each date from these copies.

---

## Cross-subsystem validation (`validate.py`)

Besides the allowed values, `jtsmm config validate` checks that the settings fit together. These cases are
errors unless marked.

| Area | Reported case |
|---|---|
| sEMG | 2000 samples per second or more with `spi0.hz` below 2 MHz |
| sEMG | a bias channel that is not active (warning when the bias is off) |
| sEMG | `during_recording` and `ac_tone` both true (warning) |
| sEMG | `profile: bench` without test signal (warning) |
| Buffers | all rings together above about 400 KB |
| IMU | no report, more than 8 reports, or a report that is not implemented or too fast |
| IMU | more than one orientation report (warning with `custom`), or `fusion` does not match it |
| IMU | reports differ from the named preset (warning) |
| IMU | `geomagnetic_rotation_vector` without `magnetometer` (warning) |
| IMU | more than 40 kB/s per IMU (error with `profile: all`, else warning) |
| IMU | `emg_drdy_divisor` with an sEMG rate that is no multiple of the report rates |
| Trigger | unknown profile, or a pulse as long as the period or longer |
| Trigger | trigger off or another rate than the cameras expect |
| Cameras | the same `id` or `device` twice |
| Cameras | exposure longer than the pulse plus 14.26 µs or than the frame period |
| Cameras | automatic exposure on (warning) |
| Old keys | `storage.base_dir` different from `paths.data_dir` (alone a warning) |
| Old keys | filter keys of `emg_filter`, any `custom` block under `mcu` |

## Where it is in the code

| Part | File |
|---|---|
| schema | [`jtsmm.schema.json`](../../schema/v1/jtsmm.schema.json), [`schema/`](../../schema/README.md) |
| loading and checks | [`config/`](../../software/jtsmm/jtsmm/config/) (`loader.py`, `strict.py`, `validate.py`) |
| presets | [`config/catalog.py`](../../software/jtsmm/jtsmm/config/catalog.py) |
| data check | [`integrity/checker.py`](../../software/jtsmm/jtsmm/integrity/checker.py) |
| firmware side | [`config_json.c`](../../firmware/jtsmm/src/runtime/config_json.c) |

After a change of the template, run `python scripts/sync_config_template.py --check`.

## See also

[`s01` installation](s01_pi5_software_stack.md),
[`h04` IMU subsystem](../hardware/h04_imu_subsystem.md),
[`h05` microcontroller firmware](../hardware/h05_microcontroller_firmware.md),
[`h06` synchronization](../hardware/h06_synchronization.md),
[`op06` checks after a configuration change](../operations/op06_config_hardware_validation.md).

<!-- docs-reviewed: 2026-12-30 -->
