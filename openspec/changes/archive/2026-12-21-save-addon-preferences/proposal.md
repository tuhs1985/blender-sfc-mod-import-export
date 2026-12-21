## Why
Artists repeatedly choose the same import and export options across Blender sessions.

## What Changes
- Store five interactive defaults in Blender with a scoped Restore Defaults button.
- Prefer matching saved settings, Automatic smoothing, quad restoration, Blender Normals and companion output on first use.
- Allow one-time changes and optional MOD-only exports.

## Capabilities
### New Capabilities
- `addon-preferences`: Persistent defaults, reset and interaction with model metadata.

### Modified Capabilities
None in archived specs. Reconcile the pending import, export and metadata changes with these defaults.

## Impact
Blender operator dialogs, output selection, preferences, tests and guide. Existing scripted execution defaults and MOD encoding remain unchanged.
