# Tasks

## 1. Storage and correspondence

- [x] 1.1 Record the embedded compatibility probe and storage decision. Use sidecars if OP or viewer evidence is incomplete.
- [x] 1.2 Specify version, binding, limits and ordered mappings. Test invalid counts, unsafe indices, changed files, unsupported versions and conflicting records.
- [x] 1.3 Capture evaluated pre-split mesh decisions through final export ordering for every mode, LOD and break piece. Stage writes and test cancellation, failures and interrupted replacements.
- [x] 1.4 Implement validation and restoration of vertex sharing, sharp flags, flat faces, custom normals and optional exact quads. Connect the Automatic and saved-only paths in offer-editable-smoothing.

## 2. Verification

- [x] 2.1 Verify fresh-session reimports and repeated round trips against a known Blender mesh with intentional triangles, coincident detached parts, UV seams, custom normals, native quads and inward faces.
- [x] 2.2 Test all export choices with and without material packs, both Restore Quads settings, legacy fallback and stale metadata rejection. Check source LCA and Daedalus locally.
- [x] 2.3 Document supported fidelity, file naming, copying, recovery and compatibility evidence. Validate all linked changes.
