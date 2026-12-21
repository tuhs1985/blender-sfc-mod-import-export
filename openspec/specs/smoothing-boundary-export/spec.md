# smoothing-boundary-export Specification

## Purpose

Let artists choose how Blender shading is exported while preserving the editable mesh.

## Requirements

### Requirement: Select smoothing in export browser
The exporter SHALL initialize interactive exports from preferences (initially Blender Normals) and offer Split Surfaces and Preserve Original with visible dash-prefixed descriptions. It SHALL respect current artist edits without automatic welding, smoothing reconstruction or outward orientation repair.

#### Scenario: Option disabled
- **WHEN** shading conversion is disabled through Preserve Original on compatible imported geometry
- **THEN** the exporter retains corresponding source shading and unchanged triangle records

#### Scenario: Option enabled
- **WHEN** a standard or break model is exported with Blender Normals or Split Surfaces
- **THEN** the operation uses temporary geometry without altering the editable mesh
- **AND** preserves face orientation, UVs, material assignments and break-piece identifiers

#### Scenario: Blender smoothing
- **WHEN** Split Surfaces encounters a manifold shared edge marked sharp or carrying discontinuous evaluated corner normals
- **THEN** the exporter splits that edge on the temporary mesh and regenerates normals

#### Scenario: Direct normals
- **WHEN** Blender Normals is selected
- **THEN** the exporter transforms and writes evaluated Blender corner normals, respecting sharp edges, flat faces and custom normals without additional vertex splits

#### Scenario: Ineligible preservation
- **WHEN** any selected mesh lacks compatible source information or shading edits invalidate replay even without topology changes
- **THEN** the browser explains why Preserve Original is unavailable and export prevents stale replay without silently changing mode

### Requirement: Preview exported geometry
The browser SHALL group model selection, smoothing, geometry counts, applicable LOD distances and optional material settings. It SHALL keep overwrite confirmation as the only routine popup.

#### Scenario: Final count
- **WHEN** a model or export setting changes
- **THEN** the preview reflects evaluated input vertices, output vertices after splitting, final triangles and vertex capacity per LOD and combined break output

#### Scenario: Limit exceeded
- **WHEN** an output approaches or exceeds the 65,536 vertex capacity
- **THEN** the browser warns near capacity and blocks writes above it with affected output, actual count, limit and a remedy
