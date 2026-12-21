## MODIFIED Requirements

### Requirement: Display imported smoothing
The standard and break importer SHALL offer Automatic, Restore Saved Smoothing, Reconstruct Smoothing, Preserve Original Normals and Flat in a dropdown. New interactive imports SHALL use the configured smoothing preference (initially Automatic) unless the saved preset applies. The importer SHALL retain source records for unchanged exports.

#### Scenario: Automatic selection
- **WHEN** Automatic is chosen
- **THEN** restore validated saved smoothing without inference when available, otherwise reconstruct and identify the path used
- **AND** warn when invalid metadata was rejected

#### Scenario: Saved data required
- **WHEN** Restore Saved Smoothing is chosen without valid matching data
- **THEN** explain why and stop before creating scene objects without silently estimating

#### Scenario: Explicit overrides
- **WHEN** Reconstruct Smoothing, Preserve Original Normals or Flat is chosen with saved data available
- **THEN** honor that mode without substituting saved shading

#### Scenario: Discover choices before importing
- **WHEN** the file browser opens with its options panel visible
- **THEN** a prominent SFC Import Options section shows the dropdown and short dash-prefixed explanations of all five modes without hovering or opening the list
- **AND** reconstruction displays a warning that estimated edges may need manual correction

#### Scenario: Independent quad restoration
- **WHEN** the user changes shading mode
- **THEN** Restore Quads retains the artist's choice and has a visible description
- **AND** enabling it uses verified saved quad relationships in every shading mode when available, otherwise displays the existing topology warnings and uses legacy inference

#### Scenario: Matched editing file
- **WHEN** an artist selects a MOD in the file browser
- **THEN** a top-level Use Saved Settings checkbox identifies the matching companion and is enabled only for valid data and initially checked when the preset preference is enabled, selecting Restore Saved Smoothing and Restore Quads even for an intentionally empty pair map
- **AND** clearing the checkbox selects reconstruction with quads off, and either individual option remains editable
- **AND** the artist can turn it off for that selection, and an automatic selection never falls back to estimating pairs if the companion goes stale

#### Scenario: Editable reconstruction
- **WHEN** Reconstruct Smoothing is chosen
- **THEN** the importer welds eligible seams within each LOD or break piece and represents inferred boundaries with editable sharp edges without custom normals
- **AND** it preserves winding, UV seams, material assignments and piece membership, skips unsafe joins and supports meshes with no seams to weld

#### Scenario: Import smoothing disabled
- **WHEN** Flat is chosen for a standard or break model
- **THEN** the mesh displays flat faces without custom normals or automatic welding, while original records remain available for unchanged standard export

#### Scenario: Shared vertex with different corner normals
- **WHEN** Preserve Original Normals is chosen and adjacent smooth faces share a vertex but carry different normal directions
- **THEN** Blender displays the stored directions without welding or detaching vertices

#### Scenario: Zero or non-unit normal
- **WHEN** Preserve Original Normals is chosen and a stored normal is zero or non-unit length
- **THEN** Blender may normalize or choose an automatic display direction, while the original record remains available for unchanged standard export
