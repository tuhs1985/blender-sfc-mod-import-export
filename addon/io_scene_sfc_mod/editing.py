"""Version 1 .sfcmeta framing and validation. No Blender dependency."""

from hashlib import sha256
import math
from pathlib import Path
from struct import Struct
from typing import NamedTuple


HEADER = Struct('<4sHB I 32s32s')
PART = Struct('<IIB')
TRI = Struct('<3IBi')
NORMALS = Struct('<9f')
SMOOTH = 8


class Row(NamedTuple):
    labels: tuple
    flags: int
    partner: int = -1
    normals: tuple | None = None


def companion(path):
    return Path(path).with_suffix('.sfcmeta')


def encode(data, is_break, groups):
    body = bytearray()
    for number, rows in sorted(groups.items()):
        custom = bool(rows and rows[0].normals is not None)
        body.extend(PART.pack(number, len(rows), custom))
        for row in rows:
            body.extend(TRI.pack(*row.labels, row.flags, row.partner))
            if custom != (row.normals is not None):
                raise ValueError('Incomplete saved corner normals')
            if custom:
                body.extend(NORMALS.pack(*(v for n in row.normals for v in n)))
    return (
        HEADER.pack(b'SFCM', 1, is_break, len(groups), sha256(data).digest(), sha256(body).digest())
        + body
    )


def _check_pair(i, j, rows, polygons):
    a, b = rows[i], rows[j]
    left, right = polygons[i], polygons[j]
    if (
        left['material'] != right['material']
        or (a.flags ^ b.flags) & SMOOTH
        or len(set(a.labels + b.labels)) != 4
    ):
        raise ValueError('Conflicting saved quad faces')
    shared = set(a.labels).intersection(b.labels)
    # Both triangles must traverse the shared edge in opposite directions.
    u = next(k for k in range(3) if a.labels[k] in shared and a.labels[k - 1] in shared)
    v = b.labels.index(a.labels[u])
    if b.labels[(v + 1) % 3] != a.labels[u - 1] or a.flags & (1 << ((u - 1) % 3)) or b.flags & (1 << v):
        raise ValueError('Invalid saved quad diagonal or winding')
    for label in shared:
        k, m = a.labels.index(label), b.labels.index(label)
        first, second = left['corners'][k], right['corners'][m]
        if (
            first['index'] != second['index']
            or first['uv'] != second['uv']
            or (a.normals and a.normals[k] != b.normals[m])
        ):
            raise ValueError('Inconsistent saved diagonal corners')


def _validate(rows, vertices, polygons):
    labels, locations, sharp = {}, {}, {}
    private = set()
    for i, (row, poly) in enumerate(zip(rows, polygons)):
        if len(poly['corners']) != 3 or row.flags > 15 or len(set(row.labels)) != 3:
            raise ValueError('Invalid editing triangle or flags')
        for k, corner in enumerate(poly['corners']):
            idx, label = corner['index'], row.labels[k]
            if not 0 <= idx < len(vertices) or label > len(locations):
                raise ValueError('Invalid editing vertex index')
            # Blender sees MOD triangle slots 1, 0, 2. The importer assigns a
            # private vertex to a second occurrence in that order, even when
            # its MOD record comes first. That label may never be reused.
            duplicate = (k == 0 and idx == poly['corners'][1]['index']) or (
                k == 2 and idx in (poly['corners'][0]['index'], poly['corners'][1]['index'])
            )
            if duplicate:
                if label in locations or row.partner != -1:
                    raise ValueError('Ambiguous repeated editing corner')
                private.add(label)
            elif label in private or labels.setdefault(idx, label) != label:
                raise ValueError('Conflicting editing vertex labels')
            position = vertices[idx]
            if locations.setdefault(label, position) != position or not all(
                map(math.isfinite, position)
            ):
                raise ValueError('Saved vertex positions differ')
            edge = tuple(sorted((label, row.labels[(k + 1) % 3])))
            value = bool(row.flags & (1 << k))
            if sharp.setdefault(edge, value) != value:
                raise ValueError('Conflicting sharp edge values')
            if row.normals:
                length = math.hypot(*row.normals[k])
                if length and (not math.isfinite(length) or abs(length - 1.0) > 1e-4):
                    raise ValueError('Invalid custom normal')
    for i, row in enumerate(rows):
        j = row.partner
        if j == -1:
            continue
        if not 0 <= j < len(rows) or i == j or rows[j].partner != i:
            raise ValueError('Invalid or conflicting saved quad pair')
        if i < j:
            _check_pair(i, j, rows, polygons)


def _size_limit(parts):
    return HEADER.size + sum(
        PART.size + len(polys) * (TRI.size + NORMALS.size) for _, polys in parts.values()
    )


def decode(blob, data, is_break, parts):
    """Accept the complete set or raise before any Blender data is created."""
    if not HEADER.size <= len(blob) <= _size_limit(parts):
        raise ValueError('Invalid editing file size')
    magic, version, kind, count, binding, checksum = HEADER.unpack_from(blob)
    if magic != b'SFCM' or version != 1:
        raise ValueError('Unsupported editing file or version')
    if kind != is_break or count != len(parts) or binding != sha256(data).digest():
        raise ValueError('Editing data belongs to another MOD or revision')
    if checksum != sha256(memoryview(blob)[HEADER.size :]).digest():
        raise ValueError('Damaged editing data')
    result = {}
    offset = HEADER.size
    for number, (vertices, polygons) in sorted(parts.items()):
        if offset + PART.size > len(blob):
            raise ValueError('Incomplete editing part')
        key, n, custom = PART.unpack_from(blob, offset)
        offset += PART.size
        if key != number or n != len(polygons) or custom > 1:
            raise ValueError('Editing LOD, piece or triangle count mismatch')
        if offset + n * (TRI.size + custom * NORMALS.size) > len(blob):
            raise ValueError('Incomplete editing triangles')
        rows = []
        for _ in polygons:
            a, b, c, flags, mate = TRI.unpack_from(blob, offset)
            offset += TRI.size
            normals = None
            if custom:
                values = NORMALS.unpack_from(blob, offset)
                offset += NORMALS.size
                normals = (values[:3], values[3:6], values[6:])
            rows.append(Row((a, b, c), flags, mate, normals))
        _validate(rows, vertices, polygons)
        result[number] = rows
    if offset != len(blob):
        raise ValueError('Unexpected trailing editing data')
    return result


def read(path, data, is_break, parts):
    try:
        with companion(path).open('rb') as stream:
            blob = stream.read(_size_limit(parts) + 1)
    except FileNotFoundError:
        return None
    return decode(blob, data, is_break, parts)
