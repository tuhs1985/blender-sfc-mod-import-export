# Blender 5.3.1 verification, 2026-12-21

The export browser was inspected on the stock Orion Pirates FCA. It showed all three LODs, switching distances and optional material settings. Blender Normals was initially selected. The local screenshot is in output/export-review.png.

- tests/blender_export_modes.py checked fresh, unchanged, transformed, UV-edited, shading-edited, welded and reconstructed meshes, plus changed quad correspondence and LOD membership. The preview and writer were exercised around 65,000 and 65,536 vertices, including a split that exceeded capacity and the combined break limit.
- tests/blender_editing.py crossed all five import choices, both Restore Quads settings, three export choices and both pack settings on standard and break fixtures. Of 120 attempts, 112 wrote a matching MOD and companion. The eight Preserve Original requests on reconstructed fixtures were rejected before writing. The test compares oriented triangle cycles, diagonals, UVs, material assignments, point positions, break IDs, original geometry records on replay and mesh snapshots. Pack selection left both model and companion bytes unchanged.
- tests/blender_daedalus.py checked the intentionally inward caps with a reversed-triangle negative control. Automatic import with and without restored quads passed both Blender Normals and Split Surfaces, alongside the legacy and standalone-weld cases.

See the [editing file checks](../save-mod-editing-metadata/evidence.md) and [reconstruction comparisons](../offer-editable-smoothing/evidence.md). Testing was local to Blender and the project parser. There was no in-game or external viewer verification of this build.
