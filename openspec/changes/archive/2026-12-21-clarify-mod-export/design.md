# Design

## Context

The current KEEP path can replay source records. The reviewed importer can change shading without changing any coordinates or vertex counts.

## Goals / Non-Goals

Make export predictable without welding, reorienting faces or reconstructing smoothing. Preserve current file types, point handling and material workflows.

## Decisions

Group the browser into Model Type, Export Smoothing, Geometry, LOD Switching Distances and Modernization Material Pack. Use short visible dash descriptions.

- Blender Normals — Write Blender shading without splitting vertices.
- Split Surfaces — Separate vertices at shading boundaries.
- Preserve Original — Reuse compatible imported shading.

Map Blender Normals to the existing direct evaluated corner path. Split on a temporary copy and regenerate normals as today. Keep scripting compatibility separate from interactive defaults.

For preservation, compare evaluated geometry, transforms, ordered face correspondence, UVs, material assignments and shading edits against the import snapshot. Distinguish Flat display from a later flat-shading edit. Reconstructed or welded meshes require proven source equivalence. Disable or explain unavailable preservation for the complete selection. Recheck before writing. Never silently switch a selected mode. Use existing original-triangle replay and Max diagonal rules.

Share final preparation with the preview and metadata writer. Invalidate counts when selection, evaluation or settings change. Count each standard LOD and the combined break index space after splitting. Show input vertices, output vertices, triangles and remaining capacity. Warn near the limit, proposed at 65,000. At overflow identify the model, counts and possible remedies. Avoid full evaluation on every redraw.

## Risks / Trade-offs

Direct output can change source records even with unchanged appearance. Document how to request preservation. Fail closed if eligibility changes after preview.

## Migration Plan

Verify existing script calls, renamed UI choices, overwrite flow and unchanged material pack behavior.
