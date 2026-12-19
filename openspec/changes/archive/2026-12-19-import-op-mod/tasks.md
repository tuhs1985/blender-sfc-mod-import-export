# Tasks

## 1. Parsing

- [x] 1.1 Implement distributable bounded parsing for geometry, points and material records, verified with synthetic malformed and valid inputs.
- [x] 1.2 Verify texture resolution, missing-map warnings and material-slot preservation on the original FCA and a second model.

## 2. Blender integration

- [x] 2.1 Implement the import operator and scene creation, verifying separate LODs, names, points, UVs and material assignments in Blender background tests.
- [x] 2.2 Verify cleanup on malformed input and absent textures using Blender background tests.
- [x] 2.3 Document installation, known limitations and a fully specified example; verify installation and import with Blender.

## 3. Integration

- [x] 3.1 Run parser tests, Blender integration checks and strict OpenSpec validation; record the results.
- [x] 3.2 Group imported hardpoints and damage points into separate child collections while preserving other named points and their original order.
- [x] 3.3 Close grouped-point review on existing evidence. Blender smoke checks cover child collections, selection and point round trips. The user confirmed hardpoints and damage points in OP before regrouping. No separate visual sign-off on the Outliner layout was recorded.
- [x] 3.4 Restore imported corner-normal directions in Blender, retaining original raw records and flat material shading; check standard and break fixtures and local OP models.
- [x] 3.5 The user inspected the FCA in Blender, identified deflector and impulse shading differences and accepted the optional Import Smoothing control in v0.4.7. Viewer shading parity remains an open research question. Export UI evidence is recorded in export-standard-mod task 5.11.
- [x] 3.6 Provide an optional, enabled-by-default import smoothing control; verify standard and break imports and original-data preservation when disabled.
