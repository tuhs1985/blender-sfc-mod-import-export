## Context

The modeller confirmed the inward caps are intentional. MOD and Blender use opposite corner order for equivalent facing.

## Goals / Non-Goals

Protect authored winding independently of shading. Exclude automatic repair and pixel comparisons.

## Decisions

Use the original Daedalus LOD 0, isolate each engine dome by material and position, and check all 108 triangles per side. Measure geometric facing relative to the dome base and check stored face normals separately. Compare positions without relying on vertex IDs. Permit restored quads to change diagonals. Run standard export in memory and parse the resulting bytes.

## Risks / Trade-offs

The real model is private. Require an explicit local fixture for this integration test and fail visibly on missing or unexpected geometry. Keep it out of Git.
