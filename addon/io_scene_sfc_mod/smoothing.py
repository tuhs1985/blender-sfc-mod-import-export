"""Editable smoothing inferred from source triangles and the chosen editing layout.

Each pass operates on one LOD or one break piece. The seam graph uses MOD
indices before welding. Bevel and profile tests use only surviving edges on
the editable mesh. The thresholds are frozen at the reviewed scene 19 values.
"""

import struct
from collections import Counter, defaultdict

import bpy
import numpy as np
from mathutils.kdtree import KDTree

from . import mod_format, weld


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-18)


def mag(v):
    return np.linalg.norm(v, axis=-1)


def angle(a, b):
    return np.degrees(np.arctan2(mag(np.cross(a, b)), (a * b).sum(-1)))


def patches(X, ids, ns, inc, ij, D):
    """Fit two weighted local height fields and cross-check their predictions."""
    patch = []
    for i, j in ij:
        for f, g in [(i, j), (j, i)]:
            ring = set.union(*(inc[u] for u in ids[f])) - {g}
            patch.append(sorted({u for h in ring if ns[h] @ ns[f] > 0.65 for u in ids[h]})[:48])
    mid = D.mean(1)
    d = D[:, 1] - D[:, 0]
    scale = np.maximum(mag(d), 1e-12)
    E = unit(d)
    B = unit(ns[ij].sum(1))
    W = unit(np.cross(B, E))
    B = unit(np.cross(E, W))
    P = np.zeros((len(patch), max(4, max(map(len, patch)))), int)
    used = np.zeros_like(P, bool)
    for i, v in enumerate(patch):
        P[i, : len(v)] = v
        used[i, : len(v)] = True
    coords = (
        (X[P] - np.repeat(mid, 2, axis=0)[:, None, :]) @ np.repeat(np.stack((E, W, B), 2), 2, axis=0)
    ) / np.repeat(scale, 2)[:, None, None]
    a, b, c = coords.transpose(2, 0, 1)
    wt = (used & (a * a + b * b < 16)) / (0.25 + a * a + b * b)
    H = np.stack([b, b * b, a * b, a * a - 0.25], 2)
    h = H * wt[:, :, None]
    rhs = c * wt
    sol = (np.linalg.pinv(h, rcond=0.005) @ rhs[:, :, None])[:, :, 0]
    good = (np.linalg.matrix_rank(h, tol=np.linalg.svd(h, compute_uv=False)[:, 0] * 0.005) == 4) & (
        (wt > 0).sum(1) >= 7
    )

    def err(v):
        r = (h @ v[:, :, None])[:, :, 0] - rhs
        return np.sqrt((r * r).sum(1) / np.maximum((wt > 0).sum(1) - 2, 1)).reshape(-1, 2).max(1)

    ang = abs(np.diff(np.degrees(np.arctan(sol[:, 0].reshape(-1, 2))), axis=1)[:, 0])
    return (
        (ang < 3)
        & (err(sol) < 0.018)
        & (err(sol[np.arange(len(sol)) ^ 1]) < 0.03)
        & good.reshape(-1, 2).all(1)
    )


