# Tasks

## 1. Integration

- [x] 1.1 Capture regression cases for scene 19, steep continuous folds, unsafe joins, and empty seam or quad sets before porting the reviewed rules.
- [x] 1.2 Integrate reconstruction per LOD and break piece, keeping stored normals, Flat, legacy boolean calls and the standalone weld command intact.
- [x] 1.3 Connect the metadata validator, add the five-mode dropdown with Automatic selected and show explanations and the actual restoration path. Keep Restore Quads independent.
- [x] 1.4 Document the new default, topology changes, fidelity option and manual cleanup in the README and user guide.

## 2. Verification

- [x] 2.1 Inspect the file browser at narrow and normal widths. Verify all five modes with Restore Quads on and off on standard and break models, including valid, missing and rejected metadata.
- [x] 2.2 Compare a fresh rebuild with scene 19 and the fleet review. Check the original Taldren LCA and preserve the Daedalus cap winding in both export modes.
- [x] 2.3 Verify UVs, materials, face orientation, break pivots, save and reopen, and the correct use of stored versus edited shading on export. Run focused regressions and strict OpenSpec validation.
- [x] 2.4 Verify automatic quad selection with matching, absent and invalid companions, file changes and explicit overrides.
