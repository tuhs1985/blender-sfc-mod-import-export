# Editable smoothing verification, 2026-12-21

Blender 5.3.1 rebuilt the first LOD from each original MOD with Automatic, Restore Quads enabled and no companion. tests/blender_smoothing.py matched reference meshes by the original file digest. The reference files and ship data remain local.

| Reference | Models | Changed sharp flags | Largest corner normal vector difference |
| --- | --- | ---: | ---: |
| Scene 19 | Majestic, Siren, WZ FCA | 0 | 0 |
| Federation 2.564 | FFF, FDD, FCL, FCA, FDN, FBB | 0 | 0 |
| Stock Orion Pirates installation | FCA, KCA, RCA, GCA, HCA, LCA | 0 | 0 |

Vertex positions, face and edge order, material indices, smooth flags and UVs matched as well. These results establish agreement with the reviewed meshes on these inputs. They cannot measure recovery of unknown original Max groups. The Lyran continuous folds are unchanged. No additional global angle cutoff or ship-specific exceptions were introduced.

Tests also covered an isolated triangle, a steep continuous fold, a detached seam, point contact, overlapping opposite faces, same-direction edges and re-export after editing a mesh on which nothing welded. The standalone weld tests still pass. See the [editing file round trips](../save-mod-editing-metadata/evidence.md) and [export checks](../clarify-mod-export/evidence.md) for debris, legacy calls, save and reload, caps and mode coverage.

In Blender 5.3.1 the file browser matched a.mod to a.sfcmeta and checked Use Saved Settings, Restore Saved Smoothing and Restore Quads. Switching to b.mod without a companion reset the options to Automatic and triangles. Switching back restored the preset. Clearing the preset selected Reconstruct Smoothing and triangles. Reapplying it and clearing only Restore Quads retained saved shading. See output/preset-valid.png and output/preset-manual.png. tests/blender_editing.py also covers invalid metadata.

Before adding the preset, the import browser opened on Automatic with Restore Quads initially off. At a 240-pixel options width, the five explanations and warning fit. At 184 pixels the labels and explanations wrapped, with scrolling for the extended quad explanation. Local captures are output/import-review.png and output/import-slim.png.

For local comparisons, run tests/blender_smoothing.py from factory-startup Blender. After the double dash, pass the review .blend followed by the matching original MOD paths. Pass the word roundtrip in place of the .blend for export and saved reimport checks. The self-contained tests run with no file arguments.
