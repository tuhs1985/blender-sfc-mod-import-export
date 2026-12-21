"""Run headlessly with Blender. Pass -- <empty directory> to retain wrapper fixtures."""
import json
from pathlib import Path
import sys
import tempfile
import bpy

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo/'addon'))
import io_scene_sfc_mod as addon


def image(path, size=4, rgb=(0.3, 0.3, 0.3)):
    temp = bpy.data.images.new(path.name, size, size)
    temp.generated_color = (*rgb, 1)
    temp.filepath_raw = str(path)
    temp.file_format = 'PNG'
    temp.save()
    return temp


def check(root):
    root.mkdir(parents=True, exist_ok=True)
    obj = bpy.context.active_object
    obj.name = 'test_1'
    mat = obj.active_material
    if not mat:
        mat = bpy.data.materials.new('Hull')
        obj.data.materials.append(mat)
    mat.use_nodes = True
    tree = mat.node_tree
    base = root/'color.png'
    tex = tree.nodes.new('ShaderNodeTexImage')
    tex.image = image(base)
    shader = tree.nodes.get('Principled BSDF')
    tree.links.new(tex.outputs['Color'], shader.inputs['Base Color'])
    glow = tree.nodes.new('ShaderNodeTexImage')
    glow.image = image(root/'light.png')
    tree.links.new(glow.outputs['Color'], shader.inputs['Emission Color'])
    debris = obj.copy()
    debris.name = 'test_brk_1'
    obj.users_collection[0].objects.link(debris)
    settings = bpy.context.scene.sfc_pack
    settings.game_folder = 'test'
    settings.pack_id = 'pilot'
    hd = root/'hd.png'
    rough = root/'rough.png'
    image(hd, 8, (1., 0., 0.))
    image(rough, 8)
    mat.sfc_pack.diffuse = str(hd)
    mat.sfc_pack.illumination = str(hd)
    mat.sfc_pack.roughness = str(rough)
    export = bpy.ops.export_scene
    assert export.sfc_mod(filepath=str(root/'baseline.mod')) == {'FINISHED'}
    assert not (root/'mods').exists()
    assert export.sfc_material_pack(directory=str(root/'standalone')) == {'FINISHED'}
    assert not list((root/'standalone').rglob('*.mod'))
    assert export.sfc_mod(filepath=str(root/'test.mod'), include_pack=True) == {'FINISHED'}
    for suffix in ('.mod','_brk.mod'):
        assert (root/('baseline'+suffix)).read_bytes() == (root/('test'+suffix)).read_bytes()
    manifest = root/'mods/pilot/mod.json'
    assert manifest.read_bytes() == (root/'standalone/mods/pilot/mod.json').read_bytes()
    assert len(json.loads(manifest.read_bytes())['overrides']) == 3
    mat.sfc_pack.diffuse = mat.sfc_pack.roughness = ''
    assert bpy.ops.import_scene.sfc_material_pack(filepath=str(manifest)) == {'FINISHED'}
    assert Path(mat.sfc_pack.diffuse).read_bytes() == hd.read_bytes()
    assert Path(mat.sfc_pack.roughness).read_bytes() == rough.read_bytes()
    assert tex.image.filepath_raw == str(base)
    # Existing destinations require explicit approval. Declining pack still permits the MOD.
    old = manifest.read_bytes()
    state = dict(active=obj.name, paths={'pack': str(manifest)},
                 snapshots={str(manifest): addon.destination_snapshot(manifest)})
    confirm = export.sfc_mod_confirm
    assert confirm(payload=json.dumps(state), overwrite_pack=False) == {'CANCELLED'}
    settings.version = '2'
    extra = root/'only.mod'
    state['paths']['standard'] = str(extra)
    state['snapshots'][str(extra)] = None
    assert confirm(payload=json.dumps(state), overwrite_pack=False) == {'FINISHED'}
    assert extra.is_file() and manifest.read_bytes() == old
    del state['paths']['standard']
    assert confirm(payload=json.dumps(state), overwrite_pack=True) == {'FINISHED'}
    assert json.loads(manifest.read_bytes())['version'] == '2'
    settings.version = '1'
    saved = base.read_bytes()
    base.write_bytes(b'stale')
    try:
        bpy.ops.import_scene.sfc_material_pack(filepath=str(manifest))
        raise AssertionError('Stale source accepted')
    except RuntimeError as exc:
        assert 'source' in str(exc).lower(), exc
    base.write_bytes(saved)
    mat.sfc_pack.roughness = str(hd)
    try:
        export.sfc_material_pack(directory=str(root/'bad'))
        raise AssertionError('Colour accepted as roughness')
    except RuntimeError as exc:
        assert 'grayscale' in str(exc), exc
    assert not (root/'bad/mods/pilot/mod.json').exists()
    transparent = root/'transparent.png'
    sample = bpy.data.images.new('transparent', 8, 8, alpha=True)
    sample.generated_color = (0.2, 0.3, 0.5, 0.2)
    sample.file_format = 'PNG'
    sample.filepath_raw = str(transparent)
    sample.save()
    mat.sfc_pack.diffuse = str(transparent)
    mat.sfc_pack.roughness = ''
    try:
        export.sfc_material_pack(directory=str(root/'alpha'))
        raise AssertionError('Transparent replacement accepted')
    except RuntimeError as exc:
        assert 'opaque' in str(exc), exc
    # Fresh import from an installed folder. Resolve identity without a scene folder hint.
    import shutil
    folder = root/'game/Assets/Models/test'
    folder.mkdir(parents=True)
    for name in ('color.png','light.png','test.mod','test_brk.mod'):
        shutil.copyfile(root/name, folder/name)
    settings.game_folder = ''
    addon.import_model(bpy.context, str(folder/'test.mod'))
    addon.import_model(bpy.context, str(folder/'test_brk.mod'))
    standard = next(c for c in bpy.data.collections if c.get('mod_source_filename') == 'test.mod')
    active = next(o for o in standard.objects if o.type == 'MESH')
    bpy.context.view_layer.objects.active = active
    assert bpy.ops.import_scene.sfc_material_pack(filepath=str(manifest)) == {'FINISHED'}
    assert active.active_material.sfc_pack.roughness
    session = root / 'session'
    session.mkdir()
    bpy.ops.wm.save_as_mainfile(filepath=str(session/'pack.blend'), relative_remap=True)
    bpy.ops.wm.open_mainfile(filepath=str(session/'pack.blend'))
    assert bpy.ops.export_scene.sfc_material_pack(directory=str(root/'installed')) == {'FINISHED'}
    assert (root/'installed/mods/pilot/mod.json').read_bytes() == (root/'standalone/mods/pilot/mod.json').read_bytes()
    (folder/'color.png').write_bytes(b'changed')
    try:
        export.sfc_material_pack(directory=str(root/'changed'))
        raise AssertionError('Stale installed source accepted')
    except RuntimeError as exc:
        assert 'source changed' in str(exc), exc
    assert not (root/'changed/mods/pilot/mod.json').exists()


if __name__ == '__main__':
    addon.register()
    try:
        if '--' in sys.argv:
            check(Path(sys.argv[sys.argv.index('--')+1]))
        else:
            with tempfile.TemporaryDirectory() as tmp:
                check(Path(tmp))
    finally:
        addon.unregister()
    print('PASS material pack')
