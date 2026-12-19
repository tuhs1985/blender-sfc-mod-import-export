# Proposal

## Why

The SFC Modernization Project already uses this add-on and has a material pack reader. Artists want to enhance installed ships independently and deliver new ships with matching enhancements.

## What Changes

- Offer standalone material pack export for existing ships and optional pack output alongside new standard or break MOD files.
- Keep classic texture assignments separate from replacement colour, illumination and authored roughness maps.
- Use the existing Unreal wrapper material manifest and allow artists to load a matching pack into Blender.

## Capabilities

### New Capabilities

- `modernization-materials` covers texture identity, pack import and both export workflows.

### Modified Capabilities

None. Existing classic MOD output and texture handling remain unchanged.

## Impact

Blender material properties, import and export UI, pack assembly, tests and artist guide. No renderer, launcher or game installation changes.
