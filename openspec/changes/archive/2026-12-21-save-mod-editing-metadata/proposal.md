# Proposal

## Why

A triangulated MOD cannot reliably distinguish a modelled diagonal from a tessellation edge or identify every original smoothing boundary. Returning artists should recover saved decisions without repeating inference.

## What Changes

- By default, capture versioned editing information for standard and break exports independently of material packs.
- Investigate an embedded record first. Use a companion .sfcmeta file unless compatibility is demonstrated.
- Validate correspondence before restoring smoothing or optional quad relationships. Preserve legacy import paths.

## Capabilities

### New Capabilities

- `mod-editing-metadata` — capture, storage, validation and restoration of editable shading and face relationships.

## Impact

Shared export layout, file handling, import validation and documentation. Supplies the saved-data path for offer-editable-smoothing. No changes to game code or installation files.
