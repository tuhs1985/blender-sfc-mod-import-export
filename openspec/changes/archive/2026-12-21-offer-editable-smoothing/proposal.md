# Proposal

## Why

The smoothing checkbox hides the choice between editable sharp edges and the original MOD shading. The modeller approved the scene 19 approach after reviewing Daedalus and the Federation and stock fleets.

## What Changes

- **Changed interactive default** — Replace the checkbox with a five-mode selector. Automatic uses verified saved smoothing first and reconstructs when unavailable. Restore Saved Smoothing requires a valid record from save-mod-editing-metadata.
- Keep Preserve Original Normals and Flat available. Show a short explanation for every choice and an explicit warning about estimated boundaries.
- Keep Restore Quads independent and initially enabled in preferences. Retain the standalone weld operation.
- Freeze the reviewed reconstruction rules. The Lyran example does not justify a new angle cutoff.

## Capabilities

### Modified Capabilities

- `blender-mod-import` — choose shading for standard models and break pieces, with clear guidance in the file browser.

## Impact

Affects the Blender importer, reconstruction and weld integration, documentation and regression tests. Export modes and the MOD format stay unchanged. Keep private fixtures local.
