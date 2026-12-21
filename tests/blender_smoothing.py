"""Factory-startup checks. Optionally pass review.blend followed by original MOD paths.
Only the file digests from the reference are used to match the supplied models.
"""

from hashlib import sha256
from pathlib import Path
import sys
import tempfile

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon'))
import io_scene_sfc_mod as ad

ad.register()
ctx = bpy.context


def load(path, restore=False, mode='AUTO'):
    before = set(bpy.data.collections)
    ad.import_model(ctx, path, smoothing_mode=mode, restore_quads=restore)
    group = next(c for c in set(bpy.data.collections) - before if 'mod_source_filename' in c)
    assert group['mod_smoothing'] == 'RECONSTRUCT'
    obj = next(o for o in group.objects if o.get('mod_lod_index') == 0)
    assert not obj.data.has_custom_normals and obj.data['mod_reconstructed']
    return obj


def synthetic(root):
    a, b, c, d = (0, 0, 0), (1, 0, 0), (0, 1, 0), (0, -0.3, 1)
    cases = [
        ('single', [a, b, c], [(0, 1, 2)], 3),
        ('steep', [a, b, c, d], [(0, 1, 2), (1, 0, 3)], 4),
        ('split', [a, b, c, b, a, d], [(0, 1, 2), (3, 4, 5)], 4),
        ('contact', [a, b, c, a, d, (-1, 0, 0)], [(0, 1, 2), (3, 4, 5)], 6),
        ('opposite', [a, b, c, b, a, c], [(0, 1, 2), (3, 4, 5)], 6),
        ('same_direction', [a, b, c, a, b, d], [(0, 1, 2), (3, 4, 5)], 6),
    ]
    for name, points, faces, count in cases:
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points, [], faces)
        obj = bpy.data.objects.new(name, mesh)
        ctx.scene.collection.objects.link(obj)
        ctx.view_layer.update()
        path = root / (name + '.mod')
        path.write_bytes(ad.prepare_new_mesh_export(ctx, obj, path)[0])
        rebuilt = load(path)
        assert len(rebuilt.data.vertices) == count, name
        assert len(rebuilt.data.polygons) == len(faces)
        if name == 'steep':
            assert not any(e.use_edge_sharp for e in rebuilt.data.edges)
            rebuilt.data.polygons[0].use_smooth = False
            group = rebuilt.users_collection[0]
            assert (
                ad.prepare_standard_export(group, path)[0]
                == ad.prepare_standard_export(group, path, direct_normals=True)[0]
            )
    print(
        'PASS empty candidates, no quads, continuous steep fold, unsafe contacts and editable re-export'
    )


def compare(review, paths):
    supplied = {sha256(p.read_bytes()).hexdigest(): p for p in paths}
    with bpy.data.libraries.load(str(review.resolve())) as (lib, result):
        result.scenes = [
            name for name in lib.scenes if name.startswith('19') or 'Automatic smoothing' in name
        ]
    checked = 0
    for scene in result.scenes:
        for obj in scene.objects:
            if obj.type != 'MESH':
                continue
            expected = obj.data
            path = supplied[expected['Original SHA256']]
            mesh = load(path, True).data
            assert [(v.co[:]) for v in mesh.vertices] == [v.co[:] for v in expected.vertices], path

            def faces(m):
                return [(p.vertices[:], p.material_index, p.use_smooth) for p in m.polygons]

            assert faces(mesh) == faces(expected), path
            assert [uv.uv[:] for uv in mesh.uv_layers.active.data] == [
                uv.uv[:] for uv in expected.uv_layers.active.data
            ]
            assert [e.vertices[:] for e in mesh.edges] == [e.vertices[:] for e in expected.edges]
            changed = [
                e.index
                for e, f in zip(mesh.edges, expected.edges)
                if e.use_edge_sharp != f.use_edge_sharp
            ]
            error = max(
                (a.vector - b.vector).length
                for a, b in zip(mesh.corner_normals, expected.corner_normals)
            )
            print(
                scene.name[:2],
                obj.name,
                'changed edges',
                len(changed),
                'max normal error',
                error,
                flush=True,
            )
            assert not changed and error < 1e-5, (path, changed[:12])
            checked += 1
    assert checked and checked == len(paths), (checked, len(paths))
    print('PASS', checked, 'review models')


def real_roundtrip(folder, paths):
    for path in paths:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        brk = path.stem.lower().endswith('_brk')
        ad.import_model(ctx, path, smoothing_mode='AUTO', restore_quads=True)
        key = 'mod_piece_id' if brk else 'mod_lod_index'
        source = {o[key]: o for o in ctx.scene.objects if key in o}
        ctx.view_layer.objects.active = next(iter(source.values()))
        ctx.view_layer.update()
        for style in ('DIRECT', 'SPLIT'):
            result = folder / (style + '_' + path.name.lower())
            assert bpy.ops.export_scene.sfc_mod(filepath=str(result), smoothing_mode=style) == {
                'FINISHED'
            }
            ad.import_model(ctx, result, smoothing_mode='SAVED', restore_quads=True)
            coll = next(c for c in bpy.data.collections if c.get('mod_source_filename') == result.name)
            restored = {o[key]: o for o in coll.objects if key in o}
            assert source.keys() == restored.keys()
            for number, obj in source.items():
                left, right = obj.data, restored[number].data

                def counts(mesh):
                    return (
                        len(mesh.vertices),
                        len(mesh.polygons),
                        len(mesh.loops),
                        sum(e.use_edge_sharp for e in mesh.edges),
                    )

                assert counts(left) == counts(right), (path, style, number, counts(left), counts(right))
                assert not right.has_custom_normals
                assert (obj.location - restored[number].location).length < 0.0001
                for f, g in zip(left.polygons, right.polygons, strict=True):
                    assert (f.loop_total, f.material_index, f.use_smooth) == (
                        g.loop_total,
                        g.material_index,
                        g.use_smooth,
                    )

                    def match(a, b):
                        la, lb = left.loops[a], right.loops[b]
                        return (
                            (
                                left.vertices[la.vertex_index].co - right.vertices[lb.vertex_index].co
                            ).length
                            < 0.0001
                            and left.edges[la.edge_index].use_edge_sharp
                            == right.edges[lb.edge_index].use_edge_sharp
                            and left.uv_layers.active.data[a].uv[:]
                            == right.uv_layers.active.data[b].uv[:]
                        )

                    corners = list(g.loop_indices)
                    assert any(
                        all(match(a, b) for a, b in zip(f.loop_indices, corners[k:] + corners[:k]))
                        for k in range(0, len(corners), 2 if len(corners) == 4 else 1)
                    ), (path, style, number, f.index)
            print('PASS', path.name, style, len(source), 'parts', flush=True)


with tempfile.TemporaryDirectory() as root:
    synthetic(Path(root))
if '--' in sys.argv:
    review, *paths = map(Path, sys.argv[sys.argv.index('--') + 1 :])
    if str(review) == 'roundtrip':
        with tempfile.TemporaryDirectory() as temp:
            real_roundtrip(Path(temp), paths)
    else:
        compare(review, paths)
