"""Round-trip and triangulation probes in a factory-startup Blender session."""
import json
import sys
import tempfile
from pathlib import Path

import bpy

repo = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(repo / 'addon'))
import io_scene_sfc_mod as addon


def mesh_object(name, faces):
    mesh = bpy.data.meshes.new(name)
    vertices = [(x + dx, y, 0) for dx in (0, 3) for x, y in ((0, 0), (2, 0), (2, 1), (0, 1))]
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    return obj


def probe(folder, brk):
    suffix = '_brk_1' if brk else '_1'
    mixed = [(0, 1, 2, 3), (4, 5, 6), (4, 6, 7)]
    obj = mesh_object('mixed' + suffix, mixed)
    triangles = [(2, 3, 0), (1, 2, 0), *mixed[1:]]
    other = mesh_object('triangles' + suffix, triangles)
    file = folder / ('probe_brk.mod' if brk else 'probe.mod')
    def export(item):
        return addon.prepare_new_mesh_export(bpy.context, item, file, break_mode=brk)[0]
    source = export(obj)
    assert source == export(other)
    print('Identical MOD for mixed and triangle-only input', file.name, triangles)
    file.write_bytes(source)
    return file


def check(file, brk, smooth, restore):
    before = set(bpy.data.collections)
    assert bpy.ops.import_scene.sfc_mod(filepath=str(file), import_smoothing=smooth,
                                        restore_quads=restore) == {'FINISHED'}
    group = next(col for col in set(bpy.data.collections)-before if 'mod_source_filename' in col)
    mesh = next(o.data for o in group.objects if o.type == 'MESH')
    assert [len(f.vertices) for f in mesh.polygons] == ([4,4] if restore else [3]*4)
    assert mesh.has_custom_normals == smooth
    def export():
        if brk:
            return addon.prepare_break_export(bpy.context, group, file)[0]
        return addon.prepare_standard_export(group, file)[0]
    if restore and smooth:
        saved_name = group.name
        session = file.with_suffix('.blend')
        bpy.ops.wm.save_as_mainfile(filepath=str(session))
        bpy.ops.wm.open_mainfile(filepath=str(session))
        group = bpy.data.collections[saved_name]
        mesh = next(o.data for o in group.objects if o.type == 'MESH')
        assert 'mod_quad_pairs' in mesh
    assert export() == file.read_bytes()
    if not restore:
        return
    mesh.uv_layers.active.data[0].uv = (0.125, 0.375)
    edited = addon.parse_model(export())['meshes'][0]
    assert any(c['uv'] == (0.125, 0.375) for p in edited['polygons'] for c in p['corners'])
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    bm.faces.remove(bm.faces[0])
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    assert len(addon.parse_model(export())['meshes'][0]['polygons']) == 2


def check_native(folder, source):
    data = source.read_bytes()
    original = addon.parse_model(data)['meshes'][0]
    expected = []
    for p in original['polygons']:
        orders = ((1,2,0), (2,3,0)) if len(p['corners']) == 4 else ((0,1,2),)
        for order in orders:
            expected.append((p['material'], [p['corners'][i]['raw'] for i in order]))
    assert len(expected) == 1380
    for brk in (False, True):
        file = folder / ('planet_brk.mod' if brk else 'planet.mod')
        file.write_bytes(data)
        for restore in (False, True):
            for smooth in (False, True):
                before = set(bpy.data.collections)
                addon.import_model(bpy.context, str(file), smooth, restore)
                group = next(c for c in set(bpy.data.collections)-before if 'mod_source_filename' in c)
                mesh = next(o.data for o in group.objects if o.type == 'MESH')
                n = sum(f.loop_total == 4 for f in mesh.polygons)
                pairs = json.loads(mesh['mod_quad_pairs'])
                assert n == 182 + len(pairs) and len(pairs) == (158 if restore else 0), n
                assert all(len(original['polygons'][i]['corners']) == 3 for q in pairs for i in q)
                assert mesh.has_custom_normals == smooth
                def export(**options):
                    if brk:
                        result = addon.prepare_break_export(bpy.context, group, file, **options)
                    else:
                        result = addon.prepare_standard_export(group, file, **options)
                    return addon.parse_model(result[0])['meshes'][0]['polygons']
                actual = [(p['material'], [c['raw'] for c in p['corners']]) for p in export()]
                assert actual == expected, (brk, restore, smooth)
                if not restore and smooth:
                    for opts in (dict(direct_normals=True), dict(split_angle='BLENDER')):
                        faces = export(**opts)
                        assert len(faces) == 1380 and all(len(p['corners']) == 3 for p in faces)
                    mesh.vertices[0].co.x += 0.25
                    faces = export()
                    assert len(faces) == 1380
                    obj = next(o for o in group.objects if o.type == 'MESH')
                    remap = (list(obj['mod_vertex_indices']) if brk else
                             list(range(len(original['vertices']))) + list(mesh['mod_repeated_vertices']))
                    for face, (mat, raw) in zip(faces, expected):
                        assert face['material'] == mat
                        assert [remap[c['index']] for c in face['corners']] == [
                            int.from_bytes(c[:2], 'little') for c in raw]
    print('PASS native quad replay, smoothing and edits')


addon.register()
try:
    with tempfile.TemporaryDirectory() as tmp:
        files = [probe(Path(tmp), brk) for brk in (False, True)]
        if '--' in sys.argv:
            check_native(Path(tmp), Path(sys.argv[sys.argv.index('--') + 1]))
        assert not bpy.ops.import_scene.sfc_mod.get_rna_type().properties['restore_quads'].default
        for brk, file in enumerate(files):
            for smooth in (False, True):
                for restore in (False, True):
                    check(file, brk, smooth, restore)
finally:
    addon.unregister()
print('PASS quad restoration')
