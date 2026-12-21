# Surface review evidence · 21 December 2026

## What to inspect

The local review file is `output/surface-review/SFC Surface Review.blend`. The adjacent files `01.png` through `04.png` show the same camera framing. These assets and the local study scripts are ignored by Git.

Use the scene selector at the upper right. Select one ship, press Numpad Period to frame it, then orbit and switch between 03 and 04. Hide the Labels and camera collection when orbiting. Use Tab to inspect the topology and sharp edges. The ships use independent display scales and identical transforms across scenes.

| Scene | What changes | What to look for |
| --- | --- | --- |
| 01 | First LOD, original triangles and imported normals | Establish the original lighting and silhouette. |
| 02 | Restore quads while retaining imported normals | Look for shading changes caused by joining triangles. |
| 03 | Weld in local space at 0.0001 and retain custom normals | Check whether edges remain crisp and UVs stay aligned. |
| 04 | Infer sharp boundaries, remove custom normals and let Blender shade the welded mesh | Check highlights across curved panels, the saucer rim and transitions to pylons. |

### Blender 5.3.1 checks

A separate background process reopened the saved file, evaluated the four scenes and rendered each one. All 12 meshes retained their source triangle counts after tessellation. For each ship, 03 and 04 matched in positions, polygon vertex order, active UV coordinates and per-face material indices. Only 04 lacks custom normals. The counts below come from the saved study and its reopen check.

| Ship | Source triangles | Restored quads | Vertices before → after weld | Sharp edges 03 → 04 | Corner directions changing by about 1° or more |
| --- | ---: | ---: | ---: | ---: | ---: |
| Majestic | 8,119 | 2,988 | 6,437 → 4,527 | 1,750 → 1,709 | 2,475 |
| Siren | 6,186 | 2,483 | 5,645 → 3,177 | 2,143 → 2,125 | 2,448 |
| WZ FCA | 6,370 | 2,536 | 6,001 → 3,545 | 2,231 → 2,185 | 5,032 |

The direction check uses a dot product below 0.99985. It measures change, not an error rate. The local prototype proposed 41, 18 and 59 smooth edges respectively. An edge may already be smooth. On WZ FCA, 48 sharp flags changed with a net reduction of 46. The extra 22 rim transitions inferred from the tapered surface remain excluded.

## Research comparison

The original 18/18 Majestic result used only exactly coincident endpoints. At 0.0001 the eligible set increased to 73 same-mask splits. The previous method found 30, including all 18 exact matches. The revised method found 37. Four further Majestic proposals lacked a pair of nonzero mask labels.

The table compares methods at the same 0.0001 candidate tolerance. Counts describe eligible split edges with overlapping, nonzero masks in matched Max data. They do not measure all mesh edges or artistic intent.

| Reference | Previous | Revised | Eligible |
| --- | ---: | ---: | ---: |
| Centurion | 1,032 | 1,054 | 1,058 |
| Macrotus-fixed | 1,403 | 1,419 | 1,512 |
| Macrotus, five objects | 1,552 | 1,568 | 1,667 |
| Majestic | 30 | 37 | 73 |
| Gladius | 0 | 0 | 0 |

The exploratory comparison retained the earlier proposals at that tolerance and added 61 mask matches. None of the 7,151 tested disjoint nonzero mask pairs were joined. Gladius contributed negative controls. The two Macrotus files share ancestry. Garth is excluded because its Max masks track materials exactly.

- Centurion and Macrotus-fixed also agreed with earlier shared geometry for the tested joins. No proposed join crossed the five verified Macrotus object partitions.
- All 18 Siren candidates were shared in the earlier mesh. The Max reference verifies connectivity only.
- WZ FCA has no independent mask baseline. The 22 additional candidate rim transitions cross materials and need visual review.
- McCoy and Soulwolf added 3 and 138 unlabelled candidates respectively. Gemini, Picard, Daedalus and V_rom_mk3_v1 added none under the revised rules. Garth remains a geometry stress test.

## Modeler review of scenes 03 and 04

The modeler clarified that all screenshots came from **03**, with the same unwanted edges visible in **04**. Count these as inherited boundaries the experiment did not resolve. The screenshots do not demonstrate that recalculation introduced a defect or that the underlying shading looks identical.

