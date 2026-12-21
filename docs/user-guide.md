# SFC MOD add-on user guide

This guide covers the Blender importer and exporter for Starfleet Command: Orion Pirates. The add-on's menu also names other SFC versions; compatibility with each version has not been established.

## 1. Install the add-on

Install one edition at a time. **Standard** includes the classic MOD workflow, textures, smoothing, quad restoration, welding, preferences and editing metadata. **Full** adds Modernization material packs. Both use the same add-on name. To switch editions, remove the current add-on, restart Blender and install the other ZIP. Note any custom preferences before removal.

1. Download the installable add-on ZIP from the [GitHub releases page](https://github.com/tuhs1985/blender-sfc-mod-import-export/releases). If you are building it from the project source, follow the archive command in the project README. This guide is also included in the ZIP as `io_scene_sfc_mod/USER_GUIDE.md`.
2. In Blender, open **Edit > Preferences > Add-ons**.
3. Open the add-ons menu in the upper right and choose **Install from Disk**. Select the downloaded add-on ZIP.
4. Enable **Starfleet Command 1/2/OP/3 MOD Import/Export** if Blender does not enable it automatically.
5. Close Preferences. If an update gives an import error, close and restart Blender, then install or enable the updated archive again.

### Set your defaults

In **Edit > Preferences > Add-ons**, search for **Starfleet Command** and expand the add-on. **Restore Defaults** resets only the five SFC MOD choices. If automatic preference saving is disabled, use Blender's **Save Preferences**. Changes in the file browser apply to that operation only.

Imports start with **Automatic** and **Restore Quads** on. **Use Saved Settings when available** enables the two-option preset below. Turn this preference off to start with your independent choices even with matching data. **Automatic** still uses saved smoothing when available. Choose **Reconstruct Smoothing** to estimate it every time.

Exports start with **Blender Normals** and **Save .sfcmeta** on. Clearing **Save .sfcmeta** skips writing editing data and leaves existing companions untouched. A previous companion may no longer match the exported MOD.

## 2. Import a ship

1. Choose **File > Import > Starfleet Command 1/2/OP/3 (.mod)**.
2. Select the standard model, for example `fca.mod`. In **SFC Import Options** on the right, choose a smoothing mode and decide whether to restore quads. Click the import button.
3. To edit the destruction model too, repeat the import with `fca_brk.mod`.
4. In Blender's Outliner, expand the new collections to see the meshes and point objects. The standard file's LODs appear as separate meshes; the break file's debris appears as separate meshes.

| Smoothing mode | What you get |
| --- | --- |
| **Automatic** (default) | Uses matching .sfcmeta data when available. Otherwise it reconstructs editable smoothing. Check the import message to see which path ran. |
| **Restore Saved Smoothing** | Requires matching data. A missing, damaged or outdated companion stops the import before creating objects. |
| **Reconstruct Smoothing** | Estimates sharp edges and welds eligible seams within 0.0001 model units per LOD or piece. This can reduce vertex counts. It leaves no custom normals. |
| **Preserve Original Normals** | Uses the MOD's stored corner normals and flat material flags. Keeps detached vertices in place. Choose this for the closest preview of the original shading. |
| **Flat** | Displays each face separately without welding or custom normals. |

For legacy models, **Automatic** can change topology even with **Restore Quads** off. Estimated edges may need manual correction. In Edit Mode, select an edge and use **Edge > Mark Sharp** or **Clear Sharp**. Switch to Object Mode to inspect the shading. Stored normals may intentionally smooth steep folds. An inward-facing cap can also be intentional. Check the original before changing either.

The importer retains the source records separately. Blender normalizes non-unit normals and substitutes its own direction for a zero normal. Choose **Preserve Original** on export when eligible to reuse the source shading, including after a Flat import.

**Native quads** always import as four-sided faces, even with Restore Quads off. Export splits each native quad along its first and third corners, following the original Max importer. Newly created Blender quads use the same diagonal rule. Blender's viewport may display a different diagonal on a twisted face. A face that repeats a vertex gets a coincident vertex in Blender for safe shading. Rebuilding edited geometry can retain this extra vertex.

With the default preset enabled, when you select a matching MOD, **Use Saved Settings** shows the matching `.sfcmeta` filename and automatically selects **Restore Saved Smoothing** and **Restore Quads**. Clear **Use Saved Settings** to reconstruct smoothing and keep triangles. To keep saved shading with triangles, clear only **Restore Quads**. You can adjust either option independently.

Without a valid match, **Use Saved Settings** is unavailable and **Restore Quads** follows your preference. With a valid companion, every smoothing mode uses only the recorded pairs. Otherwise the importer estimates pairs. Triangle records alone cannot reliably distinguish an authored quad from two intentional triangles. The estimate may miss real quads or join intentional triangles. Leave it off when the original triangle layout matters.

For estimates, each LOD or break piece is handled separately. The importer checks materials, UVs, corner normals, winding and face shape. It follows regular strips and closed loops, including on some curved surfaces. A single example can support at most one new join by shape alone. Scrambled triangle order can still leave many triangles or suggest incorrect joins. Smoothing and quad restoration are independent. No companion break file is required.

**Before subdividing**, inspect the restored wireframe, especially around holes, caps, seams and twisted details. In Object Mode add a Subdivision Surface modifier, choose Catmull-Clark and set Levels Viewport to 1 or 2. Toggle the modifier's monitor icon to compare. Leave it unapplied while inspecting. If a join cuts across a detail, select that face in Edit Mode and use **Ctrl+T** to triangulate it, then check the diagonal. Subdivision can soften hard features and increase the export vertex count.

With **Preserve Original**, compatible unchanged geometry reuses the original triangle order and diagonals, including after saving and reopening a .blend file. UV, geometry or shading edits can invalidate preservation. Choose Blender Normals or Split Surfaces to export those edits as triangles.

Importing the break model is optional. Import warnings may report missing or ambiguous texture files; the model can still be imported and the textures assigned in Blender.

## 3. Organize the objects

For imported models, keep the meshes in the model collections created by their respective imports. Recognized points are organized into child collections:

```text
SFC MOD: fca
    fca_1, fca_2, fca_3       standard LOD meshes
    HardPoints
        hardpoint1, hardpoint2, ...
    DamagePoints
        a1, a2, ...
SFC MOD: fca_brk
    fca_brk_1, fca_brk_2, ... break meshes
    any point groups from the break file
```

The exporter pairs these collections using their original filenames: `fca.mod` and `fca_brk.mod` belong together. Hardpoints such as `Hardpoint1` and damage points such as `a1` through `f3` are grouped separately; other named points, including pivots, remain directly in the model collection. Groups are created when matching points are present. Blender may add `.001` and similar suffixes to collection names when importing multiple models.

The exporter finds point empties directly in the model collection or in its `HardPoints` and `DamagePoints` child collections. It does not search other nested child collections. Keep meshes directly in the model collection and avoid linking export objects into additional collections. The exporter currently chooses the first eligible collection when an object belongs to several. Avoid importing multiple copies with the same original filename in one scene; they can make selection ambiguous.

For a model made in Blender, orient the ship with Blender **Z up** and its nose toward **−Y**. The add-on converts meshes and points to the original Max/SFC coordinate convention when exporting. MOD imports use the same Blender orientation. If you have a scene imported using version 0.4.0 or earlier, reimport the MOD or align its meshes and points to this convention before exporting; the old axis conversion is no longer used.

Place the standard and break meshes directly in one model collection. Put point empties directly there or in `HardPoints` and `DamagePoints` child collections. Use a common ship name, for example:

- Standard LODs: `fca_1`, `fca_2`, `fca_3`, and so on. Number 1 is the highest-detail mesh.
- Break pieces: `fca_brk_1`, `fca_brk_2`, and so on.
- Points: use appropriately named Blender Empty objects, for example `Hardpoint1` and `a1`.

Use a different number for each LOD and for each break piece; follow the numbering convention when adding or duplicating objects. An individual standard mesh without a numbered LOD name can be exported as one LOD. Imported meshes retain their original IDs, so existing imported objects can be renamed; give newly added meshes the matching numbered names. Empty break meshes are skipped and reported when other pieces are exported.

Hardpoints and damage points are optional for export. A model with no point objects can still be exported.

## 4. Edit the model and textures

Select the mesh you want in the Outliner. You can edit its geometry, UVs and material assignments in Blender. Select a point Empty to move or rename it. Keep unrelated ships and their points in separate collections.

The importer attempts to find referenced textures beside the MOD file. Assign or replace image textures in the material as needed. Diffuse and illumination images are separate textures in the same Blender material: diffuse connects to the Principled shader's **Base Color**, and illumination connects to **Emission Color**. The add-on does not enforce an image format.

The exported MOD stores local texture name references. OP looks in the model folder, so put the actual images beside the exported MOD yourself. The add-on reports textures outside the save folder; it does not copy or convert them. Use standard ASCII characters for point names and texture filenames referenced by the MOD, such as unaccented English letters, numbers and underscores; the game's encoding for other characters has not been established.

### Join detached surfaces for editing

1. Import your MOD with **Preserve Original Normals** to keep the stored shading. **Restore Quads** is optional. If you imported flat, welding keeps the flat faces.
2. In **Object Mode**, make one imported LOD or break piece active. Before adding shape keys, choose **Object > SFC Weld and Preserve Shading** in the 3D Viewport. You can also press **F3** and search for **SFC Weld**.
3. Check the reported vertex reduction. Inspect seams in Material Preview. Use **Ctrl+Z** to undo. Repeat separately for any other LODs or pieces.

The tool matches opposite boundary edges within 0.00001 local units. It preserves UVs per corner, marks shading differences sharp and keeps the current corner normals. Point contacts, ambiguous overlaps, collapsing faces and edges with more than two sides are skipped. Check touching parts that should move separately. Two matching open edges may belong to independent parts.

Welding changes topology. Use **Blender Normals** to retain shared vertices. **Split Surfaces** detaches them on export and recalculates normals, which can change shading and increase the vertex count. Welding does not recover numbered Max groups, add creases or apply subdivision.

### View UVs for one material

1. Select the mesh and enter **Edit Mode** with `Tab`.
2. In the 3D Viewport, press `Alt+A` to deselect faces.
3. Open **Material Properties** and choose the material slot you want.
4. Click **Select** beneath the material slots. Its faces are selected, and their UVs appear in the UV Editor. Choose the associated image in the UV Editor if needed.

If every face's UVs still appear, check the UV Editor's **UV Sync Selection** setting; the displayed selection depends on that setting. Switch to Material Preview to see textures on the model.

## 5. Export

1. Select a mesh or point in the model collection or one of its point groups. If a collection contains multiple unrelated models, select a mesh to identify which model to export.
2. Choose **File > Export > Starfleet Command 1/2/OP/3 (.mod)**.
3. Select a writable output folder and enter a filename such as `fca.mod`. Saving to a separate folder is useful while testing.
4. In the right panel, choose **Output**:
   - **Auto** exports the available standard and break models, for example `fca.mod` and `fca_brk.mod`.
   - **Standard Model Only** exports the standard model and its LODs.
   - **Break Model Only** exports the destruction pieces.
5. In the right panel, choose **Export Smoothing** as described below. If the model has multiple LODs, its switching-distance fields are displayed directly; change any values you want. Leave them as shown to keep the existing or automatically initialized settings. Then click the export button.
6. If an output file already exists, the options dialog lists an overwrite checkbox for it, checked by default. Uncheck a model to leave both its MOD and its editing file untouched. Cancel the dialog to stop that export.

Choose **Export Smoothing** in the right panel.

- **Blender Normals** (default) writes Blender's evaluated corner directions without extra vertex splits. Choose this to export edits, including shading-only changes.
- **Split Surfaces** splits a temporary mesh at sharp edges or changes in corner normals, then recalculates normals.
- **Preserve Original** reuses compatible imported shading and original triangle records. A missing import snapshot, a changed transform, a modifier, welding, reconstruction or an edit to geometry, UVs, slots or shading can prevent replay. The panel explains when this option is unavailable. Select another mode or restore the unchanged import.

**Geometry** shows evaluated input and final vertex counts and triangles per LOD and for all break pieces combined. Watch for the warning at 65,000 vertices. No export mode automatically welds or corrects inverted faces.

Check the results in MOD Viewer. The direct-normal option has automated checks, but its appearance in OP has not yet been established.

The export limit is 65,536 vertices per standard LOD or across the combined break model. **Geometry** shows evaluated input and export vertex counts and the final triangle count. The panel warns at 65,000 vertices. A count of 65,536 fits exactly. If **Split Surfaces** goes over the limit, choose **Blender Normals** or reduce geometry.

Imported LOD distances are retained. New models start with `0, 100, 200, 300, 400`; when an imported model needs an additional distance, an empty entry is initialized using 100-unit spacing. Classic export leaves all texture files in place. The optional pack exporter copies only selected replacement images into its own folder.

### Keep your smoothing and quads

With **Save .sfcmeta** enabled, each MOD export writes a small editing file beside the model. For example, `FCA.mod` goes with `FCA.sfcmeta`, and `FCA_brk.mod` goes with `FCA_brk.sfcmeta`. Copy or rename each pair together, keeping the same stem. Orion Pirates uses the ordinary MOD. The companion is for editing in Blender and works independently of the material pack. Both files share one overwrite choice.

The companion records which vertices were shared before export, sharp edges, smooth and flat faces, custom normals when present, and which triangles came from a quad. Even after **Split Surfaces**, reopening with saved smoothing restores those connections and keeps deliberately detached vertices separate. Keep **Restore Quads** checked to recover those exact pairs and their diagonals. Uncheck it to edit triangles with saved shading. A native quad in a legacy file still imports as a quad.

Keep the .blend for your modifiers, loose geometry, original n-gons and other scene details. The companion describes the evaluated surfaces, with small rounding differences possible in transformed normals. If you change the MOD with another tool or interrupt a copy, its companion may no longer match. Restore both files from the same export, or import without saved smoothing and export a new pair after checking the result.

## 6. Check the result and messages

Open the exported MOD in MOD Viewer to inspect the result. If you need an in-game check, place the model and its textures where your game installation expects them; keep a backup of files you intend to replace.

If Blender reports export warnings, switch an editor area to **Text Editor** and select **SFC MOD Export Warnings** from its text dropdown. Blender may append a number to the name if earlier reports exist. The text lists details such as textures outside the output folder or skipped empty break pieces.

If Blender reports that it cannot write to the destination, choose a folder where you have write access. Protected game installation folders may require different permissions.

## 7. Modernization material packs

This optional workflow requires the **Full** edition and targets the Unreal wrapper. Leave the original colour and illumination textures connected to the Blender shader. The pack controls refer to separate image files on disk. They do not change the viewport shader.

### Prepare the ship

1. Import an existing ship, or create a new one with its classic textures saved on disk. Select a ship mesh and select a material slot in **Material Properties**.
2. Open **SFC Modernization**. Check the two classic image names. Assign any replacement files using the folder buttons beside **HD colour**, **HD illumination** and **Roughness**. Repeat for other materials as needed. Save your image edits to disk first.
3. In **Scene pack settings**, enter a **Pack ID** such as `fca-hd` and a **Version** such as `1`. Use lowercase letters, digits, dashes, dots or underscores for the ID. Start with a letter or number. These settings apply to the whole scene.
4. For an installed ship with images under `Assets/Models`, leave **Game folder** blank. For a staged ship, enter its eventual folder under that directory, for example `fca` or `myships/refit`. Use the exact classic image files you intend to install. If you change ships, check this scene setting again.

Use opaque replacement images. PNG is a good starting point. Roughness must be opaque grayscale, with the same pixel dimensions as the replacement colour image, or the classic colour image if there is no replacement. A roughness map targets the classic diffuse file. Leave it blank to let the wrapper handle roughness. The current pack format has no normal, metallic or AO image overrides.

Every use of the same original texture shares a replacement, including across LODs and debris. One assignment is enough. If two materials specify different files for the same target and role, choose one and clear the other assignment. A single original used for colour and illumination gets the same image override in both roles.

### Export a pack

- **Existing ship** — choose **File > Export > SFC Modernization Material Pack**. Select the parent folder that should contain `mods`. The exporter considers the selected ship and matching break model. It writes no MOD files.
- **New ship** — use the usual MOD export, select the desired output mode, and enable **Include modernization pack**. The pack goes under the MOD destination directory. You can do this before installing the ship. If the pack is incomplete, switch the option off to export just the classic model.

For example, choosing `C:\SFC-Staging` and ID `fca-hd` produces `C:\SFC-Staging\mods\fca-hd\mod.json` and the selected replacement images. Filenames are derived from checksums so a changed image gets a new file. Original files are untouched. Old pack images are retained. Use a fresh ID for a separate edition.

Review any overwrite checkboxes. Declining the manifest leaves the existing pack intact. Combined export includes only selected model outputs. If you decline all model outputs, use standalone export to update just the pack. Cancel writes nothing. A new manifest lists the current assignments for the selected ship, so use separate IDs for unrelated ships.

### Load and use a pack

Select the ship, set **Game folder** if needed, then choose **File > Import > SFC Modernization Material Pack** and open its `mod.json`. Matching assignments fill the replacement fields. Unmatched fields retain their prior values. If the original files have changed, reimport the intended classic ship and rebuild the pack from the correct files.

Install the classic model and its original textures separately. Place the complete pack directory under the wrapper's `mods` folder. Enable the pack and run the wrapper's enhancement build before starting a new session. Use **Lit** shading with roughness maps enabled to see authored roughness. The last valid enabled override for a target and kind wins. Manual inspector edits take precedence. Blender does not activate packs or modify the game installation.
