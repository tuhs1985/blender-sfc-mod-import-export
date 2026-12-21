# Welding detached MOD surfaces

Blender 5.3.1, December 21, 2026. The optional Object Mode command operates on a private mesh copy. It leaves ordinary import unchanged. See the [workflow](user-guide.md#join-detached-surfaces-for-editing).

## Boundary selection

A distance-only trial on WZ FCA with restored quads reduced 6,001 vertices to 4,636 with exact positions and 3,493 at each radius from 0.000001 through 0.0001 in decade steps. At all three nonzero distances, 18 edges gained a third face. Each combined a boundary with an existing two-face edge. Majestic yielded 4,893, 4,586, 4,508 and 4,508 vertices respectively. The smallest tested radius on both plateaus was 0.00001.

At that radius the unrestricted WZ trial flagged 2,191, 2,183, 2,181 and 2,135 potential discontinuities at 0.01°, 0.1°, 1° and 5°. These are diagnostic counts. The command uses Blender's evaluated corner normals, including fallback directions, with a small numerical tolerance instead of a face-angle rule. It joins opposite boundary pairs only and excludes ambiguous endpoints. Matching open boundaries can still be artistically unrelated.

## Before and after

Matched 800 × 520 Cycles renders used a directional normal shader, fixed camera and lighting, four samples and no subdivision. Each changed pixel differed by only one 8-bit step. Corner comparisons used source loop IDs on evaluated meshes. All active UV coordinates matched exactly and Blender validation found no repairs on these welded meshes.

| Model | Vertices before | After | Peak normal change | Changed pixels, triangles | Changed pixels, restored quads |
| --- | ---: | ---: | ---: | ---: | ---: |
| WZ FCA | 6,001 | 3,545 | 0.034° | 35 | 27 |
| Majestic | 6,437 | 4,527 | 0.039° | 45 | 55 |

Peak changes are rounded up. The four Majestic break pieces also stayed below 0.04°. The images sample a single viewpoint per ship.

## Original Max evidence

All 8,119 Majestic triangle index triples matched the cached original Max face records after reversing MOD winding. With Restore Quads off, the following counts compare the two adjacent faces' Max smoothing masks with Blender edge flags after welding.

| Edge | Masks overlap, smooth | Masks overlap, sharp | Masks disjoint, smooth | Masks disjoint, sharp |
| --- | ---: | ---: | ---: | ---: |
| Already shared | 9,838 | 14 | 165 | 0 |
| Newly joined | 0 | 73 | 0 | 1,663 |

Detached sides can carry different normals even when their Max groups overlap. Conversely, some groups with no common bit have identical shading at this shape. The command preserves the shading present in Blender. A later edit may expose boundaries that were indistinguishable in the source MOD.

## Export checks

After a save and reopen, tested Keep Current Export, Direct Corner Normals and Split Smoothing Boundaries with restoration on and off. Checked triangle counts, valid indices, break membership and a subsequent face deletion under Keep Current Export. Stock FCA had no eligible joins across three LODs. An existing validation issue on its unchanged third LOD was left alone. Synthetic tests cover a welded level alongside an unchanged one.

Taldren MOD Viewer displayed textured WZ FCA direct and split exports, Majestic direct and Majestic break split. These were visual load checks. No in-game test was performed. Local models, textures, renders and original Max data stay outside Git.

Run the portable checks with Blender in background factory mode using `--python-exit-code 1 --python tests/blender_weld.py` from the repository root.