The modeler marked unwanted sharp edges on Majestic, Siren and WZ FCA, in that screenshot order. The intended result is smooth across the circled boundaries. The modeler was unsure whether Siren already had an error in Max. The screenshots identify regions without edge IDs. The following probes use zero-based IDs from the local review file and are candidate matches within those regions.

- **Majestic.** No edge newly acquired a sharp flag between 03 and 04. Two possible four-edge chains illustrate how Max mask agreement can conflict with the desired appearance. Strut edges 1929, 1932, 6903 and 7879 cross masks 1 and 4. Nacelle edges 823, 8345, 9204 and 8115 cross masks 4 and 1. Confirm the pictured chain before editing.
- **Siren.** No newly sharp flags. Centerline edge 715 corresponds to MOD faces 1964 and 2194. Max node 1319 has a shared edge (256, 2) with mask 4 on both faces. Edge 5186 corresponds to MOD faces 1956 and 2186. In Max, edge (0, 1) has mask 2 on both faces. Both findings agree across Siren63, Siren64 and Siren65. The corresponding MOD face pairs use separate vertex IDs. Nearby parts meet across distinct Max objects, so these samples cannot establish the entire region's intended shading.
- **WZ FCA.** The 22 near-vertical rim edges between rim textures were sharp in both scenes. The sole new sharp edge was 635 at a hull/window boundary. The experimental pass deliberately held back the rim candidates. The marked area supports a targeted test, without assuming all 22 should change.

Sharp flags and apparent shading need separate review. Scene 03 uses custom corner normals, so a retained sharp flag can be more noticeable once scene 04 uses Blender normals. Keep mask agreement and modeler preference as separate results.

## Isolated edge trials

The separate local file `output/surface-review/SFC Surface Review 05.blend` opens on 05. Compare with 04 in this file. Both use Blender normals. The new scene clears sharp flags on selected edges only. Select a ship and use Tab to inspect the preselected edges. The original four-scene file remains unchanged.

| Ship | Trial | Sharp flags cleared | Corner directions changing by about 1° or more |
| --- | --- | ---: | ---: |
| Majestic | Two possible arcs, strut and nacelle, with both mirror counterparts | 16 | 68 |
| Siren | Centerline edges 715 and 5186 only | 2 | 10 |
| WZ FCA | Entire set of candidate tapered rim texture boundaries | 22 | 88 |

Blender 5.3.1 reopened the new file. Compared with 04, positions, polygon indices, smooth face flags, material assignments and active UVs match. The 40 selected edges exactly match the changed flags. These manual trials do not establish a general recovery rule.

## Scene 06 screenshot review

The annotated 05 images locate the Majestic patch beside the phaser. The earlier strut and nacelle guesses missed the target. The new WZ FCA images show both nacelle collars, separate from the saucer rim.

| Ship | Control | Sharp edges cleared | Corners changing by about 1 degree or more |
| --- | --- | ---: | ---: |
| Majestic | 04 | 6 | 24 |
| Siren | 05 | 15 | 66 |
| WZ FCA | 05 | 30 | 130 |

Majestic uses the 04 flags to discard the 16 speculative edits. The six edges between bphaser and hull_sidea have matching Max mask 2 across each join. Siren tests three center seams and twelve adjacent joins while retaining steep opening lips. The original intent across separate parts remains uncertain. WZ FCA keeps the 22 rim edits and tests both collar joins with face angles below 7 degrees.

Blender 5.3.1 reopened SFC Surface Review 06.blend with all six scenes. Selected edges exactly matched each control's changed flags. Positions, polygon vertex order, face smoothing, material indices and active UVs matched. Both sides of each comparison use Blender-calculated normals. Visual acceptance remains open.

## Scenes 07 and 08

The 06 Edit Mode views identify Siren and WZ FCA despite the active Majestic label in Object Mode. Both trials clear four Siren edges, the short pair and its mirror. One edge on each side is inside hull1 and the other crosses hull1/hull3. Majestic remains unchanged.

