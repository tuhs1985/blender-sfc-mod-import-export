# Parking lot

As of December 21, 2026, two investigations remain parked. Quad restoration is complete.

## Welding while preserving shading

The WZ FCA experiments explored welding detached vertices while preserving corner normals and sharp edges. Shading preservation still needs verification without subdivision. Welding and creases remain outside the importer.

## [Original viewer smoothing](../openspec/changes/investigate-viewer-smoothing/proposal.md)

The user accepted the import smoothing option. If research resumes, use the stock FCA deflector and impulse edges to compare face normals, corner directions and vector lengths under controlled lighting. See [smoothing evidence](smoothing-review.md). The original viewer's appearance remains unexplained.

## [Optional quad restoration](../openspec/changes/archive/2026-12-21-restore-import-quads/proposal.md)

The v0.6.3 candidate imports native quads and offers optional recovery from triangle pairs. Majestic matched 2,972 of 3,005 reference pairs. See the [specification](../openspec/specs/quad-restoration/spec.md) and [tests and limits](quad-restoration.md). Exact recovery from MOD alone is not guaranteed.

## [Modernization material packs](../openspec/changes/archive/2026-12-19-preserve-modernization-materials/proposal.md)

Implemented locally in v0.5.0. See [artist instructions](user-guide.md#7-modernization-material-packs) and [offline verification](material-packs.md).
