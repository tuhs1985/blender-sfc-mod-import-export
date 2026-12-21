## MODIFIED Requirements

### Requirement: Separate break pieces
The importer SHALL create a separate mesh for each supported piece identifier while retaining polygon order, material assignments and stored UVs. For a file named `<shipname>_brk.mod`, piece IDs 0, 1, and 2 SHALL be named `<shipname>_brk_1`, `<shipname>_brk_2`, and `<shipname>_brk_3` in an empty namespace, retaining the original zero-based ID as metadata.

#### Scenario: Seven-piece model
- **WHEN** a break model contains seven valid piece identifiers
- **THEN** Blender receives seven distinct piece objects named `<shipname>_brk_1` through `<shipname>_brk_7` with all polygons represented

#### Scenario: Stored smoothing on break pieces
- **WHEN** Preserve Original Normals is selected and a break piece contains stored corner normals
- **THEN** its Blender mesh displays their representable directions without welding the piece's vertices.
#### Scenario: Automatic break shading
- **WHEN** Automatic is selected
- **THEN** use valid saved shading or reconstruct safely within each piece without welding across piece identifiers
