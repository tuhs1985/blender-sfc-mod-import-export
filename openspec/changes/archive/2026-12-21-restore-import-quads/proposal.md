# Proposal

## Why

Legacy triangle meshes are difficult to edit. Artists want optional quad recovery without losing the original triangulation.

## What Changes

- Guard against amplification from isolated bad shape matches and measure robustness under corner rotation, record edits and ordering changes.

- Offer conservative pairing after standard and break import, with an explanation of uncertainty.
- Use recurring diagonal positions within a level or piece to resolve some competing pairs.
- Import explicit four-corner polygons directly and export quads using the Max fan diagonal.
- Evaluate exact pair recovery from our exports separately.
- Extend opt-in recovery using weighted matching, surface directions and repeated construction. Compare subdivision against Majestic Scene 02 and study companion evidence offline.

## Capabilities

### New Capabilities

- `quad-restoration` covers editing topology and source triangle correspondence.

### Modified Capabilities

None.

## Impact

Blender mesh creation, export triangulation, fixtures and user guide. Priority 1.
