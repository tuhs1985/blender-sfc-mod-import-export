"""Blender integration tests for paired editing files, replay and exact reconstruction."""

import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon'))
import io_scene_sfc_mod as ad

ad.register()
context = bpy.context


def example(name):
    mesh = bpy.data.meshes.new(name)
    # Two intentional triangles on one side of a sharp UV seam. The last
    # triangle is a detached copy with the opposite winding.
    mesh.from_pydata(
        [
            (0, 0, 0),
            (1, 0, 0),
            (1, 1, 0),
            (0, 1, 0),
            (2, 0, 1),
            (2, 1, 1),
            (1, 0, 0),
            (2, 0, 1),
            (2, 1, 1),
        ],
        [],
        [(0, 1, 2, 3), (1, 4, 5), (1, 5, 2), (6, 8, 7)],
    )
    mesh.update()
    for n in range(2):
        mesh.materials.append(bpy.data.materials.new('paint'))
    uv = mesh.uv_layers.new()
    for face in mesh.polygons:
        face.material_index = int(face.index > 0)
        face.use_smooth = face.index != 3
        for i in face.loop_indices:
            uv.data[i].uv = (i / 16.0, face.index / 4.0)
    for edge in mesh.edges:
        edge.use_edge_sharp = edge.key == (1, 2)
    mesh.normals_split_custom_set(
        [(0.1, 0.0, 1.0) if i < 4 else (-0.65, 0.0, 0.76) for i in range(len(mesh.loops))]
    )
    obj = bpy.data.objects.new(name, mesh)
    context.scene.collection.objects.link(obj)
    context.view_layer.update()
    return obj


def test_rollback(folder):
    first, second = folder / 'ship.mod', folder / 'ship.sfcmeta'
    first.write_bytes(b'old file')
    second.write_bytes(b'old data')
    original = os.replace

    def fail(src, dst):
        if dst == second:
            raise OSError('Simulated companion failure')
        original(src, dst)

    outputs = {first: b'new file', second: b'new data'}
    for exists in (True, False):
        if not exists:
            first.unlink()
        snapshots = {str(p): ad.destination_snapshot(p) for p in outputs}
        with patch.object(ad.os, 'replace', fail):
            try:
                ad.write_export_outputs(outputs, snapshots)
                raise AssertionError('Failure was ignored')
            except OSError as exc:
                assert 'Simulated' in str(exc)
        assert first.exists() == exists and (not exists or first.read_bytes() == b'old file')
        assert second.read_bytes() == b'old data'
        assert not list(folder.glob('.sfc-mod-*'))


def verify_saved(path, is_break):
    for reload_quads, mode in ((False, 'SAVED'), (True, 'AUTO'), (True, 'SAVED')):
        before = set(bpy.data.collections)
        with patch.object(ad.quads, 'find_pairs', side_effect=AssertionError('unwanted inference')):
            ad.import_model(context, path, smoothing_mode=mode, restore_quads=reload_quads)
        collection = next(c for c in set(bpy.data.collections) - before if 'mod_source_filename' in c)
        assert collection['mod_smoothing'] == 'SAVED'
        items = sorted((ob for ob in collection.objects if ob.type == 'MESH'), key=lambda ob: ob.name)
        assert len(items) == 2
        for obj in items:
            mesh = obj.data
            assert len(mesh.vertices) == 9
            assert len(mesh.polygons) == (4 if reload_quads else 5)
            assert sum(p.loop_total == 4 for p in mesh.polygons) == int(reload_quads)
            assert sum(e.use_edge_sharp for e in mesh.edges) == 1
            assert sum(not p.use_smooth for p in mesh.polygons) == 1
            assert mesh.has_custom_normals
            assert len({p.material_index for p in mesh.polygons}) == 2
            assert len({tuple(v.uv) for v in mesh.uv_layers.active.data}) == 13
        if reload_quads and mode == 'AUTO':
            context.view_layer.objects.active = items[0]
            output = path.with_name('again_' + path.name)
            assert bpy.ops.export_scene.sfc_mod(
                filepath=str(output),
                smoothing_mode='DIRECT',
                output_mode='BREAK' if is_break else 'STANDARD',
            ) == {'FINISHED'}
            assert output.with_suffix('.sfcmeta').exists()
        for obj in items:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(collection)
    sidecar = path.with_suffix('.sfcmeta')
    backup = sidecar.read_bytes()
    sidecar.write_bytes(backup[:-1])
    before = len(bpy.data.collections), len(bpy.data.objects), len(bpy.data.meshes)
    try:
        ad.import_model(context, path, smoothing_mode='SAVED')
        raise AssertionError('Stale metadata accepted')
    except ValueError as exc:
        assert 'editing' in str(exc).lower()
    assert before == (len(bpy.data.collections), len(bpy.data.objects), len(bpy.data.meshes))
    sidecar.write_bytes(backup)


