#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT
"""Bench test of HAT firmware 1.2.0 with both IMUs.

Firmware 1.2.0 changes only the IMU path (edge-latch fix: a later data-ready edge replaces a
pending one at read completion) and appends 24 IMU timestamp counters to the REC_STATS record,
which grows from 144 to 240 bytes. This script checks that on the rig and records the bench takes:
(a) jaw IMU cable as is, (b) its shield disconnected, (c) cable and connector moved by
hand. Everything is automatic except the physical steps between the takes.

Run it ON THE RECORDER PI, from the repository root, with the recorder's Python:

    cd <a checkout of the repository with firmware 1.2.0>   # version.h is checked in step 1
    ~/jtsmm/venv/bin/python scripts/bench/fw120_imu_bench.py --dry-run --duration 5   # once, no hardware
    ~/jtsmm/venv/bin/python scripts/bench/fw120_imu_bench.py                          # the test

Needs: HAT on the Pi, both IMUs on their cables, both cameras connected (a take records them as
usual; no electrodes needed, the EMG contact check is switched off for these takes), the Debug
Probe on J_SWD1 for flashing (skip with --skip-flash if 1.2.0 is already on the HAT).
--shield-off: the shields of the IMU cables are not connected on the bench; takes a and c only,
with that noted in the report (take b, shield disconnected, is then what take a measures).
--imu-only: no cameras needed. The test config lists no camera (the trigger still runs into
nothing), the selftest uses that config, and findings of the integrity check (which also checks
the cameras and the frame timing) are listed as notes instead of warnings: this mode tests the
IMU path only, the camera and sEMG paths of 1.2.0 are tested separately on the full rig.

Steps (each prints PASS/WARN/FAIL; a FAIL stops the script, rerun skips what is done with flags):
  1. checkout and Python: firmware/jtsmm/include/jtsmm/version.h says 1.2.0, the Python imports
     jtsmm from this checkout and knows the 1.2.0 stats fields
  2. firmware build (pico SDK) and the firmware host tests       (--skip-build)
  3. native host extension rebuilt, so it decodes the longer stats record   (--skip-native)
  4. flash over SWD unless `jtsmm info` already reports 1.2.0, then check the version (--skip-flash)
  5. `jtsmm doctor --mcu-selftest` (fails if an IMU does not answer)
  6. a test config from the template (timed take, no optical tracking, no EMG contact check),
     validated with `jtsmm config validate`
  7. the takes (default a, b, c; 60 s each), each followed by `jtsmm integrity check` and the
     analysis below
  8. REPORT.md + report.json + all logs and sessions in one folder and one .tar.gz archive

Analysis per take and IMU (quaternion stream; counters are this take's deltas, the base-delta
and latency fields are values of the last window):
  FAIL  stats record without the 1.2.0 fields, no IMU samples, `jtsmm record` failed
  WARN  ts_no_edge > 2 % of the reads (INT line not seen, read by polling), rescued > 0.5 % of
        the reads, sequence gaps / IMU resets / I2C aborts > 0, backward stamps > 1 %, delivered
        rate outside 300-400 Hz (390 Hz requested: about 355 Hz with mixed 2.5/5 ms intervals is
        the known BNO085 behaviour), integrity check not passed
Expected (h05 12.1; bench of 2026-12-04 on the HAT with 1.2.0): no_edge a few tenths to about
1 % of the reads (polled time about 0.6 us after the physical edge, negligible; the trace study
found 0.6-1 %, the bench 0.2-0.3 %), rescued about 0.25-0.3 % of the reads (bench; the trace
study of 2026-11-20 found wrong edges in 0.026 %, whether every rescue is such a case needs a
trace-level check), backward stamps about 0.4-0.7 % (BNO085, not fixed by 1.2.0), no gaps or
resets.

Offline: --analyze SESSION.h5 [...] prints the same analysis for existing sessions.
Dry run: --dry-run walks through all steps without hardware (no build, flash or selftest, takes
recorded with `jtsmm record --mock`); its analysis findings are expected and only listed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tarfile
import time
from pathlib import Path

FW_VERSION = "1.2.0"
SLOTS = {"mta": "jaw IMU (MTA)", "cra": "head IMU (CRA)"}
COUNTERS = ("ts_edge", "ts_no_edge", "ts_stale", "ts_spurious", "ts_hdr_drops", "ts_rescued",
            "ts_clamp_late", "ts_clamp_early")
GAUGES = ("ts_base_mean_us", "ts_base_min_us", "ts_base_max_us", "ts_lat_max_us")
OTHER = {"seq_gaps": "imu_{s}_seq_gaps", "resets": "imu_{s}_resets", "drops": "imu_{s}_drops"}
I2C = {"mta": "imu_i2c_aborts", "cra": "imu_cra_i2c_aborts"}
TAKES = {
    "a": "Jaw IMU cable as it is.",
    "b": "Disconnect the SHIELD of the jaw-IMU cable (signal wires stay connected).",
    "c": "Shield connected again. During the take, MOVE the jaw-IMU cable and its connector by "
         "hand (bend, pull lightly, wiggle the plug), the whole time.",
}
# --shield-off: the shields of the IMU cables are not connected on this bench (no pin 7), so
# take b does not apply and take c only moves the cable
TAKES_SHIELD_OFF = {
    "a": "Jaw IMU cable as it is (shields of the IMU cables not connected).",
    "c": "During the take, MOVE the jaw-IMU cable and its connector by hand (bend, pull lightly, "
         "wiggle the plug), the whole time (shields not connected).",
}
RATE_OK = (300.0, 400.0)
# Reads stamped by polling (no data-ready edge seen) are normal: 0.6-1 % in the trace study of
# 2026-11-20, 0.2-0.3 % on the bench of 2026-12-04; the polled time is about 0.6 us after the
# physical edge (h05 12.1). Only a share far above that points to an INT-line fault.
NO_EDGE_WARN_PCT = 2.0
RESCUED_WARN_PCT = 0.5


class Stop(Exception):
    """A failed step: the script ends with exit code 1."""


# ------------------------------------------------------------------------------------------
# output
# ------------------------------------------------------------------------------------------
class Log:
    def __init__(self):
        self.lines: list[str] = []
        self.counts = {"PASS": 0, "WARN": 0, "FAIL": 0}

    def say(self, text=""):
        print(text, flush=True)
        self.lines.append(text)

    def mark(self, level, text):
        self.counts[level] += 1
        self.say(f"  {level}  {text}")
        if level == "FAIL":
            raise Stop(text)


def run(cmd, log_file: Path, cwd: Path, env=None, timeout=None, echo=False):
    """Run a command, write its output to ``log_file``, return (exit code, output)."""
    with open(log_file, "w") as fh:
        fh.write("$ " + " ".join(str(c) for c in cmd) + "\n")
        fh.flush()
        try:
            proc = subprocess.Popen([str(c) for c in cmd], cwd=cwd, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, errors="replace")
        except FileNotFoundError as exc:
            fh.write(str(exc) + "\n")
            return 127, str(exc)
        out = []
        start = time.monotonic()
        for line in proc.stdout:
            fh.write(line)
            out.append(line)
            if echo:
                print("    " + line.rstrip(), flush=True)
            if timeout and time.monotonic() - start > timeout:
                proc.kill()
                fh.write("\n[killed after %d s]\n" % timeout)
                break
        rc = proc.wait()
    return rc, "".join(out)


def tail(text, n=8):
    return "\n".join("      | " + ln for ln in text.strip().splitlines()[-n:])


# ------------------------------------------------------------------------------------------
# analysis of one session (also usable offline)
# ------------------------------------------------------------------------------------------
def take_delta(end, start, key):
    """Counter difference over the take (u32 wrap; a counter reset during the take keeps its end)."""
    e = int(end[key])
    if not isinstance(start, dict) or key not in start:
        return e
    d = (e - int(start[key])) & 0xFFFFFFFF
    return e if d >= 0x80000000 else d


def analyze(h5_path: Path) -> dict:
    import h5py
    import numpy as np

    res = {"session": str(h5_path), "checks": [], "imu": {}}

    def check(level, text):
        res["checks"].append([level, text])

    with h5py.File(h5_path, "r") as f:
        meta = f["meta"].attrs if "meta" in f else {}
        fw = meta.get("firmware_version", "")
        res["firmware_version"] = fw.decode() if isinstance(fw, bytes) else str(fw)
        rep = {}
        if "sync" in f and "report_json" in f["sync"].attrs:
            raw = f["sync"].attrs["report_json"]
            rep = json.loads(raw.decode() if isinstance(raw, bytes) else str(raw))
        end, start = rep.get("mcu_stats_end"), rep.get("mcu_stats_start")
        res["stats_fields"] = len(end) if isinstance(end, dict) else 0
        res["stats_end_fresh"] = rep.get("mcu_stats_end_fresh")
        if not res["firmware_version"].startswith(FW_VERSION):
            check("FAIL", f"session recorded with firmware {res['firmware_version'] or '?'}, not {FW_VERSION}")
        if not isinstance(end, dict):
            check("FAIL", "no MCU stats in the session (sync.report_json has no mcu_stats_end)")
            end = {}
        missing = [f"imu_{s}_{k}" for s in SLOTS for k in COUNTERS + GAUGES if f"imu_{s}_{k}" not in end]
        if end and missing:
            check("FAIL", f"stats record without the {FW_VERSION} fields ({len(missing)} missing, e.g. "
                          f"{missing[0]}): firmware or native extension not updated")
        elif end:
            check("PASS", f"stats record decoded with all {FW_VERSION} fields ({len(end)} values)")
        if res["stats_end_fresh"] is False:
            check("WARN", "no stats record arrived after the stop (end values may be older)")
        for s, label in SLOTS.items():
            info = {"label": label}
            g = f.get(f"imu_{s}")
            t = np.asarray(g["t_master_us_quat"][()], dtype=np.int64) if g is not None and \
                "t_master_us_quat" in g else np.zeros(0, np.int64)
            info["samples"] = int(t.size)
            if t.size < 2:
                check("FAIL", f"{label}: no orientation samples in the take")
                res["imu"][s] = info
                continue
            dtu = np.diff(t)
            span = (t[-1] - t[0]) / 1e6
            info["rate_hz"] = round((t.size - 1) / span, 1) if span > 0 else 0.0
            info["backward"] = int((dtu < 0).sum())
            info["equal"] = int((dtu == 0).sum())
            info["backward_pct"] = round(100 * (info["backward"] + info["equal"]) / dtu.size, 3)
            pos = dtu[dtu > 0] / 1000.0
            info["interval_ms_median"] = round(float(np.median(pos)), 3) if pos.size else None
            info["share_2p5ms"] = round(float(((pos > 2.0) & (pos < 3.0)).mean()), 3) if pos.size else None
            info["share_5ms"] = round(float(((pos > 4.5) & (pos < 5.5)).mean()), 3) if pos.size else None
            info["gaps_over_20ms"] = int((pos > 20).sum())
            info["max_gap_ms"] = round(float(pos.max()), 1) if pos.size else None
            if end and not missing:
                for k in COUNTERS:
                    info[k] = take_delta(end, start, f"imu_{s}_{k}")
                for k in GAUGES:
                    info[k] = int(end[f"imu_{s}_{k}"])
                for name, key in OTHER.items():
                    key = key.format(s=s)
                    if key in end:
                        info[name] = take_delta(end, start, key)
                if I2C[s] in end:
                    info["i2c_aborts"] = take_delta(end, start, I2C[s])
                reads = info["ts_edge"] + info["ts_no_edge"]
                info["rescued_pct"] = round(100 * info["ts_rescued"] / reads, 4) if reads else None
                info["no_edge_pct"] = round(100 * info["ts_no_edge"] / reads, 4) if reads else None
                if info["no_edge_pct"] is not None and info["no_edge_pct"] > NO_EDGE_WARN_PCT:
                    check("WARN", f"{label}: {info['no_edge_pct']} % of the reads without a "
                                  f"data-ready edge (read by polling; expected below about 1 %)")
                if info["rescued_pct"] is not None and info["rescued_pct"] > RESCUED_WARN_PCT:
                    check("WARN", f"{label}: {info['rescued_pct']} % of the reads needed the "
                                  f"rescued (later) edge (expected about 0.25-0.3 %)")
                for name in ("seq_gaps", "resets", "i2c_aborts", "drops"):
                    if info.get(name):
                        check("WARN", f"{label}: {info[name]} {name.replace('_', ' ')}")
            if info["backward_pct"] > 1.0:
                check("WARN", f"{label}: {info['backward_pct']} % backward or equal stamps "
                              f"(expected about 0.4-0.7 % at 390 Hz)")
            if not RATE_OK[0] <= info["rate_hz"] <= RATE_OK[1]:
                check("WARN", f"{label}: delivered rate {info['rate_hz']} Hz outside "
                              f"{RATE_OK[0]:.0f}-{RATE_OK[1]:.0f} Hz")
            res["imu"][s] = info
    if not any(c[0] in ("FAIL", "WARN") for c in res["checks"]):
        check("PASS", "IMU timing as expected")
    return res


def imu_table(results: dict[str, dict]) -> list[str]:
    """Markdown table: one column per take and IMU."""
    rows = [("samples", "samples"), ("delivered rate (Hz)", "rate_hz"),
            ("median interval (ms)", "interval_ms_median"), ("share 2.5 ms / 5 ms", None),
            ("backward or equal stamps (%)", "backward_pct"), ("gaps > 20 ms", "gaps_over_20ms"),
            ("largest gap (ms)", "max_gap_ms"), ("reads with edge", "ts_edge"),
            ("reads without edge (polling)", "ts_no_edge"), ("without edge (% of reads)", "no_edge_pct"),
            ("rescued edges", "ts_rescued"),
            ("rescued (% of reads)", "rescued_pct"), ("stale / spurious edges", None),
            ("header drops", "ts_hdr_drops"), ("clamped late / early", None),
            ("SH-2 base delta mean, min, max (us)", None), ("largest edge latency (us)", "ts_lat_max_us"),
            ("sequence gaps", "seq_gaps"), ("IMU resets", "resets"), ("I2C aborts", "i2c_aborts"),
            ("ring drops", "drops")]
    cols = [(take, s) for take in results for s in SLOTS]
    out = ["| | " + " | ".join(f"{t}: {s.upper()}" for t, s in cols) + " |",
           "|---|" + "---|" * len(cols)]
    for title, key in rows:
        cells = []
        for take, s in cols:
            i = results[take]["imu"].get(s, {})
            if title.startswith("share"):
                v = f"{i.get('share_2p5ms')} / {i.get('share_5ms')}"
            elif title.startswith("stale"):
                v = f"{i.get('ts_stale')} / {i.get('ts_spurious')}"
            elif title.startswith("clamped"):
                v = f"{i.get('ts_clamp_late')} / {i.get('ts_clamp_early')}"
            elif title.startswith("SH-2"):
                v = f"{i.get('ts_base_mean_us')}, {i.get('ts_base_min_us')}, {i.get('ts_base_max_us')}"
            else:
                v = i.get(key)
            cells.append("-" if v is None else str(v))
        out.append(f"| {title} | " + " | ".join(cells) + " |")
    return out


# ------------------------------------------------------------------------------------------
# steps on the Pi
# ------------------------------------------------------------------------------------------
def find_sdk():
    for p in (os.environ.get("PICO_SDK_PATH"), "~/workspace/pico-sdk", "~/pico/pico-sdk", "~/pico-sdk"):
        if p and (Path(p).expanduser() / "pico_sdk_init.cmake").is_file():
            return str(Path(p).expanduser())
    return None


def jtsmm_cmd():
    exe = Path(sys.executable).with_name("jtsmm")
    return [str(exe)] if exe.is_file() else [sys.executable, "-m", "jtsmm.cli"]


def firmware_version(log, out_dir, repo, name):
    rc, out = run(jtsmm_cmd() + ["info", "--json"], out_dir / f"{name}.log", repo, timeout=60)
    if rc != 0:
        return None
    try:
        return str(json.loads(out[out.index("{"):])["firmware_version"])
    except (ValueError, KeyError):
        return None


def write_config(repo: Path, out_dir: Path, data_dir: Path, take: str, duration: float,
                 imu_only: bool = False) -> Path:
    import yaml
    cfg = yaml.safe_load((repo / "software/jtsmm/etc/jtsmm.yaml").read_text())
    s = cfg["session"]
    s["use_experiment_plan"] = False
    s["duration_s"] = float(duration)
    s["optical_track"] = False
    s["ct_calibration"] = False
    s["write_jts_config"] = False
    s["protocol"] = "fw120_imu_bench"
    s["experiment"]["name"] = f"fw120_take_{take}"
    cfg["host"]["paths"]["data_dir"] = str(data_dir)
    cfg["host"]["record"]["emg_check"]["enabled"] = False     # no electrodes on the bench
    if imu_only:
        cfg["host"]["cameras"]["list"] = []                   # no cameras on this bench
    path = out_dir / f"jtsmm_fw120_take_{take}.yaml"
    path.write_text("# fw120_imu_bench.py: template + timed take, no optical tracking, "
                    "no EMG contact check" + (", no cameras" if imu_only else "") + "\n"
                    + yaml.safe_dump(cfg, sort_keys=False))
    return path


def bench(a, log: Log) -> int:
    repo = Path(a.repo).resolve()
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = Path(a.out).expanduser().resolve() / f"fw120_bench_{stamp}"
    data_dir = out_dir / "sessions"
    out_dir.mkdir(parents=True)
    log.say(f"JTS-MM firmware {FW_VERSION} IMU bench test, {stamp}" + (" (IMU only, no cameras)" if a.imu_only else ""))
    log.say(f"results: {out_dir}")
    results: dict[str, dict] = {}
    complete = False
    try:
        # 1. checkout and Python
        log.say("\n[1] checkout and Python")
        vh = repo / "firmware/jtsmm/include/jtsmm/version.h"
        if not vh.is_file():
            log.mark("FAIL", f"{vh} not found: run from the repository root or pass --repo")
        m = re.search(r'JTSMM_FW_VERSION\s+"([^"]+)"', vh.read_text())
        if not m or m.group(1) != FW_VERSION:
            log.mark("FAIL", f"version.h says {m.group(1) if m else '?'}: use a checkout with "
                             f"firmware {FW_VERSION}")
        rc, sha = run(["git", "rev-parse", "--short", "HEAD"], out_dir / "git.log", repo)
        _, dirty = run(["git", "status", "--porcelain", "--untracked-files=no", "--", "firmware",
                        "software/jtsmm"], out_dir / "git_status.log", repo)
        log.mark("PASS", f"checkout {sha.strip()} with firmware {FW_VERSION} sources"
                 + (" (uncommitted changes in firmware/ or software/jtsmm/, see git_status.log)"
                    if dirty.strip() else ""))
        import jtsmm
        from jtsmm.protocol.records import STATS_FIELDS
        if not Path(jtsmm.__file__).resolve().is_relative_to(repo):
            log.mark("FAIL", f"this Python imports jtsmm from {Path(jtsmm.__file__).parent}, not from "
                             f"{repo}: use the recorder venv whose jtsmm is installed from this checkout")
        if "imu_mta_ts_rescued" not in STATS_FIELDS:
            log.mark("FAIL", "the host package does not know the 1.2.0 stats fields")
        log.mark("PASS", f"Python {sys.executable} uses jtsmm from this checkout")

        if a.dry_run:
            log.say("\n[2-5] build, native extension, flash and selftest: skipped (--dry-run)")
        # 2. firmware build and host tests
        if not a.dry_run:
            log.say("\n[2] firmware build and firmware host tests")
        if a.dry_run:
            pass
        elif a.skip_build:
            log.say("  skipped (--skip-build)")
        else:
            sdk = find_sdk()
            if not sdk:
                log.mark("FAIL", "pico SDK not found (set PICO_SDK_PATH)")
            env = dict(os.environ, PICO_SDK_PATH=sdk)
            fw = repo / "firmware/jtsmm"
            for name, cmd, cwd in (
                    ("fw_configure", ["cmake", "-B", "build", "-DPICO_PLATFORM=rp2350"], fw),
                    ("fw_build", ["cmake", "--build", "build", "-j", str(os.cpu_count() or 2)], fw),
                    ("fw_tests_configure", ["cmake", "-S", "tests", "-B", "tests/build"], fw),
                    ("fw_tests_build", ["cmake", "--build", "tests/build", "-j", str(os.cpu_count() or 2)], fw),
                    ("fw_tests", ["ctest", "--test-dir", "tests/build", "--output-on-failure"], fw)):
                rc, out = run(cmd, out_dir / f"{name}.log", cwd, env=env)
                if rc != 0:
                    log.mark("FAIL", f"{name} failed (log {name}.log)\n{tail(out)}")
            if not (fw / "build/jtsmm.elf").is_file():
                log.mark("FAIL", "no firmware/jtsmm/build/jtsmm.elf after the build")
            m = re.search(r"(\d+)% tests passed, (\d+) tests failed out of (\d+)", out)
            log.mark("PASS", f"firmware built, host tests: {m.group(0) if m else 'passed'}")

        # 3. native host extension
        if not a.dry_run:
            log.say("\n[3] native host extension")
        if a.dry_run:
            pass
        elif a.skip_native:
            log.say("  skipped (--skip-native)")
        else:
            rc, out = run(["bash", "software/jtsmm/native/build.sh", "--python", sys.executable],
                          out_dir / "native_build.log", repo)
            if rc != 0:
                log.mark("FAIL", f"native build failed (log native_build.log)\n{tail(out)}")
            chk = ("import jtsmm.native as n, sys; m=[x for x in dir(n) if not x.startswith('_')]; "
                   "print('native modules:', m)")
            rc, out = run([sys.executable, "-c", chk], out_dir / "native_import.log", repo)
            if rc != 0:
                log.mark("FAIL", f"native extension does not import (log native_import.log)\n{tail(out)}")
            log.mark("PASS", "native extension rebuilt and importable")

        # 4. flash
        ver = None
        if not a.dry_run:
            log.say("\n[4] firmware on the HAT")
            ver = firmware_version(log, out_dir, repo, "info_before")
            log.say(f"  firmware on the HAT: {ver or 'no answer (see info_before.log)'}")
        if a.dry_run:
            pass
        elif ver and ver.startswith(FW_VERSION):
            log.mark("PASS", f"HAT already runs {ver}, not flashed")
        elif a.skip_flash:
            log.mark("FAIL", f"HAT runs {ver or '?'}, not {FW_VERSION}, and --skip-flash was given")
        else:
            rc, out = run(["bash", "scripts/flash_swd.sh"], out_dir / "flash.log", repo)
            if rc != 0:
                log.mark("FAIL", f"flashing failed (log flash.log; Debug Probe on J_SWD1? HAT powered "
                                 f"from the Pi?)\n{tail(out)}")
            ver = None
            for _ in range(10):                  # the HAT re-enumerates on USB after the reset
                time.sleep(2)
                ver = firmware_version(log, out_dir, repo, "info_after")
                if ver:
                    break
            if not ver or not ver.startswith(FW_VERSION):
                log.mark("FAIL", f"after flashing the HAT reports {ver or 'nothing'} (log info_after.log)")
            log.mark("PASS", f"flashed, HAT reports {ver}")

        # 5. selftest
        if not a.dry_run:
            log.say("\n[5] MCU selftest (both IMUs must answer)")
            dcfg = (["--config", str(write_config(repo, out_dir, data_dir, "selftest", a.duration, True))]
                    if a.imu_only else [])
            rc, out = run(jtsmm_cmd() + ["doctor", "--mcu-selftest"] + dcfg, out_dir / "doctor_selftest.log",
                          repo, timeout=180)
            if rc != 0:
                log.mark("FAIL", f"selftest failed (log doctor_selftest.log): are both IMUs plugged "
                                 f"in?\n{tail(out)}")
            log.mark("PASS", "selftest passed")

        # 6 + 7. takes
        takes = [t for t in a.takes.split(",") if t]
        if a.shield_off:
            TAKES.clear()
            TAKES.update(TAKES_SHIELD_OFF)
            takes = [t for t in takes if t in TAKES] if a.takes != "a,b,c" else ["a", "c"]
            log.say("\n  note  shields of the IMU cables not connected on this bench (--shield-off): takes a and c")
        for take in takes:
            if take not in TAKES:
                log.mark("FAIL", f"unknown take {take!r} (a, b or c)")
        log.say(f"\n[6] config and takes ({', '.join(takes)}, {a.duration:.0f} s each)")
        for take in takes:
            cfg = write_config(repo, out_dir, data_dir, take, a.duration, a.imu_only)
            rc, out = run(jtsmm_cmd() + ["config", "validate", "--config", cfg],
                          out_dir / f"config_validate_{take}.log", repo)
            if rc != 0:
                log.mark("FAIL", f"test config of take {take} rejected (log config_validate_{take}.log)\n{tail(out)}")
            log.say(f"\n  Take {take}: {TAKES[take]}")
            if not (a.yes or a.dry_run):
                input("  Prepare this, then press Enter to start the take ... ")
            before = set(data_dir.rglob("session.h5")) if data_dir.exists() else set()
            log.say(f"  recording {a.duration:.0f} s ...")
            rc, out = run(jtsmm_cmd() + ["record", "--config", cfg, "--duration", str(a.duration),
                                         "--no-viewer", "--no-optical-track"]
                          + (["--mock"] if a.dry_run else []),
                          out_dir / f"record_{take}.log", repo, timeout=a.duration + 300)
            new = sorted(set(data_dir.rglob("session.h5")) - before, key=lambda p: p.stat().st_mtime)
            if rc != 0 or not new:
                log.mark("FAIL", f"take {take}: jtsmm record exit {rc}, "
                                 f"{'no session file' if not new else new[-1]} (log record_{take}.log)\n{tail(out)}")
            h5 = new[-1]
            rc_i, out_i = run(jtsmm_cmd() + ["integrity", "check", "--plain", h5.parent],
                              out_dir / f"integrity_{take}.log", repo)
            res = analyze(h5)
            res["integrity_exit"] = rc_i
            results[take] = res
            log.say(f"  session: {h5.relative_to(out_dir)}")
            if rc_i != 0 and a.imu_only:
                log.say(f"  note  take {take}: integrity check exit {rc_i}, expected without cameras "
                        f"(log integrity_{take}.log)")
            elif rc_i != 0:
                log.mark("WARN", f"take {take}: integrity check exit {rc_i} (log integrity_{take}.log)")
            for level, text in res["checks"]:
                if a.dry_run and level != "PASS":
                    log.say(f"  (dry run, expected) {level}  take {take}: {text}")
                else:
                    log.mark(level, f"take {take}: {text}")
            for s, i in res["imu"].items():
                log.say(f"    {i['label']}: {i.get('samples')} samples, {i.get('rate_hz')} Hz, "
                        f"backward {i.get('backward_pct')} %, no_edge {i.get('ts_no_edge')}, "
                        f"rescued {i.get('ts_rescued')}, gaps {i.get('seq_gaps')}, resets {i.get('resets')}")
        complete = True
        return 0
    except Stop:
        return 1
    except KeyboardInterrupt:
        log.say("\ninterrupted")
        return 1
    except Exception as exc:                     # anything unexpected is a failure with its traceback
        import traceback
        (out_dir / "error.log").write_text(traceback.format_exc())
        log.counts["FAIL"] += 1
        log.say(f"  FAIL  unexpected error: {exc!r} (traceback in error.log)")
        return 1
    finally:
        write_report(out_dir, log, results, a.dry_run, complete)


def write_report(out_dir: Path, log: Log, results: dict, dry: bool = False, complete: bool = True) -> None:
    verdict = "FAILED" if log.counts["FAIL"] else ("PASSED WITH WARNINGS" if log.counts["WARN"] else "PASSED")
    if not complete and not log.counts["FAIL"]:
        verdict = "INCOMPLETE (stopped before the end)"
    if dry:
        verdict = "DRY RUN " + ("FAILED" if log.counts["FAIL"] else "COMPLETE (no hardware, nothing tested)"
                                if complete else "INCOMPLETE")
    md = [f"# Firmware {FW_VERSION} IMU bench test: {verdict}", "",
          f"{log.counts['PASS']} pass, {log.counts['WARN']} warnings, {log.counts['FAIL']} failures", ""]
    if results:
        md += ["## IMU timing per take", ""] + imu_table(results) + [""]
        md += [f"- take {t}: {TAKES[t]}" for t in results] + [""]
    md += ["## Log", "", "```"] + log.lines + ["```", ""]
    (out_dir / "REPORT.md").write_text("\n".join(md))
    (out_dir / "report.json").write_text(json.dumps({"verdict": verdict, "counts": log.counts,
                                                      "takes": results}, indent=1, default=str))
    archive = out_dir.with_suffix(".tar.gz")
    with tarfile.open(archive, "w:gz") as t:
        t.add(out_dir, arcname=out_dir.name)
    print(f"\n{verdict}. Archive of the results: {archive}")
    print(f"(summary: {out_dir / 'REPORT.md'})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--repo", default=".", help="repository root (default: the current folder)")
    ap.add_argument("--out", default="~/jtsmm_data", help="where the results folder goes (default ~/jtsmm_data)")
    ap.add_argument("--takes", default="a,b,c", help="takes to record, e.g. a or a,c (default a,b,c)")
    ap.add_argument("--duration", type=float, default=60.0, help="seconds per take (default 60)")
    ap.add_argument("--skip-build", action="store_true", help="firmware already built and tested")
    ap.add_argument("--skip-native", action="store_true", help="native extension already rebuilt")
    ap.add_argument("--skip-flash", action="store_true", help="never flash (fails unless 1.2.0 is on the HAT)")
    ap.add_argument("--yes", action="store_true", help="do not wait for Enter before each take")
    ap.add_argument("--shield-off", action="store_true",
                    help="IMU cable shields not connected on the bench: takes a and c only")
    ap.add_argument("--imu-only", action="store_true",
                    help="no cameras on the bench: test the IMU path only (see the module docstring)")
    ap.add_argument("--dry-run", action="store_true",
                    help="no hardware: skip build, flash and selftest, record mock takes")
    ap.add_argument("--analyze", nargs="+", metavar="SESSION.h5", help="only analyse existing sessions")
    a = ap.parse_args()
    if a.analyze:
        results = {Path(p).parent.name: analyze(Path(p)) for p in a.analyze}
        for name, r in results.items():
            print(f"\n{name}")
            for level, text in r["checks"]:
                print(f"  {level}  {text}")
        print("\n" + "\n".join(imu_table(results)))
        return 1 if any(c[0] == "FAIL" for r in results.values() for c in r["checks"]) else 0
    return bench(a, Log())


if __name__ == "__main__":
    sys.exit(main())
