# Blender SFC MOD Import/Export

![USS Majestic transitioning from a cyan wireframe to a sunlit, textured hull in Blender SFC MOD Import/Export](docs/images/majestic-banner.png)

Version 1.0.0 is the first stable Blender release for Starfleet Command: Orion Pirates `.mod` import and export. SFC3-specific features are outside the current scope.

For installation and step-by-step Blender workflows, see the [user guide](docs/user-guide.md).

## Choose one edition

- **Standard** includes classic textures, MOD import and export, smoothing, welding, quads, preferences and editing metadata.
- **Full** adds Modernization material pack tools for the Unreal wrapper.

[Release notes](docs/release-1.0.0.md) cover installation, defaults and known limitations.

## Restore smoothing and quads for editing

**Automatic** restores saved smoothing when a matching `.sfcmeta` file is available. Otherwise it welds safe seams within each LOD or break piece and estimates editable sharp edges. Check the result in Edit Mode and use **Mark Sharp** or **Clear Sharp** to correct individual edges. Choose **Restore Saved Smoothing** to require matching data, **Reconstruct Smoothing** to estimate again, **Preserve Original Normals** to retain MOD shading and detached vertices, or **Flat** for separate face shading.

Configure the five defaults under **Edit > Preferences > Add-ons > Starfleet Command**. Use **Restore Defaults** there to reset them.

By default, when a matching `.sfcmeta` is valid, the import browser checks **Use Saved Settings** and selects **Restore Saved Smoothing** and **Restore Quads**. Clear only **Restore Quads** to keep triangles with saved shading. Without a match, quad restoration starts on and estimates pairs. Native four-corner faces import as quads either way. Inspect the result before editing, especially around holes and caps.

To connect detached surfaces while retaining the original shading, import with **Preserve Original Normals**, select one imported LOD or break piece in Object Mode and choose **Object > SFC Weld and Preserve Shading**. This optional edit works with triangles or restored quads. See the [weld checks](docs/weld-shading.md) for the Majestic and WZ FCA comparisons.

**Blender Normals** (default) exports current shading. **Split Surfaces** detaches shading boundaries on a temporary mesh. **Preserve Original** preserves unchanged restored triangle pairs and their original diagonals. Native and newly authored quads export as triangles. See the [quad restoration tests and limitations](docs/quad-restoration.md).

## Inspect a MOD container

With Python installed, run:

```powershell
python tools/inspect_mod.py 'C:\path\to\model.mod'
```

The read-only tool reports top-level chunk tags, offsets, and payload sizes in the observed SFC2-style layout. It checks structural boundaries, not geometry or game compatibility. Run its synthetic tests with `python -m unittest discover -s tests -v`.

Add `--geometry` to decode observed `MOD0` records and report vertex, polygon, and material-index counts for every LOD. The Python parser also exposes stored corner indices and UVs. It does not establish coordinate orientation, winding, normal interpretation, or game compatibility.

## Modernization material packs

