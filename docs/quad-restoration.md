# Quad restoration evidence

## Bounded shape transfer, December 21, 2026

Version 0.6.3 limits each shape group to as many candidate transfers as eligible examples, with no second generation. When demand exceeds support the group abstains. Locally weak patterns need additional evidence. Closed strips of four or more disjoint pairs can qualify independently through opposite-edge connectivity. This recovered two seven-quad loops on Majestic and its break model.

| Majestic vs Scene 02 | v0.6.2 | v0.6.3 |
| --- | ---: | ---: |
| Reference matches out of 3,005 | 2,958 | 2,972 |
| Visible crossings | 0 | 0 |
| Other hidden joins | 16 | 16 |
| Level 1 symmetric sampled RMS | 0.0003805 | 0.0003553 |
| Level 2 symmetric sampled RMS | 0.0003339 | 0.0003146 |
| Level 2 maximum sample distance | 0.02679 | 0.02679 |

The 14 additions all match Scene 02 and no previous pair was lost. Scene 11 is the new import. Compare 09 (reference), 10 (previous) and 12 (new) with the same unapplied level 2 modifier. The comparison tool now uses the local Majestic - Subdivision comparison.blend as input. Of the new import's 2,988 joins, 2,480 have an equivalent four-point position set on the break model. Five of the 33 misses have companion support.

### Corruption and regression results

Run `python -B tools/check_quad_injection.py` with the private study in output/max-comparison-20261221. Each test perturbs an in-memory copy. Rotating a triangle changes its starting corner while preserving winding and attributes. Deleted faces are excluded from the surviving reference denominator.

- Independent 1% corner rotation, seeds 312–314, reduced visible crossings from 148, 2 and 79 to zero each. Recovery was 2,965, 2,963 and 2,966. Ten further seeds 600–609 recovered 2,961–2,972. Only 601 crossed visible edges, twice, including one shape transfer.
- At 10% rotation, 4–6 visible disagreements remained. Randomizing all starts produced 24–29 instead of 127–135. Shuffling records within materials still gave 912 matches and 24 visible disagreements. Renumbering vertices alone gave 2,969 matches without visible crossings.
- Majestic break recovered 2,822 of 3,045 with zero visible crossings. McCoy and Siren retained 1,876 and 642 identifiable matches respectively, with three visible crossings on McCoy and none on Siren. Both FCA samples kept 840 scoped matches. The eight standard and break MODs replayed byte-for-byte. Daedalus retains its previous mesh validation issues.
- The 1,060 synthetic cases still had one elliptical fan error and two deletion errors. Conservative transfer recovers fewer pairs on some synthetic surfaces. For example, the 52 sheared panels recovered 850 of 3,328 compared with 925 previously, with no incorrect joins in either version.

## Majestic subdivision baseline, December 21, 2026

Version 0.6.2 uses local directions, ordered matching with optional skips and a single pass of repeated-shape evidence. It does not solve a dense global frame field. On an ordered path, the best score after adding edge i improves by max(0, weight(i) − previous gain). Compute the gains from both ends. A join survives only if its weight beats the sum of the neighboring gains. These are heuristic weights, not probabilities. The importer does not search for companion files.

Scene 02 contains 3,005 pairs whose diagonal was hidden on both Max triangles and whose four outside edges were visible. Majestic was the development baseline. Recovery counts measure agreement with that proxy for authored quads. Scene 08 recovered 2,958 (98.44%), missed 47 and crossed zero visible edges. Another 16 joins were inside larger hidden regions. All 2,974 Blender loop triangle pairs retained their source diagonal. Of these, 2,466 had corresponding four-point positions in the independently imported break model. Five missed reference pairs also had companion support.

### Catmull-Clark comparison

Blender 5.3.1, limit surface enabled. Each value combines the two mean squared distances with equal weight before taking the square root. Each direction samples all evaluated vertices belonging to triangles against the nearest point on the other triangulated surface in world units. Exclude eight loose vertices. This measures sampled geometry, not exact surface equivalence, shading, UV quality or edge-loop usability.

