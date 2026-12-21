# Design

## Context

Scene 19 matched the reviewed references. Stock LCA showed continuous source normals across steep folds. Neither finding establishes a general accuracy percentage. See ../evaluate-smoothing-reconstruction/evidence.md.

## Goals / Non-Goals

Make shading choices discoverable and preserve the artist's control over topology. Exclude additional tuning, outward normal repair and exporter redesign.

## Decisions

Use an initially expanded **SFC Import Options** box in the file browser. Keep all five names and short dash-prefixed descriptions visible below the dropdown, wrapping at narrow widths. Use a separate row for topology.

- **Automatic** — Use saved smoothing when valid, otherwise reconstruct.
- **Restore Saved Smoothing** — Restore saved edges, face shading and custom normals.
- **Reconstruct Smoothing** — Weld safe seams and recover editable sharp edges.
- **Preserve Original Normals** — Use shading stored in the MOD.
- **Flat** — Shade each face separately.
- **Restore Quads** — Attempt to restore original model quads.

Use the validator from save-mod-editing-metadata. Show whether Automatic restored or estimated shading. When estimating, show “Estimated edges may need manual correction.” A saved-only request fails before scene changes if unavailable. Explicit reconstruction ignores saved shading. Preserve Original Normals reads the MOD corner directions. Flat uses neither source of shading.

Show Use Saved Settings and the matching filename above the smoothing options. With the preset preference enabled, a valid companion selects Restore Saved Smoothing and Restore Quads. Turning the preset off chooses reconstruction and triangles. Reset on file change and honor explicit overrides. Validate again on import. When Restore Quads is enabled, prefer validated saved pairs in every shading mode. Otherwise retain the existing topology warnings and inference safeguards. Native four-corner records remain quads in every mode.

Keep the existing Python helper's boolean calls mapped to stored normals and flat. Give the UI an explicit mode. Retain original source data separately. Apply the reviewed rules per LOD or piece using original triangle evidence, mapping decisions onto the chosen layout. Handle native quads, no candidate seams and meshes with no quads. Reuse the standalone weld safeguards at 0.0001 in model coordinates. Avoid sharing custom normals with the reconstructed output. Ensure export reads editable shading after reconstruction, including when no vertices merged.

## Risks / Trade-offs

Reconstruction can change vertex counts and shading. Reject unsafe joins and keep ambiguous boundaries conservative. Avoid ship-specific exceptions. Preserve Original Normals remains the fidelity option. Test break pivots and source record reuse explicitly.

## Migration Plan

Describe the changed interactive default in the user guide. Keep the standalone weld command available for artists preserving stored normals. Roll back the UI default to stored normals if acceptance checks fail.