def test_fresh(folder):
    import struct

    path = folder / 'native.mod'
    # Replace the first two rows with one old-style native quad.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = example('native_1')
    data = ad.prepare_new_mesh_export(context, obj, path, direct_normals=True)[0]
    model = ad.parse_model(data)['meshes'][0]
    left, right, *rest = model['polygons']
    a, b, c = left['corners']
    quad = dict(
        left,
        corners=[c, a, b, right['corners'][1]],
        raw_header=struct.pack('<I', 4) + left['raw_header'][4:],
    )
    model['polygons'] = [quad, *rest]
    offset = next(o for tag, o, _ in ad.inspect(data) if tag == b'MOD0')
    body = data[8:offset] + ad.write_chunk(b'MOD0', ad.write_geometry(model))
    path.write_bytes(ad.write_chunk(b'MDLS', body))
    expected = {}
    for step, mode in enumerate(('KEEP', 'SPLIT', 'DIRECT', 'DIRECT')):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        ad.import_model(
            context, path, smoothing_mode='SAVED' if step else 'ORIGINAL', restore_quads=bool(step)
        )
        obj = next(ob for ob in context.scene.objects if ob.type == 'MESH')
        context.view_layer.objects.active = obj
        context.view_layer.update()
        mesh = obj.data
        assert len(mesh.vertices) == 9 and [p.loop_total for p in mesh.polygons] == [4, 3, 3, 3]
        actual = {
            tuple(mesh.uv_layers.active.data[i].uv): (
                tuple(round(x, 5) for x in mesh.vertices[loop.vertex_index].co),
                mesh.corner_normals[i].vector.copy(),
            )
            for i, loop in enumerate(mesh.loops)
        }
        if not step:
            expected = actual
        else:
            assert actual.keys() == expected.keys()
            for key, (pos, normal) in actual.items():
                old_pos, old_normal = expected[key]
                assert old_pos == pos and old_normal.dot(normal) > 0.9999, (
                    step,
                    key,
                    pos,
                    normal,
                    old_normal,
                )
        path = folder / f'pass{step}.mod'
        assert bpy.ops.export_scene.sfc_mod(filepath=str(path), smoothing_mode=mode) == {'FINISHED'}


def signature(data, brk):
    model = ad.parse_model(data)
    result = []
    for part, (vertices, faces) in ad.editing_mesh.parts(model, brk).items():
        for face in faces:
            points = [
                (tuple(round(x, 4) for x in vertices[c['index']]), c['uv']) for c in face['corners']
            ]
            # Accept cyclic shifts, but never reversed winding or a different diagonal.
            result.append((part, face['material'], min(points[i:] + points[:i] for i in range(3))))
    return sorted(result), [(p['name'], p['position']) for p in model['points']]


