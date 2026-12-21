# Tasks

## 1. Establish pairing evidence

- [x] 1.1 Compare legacy FCA triangle ordering with known authored quads and intentional triangle pairs exported through both mesh paths. Document collisions and limits on exact recovery.
- [x] 1.2 Add tests for convex pairs, competing diagonals, nonmanifold edges, UV seams, material changes and sharp normals.

## 2. Restore and verify

- [x] 2.1 Add the default-off import control, caution text and conservative post-import pairing for each LOD and break piece.
- [x] 2.2 Retain source correspondence and invalidate stale pairs after edits. Test unchanged ordered triangle replay and edited triangulation.
- [x] 2.3 Check Blender import with smoothing on and off, verify MOD Viewer output on a representative sample and document limits.

## 3. Resolve competition using local diagonal patterns

- [x] 3.1 Test threshold boundaries, alternative patterns, isolated groups and compatibility safeguards.
- [x] 3.2 Implement local inference under Restore Quads and update instructions.
- [x] 3.3 Cross-check the study, verify Blender replay and record evidence.

## 4. Native four-corner polygons

- [x] 4.1 Test mixed records, independent import and Max triangulation.
- [x] 4.2 Implement import and export across retained and evaluated geometry.
- [x] 4.3 Verify the installed planet and ship regressions in Blender, document and package.

See [ordering experiments, verification and limits](../../../../docs/quad-restoration.md).

## 5. Recovery for subdivision

- [x] 5.1 Establish a repeatable Scene 02 comparison and failing tests for ordered confidence, direction and diagonal handling.
- [x] 5.2 Implement optional strip and path matching, curvature and repeated geometry evidence with seam and replay checks.
- [x] 5.3 Verify subdivision, disrupted controls, other ships and companion evidence. Document results and limitations.

## 6. Bound error amplification

- [x] 6.1 Reproduce the sparse corruption failures and add repeatable injection and regression tests.
- [x] 6.2 Bound transfer and improve supported matches without weakening compatibility or replay.
- [x] 6.3 Check Majestic subdivision, controls, other models, package and document evidence.
