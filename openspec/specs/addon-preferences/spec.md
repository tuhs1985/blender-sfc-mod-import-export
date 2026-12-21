# addon-preferences Specification

## Purpose

Let artists configure recurring interactive import and export choices in Blender.

## Requirements

### Requirement: Persistent interactive defaults
The add-on SHALL store five defaults in Blender preferences and provide Restore Defaults.

#### Scenario: First use or reset
- **WHEN** preferences are new or reset
- **THEN** enable Use Saved Settings when available, Automatic smoothing, Restore Quads, Blender Normals and Save .sfcmeta
- **AND** leave unrelated preferences and files alone

#### Scenario: Personal settings
- **WHEN** Blender restarts with saved preferences
- **THEN** interactive operations start with those choices and per-file changes leave them unchanged
- **AND** a valid match selects saved smoothing and quads together when the preset is enabled, with manual overrides taking priority

### Requirement: Optional companion output
The exporter SHALL honor Save .sfcmeta throughout output preparation and confirmation.

#### Scenario: Export without editing metadata
- **WHEN** Save .sfcmeta is cleared
- **THEN** skip companion checks and writes for both standard and break outputs and leave existing companions untouched
