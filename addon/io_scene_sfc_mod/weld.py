"""Join detached sides on a private copy of one imported mesh."""
from collections import defaultdict

import bmesh
import bpy
from mathutils.kdtree import KDTree


def coincident_groups(points, distance):
    # Group by a fixed representative. Never chain near matches indefinitely.
    tree = KDTree(len(points))
    for i, point in enumerate(points):
        tree.insert(point, i)
    tree.balance()
    group = {}
    for i, point in enumerate(points):
        if i not in group:
            group[i] = i
            for _, j, _ in tree.find_range(point, distance):
                group.setdefault(j, i)
    return group


def _targets(mesh, distance):
    group = coincident_groups([v.co for v in mesh.vertices], distance)
    sides = defaultdict(list)
    blocked = set()
    faces = set()
    for face in mesh.polygons:
        ids = list(face.vertices)
        ring = [group[i] for i in ids]
        key = tuple(sorted(ring))
        if len(set(ring)) != len(ids) or key in faces:
            blocked.update(ring)
        faces.add(key)
        for a, b in zip(ids, ids[1:] + ids[:1]):
            sides[tuple(sorted((group[a], group[b])))].append((a, b))
    for edge in mesh.edges:
        if edge.is_loose:
            blocked.update(group[i] for i in edge.vertices)

    pairs = []
    for key, adjacent in sides.items():
        if len(adjacent) > 2:
            blocked.update(key)
        elif len(adjacent) == 2:
            (a, b), (d, c) = adjacent
            if group[a] != group[c]:
                blocked.update(key)
            elif a != c or b != d:
                pairs.append((a, b, c, d))

    # Only opposite, matching face sides justify joining vertices. A point
    # contact alone says nothing about whether two shells belong together.
    parent = list(range(len(mesh.vertices)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b, c, d in pairs:
        if group[a] in blocked or group[b] in blocked:
            continue
        for i, j in ((a, c), (b, d)):
            left, right = sorted((root(i), root(j)))
            parent[right] = left
    return {i: root(i) for i in range(len(parent)) if root(i) != i}


def _restore(source, mesh, order, normals):
    # BMesh can reorder loops and pick either copy of a boundary edge.
    for layer in source.uv_layers:
        output = mesh.uv_layers[layer.name].data
        for i, old in enumerate(order):
            output[i].uv = layer.data[old].uv
    sides = defaultdict(list)
    for face in mesh.polygons:
        loops = list(face.loop_indices)
        for i, j in zip(loops, loops[1:] + loops[:1]):
            loop = mesh.loops[i]
            edge = mesh.edges[loop.edge_index]
            original = source.edges[source.loops[order[i]].edge_index]
            if original.use_edge_sharp:
                edge.use_edge_sharp = True
            if original.use_seam:
                edge.use_seam = True
            sides[edge.index].append({loop.vertex_index: normals[order[i]],
                                      mesh.loops[j].vertex_index: normals[order[j]]})
    for index, adjacent in sides.items():
        if len(adjacent) == 2:
            a, b = adjacent
            if any((a[v] - b[v]).length_squared > 1e-8 for v in a):
                mesh.edges[index].use_edge_sharp = True
    mesh.update()
    mesh.normals_split_custom_set([normals[i] for i in order])
    mesh.update()


def weld_copy(source, distance=0.00001):
    targets = _targets(source, distance)
    if not targets:
        return None
    normals = [n.vector.copy() for n in source.corner_normals]
    mesh = source.copy()
    bm = bmesh.new()
    try:
        bm.from_mesh(source)
        bm.verts.ensure_lookup_table()
        layer = bm.loops.layers.int.new('SFC source corner')
        for face in bm.faces:
            for loop, index in zip(face.loops, source.polygons[face.index].loop_indices):
                loop[layer] = index
        bmesh.ops.weld_verts(bm, targetmap={bm.verts[i]: bm.verts[j] for i, j in targets.items()})
        order = [loop[layer] for face in bm.faces for loop in face.loops]
        if sorted(order) != list(range(len(source.loops))):
            raise ValueError('Weld would change face corners')
        bm.loops.layers.int.remove(layer)
        bm.to_mesh(mesh)
        _restore(source, mesh, order, normals)
        for key in ('mod_quad_pairs', 'mod_repeated_vertices', 'mod_polygon_records'):
            if key in mesh:
                del mesh[key]
        mesh['mod_welded'] = True
        return mesh
    except Exception:
        bpy.data.meshes.remove(mesh)
        raise
    finally:
        bm.free()


class OBJECT_OT_sfc_weld(bpy.types.Operator):
    bl_idname = 'object.sfc_weld'
    bl_label = 'SFC Weld and Preserve Shading'
    bl_description = 'Join matching detached edges on the active imported MOD mesh and retain corner normals'
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.active_object
        return (context.mode == 'OBJECT' and obj is not None and obj.type == 'MESH'
                and obj.is_editable and ('mod_piece_id' in obj or 'mod_lod_index' in obj))

    def execute(self, context):
        obj = context.active_object
        if obj.data.shape_keys:
            self.report({'WARNING'}, 'Weld before adding shape keys')
            return {'CANCELLED'}
        try:
            result = weld_copy(obj.data)
        except (ValueError, RuntimeError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        if result is None:
            self.report({'INFO'}, 'No matching detached edges to weld')
            return {'CANCELLED'}
        count = len(obj.data.vertices) - len(result.vertices)
        obj.data = result
        self.report({'INFO'}, f'Welded {count} vertices on {obj.name}')
        return {'FINISHED'}


def menu(self, context):
    self.layout.operator(OBJECT_OT_sfc_weld.bl_idname)
