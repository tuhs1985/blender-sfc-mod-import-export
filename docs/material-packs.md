# Modernization material pack maintenance

See [artist instructions](user-guide.md#7-modernization-material-packs) and [the OpenSpec change](../openspec/changes/archive/2026-12-19-preserve-modernization-materials/proposal.md).

## Where to make changes

- `addon/io_scene_sfc_mod/material_pack.py` owns the wrapper contract. It reads and writes `sfc.ue.material-mod.v1`, checks paths and digests, combines shared targets and validates effective image sizes. It imports no Blender or wrapper modules.
- `addon/io_scene_sfc_mod/pack_ui.py` owns Blender properties, classic image lookup, disk image decoding and the standalone operators. The `CHANNELS` table maps Blender fields to original roles and wrapper kinds. It also drives the panel and replacement properties. Keep existing field identifiers stable for saved scenes.
- `addon/io_scene_sfc_mod/__init__.py` owns model selection, confirmation and staged writes. Standalone and combined exports share the pack writer. A pack manifest is written last, after any new checksum-named images. Declining the manifest skips the whole pack. Files replaced earlier cannot be rolled back after a later filesystem failure.
- `tools/package_addon.py` reads the add-on version, includes Python modules and bundles the artist guide. Rebuild after code or guide changes.

The pack version field is the artist's edition. The schema identifies the reader format. For an incompatible schema, preserve the v1 decoder and dispatch by schema. For a new channel, first verify the wrapper reader, image decoder, target role and packing rules. Update the contract tests and reader checkout before exposing it in Blender. The development reader is external and can change independently.

## Repeatable checks

Run from the repository root in PowerShell. The optional final step uses the local modernization project's reader with bytecode writes disabled and an isolated temporary library. The Blender fixture directory must be new for each run.

```powershell
python -m unittest discover -s tests -v
$blender = 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe'
$fixture = Join-Path $PWD ('output\pack-' + [guid]::NewGuid())
& $blender --background --factory-startup --python-exit-code 1 --python tests/blender_import_smoke.py
& $blender --background --factory-startup --python-exit-code 1 --python tests/blender_material_pack.py -- $fixture
& "$HOME\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe" -B tests/check_material_wrapper.py 'C:\Project\SFC-Modernize Engine' $fixture
python tools/package_addon.py
openspec validate --all --strict
```

## 2026-12-19 evidence

The add-on v0.5.0 passed 28 Python tests and the classic and pack background checks on Blender 5.0.1 and 5.3.1. The checks include byte-identical classic outputs, both model types, malformed and stale inputs, overwrite decisions, relative paths and save/reopen. Blender 5.3.1 logged a sandbox thumbnail cache write failure on a retained fixture. The scene saved and reopened successfully.

A separate Blender 5.3.1 profile installed, enabled and disabled the ZIP. With the packaged code and local FCA standard and break files, loading the pilot set two assignments. After a save and reopen the exported pack matched the pilot target, kind, original digest, replacement digest and image bytes.

The development wrapper at `C:\Project\SFC-Modernize Engine` on `codex/damage-layout-variants` included local work beyond `1a3c4ec`. Its v1 builder and reader selected two image overrides and one authored roughness override for each of three synthetic fixtures (standalone, combined and reimported). These are offline results.

### Interactive FCA checkout

Blender MCP drove the packaged add-on in an isolated Blender 5.3.1 session. The modernization FCA had one LOD and four break pieces. The pilot matched BAYDECK.BMP on both models. The material panel displayed the replacement. At default widths, Blender shortened the HD illumination, Game folder and Smoothing labels.

Both live file browsers completed through Blender's file execute operator. Standalone wrote only a manifest and one replacement. Auto with Include modernization pack enabled wrote the identical pack and both MODs. The development wrapper selected the pilot image from each output. All 84 warnings concerned textures outside the staging directory.

Both MODs matched classic-only output byte for byte. The standard file also matched the original. The break export recalculated the source radius from 8.44 to 8.682641 in both modes. Across 19,110 grouped corners, piece IDs, material assignments and UVs matched. Maximum absolute position and corner-normal component differences were 4.77e-7 and 4.45e-5 respectively. Live gameplay and packaged wrapper behavior remain unverified.

### v0.5.1 correction and retest

The previous results describe v0.5.0. In v0.5.1 the default smoothing mode compares each imported piece against its source geometry in the original pivot-relative space. Matching pieces retain the original vertex and polygon records while accepting UV and material edits. Geometry changes and explicit smoothing conversions still use the evaluated exporter.

Blender MCP retested the rebuilt ZIP on Blender 5.3.1. Both FCA.MOD and FCA_BRK.MOD matched the original files byte for byte in classic and combined export, preserving the 8.44 break radius. Standalone and combined manifests matched and both replacement checksums matched the pilot. At the same panel widths, HD illumination, Game folder, Smoothing and both export buttons were fully readable. Blender 5.0.1 and 5.3.1 passed the classic and pack suites including the new UV, vertex and transform checks.
