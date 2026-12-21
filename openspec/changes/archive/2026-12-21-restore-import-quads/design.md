# Design

## Context

Import constructs ordered faces and applies normals by corner. Export uses Blender loop triangles, whose diagonal can differ after joining faces.

## Goals / Non-Goals

Keep reconstruction optional across LODs and break pieces. Exclude welding, guessing across seams and changing the MOD layout.

## Decisions

For v0.6.3, count eligible source pairs and proposed target pairs per cyclic shape signature. Reject oversubscribed groups and conflicts. Evaluate closed bands separately by tracing opposite sides across disjoint consecutive pairs with no shared hub. A weak isolated slot pattern needs near-rectangular geometry or both UV and grid support at a candidate boundary. The companion analysis remains diagnostic. See docs/quad-restoration.md for the injection and subdivision comparisons.

Use the existing conservative pass as seeds. Recover regular strips across opposite edges and learn exporter slots locally. Treat ordered runs as paths with optional unmatched triangles. Compare the best matching with the best alternative excluding a proposed join. Require a positive margin. Weaken shifted pairings in even runs without overriding strong geometric evidence. Keep uncertain regions triangulated. Estimate local non-orthogonal directions from neighboring perimeter edges. Allow bends through 30 degrees only with supporting local curvature. Repeated shapes can corroborate candidates in ordered regions, never cascade. No runtime dependencies or automatic companion reads.

Align each inferred face's first and third corners with its stored diagonal. Check old saved face starts on replay. Compare actual imports with the fixed Majestic Scene 02 hidden-edge proxy, separately counting visible disagreements and ambiguous extra joins. Apply identical Catmull-Clark settings to disposable copies in world coordinates and measure sampled nearest-surface distances in both directions. Compare with 03 and 06. Keep source files and generated scenes local. Test synthetic controls with disrupted ordering and use companion geometry only for optional diagnostics.

Start with compatible near-planar candidates, treating initial matches as provisional. Trace both directions through opposite sides, using the vectors between side midpoints as local axes. Reject strip continuation beyond a 60-degree turn. Reconsider weak seeds when strong ordering evidence exists. Weight adjacent joins by run length and evidence, compare left and right optimal matching gains, and retain strict winners only. A single pass over remaining candidates can reuse the six lengths of a trusted quad up to cyclic order and reflection. Revalidate correspondence after edits.

Within each group, learn from unique pairs whose shared edge is strictly longer than each perimeter edge. Undo Max winding (0,2,1) and count unordered pairs of edge positions. Require at least ten examples and 80% agreement. Apply the same length and position tests to competing compatible pairs. Keep only mutually unique survivors without iterating or learning from guesses. These thresholds are heuristics. Explicit four-corner records bypass inference. Reverse winding around corner zero (0,3,2,1). On replay emit MOD triangles (1,2,0) and (2,3,0) as in the Max import/export trace, retaining the corner records and computing each face normal. For evaluated and authored quads use loop triangles (2,3,0) and (1,2,0) before winding conversion. Existing inferred pairs retain their original triangles in preservation mode. Leave larger Blender faces to Blender's tessellation.

The installed planet has a repeated vertex in one triangle. Give repeated corners separate coincident Blender vertices before setting custom normals to avoid self-edges. Replay the original indices when correspondence and positions still match. Rebuilt geometry may retain those additional vertices.

## Risks / Trade-offs

Use seeded, in-memory perturbations with known mappings back to the original reference. Track visible disagreements separately from unknown labels and missed pairs. Require independent support or abstention for repeated-shape transfer. Limit the influence of each source even when many targets have a matching signature. Evaluate in both directions against the frozen Scene 02 surface, plus control ships and synthetic cases. Do not train thresholds from the ground truth at import time.

A plausible pair may be two intentional triangles. Prefer missed pairs to false joins. Test whether our exported ordering uniquely encodes the diagonal with mixed triangle and quad inputs. If ambiguous, document the limit and defer any extra metadata to a separate decision.