def infer_seams(xx, p, group, X, ids, ns):
    """Accept consistent seam chains without implicitly smoothing another boundary."""
    parent = list(range(len(p)))

    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    adj = defaultdict(list)
    intact = {}
    for i, q in enumerate(p):
        corners = q['corners']
        for j, u in enumerate(ids[i]):
            v = ids[i, j - 1]
            a, b = group[u], group[v]
            if a == b:
                continue
            f, g = sorted([j, j - 1], key=lambda l: group[ids[i, l]])
            adj[min(a, b), max(a, b)].append(
                (
                    i,
                    ids[i, f],
                    ids[i, g],
                    a < b,
                    *[struct.unpack_from('<3f', corners[l]['raw'], 4) for l in [f, g]],
                )
            )
            key = tuple(sorted((u, v)))
            parent[root(i)] = root(intact.setdefault(key, i))
    rows = []
    for key, val in adj.items():
        if len(val) != 2:
            continue
        (i, u, v, d, a, b), (j, w, t, e, c, h) = val
        if d == e or (u == w and v == t):
            continue
        rows.append((key, (i, j), (u, v, w, t), a, b, c, h, p[i]['material'] == p[j]['material']))
    if not rows:
        return {}, np.zeros(1, bool), np.zeros(1, bool)
    keys, face_pairs, endpoints, first_a, first_b, second_a, second_b, same_material = map(
        np.array, zip(*rows)
    )
    segments = X[keys]
    face_turn = angle(*ns[face_pairs].transpose(1, 0, 2))
    normal_turn = np.maximum(angle(first_a, second_a), angle(first_b, second_b))
    normal_delta = np.maximum(mag(first_a - second_a), mag(first_b - second_b))
    by = defaultdict(list)
    links = [set() for _ in rows]
    for i, (u, v, w, h) in enumerate(endpoints):
        by[tuple(sorted((u, w)))].append(i)
        by[tuple(sorted((v, h)))].append(i)
    for l in by.values():
        if len(l) == 2 and same_material[l[0]] == same_material[l[1]]:
            a, b = l
            links[a].add(b)
            links[b].add(a)
    dirs = unit(segments[:, 1] - segments[:, 0])
    closed = np.zeros(len(face_turn), bool)
    arc = closed.copy()
    seen = set()
    wrap = np.zeros(len(face_turn), bool)
    for i in range(len(face_turn)):
        if i in seen:
            continue
        stack = [i]
        seen.add(i)
        chain = []
        while stack:
            r = stack.pop()
            chain.append(r)
            for j in links[r] - seen:
                stack.append(j)
                seen.add(j)
        closed[chain] = all(len(links[r]) == 2 for r in chain)
        if len(chain) < 3:
            continue
        turn = np.median(
            [np.degrees(np.arccos(min(1, abs(dirs[r] @ dirs[s])))) for r in chain for s in links[r]]
        )
        arc[chain] = (
            np.ptp(face_turn[chain]) < 3
            and max(normal_turn[chain]) < 20
            and max(face_turn[chain]) < 20
            and 1 < turn < 30
        )
        # Long, gentle sweeps sometimes span a wider range than a regular arc.
        sweep = sum(
            np.degrees(np.arccos(min(1, abs(dirs[r] @ dirs[t]))))
            for r in chain
            for t in links[r]
            if r < t
        )
        wrap[chain] = (
            not closed[i]
            and len(chain) >= 6
            and np.ptp(face_turn[chain]) < 8
            and max(face_turn[chain]) < 10
            and max(normal_turn[chain]) < 15
            and 1 < turn < 30
            and sweep > 120
        )
    # Build incidence once and share it across batches.
    incidence = defaultdict(set)
    for face, triangle in enumerate(ids):
        for vertex in triangle:
            incidence[vertex].add(face)
    directions = unit(ns)
    # Bound temporary SVD arrays independently of the number of split edges.
    fit = (
        np.concatenate(
            [
                patches(
                    X,
                    ids,
                    directions,
                    incidence,
                    face_pairs[start : start + 2048],
                    segments[start : start + 2048],
                )
                for start in range(0, len(face_pairs), 2048)
            ]
        )
        & (face_turn < 50)
        & (normal_turn < 50)
    )
    for (u, v, w, h), (i, j) in zip(endpoints, face_pairs):
        if u == w or v == h:
            parent[root(i)] = root(j)

    def current():
        return np.array([root(i) == root(j) for i, j in face_pairs])

    connected = current()

    def add(v):
        # Roll back an entire component if graph closure would bridge an unapproved split.
        nonlocal connected, parent
        prev = parent.copy()
        for i, j in face_pairs[v]:
            parent[root(i)] = root(j)
        bad = {root(i) for i, j in face_pairs[current() & ~(connected | v)]}
        accept = np.array([root(i) == root(j) and root(i) not in bad for i, j in face_pairs])
        parent = prev
        for i, j in face_pairs[accept]:
            parent[root(i)] = root(j)
        connected = current()

    add(~closed & (arc | fit | ((face_turn < 3) & (normal_turn < 3) & (normal_delta < 0.06))))
    gap = mag(np.array(xx)[endpoints[:, :2]] - np.array(xx)[endpoints[:, 2:]]).max(1)
    add(~closed & (gap > 0) & (gap <= 1e-5) & (face_turn < 20) & (normal_turn < 20))
    return {tuple(key): i for i, key in enumerate(keys)}, connected, wrap


