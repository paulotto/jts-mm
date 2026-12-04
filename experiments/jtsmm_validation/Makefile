# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

# System validation study (systems paper) targets. Override the interpreter with
# `make BIOMECH=...`, parallelism with `make JOBS=...` (docs/analysis/an14).
HERE    := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
REPO    := $(abspath $(HERE)../..)
BIOMECH ?= $(or $(shell command -v biomech 2>/dev/null),$(wildcard $(REPO)/software/jtsmm/.venv/bin/biomech),$(error biomech not found: activate the venv or pass BIOMECH=/path/to/biomech))
JOBS    ?= 6
CFG     := --config $(HERE)study.yaml $(if $(DATA),--data-dir $(DATA))
PAPER   := --paper $(HERE)paper_systems.yaml

.PHONY: all paper gallery verify sync-paper sync-paper-additional check-all status integrity-status integrity integrity-paper integrity-outputs

all:
	$(BIOMECH) run $(CFG) -j $(JOBS)

# The systems paper set from its pinned snapshot: preview.pdf with captions, the journal
# upload PDF per figure (figures/<id>/<id>.pdf) and the captioned PDF per item (captioned/).
paper:
	$(BIOMECH) export $(CFG) $(PAPER) --compile --check-size --standalone

# Every depiction of every item, to choose the forms from (gallery.html).
gallery:
	$(BIOMECH) export $(CFG) $(PAPER) --gallery --standalone

# The one export target (systems paper): files and numbers.tex / numbers.json / captions.tex /
# style against the manifest, every item rebuilt from the pinned snapshot (J33 B1).
verify:
	$(BIOMECH) verify-export $(CFG) $(REPO)/data/analysis/jtsmm_validation/paper_systems
	$(BIOMECH) verify-export $(CFG) $(REPO)/data/analysis/jtsmm_validation/paper_sensors_ga

# Copy the export into the IEEE Sensors manuscript (MANUSCRIPT/results; README there) and check
# the manuscript against it. paper-sync runs verify-export first and syncs only a verified
# export (J33 B1).
# folder of the systems-paper manuscript: set MANUSCRIPT=<folder> on the command line
MANUSCRIPT ?= paper/sensors
sync-paper:
	$(BIOMECH) paper-sync $(CFG) $(REPO)/data/analysis/jtsmm_validation/paper_systems --to $(MANUSCRIPT)/results --manuscript $(MANUSCRIPT)

# the same plus the additional files (interactive HTML, supplementary videos; tens of MB)
sync-paper-additional:
	$(BIOMECH) paper-sync $(CFG) $(REPO)/data/analysis/jtsmm_validation/paper_systems --to $(MANUSCRIPT)/results --manuscript $(MANUSCRIPT) --additional

check-all:
	$(BIOMECH) check-outputs $(CFG)

# J33 B9: one entry point for the integrity checks before the submission (the permanent
# procedure of the integrity checks): verify-export, check-paper --strict on the synced
# manuscript and check-outputs. Stops at the first failing step; `make -k integrity` runs
# every step. CHECK_OUTPUTS="--no-figures --no-videos" gives a quick pass.
CHECK_OUTPUTS ?=
integrity: verify integrity-paper integrity-outputs

# Comparison data of the Sensors graphical abstract (paper_sensors_ga.yaml, 2026-11-24).
paper-sensors-ga:
	$(BIOMECH) export $(CFG) --paper $(HERE)paper_sensors_ga.yaml

integrity-paper:
	$(BIOMECH) check-paper $(MANUSCRIPT) --export $(MANUSCRIPT)/results --strict --typed-allow $(HERE)typed_allow.yaml

# The paper gate checks the snapshot the paper reads (its pin), not the live store (J33 B4,
# 2026-11-25: after a re-run on another machine only the snapshots are copied here).
PIN     := $(shell sed -n 's/^snapshot: *\([^ #]*\).*/\1/p' $(HERE)paper_systems.yaml)
integrity-outputs:
	$(BIOMECH) check-outputs $(CFG) --snapshot $(PIN) -j $(JOBS) $(CHECK_OUTPUTS)

status:
	$(BIOMECH) status $(CFG)
