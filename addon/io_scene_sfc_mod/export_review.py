"""Import snapshots and temporary geometry shared by the export browser and writer."""

from array import array
from contextlib import contextmanager
from hashlib import sha256

import bmesh
import bpy

LIMIT = 65536
NEAR_LIMIT = 65000


def fingerprint(mesh):
    """Include shading-only edits, ordered loops, UVs and material assignments."""
    digest = sha256()

    def add(items, key, size=1, kind='i'):
        data = array(kind, [0]) * (len(items) * size)
        items.foreach_get(key, data)
        digest.update(len(data).to_bytes(8, 'little'))
        digest.update(data)

    add(mesh.vertices, 'co', 3, 'f')
    add(mesh.edges, 'vertices', 2)
    add(mesh.edges, 'use_edge_sharp', kind='b')
    add(mesh.loops, 'vertex_index')
    add(mesh.polygons, 'loop_total')
    add(mesh.polygons, 'material_index')
    add(mesh.polygons, 'use_smooth', kind='b')
    if mesh.uv_layers.active:
        add(mesh.uv_layers.active.data, 'uv', 2, 'f')
    if mesh.has_custom_normals:
        add(mesh.corner_normals, 'vector', 3, 'f')
    digest.update(repr([m.name_full if m else None for m in mesh.materials]).encode())
    # These import-only fields also determine whether the original topology can be replayed.
    digest.update(str(mesh.get('mod_quad_pairs', '')).encode())
    digest.update(repr(list(mesh.get('mod_repeated_vertices', ()))).encode())
    return digest.hexdigest()


def remember(obj, number):
    mesh = obj.data
    mesh['mod_import_hash'] = fingerprint(mesh)
    mesh['mod_source_number'] = number
    mesh['mod_transform'] = list(obj.location) + list(obj.rotation_euler)


def preserve_issue(obj, number):
    mesh = obj.data
    if mesh.get('mod_welded') or mesh.get('mod_reconstructed'):
        return 'Welded or reconstructed mesh'
    if not mesh.get('mod_import_hash') or number != mesh.get('mod_source_number'):
        return 'No matching import snapshot'
    if (
        obj.parent
        or obj.constraints
        or obj.modifiers
        or mesh.shape_keys
        or obj.rotation_mode != 'XYZ'
        or tuple(obj.scale) != (1.0, 1.0, 1.0)
        or tuple(obj.delta_scale) != (1.0, 1.0, 1.0)
        or any(obj.delta_location)
        or any(obj.delta_rotation_euler)
        or list(obj.location) + list(obj.rotation_euler) != list(mesh['mod_transform'])
    ):
        return 'Transform or evaluation changed'
    if mesh.get('mod_import_hash') != fingerprint(mesh):
        return 'Geometry or shading changed'
    return None


def check_limit(count, name):
    if count > LIMIT:
        raise ValueError(
            f'{name}: {count:,} export vertices exceed the {LIMIT:,} vertex index limit. '
            'Reduce geometry or try Blender Normals.'
        )


@contextmanager
def split_geometry(mesh, angle, split_indices=None):
    """Temporarily separate shading boundaries without touching the artist's mesh."""
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        if split_indices is not None:
            # BMesh can reorder faces or rotate a face's starting corner.
            layer = bm.loops.layers.int.new('sfc_source_loop')
            for face, source in zip(bm.faces, mesh.polygons, strict=True):
                for loop, index in zip(face.loops, source.loop_indices, strict=True):
                    if loop.vert.index != mesh.loops[index].vertex_index:
                        raise ValueError('Cannot match original split corners')
                    loop[layer] = index
        bm.normal_update()
        if angle == 'BLENDER':
            sides = {}
            normals = mesh.corner_normals
            for face in mesh.polygons:
                loops = list(face.loop_indices)
                for i, index in enumerate(loops):
                    first, second = mesh.loops[index], mesh.loops[loops[(i + 1) % len(loops)]]
                    sides.setdefault(first.edge_index, []).append(
                        {
                            first.vertex_index: normals[first.index].vector.copy(),
                            second.vertex_index: normals[second.index].vector.copy(),
                        }
                    )
            bm.edges.ensure_lookup_table()
            edges = []
            for edge in mesh.edges:
                adjacent = sides.get(edge.index, [])
                candidate = bm.edges[edge.index]
                if len(adjacent) != 2 or not candidate.is_manifold:
                    continue
                if edge.use_edge_sharp or any(
                    (adjacent[0][v] - adjacent[1][v]).length_squared > 1e-10 for v in edge.vertices
                ):
                    edges.append(candidate)
        else:
            edges = [e for e in bm.edges if e.is_manifold and e.calc_face_angle(0.0) > angle]
        if edges:
            bmesh.ops.split_edges(bm, edges=edges)
        if split_indices is not None:
            bm.verts.index_update()
            split_indices.extend([-1] * len(mesh.loops))
            for face in bm.faces:
                for loop in face.loops:
                    split_indices[loop[layer]] = loop.vert.index
            if -1 in split_indices:
                raise ValueError('Split changed the original face corners')
        yield bm
    finally:
        bm.free()


def counts(context, obj, split):
    evaluated = obj.evaluated_get(context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        before = after = len(mesh.vertices)
        if split:
            with split_geometry(mesh, 'BLENDER') as bm:
                after = len(bm.verts)
        return before, after, len(mesh.loops) - 2 * len(mesh.polygons)
    finally:
        evaluated.to_mesh_clear()


# Store plain counts only. Never hold evaluated datablocks across dependency updates.
_preview = {}


@bpy.app.handlers.persistent
def invalidate(scene, depsgraph):
    if _preview and any(
        update.is_updated_geometry or update.is_updated_transform for update in depsgraph.updates
    ):
        _preview.clear()


def preview(context, mode, smoothing, calculate):
    obj = context.active_object
    key = (context.scene.as_pointer(), obj.as_pointer() if obj else 0, mode, smoothing)
    if key not in _preview:
        _preview.clear()
        _preview[key] = calculate(context, obj, mode, smoothing)
    return _preview[key]
