# This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
# SPDX-FileCopyrightText: 2026 Paul-Otto Müller
# SPDX-License-Identifier: MIT

"""Recipes of the independent recompute of every macro a manuscript uses (J32 A3).

Each module ``recipes/<family>.py`` declares ``KEYS`` (the macro keys it recomputes) and
``run(ctx, R)``; ``ctx`` reads the frozen store (``DataContext``), ``R`` is the
:class:`recipes._common.Recorder`. Rules (J32): no import of ``biomech.stats`` or
``biomech.viz`` and no call of the function that computed the value; numpy, scipy, pandas,
statsmodels and the helpers of ``_common`` / ``recompute.py`` only.
"""
