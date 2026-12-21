# modernization-materials Specification

## Purpose

Allow artists to enhance installed ships and deliver new ships with compatible optional Unreal material packs.

## Requirements

### Requirement: Independent and combined export
The Full edition SHALL support standalone pack export and opt-in combined MOD and pack export without changing ordinary classic export behavior.

#### Scenario: Existing ship
- **WHEN** an artist exports a pack for an existing ship
- **THEN** only pack outputs are written and the original MOD and images remain unchanged.

#### Scenario: New ship before installation
- **WHEN** the artist supplies final classic images and confirms the intended game folder for a new ship
- **THEN** combined export produces the selected MOD outputs and a matching pack without requiring an installed copy.

#### Scenario: Classic export alone
- **WHEN** pack output is disabled or the artist chooses classic export alone after a pack validation issue
- **THEN** the exporter writes ordinary MOD data without copying textures or requiring pack inputs.

### Requirement: Wrapper-compatible texture overrides
The pack SHALL use sfc.ue.material-mod.v1, identify each override by normalized original game path and kind, and include separate SHA-256 digests of the original and replacement files.

#### Scenario: Shared textures
- **WHEN** multiple slots, LODs or pieces reference the same target and kind
- **THEN** identical replacements yield one entry and conflicting replacements require explicit resolution before publishing the pack.

#### Scenario: HD colour and authored roughness
- **WHEN** an artist replaces a diffuse image and supplies roughness
- **THEN** both rows target the original diffuse file and roughness must be opaque grayscale at the effective colour dimensions.

#### Scenario: Illumination
- **WHEN** the artist replaces a classic illumination texture
- **THEN** an image override targets that original illumination file.

### Requirement: Safe pack handling
The add-on SHALL confine replacement paths to the pack, verify file identities and respect overwrite choices.

#### Scenario: Load an existing pack
- **WHEN** the artist selects a matching pack
- **THEN** verified overrides populate the corresponding material properties without replacing classic bindings.

#### Scenario: Invalid identity
- **WHEN** a path is unsafe or an original is missing, ambiguous or stale
- **THEN** the add-on identifies the affected assignment and avoids applying or publishing an unverified match while keeping classic import usable.

#### Scenario: Existing outputs
- **WHEN** existing MOD or pack files would be replaced
- **THEN** the artist can decline replacement, cancellation writes nothing, and any published manifest matches the files actually retained.
