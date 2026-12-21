# Proposal

Resumed December 21, 2026. Compare WZ FCA and Majestic, including the original Majestic Max smoothing masks.

## Why

Legacy artists detached smoothing boundaries to keep adjacent surfaces from shading together. Welding those surfaces could make restored meshes easier to edit if Blender preserves their shading.

## What Changes

- Explore an optional post-import weld within one mesh, using original corner normals to identify sharp boundaries and retain shading on shared vertices.
- Test WZ FCA first. Keep the source available for comparison and verify both export smoothing methods.
- Keep ordinary import and export unchanged. Exclude subdivision, creases, automatic repair and reconstruction of numbered Max smoothing groups.

## Capabilities

### New Capabilities

- `welded-mesh-shading` covers editing imported geometry while preserving corner shading.

### Modified Capabilities

None.

## Impact

Future Blender mesh editing, source correspondence, regression tests and artist instructions. No MOD format changes or additional dependencies.