| Compared with Scene 02 | Level 1 RMS | Level 2 RMS | Level 2 maximum sample distance |
| --- | ---: | ---: | ---: |
| 03 previous importer | 0.0019390 | 0.0016895 | 0.04445 |
| 06 research | 0.0004970 | 0.0004291 | 0.02834 |
| 08 v0.6.2 | 0.0003805 | 0.0003339 | 0.02679 |

At level 2 the new import measured 0.0002635 toward the reference and 0.0003918 in reverse. In the local comparison, scenes 09 and 10 are geometry-only level 2 previews of 02 and 08. Run the following from the repository root in PowerShell with the private study files present. An optional final argument names a new comparison blend file.

```powershell
& 'C:/Program Files/Blender Foundation/Blender 5.3/blender.exe' -b --factory-startup --python-exit-code 1 -P tools/compare_quad_subdivision.py -- output/max-comparison-20261221
python -B tools/check_quad_controls.py
```

### Controls and limits

- Majestic break recovered 2,808 of 3,045 with zero visible crossings. McCoy matched 1,876 of 1,902 identifiable pairs with three visible crossings and one mixed edge. Siren matched 642 of 654 identifiable pairs. Many joins cannot be classified on those two ships. Both FCA ring samples retained 840 of 840 with no center fan losses.
- Eight standard and break files replayed byte-for-byte unchanged. Daedalus and its break mesh still have pre-existing validation issues. The planet fixture has 182 native quads plus 158 inferred pairs when enabled. All 1,380 exported triangle records matched the expected material and corner sequence.
- Across 820 synthetic cases the importer recovered 76,395 of 135,802 reference pairs with one wrong join in an elliptical fan. Across 240 additional order tests two wrong joins occurred after triangle deletion. Severely disrupted inputs can recover very little. In the deletion group only 49 of 7,209 reference pairs were recovered. Inspect holes and caps before applying subdivision.

## Can file order recover authored quads?

In Blender 5.3.1, a quad with vertices 0–3 followed by two triangles on separate vertices produced the same MOD bytes as the corresponding four intentionally authored triangles. Both standard and break writers produced this collision. The first two Blender triangles were (0,1,2) and (0,2,3). Exact recovery from this record is impossible without additional evidence. No custom MOD fields or sidecar files were introduced.

In the installed OP FCA, 89 consecutive pairs in each of the first two levels shared an edge. Only three followed the same ordered index pattern after winding conversion. The third level had one match in 54 pairs. These figures describe ordering, not the number of original quads.

## Original Max exporters and diagonal positions

The R3 SFCExp.dle face loop at 0x100025c0 and R4 sfcmodexp.dle loop at 0x10002640 receive a triangle mesh from Max. Each consumes a 20-byte face and writes a zero-initialized 104-byte polygon with count 3. The vertex and texture indices use the same permutation (0,2,1), verified in the binaries at 0x10005118 and 0x10005128 respectively. The loops use material and smoothing information. No diagonal choice, edge visibility transfer or original polygon identifier was found. This does not identify which Max operation originally triangulated a mesh.

The R3 and R4 sort wrappers at 0x10001580 and 0x100015d0 use qsort. The comparators read the material at offset 4 and, for the later break sort, the first corner's piece ID at offset 22. Equal keys have no original face index tie-breaker. Sorting whole records preserves corner positions. Only 35 of 72 current FCA LOD 1 pairs are adjacent in the file.

Run `python tools/study_max_edges.py "C:/Program Files (x86)/Taldren Software Inc/Starfleet Command Orion Pirates/Assets/Models"` from the repository root. Undo the Max permutation first. Label the three directed edges A (0→1), B (1→2) and C (2→0). The two letters are sorted so face order is irrelevant. FCA LOD 1 polygons 71 and 75 (zero-based) become (49,126,152) and (49,152,41). Edge 49–152 occupies C and A, giving AC.