In Full, use **Material Properties > SFC Modernization** to assign replacements. Export a standalone pack or enable **Include modernization pack** during MOD export. See [pack instructions](docs/user-guide.md#7-modernization-material-packs) and [contract and verification notes](docs/material-packs.md).

## Blender importer

The source add-on is in `addon/io_scene_sfc_mod/`; build both installable ZIPs in `output/` and test them with your Blender executable.

```powershell
python tools/package_addon.py
python tests/check_packages.py "path/to/blender"
```

Install the archive through Blender's add-on preferences, enable **Starfleet Command 1/2/OP/3 MOD Import/Export**, then use **File > Import > Starfleet Command 1/2/OP/3 (.mod)**. The add-on imports standard models as separate LOD meshes and `_brk` models as separate pieces, with point empties, material slots, diffuse maps and illumination. It has been tested in Blender 5.0.1 with original OP FCA and other local examples; compatibility with every game version remains unverified. Break pieces use matching numbered pivots when present; when absent, origins remain at the model origin without a warning. Blender's shading may differ from the original viewer, including because Blender normalizes stored normals.

Break pieces follow the manual's Max authoring convention: for `kca_brk.mod`, the objects are named `kca_brk_1`, `kca_brk_2`, etc. These names are generated for Blender; the MOD contains zero-based numeric piece IDs, which are retained as `mod_piece_id` custom properties (so `kca_brk_1` has ID 0). Original named pivot records remain separate empties. Blender adds a suffix when an object name already exists in the same file; exporters must account for that rather than relying on names alone.

Texture references are retained regardless of image format. The importer loads an exact filename or, for an extensionless name, a unique matching image in a format Blender recognizes. Missing, ambiguous, or unreadable images do not prevent model import; assign or replace them in Blender as desired. This is not a claim that OP supports every Blender image format.

The planned exporter follows the same user-directed texture policy: it must not enforce a BMP-only restriction or rename images. Original MOD examples and the old Max exporter use local filename stems without directories or extensions; for example, `thisdamntexture.bmp` is referenced as `thisdamntexture`. The Blender export workflow and game behavior for other image formats still require verification.

For the installed OP reference, select `C:\Program Files (x86)\Taldren Software Inc\Starfleet Command Orion Pirates\Assets\Models\fca\fca.mod` in the import dialog.

## standard-model exporter

### Organizing models for export

For a model imported from MOD files, import the standard file and then its break file normally. Each import creates its own collection. For example:

```text
SFC MOD: fca
    fca_1, fca_2, fca_3       (standard LOD meshes)
    HardPoints                (hardpoint empties)
    DamagePoints              (damage point empties)
SFC MOD: fca_brk
    fca_brk_1, fca_brk_2, ... (break meshes)
    any points from the break file
```

Keep imported meshes in their original model collection. Named points may be directly in that collection or in its `HardPoints` and `DamagePoints` children. The importer groups recognized points there and leaves other named points directly in the model collection. Select a mesh or point from either collection before exporting. The exporter pairs imported standard and break collections by their original source filenames: `fca.mod` and `fca_brk.mod` match. Choose **Auto** to export both if available, or choose one of the individual output modes. The name you choose in the export dialog determines the output filenames.

Avoid linking an export object into additional collections: the exporter currently takes the first eligible collection, which may not be its original model collection. Use one imported standard collection and one imported break collection per source basename in a scene; importing a second `fca.mod`, even from another folder, can make the pair ambiguous and stop export. Imported LOD and break meshes retain their original IDs, so renaming an existing mesh does not require changing its ID. Newly added objects need the matching names shown above.

For a model made in Blender, put the standard and break meshes directly in **one** model collection. Point empties can be directly in it or in `HardPoints` and `DamagePoints` child collections. Name multiple standard LOD meshes `fca_1`, `fca_2`, and so on; name break meshes `fca_brk_1`, `fca_brk_2`, and so on. Select a mesh or point to identify the model. A single standard mesh without an LOD-style name can be exported as one LOD. Keep unrelated ships and their points in separate collections. The exporter does not search other nested child collections.

For now, use ASCII characters for point names and texture filenames referenced by MOD files. The add-on currently uses ASCII for those references; the game encoding for other characters has not been established. This restriction concerns the names stored inside the MOD, not the surrounding folder path.

The add-on includes **File > Export > Starfleet Command 1/2/OP/3 (.mod)** for supported standard models imported with this version. Select a mesh or point in the imported model collection first. It preserves the original file's undecoded records and supports changes to UVs, face material indices, existing point positions/names and existing texture image references. It validates before writing, reports textures outside the save folder, and stores the complete warning list in a Blender Text Editor document.

To export newly authored Blender models, place their mesh objects and named point empties in one collection, name multiple LOD meshes with a common prefix and numeric suffix (for example `fca_1`, `fca_2`), select one mesh, and export. A mesh without that naming pattern exports as a single LOD. The evaluated meshes are triangulated; UVs, diffuse and emission images, and collection empties are encoded. If a mesh belongs to several collections, the first eligible collection is used. Imported models can include added or removed named LODs, object transforms and evaluated modifiers. Changed positions recalculate the header radius. Choose the export mode to control shading. Existing LOD transition distances are retained; the user accepted the MOD Viewer LOD checkout as sufficient. Direct-normal and split-boundary export modes use Blender shading; some shader settings are not encoded. Added or removed points and material slots and changed texture assignments are encoded. The user reports successful OP tests of an exported custom single-LOD FCA and a multi-LOD KCA before these newer edits were implemented.

## break-model export

The export file browser's right panel explains the **Auto**, **Standard Model Only**, and **Break Model Only** dropdown. Auto writes the available standard and break models, using `fca.mod` and `fca_brk.mod` for the chosen base name. For newly authored pieces, use names such as `fca_brk_1` and place them in the model collection; imported break objects retain their numeric piece IDs. With **Save .sfcmeta** enabled (default), each MOD gets an adjacent `.sfcmeta` editing file in every export mode, independently of material packs. Move or rename both files together. Each pair shares one overwrite checkbox. Uncheck a pair to leave it untouched or cancel to write nothing. Existing files are rechecked before replacement. Blender background runs cannot display the dialog and will not overwrite existing files through the main export operator.

The export file browser's right panel displays switching-distance fields for models with multiple LODs. Edit them directly or leave the displayed values unchanged. Imported values are retained. New models use 0, 100, 200, 300 and 400; new empty entries on an imported model extend the preceding distance by at least 100. The user accepted the MOD Viewer LOD checkout as sufficient; individual distance-triggered switching cases were not independently verified.

Local Blender tests cover source FCA and KCA break models and an authored sample, including their geometry, piece IDs, UVs and material assignments. Imported break export also encodes changes to texture assignments and added or removed points and material slots. The user reports that all three export modes and overwrites passed their interactive tests, and that edited break output checked out in MOD Viewer. Which original break examples were viewed has not been specified.

Break objects with no evaluated faces are skipped and identified in the export message; other pieces still export. The exporter retains the remaining numeric IDs, including gaps, and does not rename Blender objects. If all break pieces are empty, Auto exports any available standard model without replacing an existing break file. Behavior of non-consecutive IDs in the game or MOD Viewer is not yet verified.

## Reference material

The supplied 3ds Max R3 and R4 plugin packages contain compiled plugins and readme files, not source code. Their readmes describe the Starfleet Command Volume II workflow; compatibility with other SFC releases remains to be established. The original files remain in the supplied reference directories and are not included in this repository.

The documented workflow includes:

- Geometry split into level-of-detail objects, with configurable switching distances and tolerance.
- Separate sectioned break-up models, commonly named `*_brk.mod`.
- Diffuse textures alongside the model, with optional self-illumination maps named by adding `i` before the extension.
- Hardpoints named `Hardpoint1`, `Hardpoint2`, etc., and damage points such as `a1`, `a2`, and `b1`.
- Export options for smoothing and ordering levels of detail.

These describe user-visible behavior, not a specification of the binary format. The R3 readme contains a contradictory YES/NO instruction for standard versus break-up export; the R4 readme says YES for a standard model and NO for a break-up model.

See [model manual notes](docs/model-manual-op-notes.md) for the Orion Pirates scope and relevant modeling concepts, [reverse engineering](docs/reverse-engineering.md) for the decompilation workflow, [MOD0 investigation](docs/mod0-investigation.md) for geometry research, and [Remix reference evidence](docs/remix-reference.md) for prior model inspection and the locally retained Blender comparison fixture.

## Next steps

See the [parking lot](docs/parking-lot.md) for deferred work. Keep original game assets and third-party binaries out of the repository unless their redistribution is authorized.

Substantive changes use [OpenSpec](https://github.com/Fission-AI/OpenSpec). Project context and change artifacts live in `openspec/`; Codex workflow skills are in `.agents/skills/`.

Contributors and agents: see [project workflow](docs/workflow.md) and [AGENTS.md](AGENTS.md) for planning authority, verification, and delegation guidance.
