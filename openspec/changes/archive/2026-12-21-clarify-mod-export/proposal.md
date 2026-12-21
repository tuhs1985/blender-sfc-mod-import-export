# Proposal

## Why

Keep Current Export can reuse stored shading or switch paths after a weld. Artists need to know which normals and how many vertices will actually be written.

## What Changes

- **Changed interactive default** — Use the export preference (initially Blender Normals). Offer Split Surfaces and a guarded Preserve Original choice.
- Preview final geometry counts, report limit risks and protect authored shading and winding on standard and break exports.
- Retain model selection, LOD distances, optional material pack and overwrite confirmation.

## Capabilities

### Modified Capabilities

- `smoothing-boundary-export` — explicit mode semantics, preservation eligibility and geometry preview.

## Impact

Export browser, evaluated mesh preparation, record reuse checks, regression coverage and user documentation. Coordinate with offer-editable-smoothing and save-mod-editing-metadata.
