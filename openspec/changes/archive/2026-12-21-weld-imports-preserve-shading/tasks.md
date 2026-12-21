# Tasks

Resumed December 21, 2026. See [measured results](../../../docs/weld-shading.md).

## 1. Establish evidence

- [x] 1.1 Reproduce the WZ FCA weld on a disposable copy, inspect the 18 nonmanifold edges and compare weld and normal tolerances.
- [x] 1.2 Add fixtures for split normals, flat faces, smooth UV seams, coincident independent shells, repeated corners and unsafe joins.

## 2. Preserve shading while editing

- [x] 2.1 Implement opt-in welding with corner remapping, sharp boundaries and custom normals. Keep unrelated meshes and ordinary imports unchanged.
- [x] 2.2 Compare evaluated normals, UVs and matched renders before and after welding without subdivision. Include WZ FCA and Majestic with quad restoration on and off.

## 3. Verify export

- [x] 3.1 Check standard LODs and break pieces after save and reopen. Verify current export and both smoothing conversions, including edited topology and MOD Viewer inspection.
- [x] 3.2 Document the supported workflow and limitations based on measured results.
