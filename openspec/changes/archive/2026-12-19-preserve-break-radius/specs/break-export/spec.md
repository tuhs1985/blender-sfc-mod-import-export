# Spec Delta

## ADDED Requirements

### Requirement: Preserve imported break radius
With Keep Current Export selected, the exporter SHALL retain the source radius for unchanged imported break geometry, including UV-only or material-only edits, and SHALL recompute the radius for changed vertex positions.

#### Scenario: Unchanged pivoted pieces
- **WHEN** the artist exports the original break pieces with their imported transforms and topology
- **THEN** the original radius and ordered geometry records survive the round trip.

#### Scenario: UV edit
- **WHEN** only a texture coordinate changes
- **THEN** export writes the edited UV while retaining the original radius.

#### Scenario: Piece or vertex moves
- **WHEN** a piece or vertex moves beyond the original radius
- **THEN** export includes that movement and recomputes the radius from the resulting positions.
