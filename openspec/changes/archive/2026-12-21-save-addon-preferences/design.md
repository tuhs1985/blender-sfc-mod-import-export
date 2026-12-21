## Context
Browser options currently start from operator defaults. Matching files select a preset.

## Goals / Non-Goals
Keep artist choices across sessions. Leave scripts and mesh algorithms unchanged.

## Decisions
Use Blender AddonPreferences and its normal save cycle. Copy settings on invoke. The matching preset takes priority over personal defaults. Disabling the preset allows independent choices, including Automatic's existing saved smoothing behavior. Keep explicit overrides on the same selection. Reset only these five preferences. Carry the metadata choice through overwrite confirmation and skip capture and companion writes when disabled.

## Risks / Trade-offs
An existing companion may be stale after MOD-only export. Leave it untouched and validate on import. Split Surfaces can grow vertex counts, so keep the existing preview and checks.
