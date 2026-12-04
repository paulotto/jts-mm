# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

# README media (docs/media/). Run from the repository root: make -C scripts/media all
#   EXTERNAL=DIR      fallback folder for hero.mp4 and timebase.mp4 should they outgrow their
#                     limits (all videos live in docs/media)
#   SENSORS_FIG=DIR   figure folder of the systems paper's Fig. 2 (architecture import)
#   RIG_PHOTO=FILE    rig photo or its cut-out (rig.webp)
#   WORN_PHOTO=FILE   cut-out of the worn system with the electrodes, jtsmm_t2_cut.jpg (worn.webp)
#   PHOTOS=DIRS       folders with the originals of the build photos (build_photos.yaml; photos)
#   ALLOW_STALE=1     read the pinned snapshot although the analysis code changed since its freeze
#   BLENDER=PATH      Blender 4.2 or newer (fit); JTSMM_HEAD_ASSETS must name the CC0 head bundle,
#                     JTSMM_LOGOS the TU Darmstadt and SIM logo SVGs (optional, ':'-separated)
#   WIDTH=PX          fit: width of the composed canvas (16:9; default 1920), the render scales with it
#   MP4_WIDTH=PX, WEBP_WIDTH=PX, STILL_WIDTH=PX   fit: output widths (default: the storyboard)

ROOT    := $(abspath $(CURDIR)/../..)
PY      ?= $(ROOT)/software/jtsmm/.venv/bin/python
MECH_PY ?= $(ROOT)/hardware/mechanical/.venv/bin/python
EXTERNAL ?=
SENSORS_FIG ?=
RIG_PHOTO ?=
WORN_PHOTO ?=
PHOTOS ?=
ALLOW_STALE ?=
BLENDER ?= blender
SAMPLES ?= 32
WIDTH ?=
MP4_WIDTH ?=
WEBP_WIDTH ?=
STILL_WIDTH ?=
FIT_SIZE := $(if $(WIDTH),--width $(WIDTH)) $(if $(MP4_WIDTH),--mp4-width $(MP4_WIDTH)) \
            $(if $(WEBP_WIDTH),--webp-width $(WEBP_WIDTH)) $(if $(STILL_WIDTH),--still-width $(STILL_WIDTH))

EXT := $(if $(EXTERNAL),--external $(EXTERNAL))

.PHONY: all hero architecture rig worn hat parts parts3d results strip timebase fit fit-review build-figs assembly photos

all: hero architecture hat parts parts3d results strip timebase fit build-figs assembly photos $(if $(RIG_PHOTO),rig) $(if $(WORN_PHOTO),worn)

hero:
	cd $(ROOT) && $(PY) scripts/media/hero.py $(EXT) $(if $(ALLOW_STALE),--allow-stale)
	cd $(ROOT) && $(PY) scripts/media/hero.py --theme dark $(if $(ALLOW_STALE),--allow-stale)

architecture:
	cd $(ROOT) && $(PY) scripts/media/architecture.py $(if $(SENSORS_FIG),--source $(SENSORS_FIG))

rig:
	cd $(ROOT) && $(PY) scripts/media/rig_photo.py --source $(RIG_PHOTO)

worn:
	cd $(ROOT) && $(PY) scripts/media/worn_photo.py --source $(WORN_PHOTO)

hat:
	cd $(ROOT) && $(PY) scripts/media/hat.py

parts:
	cd $(ROOT) && $(MECH_PY) scripts/media/parts.py

parts3d:
	cd $(ROOT) && $(PY) scripts/media/parts_3d.py

# build guide (docs/media/assembly/): connector map and cable wiring (SVG with layers + PNGs)
build-figs:
	cd $(ROOT) && $(PY) scripts/media/hat_connectors.py
	cd $(ROOT) && $(PY) scripts/media/wiring.py

# build guide: assembly views of the arrays and the pointer tip (Blender)
assembly:
	cd $(ROOT) && $(BLENDER) --background --factory-startup --python scripts/media/assembly_scene.py -- --samples $(SAMPLES)

# build guide: photos from their originals (PHOTOS=folders), grey cards for those still missing
photos:
	cd $(ROOT) && $(if $(PHOTOS),$(PY) scripts/media/build_photos.py process --source $(PHOTOS) &&) $(PY) scripts/media/build_photos.py placeholders

results:
	cd $(ROOT) && $(PY) scripts/media/results.py

# results strip of the top README (light and dark), from the paper exports of the paper sets
strip:
	cd $(ROOT) && $(PY) scripts/media/results_strip.py

timebase:
	cd $(ROOT) && $(PY) scripts/media/timebase.py $(EXT)

# fit and landmark animation (Blender, Eevee): fit.webp, fit_still.png, fit.mp4
fit:
	cd $(ROOT) && $(BLENDER) --background --factory-startup --python scripts/media/fit_scene.py -- \
	    --prepare --animation --samples $(SAMPLES) $(FIT_SIZE) $(if $(ALLOW_STALE),--allow-stale)

# review stills and the contact sheet of the storyboard (docs/media/review/)
fit-review:
	cd $(ROOT) && $(BLENDER) --background --factory-startup --python scripts/media/fit_scene.py -- \
	    --prepare --still all --contact-sheet --samples $(SAMPLES) $(if $(WIDTH),--width $(WIDTH)) \
	    $(if $(ALLOW_STALE),--allow-stale)
