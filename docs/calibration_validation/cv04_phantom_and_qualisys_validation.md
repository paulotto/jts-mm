<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# cv04 — Phantom and Qualisys validation

This page is kept as history. It held the validation plan of the design phase, a comparison with a
Qualisys camera system and a motorized phantom. The validation that was run is described in
[`cv05`](cv05_reference_validation_protocol.md), and its results are in
[`an14`](../analysis/an14_system_validation.md).

| Part of the plan | Status |
|------------------|--------|
| Comparison with Qualisys | done after the protocol of `cv05`, with clocks registered offline |
| Trueness | measured on a printed step ladder instead of a phantom |
| Phantom rig for trueness in motion | not built, idea for future work (§3) |

## 1. Two kinds of error

Precision is the spread of repeated measurements around their mean. Trueness is the distance of this
mean from the true value. A comparison with another camera system shows agreement. Trueness needs an
object of known geometry.

## 2. Qualisys comparison

The plan locked both systems with a shared trigger signal or a flashing light. The validation used
neither. Both clocks were registered afterwards from shared motion, without any wire between the
systems ([`cv05` §3](cv05_reference_validation_protocol.md#3-synchronization-without-a-common-clock)).

## 3. Phantom rig (future work)

A motorized stage moves the jaw and head arrays along a known path. The encoders of the stage give
the true pose, and the difference to JTS-MM is the measurement error. The step ladder of `cv05`
covers static positions, while the stage would also cover motion.

| Item | Plan |
|------|------|
| Stage | three linear axes with a tilt and rotation stage, about 30 cm working volume |
| Repeatability | better than 50 µm and 0.05° per axis |
| Cost and effort | about 1500 EUR, 1 to 2 months of work |
| Time link | the stage sends a pulse at each programmed point, JTS-MM would have to timestamp it |

| Trajectory | What it shows |
|------------|---------------|
| Grid of about 100 static poses, ±50 × ±50 × ±20 mm, ±30° | bias and noise over the volume |
| Cyclic motion at about 50 mm/s, the speed of jaw opening | error in motion |
| Steps with rest between them | delay and settling |

## See also

- [`cv05` reference validation protocol](cv05_reference_validation_protocol.md)
- [`an14` system validation](../analysis/an14_system_validation.md)

<!-- docs-reviewed: 2026-12-30 -->
