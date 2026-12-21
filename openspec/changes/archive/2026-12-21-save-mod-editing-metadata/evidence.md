# Editing metadata evidence

## Storage decision

On 2026-12-21, a disposable in-memory copy of the installed Orion Pirates FCA received an extra SFCM chunk with two little-endian 32-bit fields (version 1 and zero payload length). The MDLS length was updated. The standard file grew from 107,508 to 107,524 bytes and the break file from 79,092 to 79,108. Both parsed to the same model structures as their controls with this project's parser.

| Consumer | Evidence |
| --- | --- |
| Project parser | Standard and break controls matched |
| Orion Pirates runtime | Loading, shading, textures, LOD transitions and debris unverified |
| MOD Viewer and modernization inspector | No verified embedded-record results |

Use adjacent .sfcmeta files. The probe supplies no compatibility evidence for changing game files. The installed assets were untouched.

## Version 1 layout

Little endian, with no compression or external references. The header contains the four bytes SFCM, a 16-bit version, one byte for standard (0) or break (1), a 32-bit part count, the SHA-256 of the complete final MOD including LOD distances and padding, and the SHA-256 of the remaining companion bytes. A part is a 32-bit zero-based LOD or break ID, a 32-bit triangle count, a one-byte custom normal flag and exactly that many rows. Parts follow ascending ID order. Each row follows the emitted POLY order within that part, including interleaved source replay.

A row holds three 32-bit local vertex labels in MOD corner order, a flag byte, and a signed 32-bit partner row (-1 for an independent triangle). Bits 0 through 2 mark sharp edges starting at the corresponding corner and wrapping to the next. Bit 3 means smooth face. Custom normals, when present, add three model-space float32 triples per row. Labels are assigned in first-use order to the original evaluated vertices before splitting. A reciprocal pair identifies the diagonal by its two shared corners. Reverse the MOD winding, walk the four outside edges and start on a diagonal endpoint, retaining face order up to cyclic rotation. Each independent row remains a triangle. Loose standard vertices are retained from the MOD.

The reader derives IDs, row counts and a byte ceiling from the parsed MOD. It checks both digests, exact framing, labels, positions, edge agreement and pair correspondence before creating scene data. No companion-supplied count controls an allocation. The digest detects mismatches and corruption. It provides no authentication.

## Blender 5.3.1 round trips, 2026-12-21

- tests/test_editing.py checks framing, version, truncation, corruption, cross-file binding, part IDs, out-of-bounds references, label conflicts, nonfinite normals, pair symmetry, corners, material, UVs and winding.
- tests/blender_editing.py checks two LODs, nonconsecutive debris IDs, mirrored transforms, a native quad, intentional triangles, a detached inward copy, sharp edges, flat faces, custom normals and seams. Saved mode retained the original nine vertices after temporary splitting. Resetting Blender between repeated passes through Preserve Original, Split Surfaces and Blender Normals retained UV-keyed positions and custom normal directions (dot product above 0.9999). The same suite exercised an overwrite refusal with only the companion present, an intervening file change, and failed second replacements with both existing and new MODs.
- tests/blender_quads.py with the local PlanetTemperate/Ert_brk.mod checked 182 native quads, 158 additional pairs with estimates enabled and the repeated source vertex in triangle 989. For source replay the reader accounts for the Blender triangle visit order (1, 0, 2). A second occurrence receives a private label for that face only. The game corner bytes stayed intact. The companion stores normalized custom directions, including on the zero-area triangle. The maximum allowed direction difference in this regression is 0.001.
- tests/blender_smoothing.py roundtrip checked the installed LCA (three LODs and five debris pieces), Daedalus and Ert_brk with both direct and split exports. It compared per-face winding up to cyclic rotation, the quad diagonal, UVs, vertex positions within 0.0001, sharp and smooth flags, materials and pivots.
- In a temporary Blender profile the packaged add-on imported stock LCA standard and debris in Automatic, exported Split Surfaces and then restored both companions automatically in a second process. Saving and reopening the .blend and writing Blender Normals produced two more validated pairs. The expected texture warnings came from exporting into a directory separate from the stock images.

The [export matrix](../clarify-mod-export/evidence.md) includes tests with and without material packs. The [user guide](../../../docs/user-guide.md#keep-your-smoothing-and-quads) explains file handling, recovery and limitations.
