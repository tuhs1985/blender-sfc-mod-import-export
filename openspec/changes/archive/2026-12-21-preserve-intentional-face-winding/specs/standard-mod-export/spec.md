## ADDED Requirements

### Requirement: Retain authored facing on standard export
The exporter SHALL preserve the model's current face orientation through triangulation and smoothing in both direct normals and surface split modes.

#### Scenario: Daedalus round trip
- **WHEN** Daedalus is imported and exported without manual edits in either smoothing mode
- **THEN** each Bussard dome retains all 108 inward-facing triangles with consistent stored face normals
