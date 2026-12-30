<!--
This file is part of JTS-MM (https://github.com/paulotto/jts-mm).
SPDX-FileCopyrightText: 2026 Paul-Otto Müller
SPDX-License-Identifier: CC-BY-4.0
-->

# First-generation JTS parts

The 3D-printed parts of the first-generation optical jaw tracking system (JTS), kept here as the
`jts` variants of the parts table. The same parts are also published with JTS in
[github.com/paulotto/jaw_tracking_system](https://github.com/paulotto/jaw_tracking_system)
(`models/` and `.resources/images/` there).

JTS-MM replaced all four parts with its own versions (status `superseded` in
[`../parts.yaml`](../parts.yaml)). They stay here so that the parts table, the renders and the
3D viewer can show where each part started.

## Contents

| Path | What it is |
|---|---|
| `models/JTS_Teeth_Attachment.stl` | Teeth attachment, glued to the lower incisors (variant `jts` of `teeth_attachment`) |
| `models/JTS_Mouth_Marker.stl` | Mouth marker (variant `jts` of `mouth_marker`) |
| `models/JTS_Head_Marker.stl` | Head marker (variant `jts` of `head_marker`) |
| `models/JTS_Calibration_Tool.stl` | Calibration tool (variant `jts` of `calibration_tool`) |
| `renders/*_render_blender.png` | Blender renders of the JTS parts and assemblies (`legacy_render` in `parts.yaml`) |

The files are byte-for-byte copies of the JTS release. Units are millimetres, as in every STL
of [`../parts/`](../parts/). JTS publishes them under CC BY-NC-SA 4.0. Their copyright holder
relicenses them in JTS-MM under the CERN-OHL-P-2.0 licence of the other hardware files.

## How to use

```bash
cd hardware/mechanical
make check      # checks every STL path of parts.yaml, these files included
make serve      # 3D viewer at http://127.0.0.1:8072/hardware/mechanical/viewer/
```

## See also

Up: [`hardware/mechanical/`](../README.md). Next: [parts table](../README.md#parts-and-versions),
[mechanical parts design note](../../../docs/hardware/h11_mechanical_parts.md).

<!-- docs-reviewed: 2026-12-17 -->
