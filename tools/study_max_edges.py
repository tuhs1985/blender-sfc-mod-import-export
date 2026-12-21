"""Read-only study of Max edge positions. Run with a Models directory argument."""
from collections import Counter, defaultdict
from math import dist
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon/io_scene_sfc_mod'))
import mod_format
import quads


def candidates(vertices, faces):
    edges = defaultdict(list)
    for i, face in enumerate(faces):
        # Both Max exporters write A,C,B. Undo that permutation.
        corners = face['corners']
        if len(corners) == 4:
            # Count real perimeter edges for incidence, never a native diagonal.
            ids = [c['index'] for c in corners]
            for x, y in zip(ids, ids[1:] + ids[:1]):
                edges[tuple(sorted((x, y)))].append((i, None, None))
            continue
        ids = [corners[k]['index'] for k in (0, 2, 1)]
        for k, x in enumerate(ids):
            edge = tuple(sorted((x, ids[(k + 1) % 3])))
            edges[edge].append((i, 'ABC'[k], ids[k - 1]))
    for edge, incident in edges.items():
        if len(incident) != 2:
            continue
        (i, a, x), (j, b, y) = incident
        if not quads._compatible(vertices, faces[i], faces[j], edge):
            continue
        u, w = edge
        d = dist(vertices[u], vertices[w])
        longest = d > max(dist(vertices[h], vertices[t]) for h in edge for t in (x, y))
        # Nearly right angles at both opposite corners, a proxy only.
        right = longest and all(abs((dist(vertices[h], vertices[u]) ** 2 +
                                     dist(vertices[h], vertices[w]) ** 2) / d ** 2 - 1)
                                < 0.01 for h in (x, y))
        yield i, j, ''.join(sorted((a, b))), longest, right


def study(vertices, faces):
    pairs = list(candidates(vertices, faces))
    degree = Counter(t for i, j, *_ in pairs for t in (i, j))
    anchors, right = Counter(), Counter()
    unique = adjacent = 0
    competing = []
    for i, j, code, longest, near_right in pairs:
        if near_right:
            right[code] += 1
        if degree[i] == degree[j] == 1:
            unique += 1
            adjacent += j == i + 1
            if longest:
                anchors[code] += 1
        elif longest:
            competing.append((i, j, code))
    # Illustrative thresholds. Never feed these guesses to the importer.
    dominant = None
    if anchors.total() >= 10:
        code, count = anchors.most_common(1)[0]
        if count >= 0.8 * anchors.total():
            dominant = code
    matches = [(i, j) for i, j, code in competing if code == dominant]
    uses = Counter(t for pair in matches for t in pair)
    extra = sum(uses[i] == uses[j] == 1 for i, j in matches)
    return Counter(groups=1, strong=int(bool(dominant)), unique=unique,
                   adjacent=adjacent, extra=extra), anchors, right


def main(root):
    totals = Counter()
    for file in sorted(root.rglob('*.mod')):
        try:
            model = mod_format.parse_model(file.read_bytes())
        except ValueError as error:
            print('Skipped', file.relative_to(root), error)
            continue
        totals['files'] += 1
        for level, mesh in enumerate(model['meshes'], 1):
            for piece, faces in mod_format.group_break_polygons(mesh).items():
                stats, anchors, right = study(mesh['vertices'], faces)
                totals.update(stats)
                if file.name.lower() in ('fca.mod', 'kca.mod'):
                    print(file.name, level, piece, dict(stats), 'anchors', dict(anchors),
                          'near-right', dict(right))
    print(dict(totals))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