WZ FCA has three sharp upper bevel loops. Scene 07 clears the middle loop (60 edges). Scene 08 clears all three (180 edges). Two loops run entirely within the top material. The lower rim remains unchanged. A material boundary alone cannot explain the reports.

Reopening in Blender 5.3.1 confirmed the selected edges exactly match the sharp flags cleared versus 06. Positions, polygon vertex order, material indices, face smoothing and active UVs matched. Siren changed 16 corner normals by about a degree or more in each trial. WZ FCA changed 240 in 07 and 720 in 08. These are manual alternatives pending review.

## Bevel geometry and surface continuity

The 08 screenshots show Siren's wing bevel and a short interruption before a step, WZ FCA's lower rim and a Majestic rectangular opening. The latter may need sharper inside corners. Its exact location is uncertain from Object Mode alone.

The local study used first LODs, restored quads and the 0.0001 weld. For each surviving two-face edge with opposite winding, compare the original triangle normals. Treat edges that already shared both MOD indices separately from positional splits. The local Blender scene 04 script omits the long single-use vertex runs used in the earlier corpus study. It reproduces 998, 1,320 and 1,469 positive split decisions for Centurion, Macrotus-fixed and Macrotus. Keep the earlier research totals separate. The new tests only clear remaining sharp flags. Neither strip test changed any of those three ships.

- Bevel test. Follow opposite edges in narrow quads with absolute direction dot above 0.985 and maximum cross width below 30% of the shorter rail. Require three rails with turns of the same sign between 3 and 55 degrees. Connect adjacent candidates with absolute direction dot above 0.90 and turn difference under 7 degrees. Without a run filter, 99 disjoint-mask edges would soften. Four consecutive edges still admit 24 conflicts. Six eliminate all observed conflicts. Eight lose Siren's seven-segment runs.
- Continuation test. Follow a parallel smooth neighbor across a similarly narrow quad. Require matching turn signs, both turns between 5 and 50 degrees and a difference under 5 degrees. Isolated matches include four disjoint-mask edges. Require at least two consecutive matches.
- Intact-edge test. Reconsider an imported sharp flag below 25 degrees only where both original vertex indices match across faces. This catches all six Majestic phaser edges missed by a split-only search. Keep it separate because all 22 Siren candidates cross earlier Max object boundaries.

| Model | Intact | Bevel | Continuation | Distinct candidates |
| --- | ---: | ---: | ---: | ---: |
| Centurion | 4 | 0 | 0 | 4 |
| Macrotus-fixed and Macrotus, each | 0 | 0 | 0 | 0 |
| Gladius | 4 | 0 | 0 | 4 |
| Majestic | 14 | 0 | 0 | 14 |
| Siren | 22 | 42 | 20 | 84 |
| WZ FCA | 17 | 360 | 0 | 377 |
| Garth | 0 | 120 | 60 | 120 |
| V_rom_mk3_v1 | 0 | 136 | 0 | 136 |
| Daedalus | 6 | 0 | 0 | 6 |
| Picard | 10 | 0 | 0 | 10 |
| Gemini, McCoy and Soulwolf, each | 0 | 0 | 0 | 0 |

The three tests together proposed 755 edges. Only 18 have overlapping nonzero Max masks (14 Majestic and 4 Gladius, all intact). No proposal crossed any of the 7,053 disjoint-mask edges retained for this comparison. The earlier 7,151 count includes edges outside the current Blender comparison. The bevel and continuation tests have no positive mask evidence yet. All 62 Siren strip and continuation candidates share both endpoints in the earlier Max geometry. Connectivity cannot establish shading intent. The thresholds were explored on this sample and need independent validation. Garth remains a stress test.

### Scenes 09 and 10

Scene 09 adds all three tests to 08. It clears 8 additional Majestic, 80 Siren and 197 WZ FCA flags. The WZ detector finds both sets of 180 bevel edges independently. Only the lower set was still sharp. On Siren the two short candidate turns near 25 degrees lead into a roughly 115-degree step that remains sharp.

