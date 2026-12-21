## MODIFIED Requirements

### Requirement: Optional quad restoration
The importer SHALL provide Restore Quads, enabled by default in interactive preferences, and explain that legacy reconstruction can differ from the original topology.

#### Scenario: Default import
- **WHEN** the artist opens the interactive importer with factory preferences
- **THEN** Restore Quads starts enabled and uses validated saved relationships when available, otherwise conservative inference.

#### Scenario: Restoration disabled
- **WHEN** restoration is off
- **THEN** stored triangles remain in source order.

#### Scenario: Conservative pairing
- **WHEN** restoration is on without valid saved data and two triangles uniquely form a compatible convex quad
- **THEN** the editing mesh shows one quad with consistent winding, material, UVs and shading.

#### Scenario: Local diagonal evidence
- **WHEN** no valid companion is available and at least ten unique pairs have a strictly longest shared edge and at least 80% share an edge-position pattern within one LOD or piece
- **THEN** restoration SHALL seed additional compatible matches with that pattern and strictly longest shared edge when neither triangle has another qualifying match, subject to subsequent confidence checks.

#### Scenario: Unsafe or unresolved pair
- **WHEN** competition remains unresolved, local evidence is insufficient to resolve competition, or a join would cross a piece, LOD, material, UV seam, sharp edge or incompatible corner normals
- **THEN** the affected triangles stay separate.
