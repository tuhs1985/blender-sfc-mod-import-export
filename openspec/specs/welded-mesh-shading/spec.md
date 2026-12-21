# welded-mesh-shading Specification

## Purpose

Allow artists to weld detached MOD surfaces for editing while preserving imported shading and UV seams.

## Requirements

### Requirement: Optional weld with retained shading
The add-on SHALL preserve ordinary import behavior and offer explicit welding limited to a single imported mesh.

#### Scenario: Detached shading boundary
- **WHEN** an artist welds coincident sides with different valid corner-normal directions at either endpoint
- **THEN** the merged edge is marked sharp and each face retains its own shading directions, material and corner UVs within Blender precision.

#### Scenario: Smooth UV seam
- **WHEN** two smooth sides have matching normals and different UVs
- **THEN** their distinct UVs survive without introducing a sharp edge solely because of the UV seam.

#### Scenario: Unsafe merge
- **WHEN** combining vertices would collapse a face or create an edge shared by more than two faces
- **THEN** the operation leaves those vertices separate without blocking other safe merges or subsequent export.

### Requirement: Export welded edits
The exporter SHALL honor the edited mesh and selected smoothing method without replaying stale source indices.

#### Scenario: Export choices
- **WHEN** exporting a welded standard mesh or break piece
- **THEN** Blender Normals writes evaluated corner directions and Split Surfaces splits the exported geometry at shading boundaries without detaching the editable mesh.
