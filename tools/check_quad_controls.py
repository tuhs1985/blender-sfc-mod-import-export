"""Deterministic synthetic recovery controls. Counts are matches and wrong joins."""
from collections import Counter
from math import cos, hypot, log, pi, radians, sin, tan
from pathlib import Path
import random
import struct
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon/io_scene_sfc_mod'))
import quads

def mesh_p(vs, faces):

    def cor(k):
        return dict(index=k, uv=(vs[k][0], vs[k][1]), raw=struct.pack('<I3f2fI', k, 0.0, 0.0, 1.0, vs[k][0], vs[k][1], 0))
    return [dict(material=0, corners=[cor(k) for k in f]) for f in faces]

def wheel(n=32, rows=4, twist=0.0, dr=1.0, seed=4, slope=0.1):
    rng = random.Random(seed)
    vs = [(cos(2 * pi * i / n + twist * log(r)) * r, sin(2 * pi * i / n + twist * log(r)) * r, slope * (r - 1)) for j in range(rows + 1) for i, r in ((i, 1 + j * dr) for i in range(n))]
    vs.append((0.0, 0.0, -slope))
    faces = []
    truth = set()
    for j in range(rows):
        for i in range(n):
            a = j * n + i
            b = j * n + (i + 1) % n
            c = b + n
            d = a + n
            truth.add((len(faces), len(faces) + 1))
            faces.extend([(a, d, c), (a, c, b)] if rng.randrange(2) else [(a, d, b), (b, d, c)])
    cap = set(range(len(faces), len(faces) + n))
    faces.extend([(i, (i + 1) % n, len(vs) - 1) for i in range(n)])
    return (vs, mesh_p(vs, faces), (truth, set(range(len(faces))), cap, {}))

def panel(n=12, tilt=0.0, seed=11):
    rng = random.Random(seed)
    vs = [(x + y * tan(radians(tilt)), y, 0.0) for y in range(n + 1) for x in range(n + 1)]
    faces = []
    truth = set()
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            b = a + 1
            c = b + n + 1
            d = c - 1
            truth.add((len(faces), len(faces) + 1))
            faces.extend([(a, b, c), (a, c, d)] if rng.randrange(2) else [(a, b, d), (b, c, d)])
    return (vs, mesh_p(vs, faces), (truth, set(range(len(faces))), set(), {}))

def examine(tf, acc):
    vs, ps, (gold, scope, cap, _) = tf
    m = set(quads.find_pairs(vs, ps))
    assert len({i for q in m for i in q}) == 2 * len(m)
    acc.update(models=1, truth=len(gold), found=len(m & gold), wrong=len(m - gold), cap=sum((not cap.isdisjoint(q) for q in m)))

def out(tag, acc):
    print(tag, dict(acc), flush=True)

def batch():
    for tag, settings in [('regular', [(n, 0, dr) for n in (8, 12, 16, 20, 24, 32, 48, 60, 90, 120, 180, 256) for dr in (0.035, 0.15, 0.45, 1.0)]), ('twisted', [(n, radians(deg), dr) for n in (12, 24, 60, 120) for deg in (3, 8, 14, 24, 38, 48, 58) for dr in (0.035, 0.15, 0.45)]), ('panels', [(8, deg, 0) for deg in (0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60)])]:
        acc = Counter()
        for n, tw, dr in settings:
            for seed in (2, 7, 11, 23):
                tf = panel(n, tw, seed) if tag == 'panels' else wheel(n, rows=3, twist=tw, dr=dr, seed=seed)
                examine(tf, acc)
        out(tag, acc)

def altered(index, kind):
    rng = random.Random(76581 + index)
    n = rng.choice([8, 9, 11, 12, 14, 16, 18, 19, 21, 23, 29, 33, 36, 45, 49, 61, 75, 89, 100, 140])
    k = rng.randrange(2, 6)
    dr = 10 ** rng.uniform(-1.5, 0.12)
    vs, polys, ctx = wheel(n, k, 0, dr, index + 943, slope=rng.uniform(-0.8, 0.8))
    a = rng.uniform(-pi, pi)
    b = rng.uniform(-pi, pi)
    scale = 10 ** rng.uniform(-3, 3)
    offsets = [rng.uniform(-10, 10) * scale for _ in (0, 1, 2)]
    squash = 1 if kind != 'elliptic' else rng.uniform(0.63, 1.35)
    jitter = 0 if kind != 'jitter' else 0.06
    for idx, (x, y, z) in enumerate(vs):
        if jitter and idx != len(vs) - 1:
            d = jitter * min(dr, 2 * pi * hypot(x, y) / n)
            x += rng.uniform(-d, d)
            y += rng.uniform(-d, d)
            z += rng.uniform(-d / 15, d / 15)
        x *= squash
        x, y = (x * cos(a) - y * sin(a), x * sin(a) + y * cos(a))
        y, z = (y * cos(b) - z * sin(b), y * sin(b) + z * cos(b))
        vs[idx] = tuple((off + scale * q for off, q in zip(offsets, (x, y, z))))
    return (vs, polys, ctx)

if __name__ == '__main__':
    batch()
    for kind in ['transformed', 'jitter', 'elliptic']:
        acc = Counter()
        for seed in range(80):
            examine(altered(seed, kind), acc)
        out(kind, acc)
    for mode in ['same', 'swap', 'drop', 'shufflepairs', 'scramble']:
        acc = Counter()
        for k in range(48):
            rng = random.Random(k + 452)
            vs, ps, (g, sc, cap, _) = wheel([24, 36, 60, 90][k % 4], 3, radians([8, 24, 38, 58][k // 4 % 4]), [0.035, 0.15, 0.45][k // 16], k + 561)
            parts = [list(q) for q in sorted(g)]
            if mode == 'swap':
                for pair in parts:
                    if rng.random() < 0.5:
                        pair.reverse()
            if mode == 'shufflepairs':
                rng.shuffle(parts)
            order = [t for pair in parts for t in pair] + sorted(cap)
            if mode == 'scramble':
                rng.shuffle(order)
            if mode == 'drop':
                order = [t for t in order if rng.random() > 0.025]
            new = {x: i for i, x in enumerate(order)}
            truth = {tuple(sorted((new[i], new[j]))) for i, j in g if i in new and j in new}
            examine((vs, [ps[j] for j in order], (truth, set(new.values()), {new[j] for j in cap if j in new}, {})), acc)
        out(mode, acc)
