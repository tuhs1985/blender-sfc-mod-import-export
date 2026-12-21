"""Run in factory Blender with -- followed by the local study directory and optional new blend path."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon'))
import io_scene_sfc_mod as addon


def surface(scene, level):
    bpy.context.window.scene = scene
    source = next(o for o in scene.objects if o.type == 'MESH')
    obj = source.copy()
    scene.collection.objects.link(obj)
    try:
        obj.modifiers.clear()
        sub = obj.modifiers.new('Comparison', 'SUBSURF')
        sub.subdivision_type = 'CATMULL_CLARK'
        sub.levels = level
        sub.use_limit_surface = True
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        mesh = evaluated.data
        points = [evaluated.matrix_world @ v.co for v in mesh.vertices]
        tris = [tuple(t.vertices) for t in mesh.loop_triangles]
        used = sorted({i for t in tris for i in t})
        return [points[i] for i in used], BVHTree.FromPolygons(points, tris, all_triangles=True)
    finally:
        bpy.data.objects.remove(obj, do_unlink=True)


def distances(a, b):
    values = sorted(b[1].find_nearest(v)[3] for v in a[0])
    return (math.sqrt(math.fsum(x*x for x in values)/len(values)),
            values[int(.99*len(values))], values[-1])


def preview(scene, name):
    """Make an independent, reversible subdivision preview."""
    source = next(o for o in scene.objects if o.type == 'MESH')
    sc = bpy.data.scenes.new(name)
    bpy.context.window.scene = sc
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([source.matrix_world @ v.co for v in source.data.vertices], [],
                     [tuple(f.vertices) for f in source.data.polygons])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(obj)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new('Catmull-Clark 2', 'SUBSURF')
    mod.levels = mod.render_levels = 2
    mod.use_limit_surface = True


def companion_report(path, polys, pairs, labels):
    # Spatial agreement is diagnostic only. No pairing crosses a piece boundary.
    def positions(vertices, faces, q):
        ids = {c['index'] for i in q for c in faces[i]['corners']}
        return tuple(sorted(tuple(round(x, 4) for x in vertices[i]) for i in ids))

    companion = path.with_name(path.stem + '_brk.MOD')
    if not companion.is_file():
        return
    broken = addon.parse_model(companion.read_bytes())['meshes'][0]
    shapes = set()
    for faces in addon.mod_format.group_break_polygons(broken).values():
        for q in addon.quads.find_pairs(broken['vertices'], faces):
            shapes.add(positions(broken['vertices'], faces, q))
    vertices = addon.parse_model(path.read_bytes())['meshes'][0]['vertices']
    missed = set(map(tuple, labels['isolated'])) - pairs
    print('Companion agreement, recovered / missed reference support',
          sum(positions(vertices, polys, q) in shapes for q in pairs),
          sum(positions(vertices, polys, q) in shapes for q in missed))


def main(folder, target=None):
    if target and target.exists():
        raise FileExistsError(target)
    addon.register()
    bpy.ops.wm.open_mainfile(filepath=str(folder / 'Majestic - Subdivision comparison.blend'))
    scenes = list(bpy.data.scenes)
    path = folder / 'models/majestic/majestic.MOD'
    for scene in scenes:
        if scene.name[:2] in ('01', '03', '04', '05', '06', '08'):
            bpy.context.window.scene = scene
            bpy.context.view_layer.update()
            old = next(o for o in scene.objects if o.type == 'MESH')
            assert addon.prepare_standard_export(old.users_collection[0], path)[0] == path.read_bytes(), scene.name
    trial = bpy.data.scenes.new('11  Majestic - bounded recovery')
    bpy.context.window.scene = trial
    addon.import_model(bpy.context, str(path), True, True)
    obj = next(o for o in trial.objects if o.type == 'MESH')
    obj.show_wire = obj.show_all_edges = True
    for other in trial.objects:
        if other.type == 'EMPTY':
            other.hide_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    mesh = obj.data
    assert not mesh.copy().validate(clean_customdata=False)
    result, _ = addon.prepare_standard_export(obj.users_collection[0], path)
    assert result == path.read_bytes()
    labels = json.loads((folder / 'analysis-cache/study-pairs.json').read_text())['majestic']
    pairs = set(map(tuple, json.loads(mesh['mod_quad_pairs'])))
    for key in ('isolated', 'visible', 'hidden'):
        print(key, len(pairs & set(map(tuple, labels[key]))))
    assert len(pairs & set(map(tuple, labels['isolated']))) >= .98*len(labels['isolated'])
    assert not pairs.intersection(map(tuple, labels['visible']))
    polys = addon.parse_model(result)['meshes'][0]['polygons']
    companion_report(path, polys, pairs, labels)
    expected = {i: [{c['index'] for c in polys[k]['corners']} for k in q]
                for i, (q, _) in enumerate(addon.quads.layout(polys, sorted(pairs))) if len(q) == 2}
    assert all(set(t.vertices) in expected[t.polygon_index] for t in mesh.loop_triangles
               if t.polygon_index in expected)
    for level in (1, 2):
        ref = surface(scenes[1], level)
        print('Level', level, 'reference vertices', len(ref[0]), 'RMS p99 maximum, both directions')
        for scene in (scenes[2], scenes[5], scenes[7], trial):
            sample = surface(scene, level)
            forward, reverse = distances(sample, ref), distances(ref, sample)
            print(scene.name, len(sample[0]), forward, reverse, flush=True)
            if scene == scenes[2]:
                baseline = forward[0], reverse[0]
            if scene == trial:
                assert forward[0] < baseline[0] and reverse[0] < baseline[1]
    bpy.context.window.scene = trial
    if target:
        preview(trial, '12  Bounded recovery - Subdivision 2')
        bpy.context.window.scene = trial
        bpy.data.texts.new('Scene 11 guide').write(
            '11 is the new import with Restore Quads. Switch scenes in Object Mode.\n'
            'Compare level 2 subdivision in 09 (reference), 10 (previous) and 12 (new).\n'
            'These previews are geometry only. Use 11 for export.\n')
        assert bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True) == {'FINISHED'}


if __name__ == '__main__':
    main(*(Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:]))
