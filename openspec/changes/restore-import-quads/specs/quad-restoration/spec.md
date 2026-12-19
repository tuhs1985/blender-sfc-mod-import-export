# Spec Delta

## Purpose

Make triangulated ship models easier to edit while retaining source triangle data for export.

## ADDED Requirements

### Requirement: Optional quad restoration
The importer SHALL provide Restore Quads, off by default, and explain that legacy reconstruction can differ from the original topology.

#### Scenario: Default import
- **WHEN** restoration is off
- **THEN** stored triangles remain in source order.

#### Scenario: Conservative pairing
- **WHEN** restoration is on and two triangles uniquely form a compatible convex quad
- **THEN** the editing mesh shows one quad with consistent winding, material, UVs and shading.

#### Scenario: Unsafe or ambiguous pair
- **WHEN** candidates compete or cross a piece, LOD, material, UV seam, sharp edge or incompatible corner normals
- **THEN** the affected triangles stay separate.

### Requirement: Preserve triangle correspondence
The exporter SHALL retain original ordered triangles and diagonals for unchanged restored faces in preservation mode and triangulate edited geometry for MOD output.

#### Scenario: Re-export without edits
- **WHEN** restored geometry is unchanged and no shading conversion is requested
- **THEN** original triangle order, indices, UVs and stored normals survive export.

#### Scenario: Topology edit
- **WHEN** an edit invalidates a recorded pair
- **THEN** export uses current geometry without applying stale triangle references.
