"""Run with Blender -b --factory-startup --python-exit-code 1 --python tests/blender_package.py -- <ZIP> <Standard|Full> in a clean profile."""
from pathlib import Path
import sys
import tempfile
from zipfile import ZipFile

import bpy

archive = Path(sys.argv[-2]).resolve()
edition = sys.argv[-1]
assert edition in {'Standard', 'Full'}
full = edition == 'Full'
module = 'io_scene_sfc_mod'
with ZipFile(archive) as z:
    assert z.testzip() is None
    for name in ('material_pack.py', 'pack_ui.py'):
        assert (f'{module}/{name}' in z.namelist()) == full
    assert f'{module}/USER_GUIDE.md' in z.namelist()
assert not bpy.context.preferences.addons.get(module)
assert bpy.ops.preferences.addon_install(filepath=str(archive)) == {'FINISHED'}
assert bpy.ops.preferences.addon_enable(module=module) == {'FINISHED'}
import io_scene_sfc_mod as addon

assert Path(addon.__file__).resolve().is_relative_to(Path(bpy.utils.user_resource('SCRIPTS')).resolve())
version = '.'.join(map(str, addon.bl_info['version']))
assert archive.name == f'{module}-{edition}-v{version}.zip'
assert addon.WITH_PACK == full
assert hasattr(bpy.types.Scene, 'sfc_pack') == full
assert ('include_pack' in bpy.ops.export_scene.sfc_mod.get_rna_type().properties) == full
assert (module + '.pack_ui' in sys.modules) == full
prefs = bpy.context.preferences.addons[module].preferences
assert (prefs.use_saved_settings, prefs.import_mode, prefs.restore_quads,
        prefs.export_mode, prefs.save_metadata) == (True, 'AUTO', True, 'DIRECT', True)

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    path = root / 'cube.mod'
    assert bpy.ops.export_scene.sfc_mod(filepath=str(path)) == {'FINISHED'}
    assert path.with_suffix('.sfcmeta').is_file()
    assert bpy.ops.import_scene.sfc_mod(filepath=str(path), restore_quads=True) == {'FINISHED'}
    imported = next(c for c in bpy.data.collections if c.get('mod_source_filename') == path.name)
    assert imported['mod_smoothing'] == 'SAVED' and imported['mod_saved_quads']
    assert sum(len(f.vertices) == 4 for obj in imported.objects if obj.type == 'MESH'
               for f in obj.data.polygons) == 6
    if full:
        bpy.ops.wm.read_homefile(use_empty=False)
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import blender_material_pack
        assert blender_material_pack.addon is addon
        blender_material_pack.check(root / 'pack')
assert bpy.ops.preferences.addon_disable(module=module) == {'FINISHED'}
assert not hasattr(bpy.types.Scene, 'sfc_pack')
print('PASS installed', edition, version)
