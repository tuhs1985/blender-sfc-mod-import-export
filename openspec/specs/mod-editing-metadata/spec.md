# mod-editing-metadata Specification

## Purpose

Retain supported Blender editing decisions through MOD round trips without requiring reconstruction or a modernization material pack.

## Requirements

### Requirement: Capture authored editing data
The exporter SHALL, when Save .sfcmeta is enabled (the default), automatically save versioned editing data for each supported standard and break output in every smoothing mode, independently of the material pack.

#### Scenario: Geometry preparation
- **WHEN** a model with sharp and smooth edges, flat and smooth faces, custom normals, quads and intentional triangles is exported
- **THEN** saved data identifies those attributes, pre-split vertex relationships and ordered face and corner correspondence to the emitted geometry per LOD or break piece
- **AND** distinct coincident vertices remain distinguishable

#### Scenario: Storage compatibility
- **WHEN** safe embedded handling has not been demonstrated in Orion Pirates and the supported viewers
- **THEN** use an adjacent same-stem .sfcmeta companion and leave the game MOD free of extra records

#### Scenario: Interrupted or cancelled export
- **WHEN** an overwrite is cancelled or a companion cannot be published
- **THEN** cancellation leaves prior files untouched, failures are reported and a mismatched pair cannot be accepted on import

### Requirement: Validate and restore saved decisions
The importer SHALL verify supported version, binding to the actual model, bounds, complete correspondence and separation of LODs and pieces before applying saved decisions.

#### Scenario: Reopen a split export
- **WHEN** valid saved smoothing is used after splitting surfaces
- **THEN** restore recorded sharing, sharp edges, face shading and custom normals without heuristic welding, preserving authored winding, UV seams and materials

#### Scenario: Exact quad map
- **WHEN** Restore Quads is enabled with valid complete saved face data
- **THEN** restore recorded quad pairs and diagonals, leave intentional triangles alone and skip further inference

#### Scenario: Triangle editing
- **WHEN** Restore Quads is off and saved smoothing is used
- **THEN** preserve emitted triangles and map shading onto their corners without joining them

#### Scenario: Invalid or foreign data
- **WHEN** metadata is stale, malformed, ambiguous or unsupported
- **THEN** reject it before mutation, explain the issue and follow the selected import mode without partially applying saved decisions
