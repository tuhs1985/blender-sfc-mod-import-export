# Proposal

## Why

The v0.5.0 FCA checkout exposed a break export bug independent of material packs. Transform rounding changed the radius of an untouched model from 8.44 to 8.682641.

## What Changes

- Preserve original geometry records for matching imported break pieces in Keep Current Export mode.
- Continue exporting current geometry after edits.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `break-export` preserves the original radius on unchanged geometry.

## Impact

Retrospective reconciliation of the v0.5.1 Blender exporter and regression tests. The MOD format and material pack contract are unchanged.