Within each LOD or piece, take current unique pairs whose diagonal is strictly longer than all four sides as examples. Require at least ten examples and 80% agreement on one edge combination. Among competing compatible pairs, count only those with the same combination and longest diagonal, discarding any remaining conflicts. These thresholds are exploratory.

| Installed model | Dominant combination | Matching examples | First pass | Additional candidates |
| --- | --- | ---: | ---: | ---: |
| FCA, each of levels 1 and 2 | AC | 41/45 | 72 | 18 |
| FCA, level 3 | AC | 21/22 | 39 | 11 |
| KCA, each of levels 1 and 2 | AB | 107/112 | 142 | 16 |
| KCA, level 3 | AB | 47/48 | 58 | 10 |

Across 384 parsed local files, 490 of 1,476 groups met the threshold, yielding 6,381 additional candidates. Repeated geometry counts separately. Authorship and exporter versions are unknown. These counts measure opportunities, not accuracy. The implemented importer matched the study counts for every group and constructed each face layout without overlaps. No independent original topology was available to measure accuracy.

Two files were excluded. The parser expected a STRS chunk in dummy.mod. PlanetTemperate/Ert_brk.mod contains 1,016 three-corner POLY records (104 bytes each) and 182 **four-corner** records (132 bytes each), verified by the nested decoder and raw record headers. The v0.6.0 triangle-only importer rejected this file. Version 0.6.1 accepts it. This finding does not establish ship or game support for writing quads.

## How the original Max importers handle explicit polygons

Static inspection of the supplied R3 SFCImp.dli and R4 SFCmodImp.dli shows the same fan conversion. The readers (0x100014b0 and 0x100014c0) read a 20-byte POLY header and allocate and read 28 bytes per declared corner. Optional piece separation (0x10002450 and 0x100024c0) copies all corners. The TriObject builders (0x100019f0 and 0x10001a00) sum n-2 faces per polygon with n >= 3 and allocate three UV vertices per triangle.

For i from 1 through n-2 the builders place corners (i, i+1, 0) into destination slots (0, 2, 1). The slot tables were checked in the binaries at 0x100040e8 and 0x100040f8. Each triangle receives the same material, matching UV permutation and initial low face flags 7. No special treatment for the new diagonal was observed.

The first explicit quad in PlanetTemperate/Ert_brk.mod has vertex IDs (16, 3, 4, 6). Before any piece renumbering the Max faces would be (3, 16, 4) and (4, 16, 6). The diagonal connects 16 and 4. This produces 1,380 triangles across the whole file, including 364 from explicit quads.

Applying the importer mapping and then the original exporter permutation in memory, with unchanged face slots and corner attributes, gives AB on all 182 explicit quads. This is consistent with KCA's dominant pattern, but cannot establish its provenance. In this simulation 168 pairs passed the add-on's compatibility checks in isolation and 131 of those had a strictly longest diagonal. The length test only governs pattern learning and competition. Explicit polygons should bypass inference. This was a static trace and simulation, without running vintage Max or the game.

## Native quad verification in v0.6.1

Blender 5.3.1 imported the installed planet into a temporary standard file and a break file with each combination of smoothing and restoration. With restoration off, the mesh contained 182 quads and 1,016 triangles. With restoration on, it contained 311 quads and 758 triangles. All eight default exports produced 1,380 triangles with matching material and raw corner records in the predicted Max order. Position edits retained that diagonal. Direct normals and surface splitting also produced triangle-only output.

One source triangle at zero-based polygon 989 references vertex 685 twice. Passing this self-edge to Blender's custom-normal setter caused a background crash. A coincident local copy removes the self-edge while retaining separate loop data. Unchanged export uses the original index. The optional planet regression in tests/blender_quads.py accepts the path to Ert_brk.mod after Blender's double dash.

The current synthetic collision test uses (2,3,0) and (1,2,0) for a new Blender quad before the writer's winding conversion. The earlier ordering experiment above describes v0.6.0.

### SFC Model Inspector MCP check

