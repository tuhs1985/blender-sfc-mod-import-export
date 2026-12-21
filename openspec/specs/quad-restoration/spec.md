# quad-restoration Specification

## Purpose

Make triangulated ship models easier to edit while retaining source triangle data for export.

## Requirements

### Requirement: Bound repeated-shape errors
A single inferred pair SHALL NOT authorize multiple new joins solely by shape similarity. Recovery SHALL remain deterministic and keep the seam and replay checks.

#### Scenario: Sparse corruption
- **WHEN** one percent of Majestic triangle starts are independently rotated with seeds 312 through 314
- **THEN** the repeated-shape pass adds no visible-edge mistakes and total visible disagreements stay below ten per run.

#### Scenario: Clean comparison
- **WHEN** importing unchanged Majestic
- **THEN** recover at least 98 percent of Scene 02 reference pairs with zero visible disagreements and report subdivision distance, ambiguity and other-model results.

### Requirement: Evidence-based recovery for subdivision
With Restore Quads enabled, the importer SHALL consider compatible competing pairs within a piece or level using local surface directions, ordered matching confidence and repeated construction. It SHALL preserve source diagonals for inferred quads and allow unmatched triangles.

#### Scenario: Ambiguous strip
- **WHEN** alternate matches have indistinguishable support and no independent evidence resolves the choice
- **THEN** the disputed triangles remain separate.

#### Scenario: Ordered curved strip
- **WHEN** consistent exporter patterns and local curvature support a convex join within 30 degrees
- **THEN** the importer may join it subject to all seam and correspondence safeguards.

#### Scenario: Majestic comparison
- **WHEN** evaluating the local standard model against Scene 02
- **THEN** recover at least 96 percent of isolated reference pairs with no visible-edge disagreements and lower bidirectional sampled subdivision RMS than Scene 03, reporting Scene 06 and remaining uncertainty separately.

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

### Requirement: Native quad support
The importer SHALL represent each four-corner POLY as a single Blender quad regardless of Restore Quads. The exporter SHALL split native and newly tessellated quads along the first-to-third diagonal.

#### Scenario: Mixed source
- **WHEN** a level or break piece contains native quads and triangles
- **THEN** native faces retain all four corners, UVs, material and shading data independently of inference.

#### Scenario: Export native faces
- **WHEN** a native quad is exported
- **THEN** two triangles share the first and third source corners with consistent winding, UVs, material and break membership.

### Requirement: Preserve triangle correspondence
The exporter SHALL retain original ordered triangles and diagonals for unchanged restored faces in preservation mode and triangulate edited geometry for MOD output.

#### Scenario: Re-export without edits
- **WHEN** restored geometry is unchanged and no shading conversion is requested
- **THEN** original triangle order, indices, UVs and stored normals survive export.

#### Scenario: Topology edit
- **WHEN** an edit invalidates a recorded pair
- **THEN** export uses current geometry without applying stale triangle references.
