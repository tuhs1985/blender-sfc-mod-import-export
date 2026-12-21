# addon-packaging Specification

## Purpose

Offer separate classic and modernization downloads with shared Blender editing tools.

## Requirements

### Requirement: Edition packaging
The build SHALL produce Standard and Full installable ZIPs with the same source version, module identity, guide and core behavior.

#### Scenario: Standard installation
- **WHEN** Standard is installed alone
- **THEN** classic textures, standard and break MODs, editing metadata, preferences and restoration work without pack modules, controls or registration

#### Scenario: Full installation
- **WHEN** Full is installed alone
- **THEN** all core features remain available and the artist can optionally import and export material packs
