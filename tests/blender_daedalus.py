"""Run with factory Blender in background, passing -- path/to/Daedalus.MOD."""
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon'))
import io_scene_sfc_mod as addon


def mod_faces(mesh):
    for face in mesh['polygons']:
        points = [Vector(mesh['vertices'][c['index']]) for c in face['corners']]
        normal = Vector(struct.unpack_from('<3f', face['raw_header'], 8))
        # MOD stores clockwise triangles. Use Blender order for the geometric check.
        yield face['material'], points[::-1], normal


def blender_faces(mesh):
    for face in mesh.polygons:
        yield face.material_index, [mesh.vertices[i].co for i in face.vertices], face.normal


def verify(rows):
    # Local file axes. Exclude the antenna, flat backing and adjacent nacelle rings.
    caps = {-1: [], 1: []}
    for material, points, normal in rows:
        if material != 3:
            continue
        center = sum(points, Vector()) / len(points)
        if abs(center.z) <= 1.06 or center.x <= .69:
            continue
        side = 1 if center.z > 0 else -1
        radial = center - Vector((.684, .361525, side * 1.299732))
        if normal.dot(radial) >= 0:
            raise AssertionError(f'Outward face normal at {center}')
        for i in range(1, len(points) - 1):
            a, b, c = points[0], points[i], points[i + 1]
            if (b - a).cross(c - a).dot(radial) >= 0:
                raise AssertionError(f'Reversed winding at {center}')
            caps[side].append((a, b, c))
    for side, triangles in caps.items():
        assert len(triangles) == 108, (side, len(triangles))
    return {side: {tuple(round(x, 5) for x in p) for tri in tris for p in tri}
            for side, tris in caps.items()}


if not bpy.app.background:
    raise RuntimeError('Run this regression in a separate background Blender process')
source = Path(sys.argv[sys.argv.index('--') + 1]).resolve()
addon.register()
rows = list(mod_faces(addon.parse_model(source.read_bytes())['meshes'][0]))
reference = verify(rows)
for i, (material, points, normal) in enumerate(rows):
    if material == 3 and all(p.x > .72 and p.z > 1.06 for p in points):
        rows[i] = material, points[::-1], normal
        break
try:
    verify(rows)
except AssertionError as error:
    assert 'Reversed winding' in str(error), error
    print('PASS single reversed triangle detected')
else:
    raise AssertionError('Negative control failed')

for smoothing, quads in [(False, False), (True, False), (True, True), ('AUTO', False), ('AUTO', True)]:
    bpy.context.window.scene = bpy.data.scenes.new('Daedalus regression')
    before = set(bpy.data.collections)
    addon.import_model(bpy.context, str(source), smoothing, quads,
                       smoothing_mode='AUTO' if smoothing == 'AUTO' else None)
    group = next(g for g in set(bpy.data.collections) - before if 'mod_source_filename' in g)
    obj = next(o for o in group.all_objects if o.get('mod_lod_index') == 0)
    for weld in ([False, True] if quads and smoothing is True else [False]):
        if weld:
            bpy.context.view_layer.objects.active = obj
            assert bpy.ops.object.sfc_weld() == {'FINISHED'}
        assert verify(blender_faces(obj.data)) == reference
        for options in ({'direct_normals': True}, {'split_angle': 'BLENDER'}):
            data, warnings = addon.prepare_standard_export(group, Path('review.mod'), **options)
            result = addon.parse_model(data)['meshes'][0]
            assert verify(mod_faces(result)) == reference
            print('PASS', smoothing, quads, weld, options)
addon.unregister()