Scene 10 adds only a Majestic trial sharpening 20 previously smooth, intact edges within half a degree of 90 degrees. These have zero masks and are excluded from verified gains. Compare the recess with 09 before considering any general rule. Blender 5.3.1 reopened the ten-scene file and confirmed selected edges matched each change, with positions, face indices, material indices, face smoothing and active UVs preserved. Local scripts and caches are under output/surface-review. No production behavior changed.

## Scene 11 localized comparison

The modeler reported fewer visible issues in 10. The four marked Siren edges are two mirrored pairs in the center recess. Both endpoints of each edge were shared in the earlier Max mesh. The upright pair turns 21.2 degrees and the lower pair 20.0 degrees. Test smoothing all four. Connectivity alone cannot certify shading intent.

The projected short edge at Majestic's deflector corner matches a turn of 81.6 degrees, outside the 90-degree trial. Test sharpening it and its mirror. Both adjacent Max masks are zero. Leave the other two deflector corners and WZ FCA unchanged. These are manual review edits only.

Blender 5.3.1 reopened 11. Only the six selected flags changed versus 10. Positions, polygon vertex order, material indices, face smoothing and active UVs matched. Eight Majestic and 24 Siren corner normals changed by about a degree or more.

## Scene 12 automatic rebuild

A clean Blender process imported the three original first LODs with quad restoration and a 0.0001 weld. It ran the 04 inference, intact, bevel, continuation and right-angle tests uniformly without Max labels, manual edge IDs or earlier scene meshes. A second process placed the meshes beside the earlier scenes and selected the differences from 11. Reopening verified source hashes, matching positions, edge and face order, UVs, face smoothing, material indices and transforms.

Against the changes from 03 to 11, the rebuild reproduced 75/77 Majestic, 102/123 Siren and 425/477 WZ FCA decisions. The 76 differences comprise two softer Majestic edges, 21 sharper Siren edges and 53 sharper WZ FCA edges including one extra right-angle decision. Agreement with a modeler-guided trial measures reproducibility only. The rules were developed on these ships.

## Scene 13 automatic seam trials

The modeler spotted returning nacelle, hull and aft seams in 12. All 73 sharper Siren and WZ FCA seams were already sharp in 03 and 04. The local 05–11 trials had cleared them. The separate extra WZ FCA edge was introduced by the right-angle rule at torpout.

- The 30 WZ collar edges form four runs of seven or eight. The spread of face angles reached 6.7 degrees, above the 3-degree limit. Increasing the limit alone to 8 admitted six known hard edges in each Macrotus file. Test open runs of at least six with maximum face angle below 10 degrees, corner angle below 15 and cumulative direction change over 120 degrees. The collar runs turn through 169–175 degrees versus 69 on the conflicting Macrotus runs.
- The 22 WZ rim splits each appear alone along the seam. Across adjacent quads, the turns repeat at about 5.77 degrees. Test matching signed turns within 0.1 degree on both sides with nearly parallel edges of matching length.
- Siren's four side joins interrupt the hull in two pairs. Each pair turns 22.5 and 24.8 degrees. Their quad widths exceed the narrow bevel limit. Test a parallel pair bounded by a steep wall and a smooth neighbor. Two additional aft edges share both indices but exceed the 25-degree test at 26.3. Test a short gap under 30 degrees with smooth aligned continuations at both ends.
- Of 15 remaining aft edges, six shared endpoints in earlier Max geometry and nine crossed object partitions. They include short runs, triangles without opposite quad edges, and transitions up to 46.7 degrees. Connectivity alone does not establish intended shading.

Across 14 files the combined additions were 52 WZ, 6 Siren, 24 Picard and 8 Soulwolf. No new decisions on the five mask controls. Picard and Soulwolf are unverified. No ship-specific selection was used to generate 13. Blender reopened 13 and verified input hashes, transforms, mesh topology, material indices, UVs and edge selections against 11. All 58 changes from 12 moved toward 11, reproducing 660 of 677 corrections. Two Majestic corners, 15 Siren aft edges and the additional WZ torpout edge differ. This measures agreement with 11 on the development examples.

## Scene 14 curvature trials