def test_matrix(root):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = example('test_1')
    debris = example('test_brk_1')
    for name in ('1pivot', 'point01'):
        point = bpy.data.objects.new(name, None)
        point.location = (1.25, 0.5, 0.125)
        context.scene.collection.objects.link(point)
    for name, size in (('classic', 4), ('hd', 8)):
        image = bpy.data.images.new(name, size, size)
        image.filepath_raw = str(root / (name + '.png'))
        image.file_format = 'PNG'
        image.save()
    for item in (obj, debris):
        mat = item.data.materials[0]
        mat.use_nodes = True
        tree = mat.node_tree
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images['classic']
        tree.links.new(tex.outputs['Color'], tree.nodes.get('Principled BSDF').inputs['Base Color'])
    context.view_layer.objects.active = obj
    context.view_layer.update()
    assert bpy.ops.export_scene.sfc_mod(filepath=str(root / 'matrix.mod')) == {'FINISHED'}
    context.scene.sfc_pack.game_folder = 'matrix'
    context.scene.sfc_pack.pack_id = 'check'
    inputs = [root / 'matrix.mod', root / 'matrix_brk.mod']
    for p in inputs:
        source = p.read_bytes()
        companion = p.with_suffix('.sfcmeta')
        metadata = companion.read_bytes()
        brk = p == inputs[1]
        original = signature(source, brk)
        for state in ('missing', 'rejected', 'valid'):
            if state == 'missing':
                companion.unlink()
            else:
                companion.write_bytes(metadata if state == 'valid' else metadata[:-1])
            for quads in (False, True):
                for mode, _, _ in ad.IMPORT_MODES:
                    before = set(bpy.data.collections)
                    if mode == 'SAVED' and state != 'valid':
                        try:
                            ad.import_model(context, p, smoothing_mode=mode, restore_quads=quads)
                            raise AssertionError('unexpected saved-only success')
                        except ValueError as exc:
                            assert 'editing' in str(exc) or 'Missing' in str(exc)
                        assert before == set(bpy.data.collections)
                        continue
                    status = []
                    warnings = ad.import_model(
                        context, p, smoothing_mode=mode, restore_quads=quads, report=status.append
                    )
                    assert bool(warnings) == (state == 'rejected' and (quads or mode == 'AUTO')), (
                        warnings
                    )
                    group = next(
                        c for c in set(bpy.data.collections) - before if 'mod_source_filename' in c
                    )
                    selected = (
                        ('SAVED' if state == 'valid' else 'RECONSTRUCT') if mode == 'AUTO' else mode
                    )
                    assert group['mod_smoothing'] == selected and status
                    item = next(o for o in group.objects if o.type == 'MESH')
                    mesh = item.data
                    if brk:
                        assert item['mod_piece_id'] == 0 and item['mod_pivot_name'] == '1pivot'
                    assert mesh.has_custom_normals == (selected in ('SAVED', 'ORIGINAL'))
                    assert bool(mesh.get('mod_reconstructed')) == (selected == 'RECONSTRUCT')
                    if selected == 'FLAT':
                        assert not any(f.use_smooth for f in mesh.polygons)
                    if state == 'valid':
                        assert len(mesh.polygons) == (4 if quads else 5)
                        context.view_layer.objects.active = item
                        context.view_layer.update()
                        mesh.materials[0].sfc_pack.diffuse = str(root / 'hd.png')
                        snapshot = ad.export_review.fingerprint(mesh)
                        for style in ('DIRECT', 'SPLIT', 'KEEP'):
                            plain = None
                            for pack in (False, True):
                                folder = root / f'{mode}-{quads}-{style}-{pack}-{brk}'
                                folder.mkdir()
                                target = folder / p.name
                                try:
                                    outcome = bpy.ops.export_scene.sfc_mod(
                                        filepath=str(target), smoothing_mode=style, include_pack=pack
                                    )
                                except RuntimeError as error:
                                    assert (
                                        style == 'KEEP'
                                        and selected == 'RECONSTRUCT'
                                        and 'Preserve Original unavailable' in str(error)
                                    ), error
                                    assert not list(folder.iterdir())
                                    continue
                                assert outcome == {'FINISHED'}
                                assert style != 'KEEP' or selected != 'RECONSTRUCT'
                                pair = (
                                    target.read_bytes(),
                                    target.with_suffix('.sfcmeta').read_bytes(),
                                )
                                assert signature(pair[0], brk) == original, (mode, quads, style, brk)
                                assert (folder / 'mods/check/mod.json').exists() == pack
                                if pack:
                                    assert plain == pair
                                else:
                                    plain = pair
                                if style == 'KEEP':
                                    assert (
                                        ad.parse_model(source)['meshes']
                                        == ad.parse_model(pair[0])['meshes']
                                    )
                                assert ad.export_review.fingerprint(mesh) == snapshot
                    for ob in list(group.all_objects):
                        bpy.data.objects.remove(ob, do_unlink=True)
                    for collection in set(bpy.data.collections) - before:
                        bpy.data.collections.remove(collection)
    print(
        'PASS standard and break, five import and three export choices, quads and packs, invalid metadata'
    )


