# Starfleet Command MOD Import/Export 1.0.0

First stable release for Orion Pirates. Choose one ZIP in Blender under **Edit > Preferences > Add-ons > Install from Disk**.

| Download | Contents |
| --- | --- |
| `io_scene_sfc_mod-Standard-v1.0.0.zip` | Classic MOD tools and editing metadata |
| `io_scene_sfc_mod-Full-v1.0.0.zip` | Standard plus Modernization material pack import and export |

Both editions use the same add-on identity. To switch, note your preferences, remove the previous edition, restart Blender and install the other ZIP. Expand **Starfleet Command** to check the edition and change defaults.

## Changes since 0.6.3

- Automatic smoothing restores saved decisions or reconstructs editable sharp edges within each LOD or break piece. Choose Preserve Original Normals to keep stored directions and detached vertices. An optional weld command retains corner shading and UVs.
- Restore Quads starts on for interactive imports. A matching editing file selects saved smoothing and quads together. Turn off only Restore Quads to edit triangles with saved shading.
- Blender Normals is the export default. Split Surfaces and Preserve Original are available alongside a geometry preview and vertex limit warnings. Intentional inward faces keep their orientation.
- Save .sfcmeta starts on. Keep each editing file beside its matching MOD when copying or renaming. Orion Pirates only needs the game files. Disabling companion output leaves existing metadata untouched.
- Restore Defaults resets the five SFC preferences. File browser overrides last for one operation.

## Scope and limitations

Legacy reconstruction estimates missing information. Inspect sharp edges, seams and inferred pairs before editing. A changed MOD can invalidate its companion. Preserve Original requires compatible, unchanged source data. The game limit is 65,536 vertices per standard LOD or combined break model. Compatibility with other SFC games is unverified.

See the [user guide](user-guide.md) for workflow details.