def _tree(points):
    tree = KDTree(len(points))
    for i, point in enumerate(points):
        tree.insert(point, i)
    tree.balance()
    return tree


def _continuity(left, edges, e, k, h, co, vec, theta, ns, i, j, turns, signs, le, groups):
    """Require a consistent curvature profile and support across the reflection plane."""
    adj = defaultdict(list)
    star = defaultdict(list)
    for aa, bb in zip(k, h):
        adj[aa].append(bb)
        adj[bb].append(aa)
    for er in e[left]:
        for vv in edges[er]:
            star[vv].append(er)
    mid = co[edges].mean(1)
    candidates = np.where(left & (theta > 2) & (theta < 60))[0]
    ends = np.zeros(len(e), int)
    for rr in candidates:
        er = e[rr]
        ends[rr] = sum(
            not any(t != er and abs(vec[t] @ vec[er]) > 0.85 for t in star[vv]) for vv in edges[er]
        )
    paths = []
    for rr in candidates:
        er = e[rr]
        if len(adj[er]) != 2:
            continue
        side = []
        for other in adj[er]:
            chain = [other]
            last = er
            for step in range(2):
                if len(adj[other]) != 2:
                    break
                nxt = next((t for t in adj[other] if t != last), None)
                if nxt is None:
                    break
                chain.append(nxt)
                last, other = other, nxt
            side.append(chain)
        if min(map(len, side)) >= 2:
            paths.append((rr, side))

    def profile(size):
        # Project five or seven parallel rails into a cross-section of the surface.
        selected = [
            (rr, l[:size][::-1] + [e[rr]] + r[:size])
            for rr, (l, r) in paths
            if min(len(l), len(r)) >= size
        ]
        if not selected:
            return
        rows = np.array([r for r, _ in selected])
        path = np.array([p for _, p in selected])
        direction = vec[e[rows]]
        pts = mid[path] - mid[e[rows], None]
        along = np.sum(pts * direction[:, None], 2)
        pts -= direction[:, None] * along[:, :, None]
        chord = pts[:, size + 1] - pts[:, size - 1]

        def norm(x):
            return np.linalg.norm(x, axis=-1)

        def unitv(x):
            return x / np.maximum(norm(x)[..., None], 1e-12)

        scale = np.maximum(norm(chord), 1e-10)
        tangent = unitv(chord)
        frame = np.stack([tangent, np.cross(direction, tangent)], 2)
        xy = (pts @ frame) / scale[:, None, None]
        seg = np.diff(xy, axis=1)
        lengths0 = norm(seg)
        dirs0 = unitv(seg)
        bends = np.diff(np.unwrap(np.arctan2(dirs0[:, :, 1], dirs0[:, :, 0]), axis=1), axis=1)
        curvature = 2 * np.sin(bends) / np.maximum(norm(xy[:, 2:] - xy[:, :-2]), 1e-10)
        ratio = np.min(abs(curvature), 1) / np.maximum(abs(curvature).max(1), 1e-10)
        monotone = (curvature * curvature[:, size - 1, None] > 0).all(1)
        symmetry = np.max(norm(xy[:, :size] * [-1, 1] - xy[:, size + 1 :][:, ::-1]), axis=1)

        def circle(x):
            design = np.concatenate([2 * x, np.ones_like(x[:, :, :1])], 2)
            sol = (np.linalg.pinv(design, rcond=1e-6) @ np.sum(x * x, 2)[:, :, None])[:, :, 0]
            distance = norm(x - sol[:, None, :2])
            radius = distance.mean(1)
            return abs(distance - radius[:, None]).max(1), abs(norm(sol[:, :2]) - radius)

        residual, _ = circle(xy)
        outside = np.delete(xy, size, axis=1)
        _, pred = circle(outside)
        xx0, yy0 = outside.transpose(2, 0, 1)
        polynomial = np.stack([xx0**2, xx0, np.ones_like(xx0)], 2)
        coeff = (np.linalg.pinv(polynomial, rcond=0.0001) @ yy0[:, :, None])[:, :, 0]
        extrap = abs(coeff[:, 2])
        match = (abs(np.sum(vec[path] * direction[:, None], 2))).min(1)
        smooths = np.isin(path, e[~left])
        inner = smooths[:, size - 1] & smooths[:, size + 1]
        return {
            'rows': rows,
            'path': path,
            'monotone': monotone,
            'ratio': ratio,
            'residual': residual,
            'symmetry': symmetry,
            'extrap': extrap,
            'pred': pred,
            'inner': inner,
            'match': match,
            'lengths0': lengths0,
        }

    pr = profile(2)
    if pr is None:
        return np.zeros(len(e), bool)
    rows = pr['rows']

    def test0(cond):
        out0 = np.zeros(len(e), bool)
        out0[rows] = cond
        return out0

    domain = left & (theta > 2) & (theta < 60)
    flow = test0(pr['monotone'] & (pr['ratio'] > 0.25))
    circ = test0(pr['residual'] < 0.04)
    mirror = test0(pr['symmetry'] < 0.03)
    predict = test0((pr['extrap'] < 0.08) & (pr['pred'] < 0.1))
    stop = domain & (ends > 0)
    quality = test0(pr['inner'] & (pr['match'] > 0.97) & (pr['lengths0'].min(1) > 0.08))
    combined = flow & circ & mirror & predict & stop & quality
    incident = defaultdict(list)
    for er, (aa, bb) in enumerate(edges):
        incident[aa].append(er)
        incident[bb].append(er)
    smoothset = set(e[~left])
    across = np.zeros(len(e), bool)

    def bisector(r):
        t = ns[i[r]] - ns[j[r]]
        return t / max(np.linalg.norm(t), 1e-10)

    lookup = {f: r for r, f in enumerate(e)}
    tree = _tree(co) if combined.any() else None

    def global_support(rr):
        normal = bisector(rr)
        points = co[np.linspace(0, len(co) - 1, min(len(co), 256), dtype=int)]
        refl = points - 2 * ((points - mid[e[rr]]) @ normal)[:, None] * normal
        tol = np.linalg.norm(np.ptp(co, axis=0)) * 0.0001
        return np.mean([tree.find(p)[2] <= tol for p in refl])

    support = np.zeros(len(e))
    for rr in np.where(combined)[0]:
        support[rr] = global_support(rr)
    combined &= support > 0.6
    for rr in np.where(combined)[0]:
        er = e[rr]
        for vv in edges[er]:
            for t in star[vv]:
                r = lookup[t]
                if (
                    r != rr
                    and ends[r]
                    and signs[er] == signs[t]
                    and abs(vec[er] @ vec[t]) > 0.7
                    and abs(theta[r] - theta[rr]) < 8
                    and abs(bisector(rr) @ bisector(r)) > 0.98
                ):
                    across[r] = True
    # curved chains along seams
    supported = set(e[combined])
    chain = np.zeros(len(e), bool)
    for g in groups(left & (theta > 10) & (theta < 45)):
        if len(g) < 4:
            continue
        vertices = edges[e[g]].ravel()
        countv = Counter(vertices)
        if max(countv.values()) > 2 or sum(vv == 1 for vv in countv.values()) != 2:
            continue
        if not any(er in supported for v0 in countv for er in star[v0]):
            continue
        if np.ptp(theta[g]) > 5:
            continue
        linked = [t for v0 in countv for t in star[v0] if t in supported]
        normal = bisector(lookup[linked[0]])
        coords = mid[e[g]] - mid[linked[0]]
        reflected = coords - 2 * (coords @ normal)[:, None] * normal
        tree_chain = _tree(coords)
        if any(tree_chain.find(point)[2] > 0.05 * np.median(le[e[g]]) for point in reflected):
            continue
        chain[g] = True
    pr3 = profile(3)
    outer = np.zeros(len(e), bool)
    if pr3 is not None:
        for row, r in enumerate(pr3['rows']):
            if not combined[r] or not pr3['monotone'][row] or pr3['symmetry'][row] > 0.03:
                continue
            track = pr3['path'][row]
            if not all(t in smoothset for t in track[[1, 2, 4, 5]]):
                continue
            tips = track[[0, 6]]
            if (
                all(
                    t in lookup
                    and left[lookup[t]]
                    and ends[lookup[t]] == 2
                    and signs[t] == signs[e[r]]
                    and turns[t] < 35
                    and abs(vec[t] @ vec[e[r]]) > 0.97
                    for t in tips
                )
                and abs(turns[tips[0]] - turns[tips[1]]) < 2
            ):
                outer[[lookup[t] for t in tips]] = True
    slim = np.zeros(len(e), bool)
    for rr in np.where(stop & (theta < 30) & (theta > 5))[0]:
        er = e[rr]
        if len(adj[er]) != 0 or ends[rr] != 2:
            continue
        for vv in edges[er]:
            far = edges[er].sum() - vv
            for t in incident[vv]:
                if t not in smoothset or turns[t] > 5 or abs(vec[er] @ vec[t]) < 0.99:
                    continue
                tail = edges[t].sum() - vv
                if any(
                    edges[f].sum() - tail == far and le[f] < 0.18 * le[er] and turns[f] > 45
                    for f in incident[tail]
                ):
                    slim[rr] = True

    guarded = slim.copy()
    for rr in np.where(slim)[0]:
        er = e[rr]
        guarded[rr] = all(
            any(
                t in smoothset
                and signs[t] == signs[er]
                and 0.5 * theta[rr] < turns[t] < 1.5 * theta[rr]
                for t in incident[vv]
            )
            for vv in edges[er]
        )
    recover = combined | across | chain | outer | guarded

    return recover


