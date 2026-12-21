## Why

Daedalus uses inward-facing Bussard domes with a separately textured flat surface for a deliberate backface-culling effect. Automatic outward correction would change the model.

## What Changes

Make preservation of authored facing explicit and verify both caps with a local Blender round trip.

## Capabilities

### Modified Capabilities

- `blender-mod-import` preserves intentional inward faces through shading and topology restoration.
- `standard-mod-export` preserves facing through both smoothing modes.

## Impact

Regression coverage for standard MODs. No new controls, format changes or distributed model assets.
