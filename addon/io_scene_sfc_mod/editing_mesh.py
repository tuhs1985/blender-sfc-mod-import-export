"""Capture editing decisions in final POLY order and restore them on import."""

import json

from . import editing, quads
from .mod_format import group_break_polygons, parse_model


def parts(model, is_break):
    meshes = model['meshes']
    if is_break:
        return {
            i: (meshes[0]['vertices'], polys) for i, polys in group_break_polygons(meshes[0]).items()
        }
    return {i: (m['vertices'], m['polygons']) for i, m in enumerate(meshes)}


def checked_bytes(data, is_break, groups):
    """Verify coverage against the final game file, including any LOD edits."""
    blob = editing.encode(data, is_break, groups)
    editing.decode(blob, data, is_break, parts(parse_model(data), is_break))
    return blob


def replay_loops(mesh, polygons):
    """Invert the original import, including nonconsecutive pairs and native quads."""
    pairs = json.loads(mesh.get('mod_quad_pairs', '[]'))
    by_source = [None] * len(polygons)
    for face, (ids, corners) in zip(mesh.polygons, quads.layout(polygons, pairs), strict=True):
        loops = list(face.loop_indices)
        if len(ids) == 2:
            lookup = {c['index']: i for c, i in zip(corners, loops)}
            for index in ids:
                by_source[index] = [tuple(lookup[c['index']] for c in polygons[index]['corners'])]
        elif len(corners) == 4:
            a, b, c, d = loops
            by_source[ids[0]] = [(d, c, a), (c, b, a)]
        else:
            a, b, c = loops
            by_source[ids[0]] = [(b, a, c)]
    return [triangle for group in by_source for triangle in group]


def capture(mesh, triangles, transform=None):
    """Use original loop indices, even when the writer temporarily splits vertices."""
    faces = [None] * len(mesh.loops)
    for face in mesh.polygons:
        for i in face.loop_indices:
            faces[i] = face
    normals = None
    if mesh.has_custom_normals:
        normals = [
            transform(c.vector) if transform else tuple(c.vector.normalized())
            for c in mesh.corner_normals
        ]
    labels, pending, rows = {}, {}, []
    for loops in triangles:
        face = faces[loops[0]]
        if any(faces[i].index != face.index for i in loops):
            raise ValueError('Export triangle crosses Blender faces')
        flags = editing.SMOOTH if face.use_smooth else 0
        vertices = []
        for k, i in enumerate(loops):
            loop = mesh.loops[i]
            vertices.append(labels.setdefault(loop.vertex_index, len(labels)))
            # The tessellation diagonal has no corresponding Blender edge.
            j = loops[(k + 1) % 3]
            if (i - face.loop_start + 1) % face.loop_total == j - face.loop_start:
                edge_loop = i
            elif (j - face.loop_start + 1) % face.loop_total == i - face.loop_start:
                edge_loop = j
            else:
                continue
            if mesh.edges[mesh.loops[edge_loop].edge_index].use_edge_sharp:
                flags |= 1 << k
        partner = -1
        if face.loop_total == 4:
            partner = pending.pop(face.index, -1)
            if partner < 0:
                pending[face.index] = len(rows)
            else:
                rows[partner] = rows[partner]._replace(partner=len(rows))
        custom = tuple(normals[i] for i in loops) if normals is not None else None
        rows.append(editing.Row(tuple(vertices), flags, partner, custom))
    if pending:
        raise ValueError('Incomplete quad in export')
    return rows


def saved_vertices(rows, polygons, used):
    """Map split copies to the first recorded MOD vertex, keeping detached copies distinct."""
    by_index = {}
    for row, polygon in zip(rows, polygons):
        # Match the first occurrence used by the triangle importer's repeat guard.
        for k in (1, 0, 2):
            by_index.setdefault(polygon['corners'][k]['index'], row.labels[k])
    original, remap, local = [], {}, {}
    for index in used:
        label = by_index.get(index)
        if label is None or label not in local:
            if label is not None:
                local[label] = len(original)
            original.append(index)
        remap[index] = local[label] if label is not None else len(original) - 1
    return original, remap


def restore(mesh, rows, polygons, layout):
    """Read saved flags in the original MOD corner order and apply in Blender order."""
    values = {}
    sharp = set()
    for row, poly in zip(rows, polygons):
        for k, corner in enumerate(poly['corners']):
            values[id(corner)] = (row.labels[k], row.normals[k] if row.normals else None)
            if row.flags & (1 << k):
                sharp.add(tuple(sorted((row.labels[k], row.labels[(k + 1) % 3]))))
    normals = []
    marked = set()
    for face, (ids, corners) in zip(mesh.polygons, layout, strict=True):
        face.use_smooth = bool(rows[ids[0]].flags & editing.SMOOTH)
        labels = [values[id(c)][0] for c in corners]
        for k, loop in enumerate(face.loop_indices):
            if tuple(sorted((labels[k], labels[(k + 1) % len(labels)]))) in sharp:
                marked.add(mesh.loops[loop].edge_index)
            normals.append(values[id(corners[k])][1])
    for edge in mesh.edges:
        edge.use_edge_sharp = edge.index in marked
    if normals and normals[0] is not None:
        mesh.normals_split_custom_set(normals)
    mesh.update()
