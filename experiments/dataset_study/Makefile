# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

# Dataset study targets (requirements paper, JNER; camera-free paper, ICORR 2027). Override
# the interpreter with `make BIOMECH=...`, the session root with `make DATA=...`, parallelism
# with `make JOBS=...`; `make video PID=s03 LAYOUT=kinematics PHASE=open_close SPEED=0.25`
# renders another clip (docs/analysis/an11).
HERE    := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
REPO    := $(abspath $(HERE)../..)
# `biomech` on PATH (activated venv) or the repo venv, so `make` works without activating.
BIOMECH ?= $(or $(shell command -v biomech 2>/dev/null),$(wildcard $(REPO)/software/jtsmm/.venv/bin/biomech),$(error biomech not found: activate the venv or pass BIOMECH=/path/to/biomech))
JOBS    ?= 6
CFG     := --config $(HERE)study.yaml $(if $(DATA),--data-dir $(DATA))
PID     ?= s01
LAYOUT  ?= multimodal
PHASE   ?= chewing
SPEED   ?= 0.5

.PHONY: all check qc paper paper-journal paper-camerafree gallery verify sync-paper sync-paper-icorr sync-paper-additional export-all view status check-all video integrity integrity-paper integrity-outputs

all: check
	$(BIOMECH) run $(CFG) -j $(JOBS)

check:
	$(BIOMECH) cohort check $(CFG)

qc: check
	$(BIOMECH) run $(CFG) --stage qc_cohort -j $(JOBS)

paper: paper-journal

# The requirements paper set (JNER); --standalone writes one upload PDF per figure
# (figures/<id>/<id>.pdf).
paper-journal:
	$(BIOMECH) export $(CFG) --paper $(HERE)paper_dataset.yaml --target journal --compile --check-size --standalone

# The camera-free paper (ICORR 2027, 2026-11-12): X5 in IEEE two-column format
paper-camerafree:
	$(BIOMECH) export $(CFG) --paper $(HERE)paper_camerafree.yaml --target conference --compile --check-size --standalone

# The data strip of the Sensors graphical abstract (paper_sensors_ga.yaml, 2026-11-24).
paper-sensors-ga:
	$(BIOMECH) export $(CFG) --paper $(HERE)paper_sensors_ga.yaml

# Every depiction of every item of the journal set, to choose the forms from (gallery.html).
gallery:
	$(BIOMECH) export $(CFG) --paper $(HERE)paper_dataset.yaml --target journal --gallery --standalone

# Every export target of the study (dataset journal, camera-free conference):
# files and numbers.tex / numbers.json / captions.tex / style against the manifest, every item
# rebuilt from the pinned snapshot (J33 B1).
verify:
	$(BIOMECH) verify-export $(CFG) $(REPO)/data/analysis/icorr2027/paper_dataset/journal
	$(BIOMECH) verify-export $(CFG) $(REPO)/data/analysis/icorr2027/paper_camerafree/conference
	$(BIOMECH) verify-export $(CFG) $(REPO)/data/analysis/icorr2027/paper_sensors_ga

# Copy the journal export into the JNER manuscript (MANUSCRIPT/results: numbers, captions,
# figures and tables by paper label; README there) and check the manuscript against it.
# paper-sync runs verify-export first and syncs only a verified export (J33 B1).
# folder of the JNER manuscript: set MANUSCRIPT=<folder> on the command line
MANUSCRIPT ?= paper/jner
sync-paper:
	$(BIOMECH) paper-sync $(CFG) $(REPO)/data/analysis/icorr2027/paper_dataset/journal --to $(MANUSCRIPT)/results --manuscript $(MANUSCRIPT)

# The camera-free paper (ICORR 2027, 2026-11-12)
# folder of the ICORR manuscript: set ICORR_MANUSCRIPT=<folder> on the command line
ICORR_MANUSCRIPT ?= paper/icorr
sync-paper-icorr:
	$(BIOMECH) paper-sync $(CFG) $(REPO)/data/analysis/icorr2027/paper_camerafree/conference --to $(ICORR_MANUSCRIPT)/results --manuscript $(ICORR_MANUSCRIPT)

# the requirements paper (JNER) plus the additional files (interactive HTML, supplementary
# videos; tens of MB)
sync-paper-additional:
	$(BIOMECH) paper-sync $(CFG) $(REPO)/data/analysis/icorr2027/paper_dataset/journal --to $(MANUSCRIPT)/results --manuscript $(MANUSCRIPT) --additional

# Every registered view (paper, dashboards, data atlas; all perspectives and participants)
# as TikZ + PNG/PDF previews -> data/analysis/icorr2027/export_all/ (git-ignored).
export-all:
	$(BIOMECH) export $(CFG) --all

# J33 B9: one entry point for the integrity checks before a submission (the permanent
# procedure of the integrity checks): verify-export of every target, check-paper --strict on
# both synced manuscripts and check-outputs. Stops at the first failing step; `make -k
# integrity` runs every step. The full check-outputs renders every view (slow: run it on a
# strong machine); CHECK_OUTPUTS="--no-figures --no-videos" gives a quick pass.
CHECK_OUTPUTS ?=
integrity: verify integrity-paper integrity-outputs

integrity-paper:
	$(BIOMECH) check-paper $(MANUSCRIPT) --export $(MANUSCRIPT)/results --strict --typed-allow $(HERE)typed_allow_jner.yaml
	$(BIOMECH) check-paper $(ICORR_MANUSCRIPT) --export $(ICORR_MANUSCRIPT)/results --strict --typed-allow $(HERE)typed_allow_icorr.yaml

# The paper gate checks the snapshot the paper reads (its pin), not the live store (J33 B4,
# 2026-11-25: after a re-run on another machine only the snapshots are copied here).
PIN     := $(shell sed -n 's/^snapshot: *\([^ #]*\).*/\1/p' $(HERE)paper_dataset.yaml)
PINVAR  := $(shell sed -n 's/^variant: *\([^ #]*\).*/\1/p' $(HERE)paper_dataset.yaml)
integrity-outputs:
	$(BIOMECH) check-outputs $(CFG) $(if $(PINVAR),--variant $(PINVAR)) --snapshot $(PIN) -j $(JOBS) $(CHECK_OUTPUTS)

view:
	$(BIOMECH) view $(CFG)

status:
	$(BIOMECH) status $(CFG)

check-all:
	$(BIOMECH) check-outputs $(CFG)

# Synchronized video (+ filmstrip) -> data/analysis/icorr2027/videos/ (git-ignored). Camera
# frames show the participant and are never included here (biomech animate --with-camera).
video:
	$(BIOMECH) animate $(CFG) --pid $(PID) --layout $(LAYOUT) --phase $(PHASE) \
		--speed $(SPEED) --fps 30 --size 1080p --filmstrip