The modeler confirmed that the steep aft center on Siren should shade continuously. The study starts from remaining sharp edges in 13 and never reverses a previous smooth decision. Candidates between 2 and 60 degrees can use a transverse section through five opposite edge midpoints, projected perpendicular to the seam. Normalize distances by the chord between the nearest neighbors. Check where a sharp run stops even when a full section is unavailable.

| Signal tested alone | Siren hits out of 15 | Disjoint mask conflicts across controls |
| --- | ---: | ---: |
| Consistent signed curvature with minimum magnitude above a quarter of maximum | 3 | 38 |
| Circle fit with maximum radial residual below 4% of chord | 3 | 255 |
| Local reflection error below 3% of chord | 3 | 2 |
| Predict omitted center from quadratic and circle fits within 8% and 10% of chord respectively | 3 | 359 |
| Sharp run stops at one or both ends | 9 | 812 |

These sets overlap. The combined test also requires smooth adjoining rails and a sufficiently parallel, nondegenerate section. Nine candidates survived across four files. Reflecting up to 256 mesh vertices through each candidate's estimated symmetry plane and requiring over 60% positional support retained three on Siren. The steepest turn measured 46.7 degrees. Its circle residual was 3.0%, with omitted-center errors of about 7.0% and 8.6%. Local evidence alone can misidentify a symmetric feature away from the overall plane.

Two matching continuations of those center edges, a six-edge mirrored curved run and two matching ends of a seven-point section added ten more. Two thin-triangle joins completed the 15. The thin-triangle test alone also selected two known Centurion hard edges. Requiring existing smooth turns of the same sign and comparable magnitude at both ends excluded those and all other unmatched proposals. Moving six principal fit and reflection thresholds together by 10% in either direction gave the same selections.

The comparison across the 14 cached first LODs changed only Siren. A separate automatic rebuild from the review ships' original MOD files used no manual edge lists or Max data. Blender 5.3.1 reopened 14. Siren matched 11 in sharp flags and corner normals within 0.00001 vector distance. Majestic and WZ FCA matched 13. Input hashes, positions, topology, UVs, material indices, face smoothing, transforms and the selection of changes since 13 passed. The resulting 675 of 677 reproduced decisions still leave two softer Majestic corners and one additional WZ FCA sharp edge. This is agreement on development data. The other files provided negative checks but no new positive examples. Keep the experiment separate from the importer.

## Visual inspection of remaining differences

The modeler reported that 14 looked good and requested pointers to the remaining differences. Comparing 11 and 14 directly, eight Majestic corner normals differ across the mirrored deflector edges 3962 and 4971. Siren matches exactly. All 14,038 WZ FCA corner normals match despite the additional sharp flag at 2801. Treat these as differences from 11, pending judgment of the preferred shading. The local SFC Edge Closeups.blend contains a comparison board in 15 and marked detail views in 16–18.

## Scene 19 modeler-confirmed corners

The modeler confirmed both mirrored Majestic deflector corners should be sharp. The sharp WZ FCA torpedo edge in 14 is correct and supersedes the earlier reference for that edge.

The automatic trial tests previously smooth intact folds from 75 to below 90 degrees between two quads. Each quad must have two sharp, longer, nearly parallel side edges with turns matching within one degree. Across the 14 cached models only Majestic 3962 and 4971 changed. The rule uses geometry without ship or edge identifiers.

Reopened the fresh three-ship rebuild. The 19 flags match 11 on Majestic and Siren, and 14 on WZ FCA. The comparison against 11 differs only at the approved WZ FCA edge 2801. All tested transforms, topology, material indices, UVs and corner normals matched the updated reference. This is agreement on reviewed examples, not a general accuracy estimate.

## Interpretation

The modeller reviewed Daedalus, six updated Federation ships and six stock Orion Pirates ships. The selected four Lyran side edges and their mirrors had continuous stored normals despite turns of roughly 40–80 degrees. The stock install and updated LCA agreed on all 1,380 first-LOD corner normals. The Inspector showed the same shading concern independently. Authorial intent remains unknown.

Decision: freeze the reviewed rules and proceed with the separate offer-editable-smoothing proposal. Make reconstruction the interactive default and keep stored normals and flat shading available. Treat the fleet review as qualitative evidence. No general accuracy percentage was established.
