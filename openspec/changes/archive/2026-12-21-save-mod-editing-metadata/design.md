# Design

## Context

The MOD layout research establishes chunk framing only. A successful parse in our tools provides no proof that OP accepts an extension.

## Goals / Non-Goals

Recover the supported evaluated mesh's editable shading and quad decisions. Exclude modifier history, arbitrary n-gons, Max group numbers and Blender scene reconstruction.

## Decisions

1. Probe a versioned, length-bounded embedded record on disposable standard and break copies. Compare loading, visible shading, textures, LOD transitions and debris against unmodified controls in OP and supported viewers. Record versions and outcomes separately. If unverified or incompatible, ship sibling files such as FCA.sfcmeta and FCA_brk.sfcmeta. Never repurpose opaque fields.
2. Capture the evaluated layout before export-only splits and triangulation. Carry source vertex, face and corner identities through the final writer. Record split-to-original vertex mapping, intentional coincident separations, sharp flags, smooth/flat flags, optional custom normals in model space, ordered quad corners, emitted pairs, diagonals and intentionally unpaired triangles. Include standard LOD or break identity. Preserve correspondence through source replay too.
3. Bind a versioned manifest to a digest of the final MOD payload excluding the metadata record itself. Define canonical framing before hashing. Check type, counts, indices, finite values, adjacency, orientation and unique complete coverage. Bound reads and allocations by file and mesh sizes. Never execute data or follow paths supplied by it. Reject ambiguous or conflicting records as a unit.
4. Restore only recorded split relationships for saved smoothing. Map corners onto triangles when Restore Quads is off. With it on, consume the complete valid quad map without guessing additional pairs. Preserve UVs, materials, authored facing and piece boundaries. Keep explicit shading overrides independent.
5. Stage the MOD and metadata together. Include existing companions in the overwrite decision. Roll back failed replacements where possible and report any partial result. Never trust stale files after interruption. Document moving or renaming both files together.

## Risks / Trade-offs

Strict matching can reject harmless edits. Prefer explicit recovery choices over applying incorrect data. Missing metadata on legacy files is normal. Exactness covers supported flags and topology, with numeric tolerance for transformed normals.

## Migration Plan

Use one authoritative storage form per export. Keep standalone MOD loading available without metadata. Test downgrade and unsupported versions through the legacy path.
