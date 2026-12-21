## ADDED Requirements

### Requirement: Preserve intentional inward faces on import
The importer SHALL preserve each authored face's front side under the MOD to Blender conversion, including through optional smoothing, quad restoration and welding. It SHALL NOT automatically orient faces outward.

#### Scenario: Inverted Bussard domes
- **WHEN** the original Daedalus MOD is imported with flat or stored shading
- **THEN** both Bussard domes face inward before and after optional restoration and welding
