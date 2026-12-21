"""Run from the repository root with the private Max study. Never change the input files."""
from collections import defaultdict
import json
from pathlib import Path
import random
import struct
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon/io_scene_sfc_mod'))
import mod_format
import quads


def perturb(vertices, faces, mode, seed):
    rng = random.Random(seed)
    order = list(range(len(faces)))
    perm = list(range(len(vertices)))
    if mode == 'ids':
        rng.shuffle(perm)
    if mode == 'shuffle':
        groups = defaultdict(list)
        for i, face in enumerate(faces):
            groups[face['material']].append(i)
        for group in groups.values():
            other = group.copy()
            rng.shuffle(other)
            for i, k in zip(group, other):
                order[i] = k
    if mode.startswith('drop'):
        order = [i for i in order if rng.random() >= int(mode[4:])/100]
    points = list(vertices)
    for i, k in enumerate(perm):
        points[k] = vertices[i]
    result = []
    for i in order:
        corners = []
        for c in faces[i]['corners']:
            index = perm[c['index']]
            corners.append(dict(c, index=index, raw=struct.pack('<H', index) + c['raw'][2:]))
        k = 0
        if mode == 'rotate':
            k = rng.randrange(3)
        elif mode.startswith('noise') and rng.random() < int(mode[5:])/100:
            k = rng.randint(1, 2)
        result.append(dict(faces[i], corners=corners[k:] + corners[:k]))
    return points, result, order


def measure(mesh, labels, mode, seed):
    points, faces, order = perturb(mesh['vertices'], mesh['polygons'], mode, seed)
    present = set(order)
    truth = {q for q in labels['isolated'] if present.issuperset(q)}
    visible = labels['visible']
    copies = set()
    original = getattr(quads, '_copies', None)

    def record(*args):
        copies.update(original(*args))
        return copies

    with patch.object(quads, '_copies', record, create=True):
        pairs = quads.find_pairs(points, faces)
    assert len({i for q in pairs for i in q}) == 2*len(pairs)

    def mapped(items):
        return {tuple(sorted((order[i], order[j]))) for i, j in items}

    chosen = mapped(pairs)
    wrong = len(chosen & visible)
    added = len(mapped(copies) & visible) if original else None
    hits = len(chosen & truth)
    print(mode, seed, len(truth), hits, wrong, added, len(chosen & labels['hidden']), flush=True)
    if mode == 'clean':
        return hits >= .98*len(truth) and wrong == 0
    if mode == 'noise1':
        return wrong < 10 and added == 0
    return True


if __name__ == '__main__':
    folder = Path('output/max-comparison-20261221')
    data = json.loads((folder/'analysis-cache/study-pairs.json').read_text())['majestic']
    labels = {k: set(map(tuple, v)) for k, v in data.items()}
    mesh = mod_format.parse_model((folder/'models/majestic/majestic.MOD').read_bytes())['meshes'][0]
    modes = sys.argv[1:] or ['clean', 'noise1', 'noise10', 'noise25', 'rotate', 'ids', 'shuffle', 'drop1', 'drop5']
    print('mode seed surviving matches visible copied_visible larger_hidden')
    results = [measure(mesh, labels, mode, seed) for mode in modes
               for seed in ([312] if mode == 'clean' else [312, 313, 314])]
    if not all(results):
        raise SystemExit('Recovery or amplification regression')
