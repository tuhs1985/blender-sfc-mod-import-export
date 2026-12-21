## MODIFIED Requirements

### Requirement: Independent and combined export
The Full edition SHALL support standalone pack export and opt-in combined MOD and pack export without changing ordinary classic export behavior.

#### Scenario: Existing ship
- **WHEN** an artist exports a pack for an existing ship
- **THEN** only pack outputs are written and the original MOD and images remain unchanged.

#### Scenario: New ship before installation
- **WHEN** the artist supplies final classic images and confirms the intended game folder for a new ship
- **THEN** combined export produces the selected MOD outputs and a matching pack without requiring an installed copy.

#### Scenario: Classic export alone
- **WHEN** pack output is disabled or the artist chooses classic export alone after a pack validation issue
- **THEN** the exporter writes ordinary MOD data without copying textures or requiring pack inputs.
