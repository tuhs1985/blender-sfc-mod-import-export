"""Factory Blender regression tests for the optional SFC weld."""
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon'))
import io_scene_sfc_mod as addon


def sample(points, faces):
    m = bpy.data.meshes.new('Detached')
    m.from_pydata(points, [], faces)
    m.update()
    return m


a, b, c, d = (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)
two = [(0, 1, 2), (3, 4, 5)]
addon.register()
for sharp, flat in [(True, False), (False, False), (True, True)]:
    m = sample([a, b, c, b, a, d], two)
    for f in m.polygons:
        f.use_smooth = not flat
        m.materials.append(bpy.data.materials.new('Hull'))
        f.material_index = f.index
    for name in ('UV', 'Light'):
        uv = m.uv_layers.new(name=name)
        for i, item in enumerate(uv.data):
            item.uv = (i, i + len(name))
    if not flat:
        m.normals_split_custom_set([(0, 0, 1)] * 3 + ([(0, 1, 0)] if sharp else [(0, 0, 1)]) * 3)
    normals = [n.vector.copy() for n in m.corner_normals]
    out = addon.weld.weld_copy(m)
    assert len(m.vertices) == 6 and len(out.vertices) == 4
    assert [p.material_index for p in out.polygons] == [0, 1]
    assert all(p.use_smooth != flat for p in out.polygons)
    assert sum(e.use_edge_sharp for e in out.edges) == int(sharp)
    for layer in m.uv_layers:
        assert [tuple(x.uv) for x in layer.data] == [tuple(x.uv) for x in out.uv_layers[layer.name].data]
    assert all((x.vector-y).length < .0002 for x, y in zip(out.corner_normals, normals))
    assert addon.weld.weld_copy(out) is None

# Point contacts, overlapping shells, repeated coordinates and a third side.
for points, faces in [
    ([a, b, c, a, d, (2, 0, 1)], two),
    ([a, b, c, a, c, b], two),
    ([a, a, b], [(0, 1, 2)]),
    ([a, b, c, b, a, d, (0, -1, 0)], two + [(1, 0, 6)]),
]:
    assert addon.weld.weld_copy(sample(points, faces)) is None
print('PASS weld shading, UVs, materials, flat faces, unsafe joins')


def round_trip(folder, brk):
    stem = 'probe_brk' if brk else 'probe'
    path = folder / (stem + '.mod')
    collection = bpy.data.collections.new(stem)
    bpy.context.scene.collection.children.link(collection)
    for number in (1, 2):
        obj = bpy.data.objects.new(f'{stem}_{number}', sample([a, b, c, b, a, d], two))
        obj.location.x = number * 5
        collection.objects.link(obj)
    bpy.context.view_layer.update()
    path.write_bytes(addon.prepare_new_mesh_export(bpy.context, obj, path, break_mode=brk)[0])
    before = set(bpy.data.collections)
    addon.import_model(bpy.context, str(path), import_smoothing=False)
    group = next(g for g in set(bpy.data.collections)-before if 'mod_source_filename' in g)
    key = 'mod_piece_id' if brk else 'mod_lod_index'
    first, other = sorted((o for o in group.objects if o.type == 'MESH'), key=lambda o: o[key])
    bpy.context.view_layer.objects.active = first
    assert bpy.ops.object.sfc_weld() == {'FINISHED'}
    assert len(first.data.vertices) == 4 and len(other.data.vertices) == 6
    assert not any(p.use_smooth for p in first.data.polygons)
    name = group.name
    blend = str(folder / (stem + '.blend'))
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    group = bpy.data.collections[name]
    for options, expected in [({}, 10), ({'direct_normals': True}, 10), ({'split_angle': 'BLENDER'}, 12)]:
        data, warnings = (addon.prepare_break_export(bpy.context, group, path, **options) if brk
                          else addon.prepare_standard_export(group, path, **options))
        assert not any('not encoded' in warning for warning in warnings), warnings
        levels = addon.parse_model(data)['meshes']
        assert len(levels) == (1 if brk else 2)
        assert sum(len(x['vertices']) for x in levels) == expected
        assert sum(len(x['polygons']) for x in levels) == 4
        if brk:
            assert len(addon.group_break_polygons(levels[0])) == 2


with tempfile.TemporaryDirectory() as tmp:
    for brk in (False, True):
        round_trip(Path(tmp), brk)
addon.unregister()
print('PASS welded and untouched LODs and break pieces, save/reopen, all export modes')
