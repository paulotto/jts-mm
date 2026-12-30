#!/usr/bin/env python3
# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Build the release folders ``experiments/*/supplementary_results/`` from the paper exports.

Two folders, one per paper study:

* ``experiments/dataset_study/supplementary_results/`` (study ``dataset``): the items that the
  JNER data-set paper states in one sentence each and cites from the release. The JNER
  shortening round (2026-11-11) and the split into two papers (2026-11-12) moved them out of
  Additional file 1 Part B.
* ``experiments/jtsmm_validation/supplementary_results/`` (study ``systems``, release v1.1.0):
  every result figure and table of the main text and the supplement of the systems paper (IEEE
  Sensors Journal), which states that the analysis code and its results are openly available,
  plus ``numbers.csv`` with every number macro of its paper set.

Per item a folder holds

* ``<label>.pdf``: the figure or table with its full caption, sources, snapshot and code
  version (the export's ``captioned/`` PDF);
* ``<label>.csv``: the data behind it (the figure's ``source_data.csv`` or the table's CSV;
  first line: a provenance comment). A CSV above ``ZIP_ABOVE_MB`` is stored as
  ``<label>.csv.zip`` (one member ``<label>.csv``, deterministic), so that per-frame data
  stay small in the repository;

plus ``index.csv`` and a ``README.md`` with the snapshot and the bundle checksums. Items and
the one-line descriptions are fixed in the study specs below. Every file comes from the export
(``biomech export --paper ...``), never from hand edits.

**Pins.** The export folder, the pinned snapshot and the variant come from the paper set
(``experiments/<study>/paper_*.yaml``). The build refuses an export whose snapshot is not the
pinned one. After a pin move, one command exports both paper sets again and rebuilds both
folders (``--export`` runs the study's ``make`` export target first):

    software/jtsmm/.venv/bin/python scripts/paper/build_supplementary_results.py --export

Without ``--export`` the existing exports are read. A file is rewritten only when its content
changed (CSV: the rows and the provenance line without its export time; PDF: the whole text,
provenance line included), so a re-export of the same snapshot from the same commit leaves the
repository clean. Files of items that are no longer released are listed, never deleted.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import shutil
import subprocess
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ZIP_ABOVE_MB = 5.0      # the exporter's warn level per file (file size limit of the public export)
FORCE_PDF = False       # --force-figures: a design change leaves the PDF text unchanged

# -- data-set paper (JNER) -------------------------------------------------------------------

# (export label, claim label of the paper, one line on what it shows); paper order A, B, C
RELEASE_DATASET = [
    ("suppTabAcquisition", "methods (X11)",
     "Acquisition quality per take: camera frame drops, camera time-base residual, lag of the "
     "jaw IMU behind the optics, epipolar error of the stereo calibration in use."),
    ("suppLowpassBound", "S2",
     "Peak opening angular velocity under the primary pose low-pass and the low-pass "
     "sensitivity runs, which shows that the velocity requirement is a lower bound."),
    ("suppBandwidth", "X1",
     "Jaw angular-velocity bandwidth per task and participant: raw IMU power quantiles and the "
     "part confirmed by the IMU-optical coherence."),
    ("suppNullVariants", "C1",
     "Hinge residual against every noise-only null (bench, in vivo, sensitivity nulls, hinge at "
     "the joint) and the condyle-based outcomes under the plausibility variants."),
    ("suppImpedance", "methods (D21)",
     "Electrode-skin impedance per channel from the check before each take, and against the "
     "rest signal level of the motion take."),
    ("tabImpedance", "methods (D21)",
     "Correlations between the pre-take electrode impedance and the rest signal of the motion "
     "take (pooled, within participants, within muscles)."),
    ("suppActivationMap", "S1",
     "Median normalized EMG envelope per task and muscle over the participants."),
    ("suppVariability", "S2",
     "Opening-angle waveform similarity (CMC) within and between participants, and the cycles "
     "needed for a stable participant mean."),
    ("suppUsabilityFlow", "C2",
     "Channel-cycles through the gates of the onset analysis (first-onset rule), the "
     "denominator of the C2 test."),
    ("suppDetectors", "C2",
     "Opening lead under every combination of onset detector, mechanical onset and onset rule."),
    ("suppReleaseSweep", "X3",
     "Causal closer-release detector over its drop threshold and hold time: detection above "
     "chance and decision time."),
    ("suppHTwoPower", "X3",
     "Simulated power of a future confirmatory closer-release test against the number of "
     "participants."),
    ("suppCompute", "X4",
     "Simulated real time: compute per 20-ms chunk, its ratio to signal time, the one-off "
     "calibration and the decision delay."),
    ("tabRequirementsIntent", "C2, X3",
     "Requirements from muscle timing and intent: leads, closer release and decoding relative "
     "to the jaw motion, with the shift null."),
    ("timingCues", "C2",
     "Every timing cue relative to the motion onset (opener and closer cues, causal IMU "
     "detector) and the lag from EMG to the acceleration it drives."),
    ("tabSequence", "X6",
     "Cohort tests of the order of muscle and motion events with supporting and structure rows "
     "and the decision of the hypothesis family."),
    ("release", "X3",
     "Causal closer-release detector: detection against chance, anticipation and false "
     "releases offline and in simulated real time, every setting."),
    ("online", "X4",
     "Simulated real-time decoding: balanced accuracy, latency, false activations at rest and "
     "compute per chunk."),
    ("tabDecodingRealtime", "X4",
     "Seven-class decoding in simulated real time: balanced accuracy, latency, false "
     "activations, comparison with IMU alone."),
    ("suppAblation", "X10",
     "Decoding with the EMG features of one muscle group left out, per participant."),
    ("tabCameraFree", "X5",
     "Camera-free estimates per step: opening and incisor RMSE against the optics with the "
     "verdict against the bounds and the paired contrasts."),
    ("robustnessRuns", "S2",
     "Opening lead and closer release in the primary analysis and in each sensitivity run of "
     "the robustness table."),
]

# Data files of the export's `additional` list released as they are (label, claim, shows)
RELEASE_DATA_DATASET = [
    ("workspaceEnvelope", "requirements",
     "Coordinates of the cohort workspace envelope of the incisal point in the sagittal and the "
     "frontal plane (the blue area of the requirements figure (a, b)), mm from the rest position."),
]

README_DATASET = """<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Supplementary results of the requirements paper (JNER)

This folder holds the figures and tables that the paper states in one sentence each and cites
from the public release. `scripts/paper/build_supplementary_results.py` generates every file
from the paper export, so nothing here is edited by hand.

| File | Content |
|---|---|
| `index.csv` | One row per item with `item` (the paper's label), `figure` (PDF), `data` (CSV), `kind`, `claim`, `sources` and `shows`. `claim` is the paper's claim label, and "methods" marks a quality check of the methods with its analysis-plan entry. `sources` names the store tables of the analysis pipeline. |
| `<item>.pdf` | The figure or table with its full caption. The line under the caption names the store tables, the snapshot and the code version it was exported from. |
| `<item>.csv` | The data behind it. The first line is a provenance comment (`#`). Figures are in long format (`panel`, `series`, `kind`, `x`, `y`, ...), tables as printed. A file above {zip_mb:g} MB is stored as `<item>.csv.zip` with the CSV as its only member. |
| `workspaceEnvelope.csv` | A data file without a figure (`figure` empty in the index), with the coordinates as the paper cites them. |

The population is the 13 adult participants (pseudonymized P1 to P13, store `{variant}`,
snapshot `{snapshot}`). Claim labels and the analysis plan are in
[`../analysis_plan.md`](../analysis_plan.md), later changes in
[`../change_log.md`](../change_log.md).

## Data snapshot

Every item was computed from one frozen snapshot of the processed data.

- snapshot `{snapshot}` (store `{variant}`)
- analysis code hash `{code_hash}`
- bundle file `{bundle_file}`
- checksum of the content (sha256 over the bundle's manifest, which lists the sha256 of
  every table, and its provenance) `{bundle_sha256}`
- checksum of the bundle file (sha256) `{file_sha256}`

The data set is not part of this release
([data availability](../../../docs/analysis/README.md#data-availability)). A copy of the bundle
can be checked against these values with
`biomech bundle --config experiments/dataset_study/study.yaml --verify <file>` (from the
repository root).

## See also

Up: [`dataset_study/`](../README.md). The results of the systems paper:
[`jtsmm_validation/supplementary_results/`](../../jtsmm_validation/supplementary_results/README.md).
"""

# -- systems paper (IEEE Sensors Journal) ----------------------------------------------------

# (export label, place in the paper, one line on what it shows); paper order, main text first.
# "release only": items that the supplement states in words since its condensed version of
# 2026-12-30. Numbering as in that manuscript; `--manuscript DIR` checks it
# against the manuscript's .aux files.
RELEASE_SYSTEMS = [
    ("valTimebase", "Fig. 3",
     "Time base of both takes: deviation of the frame intervals from their median, frames "
     "assigned to a wrong trigger in a fault replay, and the residual lag to Qualisys in "
     "15-s windows."),
    ("valTableTimebase", "Table III",
     "Camera frame timing, the lag of the jaw IMU behind the optics, and the affine clock "
     "that maps Qualisys onto the JTS-MM master clock, per take."),
    ("valBenchSteps", "Fig. 4",
     "Bench tests of the optical tracking: sketch of the ladder test, step error of both "
     "systems on the 20-mm ladder (frontal, lateral; near, far), and static precision."),
    ("valKinErrorEcdf", "Fig. 5",
     "Share of frames at or below an incisor and a rotation difference to Qualisys in the "
     "movement tasks, in own and in aligned anatomical frames."),
    ("valTableAgreement", "Table IV",
     "RMS differences to Qualisys in own and aligned frames, the incisor scatter at rest and "
     "in the tasks with the Qualisys share, and the equivalence margins."),
    ("valTableFitness", "Table V",
     "Fitness for purpose: the data set's hinge models on both systems, the camera-free "
     "opening against Qualisys, and the data set's sampling chain."),
    ("valSyncCombined", "Fig. S1",
     "Shared clock of JTS-MM and Qualisys from the pointer waved at the start and end of the "
     "take: pointer visibility in both systems and its angular speed after the clock fit."),
    ("assocFaults", "release only",
     "Frame-trigger association of the comparison and the dataset take of T1 and T2 replayed "
     "with injected faults, frames assigned to a wrong trigger and unassigned frames per fault "
     "level."),
    ("valTableMethods", "release only",
     "Sensors, sampling rates and the affine clocks of Qualisys and Delsys with their "
     "held-out residuals."),
    ("valBench", "release only",
     "Step error of both systems on the 20-mm bench ladder per orientation and camera "
     "distance, with the slot residuals, and the static precision."),
    ("valTableLadder", "Table S2",
     "Trueness, scale error, accuracy and static precision on the bench ladder per system, "
     "orientation and camera distance."),
    ("valTableEmgBench", "Table S3",
     "The sEMG front end on the bench per channel, impedance scale against known resistors "
     "and noise with shorted inputs next to the in-vivo check."),
    ("valMarkingCombined", "Fig. S2",
     "Point marking of JTS-MM against Qualisys, landmark distances, the error budget of teeth "
     "and condyles, and the frame errors from the marks and from motion."),
    ("valTableMarking", "Table S4",
     "Point marking as RMS difference of the tooth distances, frame angle differences, the "
     "incisor offset at rest and the precision of the pointer tip."),
    ("valLabelSwaps", "release only",
     "Marker label swaps of the motion-capture software, corrected before every result, with "
     "the label margin of each Qualisys body."),
    ("valKinPlanesPaperGrid", "Fig. S3",
     "Lower-incisor paths of both systems in the sagittal and the frontal plane for the four "
     "protocol tasks, frames aligned."),
    ("valKinWaveformsSensors", "Fig. S4",
     "Open-close cycles of both systems, frames aligned, with the mean difference, its 95 % "
     "band and the SPM clusters."),
    ("valMotionAgreement", "release only",
     "Bias of cycle amplitude, incisor excursion and rotation excursion per task, with 95 % "
     "CIs, frames aligned."),
    ("valTableSegmentsBoth", "Table S5",
     "Jaw-in-head difference per movement task, RMS of the incisor distance and of the "
     "rotation angle, in own and aligned frames."),
    ("valTableFeaturesBoth", "Table S6",
     "Cycle-feature agreement in own and aligned frames, Bland-Altman bias with its 95 % CI, "
     "concordance and margin."),
    ("valBudget", "Fig. S5",
     "Error budget of the motion difference to Qualisys, split in quadrature into a Qualisys "
     "and a JTS-MM part, for incisor, condyles and rotation at rest and in the tasks."),
    ("valImuAlone", "Fig. S7",
     "Opening angle from the calibrated IMUs alone against Qualisys per movement task in "
     "recording order, next to the optics."),
    ("valFusionDropout", "Fig. S6",
     "Difference to Qualisys on simulated optical dropouts against the gap length, per "
     "estimator, rotation and incisor."),
    ("valFusionSmoothingOpenClose", "Fig. S8",
     "Incisor of T1 over 4 s of open-close for the optics and the fused estimates, with the "
     "difference to Qualisys and its part above 6 Hz per task."),
    ("valErrorsVsEffects", "Fig. S9",
     "Equivalence margins of the matching cycle features next to the effects in the data set, "
     "and their ratio."),
    ("valSampling", "release only",
     "Peak velocities after 40-Hz optics and the data-set processing, and the opening-rate "
     "bandwidth of Qualisys."),
    ("valEmgProfilesBothOpenCloseOverlayAll", "Fig. S10",
     "Open-close activation profiles of the six muscles, JTS-MM (data-set take) and Delsys "
     "(comparison take), with Pearson's r, CMC and SPM clusters."),
    ("valTableEmgAgreement", "Table S8",
     "sEMG profile agreement of JTS-MM and Delsys in open-close and chewing, medians over the "
     "muscles."),
    ("valEmgSide", "release only",
     "Side check of the JTS-MM electrode montage against the side-labelled Delsys sensors for "
     "masseter, temporalis and digastric."),
    ("suppParts", "Fig. S11",
     "The 3D-printed parts of the system, rendered from the print geometry."),
    ("suppBom", "Table S10",
     "Cost of one system by subsystem, summed from the line items of the bill of materials."),
]

# aux labels of the main-text items (the supplement uses fig:s-<label> / tab:s-<label>)
MAIN_AUX_SYSTEMS = {
    "valTimebase": "fig:timebase", "valTableTimebase": "tab:timebase",
    "valBenchSteps": "fig:bench", "valKinErrorEcdf": "fig:difference-sources",
    "valTableAgreement": "tab:agreement",
    "valTableFitness": "tab:fitness",
}

README_SYSTEMS = """<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# Supplementary results of the systems paper

This folder holds every result figure and table of the systems paper (IEEE Sensors Journal,
JTS-MM against the commercial references Qualisys and Delsys), main text and supplement, and
the figures behind checks that the supplement states in words (`release only` in the index),
with the data behind each one and every number macro of the paper.
`scripts/paper/build_supplementary_results.py` generates every file from the paper export, so
nothing here is edited by hand.

| File | Content |
|---|---|
| `index.csv` | One row per item with `item` (the paper's label), `figure` (PDF), `data` (CSV), `kind`, `paper` (place in the paper, `S` for the supplement, `release only` for items shown here only), `sources` and `shows`. `sources` names the store tables of the analysis pipeline. |
| `<item>.pdf` | The figure or table with its full caption. The line under the caption names the store tables, the snapshot and the code version it was exported from. |
| `<item>.csv` | The data behind it. The first line is a provenance comment (`#`). Figures are in long format (`panel`, `series`, `kind`, `x`, `y`, ...), tables as printed. A file above {zip_mb:g} MB is stored as `<item>.csv.zip` with the CSV as its only member. |
| `numbers.csv` | Every number macro of the paper set (`\\num<Key>` in the manuscript, which prints a subset), with the printed text, the unrounded value, the unit, the interval, n, and the source as store table, filter and column. The values cited from the requirements study are rows of it too: the five effect sizes of the dataset (`datasetMedian*`) and the required range of motion (`reqOpening`, `reqOpeningAngle`). |

Not in this folder are the setup photograph (Fig. 1), the architecture diagram (Fig. 2) and the
tables that the manuscript writes as text (Tables I, II and S1). The values in Table II are
macros of `numbers.csv`.

## Participant labels

The paper calls the two comparison participants T1 and T2, after their comparison take, so
that they are not read as P1 and P2 of the requirements paper (JNER). The analysis plan, the
change log and the configuration files of this study were written before that and call them
P1 and P2.
{label_lines}
Number macros keep the older form (`...POne` for T1, `...PTwo` for T2).

## Data snapshot

Every item was computed from one frozen snapshot of the processed data.

- snapshot `{snapshot}` (system validation study, two participants)
- analysis code hash `{code_hash}`
- bundle file `{bundle_file}`
- checksum of the content (sha256 over the bundle's manifest, which lists the sha256 of
  every table, and its provenance) `{bundle_sha256}`
- checksum of the bundle file (sha256) `{file_sha256}`

The recordings are not part of this release
([data availability](../../../docs/analysis/README.md#data-availability)). A copy of the bundle
can be checked against these values with
`biomech bundle --config experiments/jtsmm_validation/study.yaml --verify <file>` (from the
repository root). The analysis plan is
[`../analysis_plan.md`](../analysis_plan.md), later changes are in
[`../change_log.md`](../change_log.md).

## See also

Up: [`jtsmm_validation/`](../README.md). The results of the requirements paper:
[`dataset_study/supplementary_results/`](../../dataset_study/supplementary_results/README.md).
"""

# siunitx unit macros of numbers.json in plain text
UNITS = {
    r"\milli\metre": "mm", r"\degree": "deg", r"\percent": "%", r"\hertz": "Hz",
    r"\milli\second": "ms", r"\second": "s", r"\micro\second": "us", r"\micro\metre": "um",
    r"\milli\metre\per\second\squared": "mm/s^2", r"\milli\metre\per\second": "mm/s",
    r"\micro\volt": "uV", r"\degree\per\minute": "deg/min", r"\kilo\ohm": "kOhm",
    r"\gram": "g", r"\euro": "EUR", r"\degree\per\second": "deg/s", r"\decibel": "dB",
    "px": "px", "": "",
}


# a session name carries its recording time: never in a released file
SESSION = re.compile(r"session_\w*?\d{8}T\d{6}Z(?:_[0-9a-f]+)?")
SESSION_TEXT = "(recording session, name not released)"


@dataclass(frozen=True)
class Study:
    name: str
    paper: str                  # paper set, relative to the repository
    target: str | None          # export target of the paper set (None: its default)
    out: str                    # release folder, relative to the repository
    make_dir: str               # folder of the study's Makefile
    make_target: str            # its export target
    release: list               # (label, place, shows)
    readme: str
    place_column: str           # header of the place column in index.csv
    release_data: list = field(default_factory=list)
    numbers: bool = False       # write numbers.csv
    main_aux: dict = field(default_factory=dict)


STUDIES = {
    "dataset": Study("dataset", "experiments/dataset_study/paper_dataset.yaml", "journal",
                     "experiments/dataset_study/supplementary_results",
                     "experiments/dataset_study", "paper-journal",
                     RELEASE_DATASET, README_DATASET, "claim", RELEASE_DATA_DATASET),
    "systems": Study("systems", "experiments/jtsmm_validation/paper_systems.yaml", None,
                     "experiments/jtsmm_validation/supplementary_results",
                     "experiments/jtsmm_validation", "paper",
                     RELEASE_SYSTEMS, README_SYSTEMS, "paper", numbers=True,
                     main_aux=MAIN_AUX_SYSTEMS),
}


# -- comparison: rewrite a file only when its content changed --------------------------------

_EXPORTED = re.compile(r",? exported \S+")


def _csv_text(t: str) -> str:
    """CSV text without the export time of its provenance comment (first line, ``#``)."""
    if not t.startswith("#"):
        return t
    head, _, body = t.partition("\n")
    return _EXPORTED.sub("", head) + "\n" + body


def _csv_key(f: Path) -> str:
    if not f.exists():
        return ""
    if f.suffix == ".zip":
        with zipfile.ZipFile(f) as z:
            return _csv_text(z.read(z.namelist()[0]).decode("utf-8"))
    return _csv_text(f.read_bytes().decode("utf-8"))   # bytes: keep the \r\n of the export


def _pdf_text(f: Path) -> str:
    """The PDF's text, whitespace normalized (the layout shifts with the provenance line)."""
    if not f.exists():
        return ""
    t = subprocess.run(["pdftotext", str(f), "-"], capture_output=True, text=True).stdout
    return " ".join(t.split())


def _copy_pdf(src: Path, dst: Path) -> bool:
    if dst.exists() and not FORCE_PDF and _pdf_text(src) == _pdf_text(dst):
        return False
    shutil.copyfile(src, dst)
    return True


def _zip_bytes(name: str, data: bytes) -> bytes:
    """A zip with one member, byte-identical for identical input (fixed time and mode)."""
    buf = io.BytesIO()
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(info, data, compresslevel=9)
    return buf.getvalue()


def _copy_csv(src: Path, out: Path, label: str) -> tuple[str, bool]:
    """Copy the CSV as ``<label>.csv`` or, above ZIP_ABOVE_MB, ``<label>.csv.zip``."""
    data = src.read_bytes()
    if len(data) > ZIP_ABOVE_MB * 1e6:
        dst = out / f"{label}.csv.zip"
        if dst.exists() and _csv_key(dst) == _csv_text(data.decode("utf-8")):
            return dst.name, False
        dst.write_bytes(_zip_bytes(f"{label}.csv", data))
        return dst.name, True
    dst = out / f"{label}.csv"
    if dst.exists() and _csv_key(dst) == _csv_text(data.decode("utf-8")):
        return dst.name, False
    shutil.copyfile(src, dst)
    return dst.name, True


def _write_if_changed(dst: Path, text: str, key=lambda t: t) -> bool:
    if dst.exists() and key(dst.read_text(encoding="utf-8")) == key(text):
        return False
    dst.write_text(text, encoding="utf-8")
    return True


# -- pins and exports -----------------------------------------------------------------------

def _paper_set(st: Study):
    from biomech import papers   # the venv's biomech (outside the analysis code hash)
    return papers.load(ROOT / st.paper)


def export_dir(st: Study) -> tuple[Path, str | None, str | None]:
    """Export folder, pinned snapshot and variant of the study's paper set."""
    ps = _paper_set(st)
    return ps.target(st.target).out_dir, ps.snapshot, ps.variant


def run_export(st: Study) -> None:
    cmd = ["make", "-C", str(ROOT / st.make_dir), st.make_target]
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)


def load_manifest(st: Study, export: Path, pinned: str | None, variant: str | None,
                  other_snapshot: bool) -> dict:
    if not (export / "manifest.json").exists():
        raise SystemExit(f"{st.name}: no export in {export}: run `make -C {st.make_dir} "
                         f"{st.make_target}` or pass --export")
    manifest = json.loads((export / "manifest.json").read_text())
    prov = manifest.get("provenance") or {}
    got = prov.get("snapshot")
    if (got != pinned or (prov.get("variant") or None) != (variant or None)) and not other_snapshot:
        raise SystemExit(f"{st.name}: the export in {export} is from snapshot {got!r} "
                         f"(variant {prov.get('variant')!r}), the paper set {st.paper} pins "
                         f"{pinned!r} (variant {variant!r}): export again (--export)")
    if (prov.get("git") or {}).get("dirty"):
        print(f"warning: {st.name}: the export was made from a working tree with changes "
              f"({', '.join((prov['git'].get('dirty_paths') or [])[:5])})", file=sys.stderr)
    return manifest


# -- the build ------------------------------------------------------------------------------

def _label_lines(st: Study) -> str:
    """T<k> = P<k> and the participant id, from the per-participant items of the paper set.

    The pseudonym is the 1-based index of the id among the included participants
    (``DataContext.pseudonym``); both comparison participants have items of their own."""
    if not st.numbers:
        return ""
    pids = sorted({str(i.params["pid"]) for i in _paper_set(st).items if i.params.get("pid")})
    if len(pids) != 2:
        raise SystemExit(f"{st.paper}: expected the two comparison participants, got {pids}")
    return (f"T1 is P1 (participant id `{pids[0]}` in the paper set `../paper_systems.yaml`), "
            f"and T2 is P2 (id `{pids[1]}`).")


def _value_text(x: object) -> str:
    """A number as its repr (full precision); a text value (the package versions and commits
    of the provenance macros) as it is."""
    if x is None:
        return ""
    try:
        return repr(float(x))
    except (TypeError, ValueError):
        return str(x)


def _numbers_csv(export: Path) -> tuple[str, int]:
    doc = json.loads((export / "numbers.json").read_text())
    prov = doc.get("provenance") or {}
    rows = []
    # the values a paper cites from the other study (block `cite` of the number definitions) are
    # macros of the manuscript too; their row names the study and snapshot they come from
    entries = dict(doc["numbers"])
    for key, v in (doc.get("cited") or {}).items():
        if key not in entries:
            entries[key] = {**v, "what": f"{v.get('what') or ''} (cited from the "
                                         f"{v.get('cited_as') or 'other study'}, snapshot "
                                         f"{v.get('snapshot')})"}
    for key, v in sorted(entries.items(), key=lambda kv: kv[0].lower()):
        unit = v.get("unit") or ""
        if unit not in UNITS:
            raise SystemExit(f"numbers.csv: unit {unit!r} of {key} has no plain-text name (UNITS)")
        filt = v.get("filter") or {}
        rows.append({
            "key": key, "macro": v.get("macro") or "", "text": v.get("text") or "",
            "unit": UNITS[unit], "ci_text": v.get("ci_text") or "",
            "value": _value_text(v.get("value")),
            "ci_low": "" if not v.get("ci") else repr(float(v["ci"][0])),
            "ci_high": "" if not v.get("ci") else repr(float(v["ci"][1])),
            "n": "" if v.get("n") is None else str(v["n"]), "n_of": v.get("n_of") or "",
            "source": v.get("source") or "",
            "filter": SESSION.sub(SESSION_TEXT, "; ".join(f"{k}={filt[k]}" for k in filt)),
            "column": v.get("column") or "",
            "mean_of": "; ".join(v.get("mean_of") or []),
            "what": SESSION.sub(SESSION_TEXT, " ".join(str(v.get("what") or "").split())),
        })
    buf = io.StringIO()
    buf.write(f"# numbers of {export.name}; source {prov.get('snapshot')}, run "
              f"{prov.get('newest_run')}, exported {prov.get('exported_utc')}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue(), len(rows)


def build(st: Study, export: Path, out: Path, manifest: dict) -> tuple[list[str], list[str], int]:
    """Write the folder; returns (changed files, stale files, item count)."""
    by_label = {it["label"]: it for it in manifest["items"]}
    missing = [lab for lab, _, _ in st.release if lab not in by_label]
    if missing:
        raise SystemExit(f"{st.name}: not in the export: {missing}")
    out.mkdir(parents=True, exist_ok=True)
    changed, rows, keep = [], [], {"README.md", "index.csv"}
    for lab, place, shows in st.release:
        it = by_label[lab]
        files = list(it["files"])
        pdf = next(f for f in files if f.startswith("captioned/"))
        data = next(f for f in files if f.endswith(".csv"))
        if _copy_pdf(export / pdf, out / f"{lab}.pdf"):
            changed.append(f"{lab}.pdf")
        name, ch = _copy_csv(export / data, out, lab)
        if ch:
            changed.append(name)
        keep |= {f"{lab}.pdf", name}
        rows.append({"item": lab, "figure": f"{lab}.pdf", "data": name, "kind": it["kind"],
                     st.place_column: place, "sources": "; ".join(it.get("sources") or []),
                     "shows": shows})
    extra = {a["label"]: a for a in manifest.get("additional", [])}
    for lab, place, shows in st.release_data:
        if lab not in extra or "file" not in extra[lab]:
            raise SystemExit(f"{st.name}: not in the export's additional files: {lab}")
        a = extra[lab]
        name, ch = _copy_csv(export / a["file"], out, lab)
        if ch:
            changed.append(name)
        keep.add(name)
        rows.append({"item": lab, "figure": "", "data": name, "kind": "data",
                     st.place_column: place, "sources": "; ".join(a.get("sources") or []),
                     "shows": shows})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    if _write_if_changed(out / "index.csv", buf.getvalue()):
        changed.append("index.csv")
    if st.numbers:
        text, _ = _numbers_csv(export)
        keep.add("numbers.csv")
        if _write_if_changed(out / "numbers.csv", text, key=_csv_text):
            changed.append("numbers.csv")
    prov = manifest.get("provenance") or {}
    bundle = prov.get("bundle") or {}
    readme = st.readme.format(
        snapshot=prov.get("snapshot") or "not recorded",
        variant=prov.get("variant") or "primary",
        code_hash=prov.get("code_hash") or "not recorded",
        bundle_file=bundle.get("file") or "not recorded",
        bundle_sha256=bundle.get("bundle_sha256") or "not recorded",
        file_sha256=bundle.get("sha256") or "not recorded",
        zip_mb=ZIP_ABOVE_MB, label_lines=_label_lines(st))
    if _write_if_changed(out / "README.md", readme):
        changed.append("README.md")
    stale = sorted(p.name for p in out.iterdir() if p.is_file() and p.name not in keep)
    return changed, stale, len(rows)


def check_numbering(st: Study, manuscript: Path) -> list[str]:
    """Places of the index against the manuscript's .aux files (systems paper)."""
    labels: dict[str, str] = {}
    for aux in ("sensors_journal_2026_jtsmm.aux", "supplementary.aux"):
        f = manuscript / aux
        if not f.exists():
            return [f"{f} not found (compile the manuscript first)"]
        for m in re.finditer(r"\\newlabel\{([^}]+)\}\{\{([^}]+)\}", f.read_text(errors="replace")):
            labels[m.group(1)] = m.group(2)
    bad = []
    for lab, place, _ in st.release:
        if place == "release only":
            continue
        kind = "Table" if place.startswith("Table") else "Fig."
        aux = st.main_aux.get(lab) or f"{'tab' if kind == 'Table' else 'fig'}:s-{lab}"
        got = labels.get(aux)
        if got is None or f"{kind} {got}" != place:
            bad.append(f"{lab}: index says {place}, manuscript {aux} = {got}")
    return bad


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--study", choices=[*STUDIES, "all"], default="all")
    ap.add_argument("--export", action="store_true",
                    help="export the paper set(s) again first (`make -C <study> <target>`), "
                         "after a pin move")
    ap.add_argument("--export-dir", type=Path,
                    help="read this export instead of the paper set's (one study only)")
    ap.add_argument("--out", type=Path, help="write here instead of the release folder (one "
                                             "study only; for a comparison)")
    ap.add_argument("--allow-other-snapshot", action="store_true",
                    help="accept an export whose snapshot is not the pinned one")
    ap.add_argument("--manuscript", type=Path,
                    help="systems paper: check the figure and table numbers of the index "
                         "against the manuscript's .aux files")
    ap.add_argument("--force-figures", action="store_true",
                    help="copy every PDF again (after a change of the figure design, which "
                         "the text comparison cannot see)")
    a = ap.parse_args()
    global FORCE_PDF
    FORCE_PDF = a.force_figures
    names = list(STUDIES) if a.study == "all" else [a.study]
    if (a.export_dir or a.out) and len(names) != 1:
        ap.error("--export-dir and --out need one --study")
    failed = False
    for name in names:
        st = STUDIES[name]
        if a.export:
            run_export(st)
        export, pinned, variant = export_dir(st)
        export = a.export_dir or export
        manifest = load_manifest(st, export, pinned, variant, a.allow_other_snapshot)
        out = a.out or ROOT / st.out
        changed, stale, n = build(st, export, out, manifest)
        snap = (manifest.get("provenance") or {}).get("snapshot")
        print(f"{out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}: {n} items from "
              f"{snap}; changed: {', '.join(changed) or 'nothing'}")
        if stale:
            failed = True
            print(f"  files of items no longer released (remove them by hand): {stale}",
                  file=sys.stderr)
        if a.manuscript and st.main_aux:
            bad = check_numbering(st, a.manuscript)
            for b in bad:
                print(f"  numbering: {b}", file=sys.stderr)
            failed |= bool(bad)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
