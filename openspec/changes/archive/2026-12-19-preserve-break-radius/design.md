# Design

## Context

Import subtracts each piece pivot in local space. The previous break exporter transformed all vertices through world space. Tiny differences triggered a fresh enclosing radius calculation.

## Goals / Non-Goals

Keep the authored radius when possible. Preserve real edits and explicit smoothing conversions.

## Decisions

Compare group IDs, transforms, ordered local positions and topology with the original triangles using the import subtraction. Reuse matching geometry and update UVs and material indices. Fall back to evaluated export for changed geometry, modifiers, parenting or explicit shading conversions.

## Risks / Trade-offs

Exact comparison avoids dropping a small intentional edit. A mismatch can still cause a rebuild. No radius override applies to newly authored pieces.
