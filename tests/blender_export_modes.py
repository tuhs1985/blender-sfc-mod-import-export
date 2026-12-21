"""Background Blender regression for preservation eligibility and the export preview."""

import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon'))
import io_scene_sfc_mod as addon

addon.register()
context = bpy.context


def example(name):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (2, 1, 3)])
    mesh.uv_layers.new()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    context.scene.collection.objects.link(obj)
    context.view_layer.update()
    return obj


def preserve(obj, path, allowed):
    try:
        result, _ = addon.prepare_selected_outputs(context, obj, {'standard': path}, preserve=True)
    except ValueError as exc:
        assert not allowed and 'Preserve Original' in str(exc), exc
    else:
        assert allowed and path in result


def run(folder):
    obj = example('demo_1')
    path = folder / 'demo.mod'
    preserve(obj, path, False)
    path.write_bytes(addon.prepare_new_mesh_export(context, obj, path, direct_normals=True)[0])
    addon.import_model(context, str(path))
    ship = next(o for o in context.scene.objects if 'mod_lod_index' in o)
    preserve(ship, path, True)
    m = ship.data
    m['mod_quad_pairs'] = '[[0,1]]'
    preserve(ship, path, False)
    del m['mod_quad_pairs']
    ship.users_collection[0]['mod_source_numbers'] = [0, 1]
    preserve(ship, path, False)
    ship.users_collection[0]['mod_source_numbers'] = [0]
    preserve(ship, path, True)
    edge = next(e for e in m.edges if set(e.vertices) == {1, 2})
    edge.use_edge_sharp = not edge.use_edge_sharp
    preserve(ship, path, False)
    edge.use_edge_sharp = not edge.use_edge_sharp
    preserve(ship, path, True)
    m.polygons[0].use_smooth = False
    preserve(ship, path, False)
    m.polygons[0].use_smooth = True
    for key in ('mod_welded', 'mod_reconstructed'):
        m[key] = True
        preserve(ship, path, False)
        del m[key]
    ship.scale.x = 2
    preserve(ship, path, False)
    ship.scale.x = 1
    preserve(ship, path, True)
    m.uv_layers.active.data[0].uv.x += 0.125
    preserve(ship, path, False)
    print('PASS preservation guards')


def limits(folder):
    def populate(obj, size):
        obj.data.vertices.add(size - len(obj.data.vertices))
        obj.data.update()
        context.view_layer.update()

    def expect_limit(obj, brk=False, split=False):
        try:
            addon.prepare_new_mesh_export(
                context,
                obj,
                folder / 'limit.mod',
                break_mode=brk,
                split_angle='BLENDER' if split else None,
            )
        except ValueError as exc:
            assert '65,536' in str(exc) and 'vertex index limit' in str(exc), exc
        else:
            raise AssertionError('Overflow accepted')

    first = example('limit_1')
    second = example('limit_2')
    populate(first, 65000)
    populate(second, 65536)
    assert addon.geometry_preview(context, first, 'STANDARD', 'DIRECT')[0] == [
        ('LOD 1', 65000, 65000, 2),
        ('LOD 2', 65536, 65536, 2),
    ]
    data, _ = addon.prepare_new_mesh_export(context, first, folder / 'limit.mod', direct_normals=True)
    assert [len(m['vertices']) for m in addon.parse_model(data)['meshes']] == [65000, 65536]
    for edge in second.data.edges:
        edge.use_edge_sharp = True
    second.data.update()
    context.view_layer.update()
    assert addon.geometry_preview(context, first, 'STANDARD', 'SPLIT')[0][1][2] == 65538
    expect_limit(first, split=True)
    populate(second, 65537)
    expect_limit(first)
    one, two = example('limit_brk_1'), example('limit_brk_2')
    populate(one, 32768)
    for n in (32232, 32768, 32769):
        populate(two, n)
        total = 32768 + n
        assert addon.geometry_preview(context, one, 'BREAK', 'DIRECT')[0] == [
            ('Break', total, total, 4)
        ]
        if total <= 65536:
            data, _ = addon.prepare_new_mesh_export(
                context, one, folder / 'limit_brk.mod', break_mode=True
            )
            assert len(addon.parse_model(data)['meshes'][0]['vertices']) == total
        else:
            expect_limit(one, brk=True)
    print('PASS evaluated vertex limits, split overflow, standard LODs and combined break')


with tempfile.TemporaryDirectory() as folder:
    run(Path(folder))
    limits(Path(folder))
addon.unregister()