def classify(mesh, xx, polygons):
    """Classify only two-sided, oppositely oriented edges present after safe welding."""
    if not polygons or not len(mesh.edges):
        return
    group = weld.coincident_groups(xx, 0.0001)
    X = np.asarray([xx[group[i]] for i in range(len(xx))])
    ids = np.array([[c['index'] for c in t['corners']] for t in polygons])
    ns = np.array([struct.unpack_from('<3f', t['raw_header'], 8) for t in polygons])
    ns[~np.isfinite(ns)] = 0.0
    split, seam_smooth, swept = infer_seams(xx, polygons, group, X, ids, ns)
    triangles = np.asarray([group[i] for i in range(len(xx))])[ids]
    ix = {tuple(coords): group[i] for i, coords in enumerate(xx)}
    source_index = [ix[tuple(vertex.co)] for vertex in mesh.vertices]
    adj = defaultdict(list)
    for i, t in enumerate(triangles):
        for j, u in enumerate(t):
            adj[tuple(sorted((u, t[j - 1])))].append((i, u))
    count = Counter(l.edge_index for l in mesh.loops)
    rows = []
    for edge in mesh.edges:
        k = tuple(sorted(source_index[u] for u in edge.vertices))
        if len(adj[k]) != 2 or count[edge.index] != 2:
            continue
        (i, u), (j, h) = adj[k]
        if u == h:
            continue
        rows.append((*k, i, j, edge.use_edge_sharp, split.get(k, -1), edge.index))
    if not rows:
        return
    data = np.array(rows, int)

    quad_edges = np.array(
        [
            [mesh.loops[l].edge_index for l in f.loop_indices]
            for f in mesh.polygons
            if f.loop_total == 4
        ],
        int,
    ).reshape(-1, 4)
    co = np.array([tuple(v.co) for v in mesh.vertices])
    edges = np.array([tuple(ed.vertices) for ed in mesh.edges])
    u, v, i, j, original_sharp, seam, edge_ids = data.T
    theta = np.degrees(np.arccos(np.clip(np.sum(ns[i] * ns[j], 1), -1, 1)))
    sharp = np.where(seam < 0, original_sharp.astype(bool), ~seam_smooth[seam])
    intact = sharp & (seam < 0)
    # Compute signed fold angles and compare opposite edges of the same quad.
    diff = co[edges[:, 0]] - co[edges[:, 1]]
    edge_length = np.linalg.norm(diff, axis=1)
    vec = diff / np.maximum(edge_length[:, None], 1e-12)
    turns = np.zeros(len(edges))
    signs = np.zeros(len(edges))
    direct = triangles[i, (np.argmax(triangles[i] == u[:, None], axis=1) + 1) % 3] == v
    signs[edge_ids] = np.sign(np.sum(np.cross(ns[i], ns[j]) * (X[v] - X[u]), 1)) * np.where(
        direct, 1, -1
    )
    turns[edge_ids] = theta
    k, h = quad_edges[:, :2].ravel(), quad_edges[:, 2:].ravel()
    width = edge_length[np.roll(quad_edges, -1, 1)]
    thin = np.maximum(width[:, :2], width[:, 2:]).ravel() / np.maximum(
        np.minimum(edge_length[k], edge_length[h]), 1e-12
    )
    parallel = abs((vec[k] * vec[h]).sum(1)) > 0.985

    def strip(lim, angle=55):
        ok = (
            parallel
            & (thin < lim)
            & (signs[k] * signs[h] > 0)
            & (np.maximum(turns[k], turns[h]) < angle)
            & (np.minimum(turns[k], turns[h]) > 3)
        )
        w = np.bincount(np.r_[k[ok], h[ok]], minlength=len(edges))
        triple = ok & ((w[k] == 2) | (w[h] == 2))
        return np.isin(edge_ids, np.r_[k[triple], h[triple]]) & sharp

    def groups(test):
        groups = []
        inc = {}
        for r0 in np.where(test)[0]:
            for x in edges[edge_ids[r0]]:
                inc.setdefault(x, []).append(r0)
        seen = set()
        for r0 in np.where(test)[0]:
            if r0 in seen:
                continue
            stack = [r0]
            seen.add(r0)
            part = []
            while stack:
                rr = stack.pop()
                part.append(rr)
                for x in edges[edge_ids[rr]]:
                    for t in inc[x]:
                        if (
                            t not in seen
                            and abs(vec[edge_ids[t]] @ vec[edge_ids[rr]]) > 0.90
                            and abs(theta[t] - theta[rr]) < 7
                            and signs[edge_ids[t]] == signs[edge_ids[rr]]
                        ):
                            seen.add(t)
                            stack.append(t)
            groups.append(part)
        return groups

    def runs(sel, n):
        return np.isin(edge_ids, edge_ids[[x for part in groups(sel) if len(part) >= n for x in part]])

    already_smooth = np.zeros(len(edges), bool)
    already_smooth[edge_ids] = ~sharp

    def follow(limit=0.3):
        ok = (
            parallel
            & (thin < limit)
            & (signs[k] * signs[h] > 0)
            & (np.maximum(turns[k], turns[h]) < 50)
            & (np.minimum(turns[k], turns[h]) > 5)
            & (abs(turns[k] - turns[h]) < 5)
        )
        return sharp & np.isin(edge_ids, np.r_[k[ok & already_smooth[h]], h[ok & already_smooth[k]]])

    shallow = intact & (theta < 25)
    bevel_runs = runs(strip(0.3), 6)
    continuations = runs(follow(), 2)
    left = sharp & ~(shallow | bevel_runs | continuations)
    # chain of regular turns on the opposite sides of quads
    ok = (
        (abs((vec[k] * vec[h]).sum(1)) > 0.999)
        & (signs[k] * signs[h] > 0)
        & (abs(turns[k] - turns[h]) < 0.1)
        & (turns[k] > 1)
        & (turns[k] < 15)
        & (abs(edge_length[k] - edge_length[h]) < 0.01 * edge_length[k])
    )
    degree = np.bincount(np.r_[k[ok], h[ok]], minlength=len(edges))
    regular = left & (degree[edge_ids] == 2)
    wider = left & (seam < 0) & (theta < 30)

    wrap = left & (seam >= 0) & swept[seam]
    pairs = (
        parallel
        & (thin < 0.85)
        & (signs[k] * signs[h] > 0)
        & (np.maximum(turns[k], turns[h]) < 35)
        & (np.minimum(turns[k], turns[h]) > 10)
        & (abs(turns[k] - turns[h]) < 4)
    )
    # flanked by smaller turns and steep wall
    support = (turns[k] > 75) | (turns[h] > 75)
    wall = np.isin(edge_ids, np.r_[k[support], h[support]])
    hardside = np.zeros(len(edges), bool)
    hardside[edge_ids] = wall
    softside = np.zeros(len(edges), bool)
    softside[np.r_[k[already_smooth[h] & parallel], h[already_smooth[k] & parallel]]] = True
    border = pairs & ((hardside[k] & softside[h]) | (hardside[h] & softside[k]))
    bounded = left & np.isin(edge_ids, np.r_[k[border], h[border]])

    nextok = np.zeros((len(edge_ids), 2), bool)
    near = {}
    for edge in edge_ids[already_smooth[edge_ids] | shallow | bevel_runs | continuations]:
        for x in edges[edge]:
            near.setdefault(x, []).append(edge)
    for rr in np.where(left & (theta < 35))[0]:
        for t, x in enumerate(edges[edge_ids[rr]]):
            nextok[rr, t] = any(
                abs(vec[f] @ vec[edge_ids[rr]]) > 0.95
                and turns[f] > 5
                and signs[f] == signs[edge_ids[rr]]
                for f in near.get(x, [])
            )
    bridge = left & nextok.all(1)
    extra = regular | wrap | bounded | (bridge & wider)

    smooth = shallow | bevel_runs | continuations | extra
    smooth |= _continuity(
        sharp & ~smooth,
        edges,
        edge_ids,
        k,
        h,
        co,
        vec,
        theta,
        ns,
        i,
        j,
        turns,
        signs,
        edge_length,
        groups,
    )

    # Keep right angles and short, steep corners framed by matching hard rails.
    left = sharp & ~smooth
    right_angles = (~sharp) & (seam < 0) & (abs(theta - 90) < 0.5)
    check = (seam < 0) & ~sharp & ~right_angles & (theta >= 75) & (theta < 90)
    rails = np.zeros(len(edges), bool)
    rails[edge_ids] = left | right_angles
    corner = np.zeros(len(edge_ids), bool)
    sides_by_edge = defaultdict(list)
    if check.any():
        for quad in quad_edges:
            for edge in quad:
                sides_by_edge[edge].append(quad)
    for r in np.flatnonzero(check):
        er = edge_ids[r]
        sides = sides_by_edge[er]
        if len(sides) != 2:
            continue
        cross = np.array([[row[(list(row).index(er) + j0) % 4] for j0 in (-1, 1)] for row in sides])
        if (
            (edge_length[cross] > edge_length[er]).all()
            and (np.ptp(turns[cross], axis=1) < 1).all()
            and rails[cross].all()
            and (abs((vec[cross[:, 0]] * vec[cross[:, 1]]).sum(1)) > 0.98).all()
        ):
            corner[r] = True

    right_angles |= corner
    sharp = (sharp & ~smooth) | right_angles
    for edge, flag in zip(edge_ids, sharp):
        mesh.edges[int(edge)].use_edge_sharp = bool(flag)


def reconstruct(source, part, used):
    """Return editable geometry. Never change winding, materials, UVs or pivot space."""
    mesh = weld.weld_copy(source, 0.0001) if len(source.vertices) else None
    if mesh is None:
        mesh = source
    try:
        if 'custom_normal' in mesh.attributes:
            mesh.attributes.remove(mesh.attributes['custom_normal'])
        if 'mod_imported_normals' in mesh:
            del mesh['mod_imported_normals']
        mesh['mod_reconstructed'] = True
        # Only this part contributes to the seam graph, even when break pieces
        # share a global vertex table. Use the same pivot subtraction as import.
        local = {}
        for i, index in enumerate(used):
            local.setdefault(index, i)
        xx = [tuple(v.co) for v in source.vertices]
        polys = [
            dict(t, corners=[dict(c, index=local[c['index']]) for c in t['corners']])
            for t in mod_format._max_triangles(part)
        ]
        classify(mesh, xx, polys)
        mesh.update()
        return mesh
    except Exception:
        if mesh != source:
            bpy.data.meshes.remove(mesh)
        raise