The local inspector's fast renderer rejected the original mixed-face Ert_brk.mod with "Unsupported mesh layout". A separate raw chunk reader expanded each original quad into (0,1,2) and (0,2,3) directly, keeping the source corner bytes. The inspector loaded that reference and both packaged 0.6.1 Blender break exports with local BMPs and smoothing enabled. Restore Quads was off for one export and on for the other. At yaw/pitch (0,10), (135,40) and (255,-35), all six RGB comparisons against the corresponding reference were pixel-identical. This checks the Max fan interpretation in the inspector. Original mixed-face rendering in Taldren MOD Viewer or the game remains unverified. Captures and local inputs stay under ignored output/inspector-native.

## Selection and replay

The importer constructs edge adjacency within each LOD or break piece. A candidate requires exactly two incident triangles with opposite traversal, four distinct vertices, the same material, matching shared UVs and identical stored corner normals. The outline must be convex and the triangle planes must differ by less than five degrees. Five degrees is a conservative editing heuristic, not an SFC limit. The second pass applies the local diagonal test above to competing candidates. Unresolved conflicts remain triangles.

The mesh stores the original polygon pairs. The default exporter verifies face count, vertex loops and source correspondence before mapping UV and material edits to source triangles. When correspondence is invalid the exporter can retessellate the affected mesh. Blender's preview of a nonplanar quad can use a different diagonal. Explicit smoothing conversion also uses the evaluated mesh.

## Local verification

| Source | Reconstructed quads | Unchanged default export |
| --- | --- | --- |
| Installed FCA, LODs 1–3 | 90, 90, 50 | Byte-identical |
| Installed FCA break, seven pieces | 177 total | Byte-identical |
| Installed KCA, LODs 1-3 | 158, 158, 68 | Byte-identical |
| Installed KCA break, five pieces | 228 total | Byte-identical |
| Modernization FCA | 1,531 | Byte-identical |
| Modernization FCA break, four pieces | 1,532 total | Byte-identical |

All six files were checked with Import Smoothing both enabled and disabled in Blender 5.3.1. Before the second pass was added, Taldren MOD Viewer loaded the exported stock ship with local textures, reported three LODs and displayed LOD 1. No live game test or manual review of every inferred pair was performed.

Run `tests/blender_quads.py` with Blender in factory-startup background mode. The synthetic test compares both writers, checks the default-off control, saves and reopens restored meshes, changes UVs and deletes a face. The local game assets stay outside Git.

## WZ Refit saucer numbering study, December 21, 2026

The top material of WickedZombie45's fca_sfc2.MOD has 660 triangles. Grouping by inner radius, outer radius and adjacent angular positions gives five bands of 60 sectors plus a 60-triangle center fan. These 300 proposed pairs are a geometric reference, not verified source topology. Of 608 compatible pairs, v0.6.1 selects 82, all consistent with that reference.

In three inner bands the zero-based IDs typically advance by one outward and four around the ring. For example, triangles (1041,1038,1037) and (1041,1042,1038) share diagonal 1041–1038. The next band uses steps 1 and 60, and the outermost uses 1 and 2. Both diagonal directions occur.

For shared edge AC and opposite vertices B and D, test A+C=B+D using vertex IDs. This alone also matches 109 competing edges on the SFC2 saucer. Group candidates by their two sorted absolute perimeter steps from A. Connect same-pattern pairs sharing a perimeter edge without sharing a triangle. In this experiment require components of at least four pairs, keep candidates from the largest component touching each of their triangles and discard remaining conflicts. No radii or angles enter that selection.

The three largest matching regions contain 171, 57 and 57 pairs. Combining the 285 matches with existing restoration yields 289 of 300, all consistent with the ring reference. All 11 misses border the numbering wrap in sectors 58–59, 59–0 and 0–1. The bundled SFC1 variant gave the same counts. The modernization FCA yielded only 71 numbering matches and 141 combined, despite similar geometry. Treat numbering as supporting evidence. A separate test of all four interior angles within five degrees of 90 selected exactly the 300 reference pairs on both the SFC2 and modernization saucers. These are exploratory measurements only.
