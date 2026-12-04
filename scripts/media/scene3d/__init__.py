# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Shared library of the Blender scenes of JTS-MM (README fit animation, graphical abstract).

Modules without ``bpy`` (usable in the venv and in Blender): ``assets`` (asset lookup, fetch,
mesh checks), ``geometry`` (rigid transforms, anatomical frames as ``biomech.frames`` builds
them, STL reading, tag seats and body frames). Modules with ``bpy``: ``blender`` (materials,
primitives, labels, triads, dots, lights, Eevee), ``anatomy`` (head and skull, teeth, scan
registration, condyles, skin weights of the jaw), ``emg`` (masticatory muscles and sEMG
electrodes of the graphical abstract), ``parts`` (printed parts, tags, IMU boards, body
frames, the pointer's dart point), ``recorder`` (Raspberry Pi 5 with the JTS-MM HAT from its
KiCad board, the cameras on their base, from the graphical abstract). ``host.py`` runs in the venv and prepares the inputs (YAML, store, tag images).
"""
