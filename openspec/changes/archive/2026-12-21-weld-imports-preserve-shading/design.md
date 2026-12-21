# Design

## Context

Resumed after the WZ FCA experiment on 2026-12-21. The importer already applies custom split normals and marks normal discontinuities on shared smooth edges. Detached faces lack shared edges until mapped through a weld.

Local reference: WickedZombie45 Refit Constitution, SFC 1 and SFC 2/fca_sfc2.MOD. With v0.6.3 Restore Quads enabled, 6,370 triangles became 3,834 faces including 2,536 quads. A 0.0001 Blender-unit weld reduced vertices from 6,001 to 3,493 and boundary edges from 5,018 to 598. It also created 18 edges with more than two incident faces. A 1° normal difference at either endpoint identified 2,181 candidate edges for a crease preview. Those values are experimental. The preview demonstrated a change in subdivided shape. It did not verify shading preservation.

## Goals / Non-Goals

Preserve editable shading boundaries, UV seams and corner directions across welding. Leave subdivision, crease weights, viewer reverse engineering and original group numbers out of scope.

## Decisions

1. Prototype an explicit undoable operation on a copy after import. Preserve default behavior, including Import Smoothing off. Keep LODs and break pieces independent.
2. Before merging, record face and corner identities, normals, UV layers, materials, flat flags and sharp edges. Map source edge endpoints through the proposed weld. Compare directions at matching endpoints regardless of winding. A UV split alone does not imply a hard edge.
3. Skip ambiguous merges that would collapse faces or create nonmanifold joins. Restore sharp flags and per-corner normals after rebuilding loops. Test actual evaluated normals with matched lighting and no subdivision.
4. Treat welding as an edit. Check source mapping before replay, particularly restored triangle pairs and break membership. Exercise Direct Corner Normals and Split Smoothing Boundaries separately.

5. Use a fixed 0.00001 local-unit search radius and compare evaluated unit normals at both endpoints with a 0.0001 vector tolerance. Opposite edge pairs supply the only connections. Keep Current Export uses evaluated normals for welded levels or the entire combined break geometry. Explicit split export remains available. See [measurements](../../../docs/weld-shading.md).

## Risks / Trade-offs

Coincident vertices may belong to unrelated parts. Inspect the 18 problem edges before choosing a tolerance. Compare exact matches and distances from 0.000001 through 0.0001. Test normalized directions, zero normals and small differences separately. Document measurable shading deviations and keep the original available. Do not reject exports solely because the mesh is open.