def run(folder):
    test_rollback(folder)
    obj = example('demo_1')
    example('demo_2').scale.x = -1
    example('demo_brk_2')
    example('demo_brk_5')
    context.view_layer.objects.active = obj
    context.view_layer.update()
    for mode in ('DIRECT', 'SPLIT'):
        path = folder / (mode + '.mod')
        assert bpy.ops.export_scene.sfc_mod(
            filepath=str(path), smoothing_mode=mode, distances=(0, 50, 120, 200, 220)
        ) == {'FINISHED'}
        for is_break in (False, True):
            model_path = folder / (mode + ('_brk.mod' if is_break else '.mod'))
            data = model_path.read_bytes()
            model = ad.parse_model(data)
            rows = ad.editing.read(model_path, data, is_break, ad.editing_mesh.parts(model, is_break))
            assert set(rows) == ({1, 4} if is_break else {0, 1})
            for group in rows.values():
                assert len(group) == 5
                assert [r.partner for r in group] == [1, 0, -1, -1, -1]
                assert len({v for r in group for v in r.labels}) == 9
                assert group[-1].flags & 8 == 0 and all(r.normals for r in group)
                assert any(r.flags & 7 for r in group)
            verify_saved(model_path, is_break)
        context.view_layer.objects.active = obj
        # Existing companion alone still needs confirmation and follows the MOD checkbox.
        path.unlink()
        companion = path.with_suffix('.sfcmeta')
        blob = companion.read_bytes()
        state = {
            'active': obj.name,
            'paths': {'standard': str(path)},
            'snapshots': {str(p): ad.destination_snapshot(p) for p in (path, companion)},
        }
        assert bpy.ops.export_scene.sfc_mod_confirm(
            payload=json.dumps(state), overwrite_standard=False
        ) == {'CANCELLED'}
        assert not path.exists() and companion.read_bytes() == blob
        path.write_bytes(b'changed')
        try:
            bpy.ops.export_scene.sfc_mod_confirm(payload=json.dumps(state))
            raise AssertionError('Changed destination accepted')
        except RuntimeError as exc:
            assert 'changed since confirmation' in str(exc)
        assert path.read_bytes() == b'changed' and companion.read_bytes() == blob


def test_preset(root):
    from types import SimpleNamespace
    path = root / 'preset.mod'
    context.view_layer.objects.active = example('preset_1')
    assert bpy.ops.export_scene.sfc_mod(filepath=str(path)) == {'FINISHED'}
    op = SimpleNamespace(filepath=str(path), smoothing_mode='AUTO', restore_quads=False)
    check = ad.IMPORT_OT_sfc_mod.check
    assert check(op, context) and ad.saved_settings_enabled(op)
    assert op.smoothing_mode == 'SAVED' and op.restore_quads
    op.restore_quads = False
    check(op, context)
    assert not op.restore_quads and op.smoothing_mode == 'SAVED'
    assert not ad.saved_settings_enabled(op)
    ad.set_saved_settings(op, True)
    assert ad.saved_settings_enabled(op)
    ad.set_saved_settings(op, False)
    assert op.smoothing_mode == 'RECONSTRUCT' and not op.restore_quads
    other = root / 'legacy.mod'
    other.write_bytes(path.read_bytes())
    op.filepath = str(other)
    check(op, context)
    assert not op.saved_available and op.restore_quads and op.smoothing_mode == 'AUTO'
    op.filepath = str(path)
    check(op, context)
    assert ad.saved_settings_enabled(op)
    other.with_suffix('.sfcmeta').write_bytes(b'bad')
    op.filepath = str(other)
    check(op, context)
    assert not op.saved_available and op.restore_quads and op.smoothing_mode == 'AUTO'
    print('PASS saved settings preset and file changes')


with tempfile.TemporaryDirectory() as root:
    test_preset(Path(root))
    run(Path(root))
    test_fresh(Path(root))
    test_matrix(Path(root))
print('Editing metadata checks passed')
