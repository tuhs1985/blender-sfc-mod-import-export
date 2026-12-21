# blender-mod-import Specification

## Purpose

Allow artists to bring supported Orion Pirates models into Blender for inspection and editing.

## Requirements

### Requirement: Import LOD meshes
The importer SHALL create a separate mesh for each supported MOD0 chunk, preserving stored polygon order, material associations and UVs while applying the established FCA orientation and winding.

#### Scenario: Three LODs
- **WHEN** a supported model has three MOD0 chunks
- **THEN** Blender receives three separate mesh objects in file order

### Requirement: Import point markers
The importer SHALL represent valid named points as Blender empties with original coordinates and names preserved.

#### Scenario: Hardpoint present
- **WHEN** a valid model contains a named hardpoint
- **THEN** an empty is created with the corresponding name and transformed position in a HardPoints child collection

#### Scenario: Damage point present
- **WHEN** a valid model contains an `a1` through `f`-series damage point
- **THEN** its empty is placed in a DamagePoints child collection; other named points remain directly in the model collection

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

### Requirement: Preserve material slots
The importer SHALL preserve material table order and assign polygon material indices without discarding early or unused slots.

#### Scenario: First slots used
- **WHEN** polygons use material slots 1 and 2
- **THEN** those polygons retain the corresponding material assignments

### Requirement: Connect texture maps
The importer SHALL use available diffuse and illumination images as separate nodes in the same material without restricting them to BMP. It SHALL preserve references and allow unresolved, ambiguous, or unreadable images without rejecting the model.

#### Scenario: Missing illumination image
- **WHEN** a referenced illumination map is absent
- **THEN** the model still imports and the user receives a warning

#### Scenario: Alternate image format
- **WHEN** a texture stem uniquely matches a Blender-supported PNG image
- **THEN** the importer loads that image without requiring a BMP

#### Scenario: Ambiguous image stem
- **WHEN** a texture stem matches more than one supported image
- **THEN** the importer retains the reference and reports the ambiguity without selecting one arbitrarily

### Requirement: Reject malformed input
The importer SHALL report invalid structure without leaving partially created scene objects.

#### Scenario: Bad vertex reference
- **WHEN** a polygon references a nonexistent vertex
- **THEN** the import fails and creates no model objects

### Requirement: Preserve intentional inward faces on import
The importer SHALL preserve each authored face's front side under the MOD to Blender conversion, including through optional smoothing, quad restoration and welding. It SHALL NOT automatically orient faces outward.

#### Scenario: Inverted Bussard domes
- **WHEN** the original Daedalus MOD is imported with flat or stored shading
- **THEN** both Bussard domes face inward before and after optional restoration and welding
