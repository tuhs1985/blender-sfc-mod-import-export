# Smoothing reconstruction study

## Context

The modeler recalled attaching a ship and detaching selections by smoothing group. Converted Max meshes already contain additional IDs. Centurion and the earlier Macrotus pair preserved all 4,666 and 4,662 triangles respectively across the compared stages. In 21 distinct MOD files, all 434,343 sampled corner vectors agreed within 0.00001 with the face-normal mean per material and vertex. No independent per-face group field emerged. See [prior plugin review](../../../docs/smoothing-review.md) and [weld evidence](../../../docs/weld-shading.md).

## Goals / Non-Goals

Decide whether inferred sharp edges improve editing after custom normals are removed. Keep vertex recovery, mask agreement and visual quality as separate measurements. No numbered group recovery, subdivision, game-rendering claim or change to shipping defaults.

## Decisions

- Use the first LOD of 14 files. Compare opposite triangle sides with matching endpoints. Group nearby coordinates against a fixed representative before inferring continuity. Use original Max connectivity to check joins where available and compare nonzero masks separately. A shared group number across unrelated pieces is weak evidence.
- Compare exact, 0.00001 and 0.0001 weld distances before display scaling. Blender 5.3.1 produced identical target maps at the last two distances except Soulwolf (4,617 versus 4,697 merges). Keep the add-on default at 0.00001. For the local comparison use 0.0001. Exact matching missed 1,113 WZ FCA merges relative to the default.
- Start with intact faces and one-end splits. Evaluate long runs of single-use IDs, normal direction and magnitude, open seam turns, and independent quadratic fits on each side. Reject unsupported joins implied by connecting larger regions. A closed rim can remain intentionally sharp even at a shallow angle.
- Test cylinders, tapered bands and surfaces of revolution using local circle fits and common axes, including axes estimated from repeated turns. Test mirrored counterparts and ordinal evidence scores. Repetition also occurs at hard boundaries. Hold back the 22 unverified WZ FCA rim joins crossing texture assignments.
- For these three review meshes the long-run tests do not apply. The local prototype uses the connected-face, open seam, near-coincident and curvature tests on original triangles. Transfer decisions onto surviving welded edges, keep uncertain detached boundaries sharp and remove custom normals only in scene 04. See [comparison evidence](evidence.md).

## Risks / Trade-offs

The screenshots came from 03 and the same unwanted edges remained in 04. Test the manual edge hypotheses in a separate 05 copy of 04 with the same Blender-calculated normals workflow. Keep the four original scenes intact. A candidate edge can be useful for review even where its exact correspondence to a screenshot is uncertain. Do not turn manual edge IDs into an importer rule.

Thresholds were explored on this corpus. Macrotus variants are related. Garth uses a mask per material and is excluded from independent mask totals. Five paths yielded four distinct Garth files with no duplicate ring faces found. Overlaps at vent faces were observed. Siren validates vertex sharing only. A perfect mask score cannot certify a visually correct model.

The experiment changes both sharp flags and the source of normals. A shading difference between scenes 03 and 04 cannot be attributed solely to a particular join. Artist review is required before selecting a product direction.
