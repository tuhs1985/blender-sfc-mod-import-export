"""Conservative triangle pairing within one MOD level or break piece."""
from collections import Counter, defaultdict
from math import acos, cos, degrees, dist, radians, sqrt
from struct import unpack_from

# Maximum angle between triangle planes. This is an editing heuristic.
MIN_ALIGNMENT = cos(radians(5))


def _cross(a, b, c):
    x, y, z = (b[i] - a[i] for i in range(3))
    u, v, w = (c[i] - a[i] for i in range(3))
    return y*w-z*v, z*u-x*w, x*v-y*u


def _dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def _compatible(vertices, left, right, edge, alignment=None):
    if left['material'] != right['material']:
        return False
    a, b = left['corners'], right['corners']
    if len(a) != 3 or len(b) != 3:
        return False
    li = [c['index'] for c in a]
    ri = [c['index'] for c in b]
    if len(set(li)) != 3 or len(set(ri)) != 3 or len(set(li + ri)) != 4:
        return False
    for vertex in edge:
        x, y = a[li.index(vertex)], b[ri.index(vertex)]
        if x['uv'] != y['uv'] or x['raw'][4:16] != y['raw'][4:16]:
            return False
    # Rotate the left face to (u,v,p). Its neighbor must traverse v -> u.
    i = next(i for i, index in enumerate(li) if index not in edge)
    p, u, v = li[i], li[(i+1) % 3], li[(i+2) % 3]
    j = ri.index(v)
    if ri[(j+1) % 3] != u:
        return False
    q = ri[(j+2) % 3]
    p, u, q, v = (vertices[k] for k in (p, u, q, v))
    n, m = _cross(p, u, v), _cross(q, v, u)
    if alignment is None:
        alignment = MIN_ALIGNMENT
    if not _dot(n, m) > alignment * sqrt(_dot(n, n) * _dot(m, m)):
        return False
    # Both possible diagonals must be inside the projected outline.
    return _dot(n, _cross(p, u, q)) > 0 and _dot(n, _cross(q, v, p)) > 0


def _diagonal_pattern(vertices, polygons, edge, pair):
    """Return the two Max edge slots only for a strictly longest diagonal."""
    u, v = (vertices[k] for k in edge)
    length = dist(u, v)
    slots = []
    for index in pair:
        corners = polygons[index]['corners']
        # Undo the Max writer's A,C,B winding. The shared edge starts
        # immediately after the opposite vertex in this cyclic order.
        for slot, k in enumerate((0, 2, 1)):
            other = corners[k]['index']
            if other not in edge:
                p = vertices[other]
                if not (length > dist(u, p) and length > dist(v, p)):
                    return None
                slots.append((slot + 1) % 3)
                break
    return tuple(sorted(slots))


def find_pairs(vertices, polygons):
    edges = defaultdict(list)
    for i, poly in enumerate(polygons):
        ids = [c['index'] for c in poly['corners']]
        for a, b in zip(ids, ids[1:] + ids[:1]):
            edges[min(a, b), max(a, b)].append(i)
    candidates = []
    for edge, faces in edges.items():
        if len(faces) == 2:
            i, j = faces
            if _compatible(vertices, polygons[i], polygons[j], edge):
                candidates.append(((i, j), edge))
    counts = Counter(i for pair, _ in candidates for i in pair)
    pairs = []
    examples = Counter()
    competing = []
    for pair, edge in candidates:
        i, j = pair
        pattern = _diagonal_pattern(vertices, polygons, edge, pair)
        if counts[i] == counts[j] == 1:
            pairs.append(pair)
            if pattern is not None:
                examples[pattern] += 1
        elif pattern is not None:
            competing.append((pair, pattern))

    # Learn once per LOD or piece. Guesses never become training examples.
    total = sum(examples.values())
    if total >= 10 and competing:
        dominant, votes = examples.most_common(1)[0]
        if votes * 5 >= total * 4:
            matches = [pair for pair, pattern in competing if pattern == dominant]
            uses = Counter(i for pair in matches for i in pair)
            pairs.extend((i, j) for i, j in matches if uses[i] == uses[j] == 1)
    if len(polygons) < 12:
        return pairs
    return sorted(_recover(vertices, polygons, edges, {q for q, _ in candidates}, set(pairs)))


def _confident(weights):
    """Starts of edges required by every best path matching, allowing skips."""
    # Gain on adding the last edge equals its weight less the previous gain.
    # Excluding edge i separates the path into independent left/right halves.
    left = {}
    order = sorted(weights)
    for i in order:
        left[i] = max(0, weights[i] - left.get(i-1, 0))
    right = {}
    for i in reversed(order):
        right[i] = max(0, weights[i] - right.get(i+1, 0))
    return {i for i in order if weights[i] > left.get(i-1, 0) + right.get(i+1, 0)}


def _edges(ring):
    return [tuple(sorted(edge)) for edge in zip(ring, ring[1:] + ring[:1])]


def _angle(a, b):
    scale = sqrt(_dot(a, a)*_dot(b, b))
    return degrees(acos(max(-1, min(1, _dot(a, b)/scale)))) if scale else 0.


def _delta(a, b):
    return tuple(x-y for x, y in zip(a, b))


def _skew(points):
    return max(abs(90 - _angle(_delta(points[i-1], p), _delta(points[(i+1)%4], p)))
               for i, p in enumerate(points))


def _strips(vertices, pairs, rings, codes, skew, minimum, limit, uniform):
    # Each quadrilateral continues two independent directions across opposite sides.
    # Trace each path or closed loop once, including non-orthogonal grids.
    links = defaultdict(list)
    for pair in pairs:
        edges = _edges(rings[pair])
        for a, b in zip(edges[:2], edges[2:]):
            links[a].append((b, pair))
            links[b].append((a, pair))
    seen = set()
    for start in links:
        if start in seen:
            continue
        stack, strip = [start], set()
        follows_surface = True
        while stack:
            edge = stack.pop()
            if edge in seen:
                continue
            seen.add(edge)
            if len(links[edge]) == 2:
                # Both local axes come from opposite side midpoints. They
                # need not intersect at right angles on a sheared surface.
                axes = []
                for side, _ in links[edge]:
                    axes.append(tuple(a+b-c-d for a,b,c,d in
                                      zip(*(vertices[i] for i in side + edge))))
                if _angle(*axes) < 120:
                    follows_surface = False
            for neighbor, pair in links[edge]:
                strip.add(pair)
                stack.append(neighbor)
        if follows_surface and len(strip) >= minimum and all(skew[q] < limit for q in strip):
            if not uniform or len({codes[q] for q in strip}) == 1:
                yield from strip


def _free(candidates, selected):
    used = {i for q in selected for i in q}
    return {q for q in candidates if used.isdisjoint(q)}


def _best_shape(pool, skew, limit, margin):
    choices = defaultdict(list)
    for q in pool:
        if skew[q] < limit:
            for i in q:
                choices[i].append(q)
    return {q for q in pool if skew[q] < limit and
            all(skew[q]+margin < skew[t] for i in q for t in choices[i] if t != q)}


def _runs(polygons, codes):
    lengths = {}
    for i, j in sorted(codes):
        if j != i+1 or (i, j) in lengths:
            continue
        run = []
        k = i
        while codes.get((k, k+1)) == codes[i, j] and polygons[k]['material'] == polygons[i]['material']:
            run.append((k, k+1))
            k += 2
        lengths.update(dict.fromkeys(run, len(run)))
    return lengths


def _shifted(ids, polygons):
    # In an even chain, the other phase leaves both endpoints unmatched.
    i = 0
    while i < len(ids):
        end = i+1
        while (end < len(ids) and len(ids[end]) == len(ids[end-1]) == 3
               and polygons[end]['material'] == polygons[i]['material']
               and len(ids[end] & ids[end-1]) == 2):
            end += 1
        if (end-i) % 2 == 0:
            yield from ((k, k+1) for k in range(i+1, end-1, 2))
        i = end


def _signature(points, unit):
    """Cyclic side lengths and corresponding diagonals, invariant to reflection."""
    sides = [round(dist(points[i], points[(i+1)%4])/unit) for i in range(4)]
    diag = [round(dist(points[i], points[i+2])/unit) for i in range(2)]
    return min(tuple(s[i:] + s[:i]) + (diag[i%2], diag[1-i%2])
               for s in (sides, sides[::-1]) for i in range(4))


def _closed_bands(candidates, rings):
    """Trace opposite edges around closed strips without a shared fan center."""
    links = defaultdict(list)
    for q in candidates:
        if q[1] != q[0]+1:
            continue
        edges = _edges(rings[q])
        for a, b in zip(edges[:2], edges[2:]):
            links[a].append((b,q))
            links[b].append((a,q))
    seen = set()
    result = set()
    for start in sorted(links):
        if start in seen:
            continue
        edge = start
        last = None
        band = set()
        vertices = set()
        while edge not in seen and len(links[edge]) == 2 and vertices.isdisjoint(edge):
            seen.add(edge)
            vertices.update(edge)
            a, b = links[edge]
            edge, last = b if a[1] == last else a
            band.add(last)
        if (edge == start and len(band) >= 4 and len(vertices) == 2*len(band)
                and len({t for q in band for t in q}) == 2*len(band)):
            result.update(band)
    uses = Counter(t for q in result for t in q)
    return {q for q in result if all(uses[t] == 1 for t in q)}


def _copies(sources, candidates, signature):
    """Abstain when one shape has more destinations than independent examples."""
    support = Counter(map(signature, sources))
    groups = defaultdict(list)
    for q in candidates:
        key = signature(q)
        if key in support:
            groups[key].append(q)
    # Count conflicts before discarding oversubscribed groups. A competing
    # explanation doesn't disappear just because it lacks enough examples.
    uses = Counter(i for group in groups.values() for q in group for i in q)
    return {q for key, group in groups.items() if len(group) <= support[key]
            for q in group if all(uses[i] == 1 for i in q)}


def _recover(vertices, polygons, edges, strict, seeds):
    ids = [{c['index'] for c in f['corners']} for f in polygons]
    rings, codes, skew = {}, {}, {}
    normals = [_cross(*(vertices[c['index']] for c in f['corners'][:3])) for f in polygons]
    turns = {}
    for edge, faces in edges.items():
        if len(faces) != 2:
            continue
        i, j = faces
        turns[edge] = _angle(normals[i], normals[j])
        if not _compatible(vertices, polygons[i], polygons[j], edge, cos(radians(30))):
            continue
        a, c = edge
        b, = ids[i] - ids[j]
        d, = ids[j] - ids[i]
        rings[i,j] = (a,b,c,d)
        skew[i,j] = _skew([vertices[k] for k in rings[i,j]])
        codes[i,j] = tuple(sorted((0,2,1).index(next(k for k, x in enumerate(polygons[t]['corners'])
                                                   if x['index'] not in edge)) for t in faces))

    # Only uncontested near-rectangles start the first strips.
    count = Counter(i for q in strict if skew[q] < 10 for i in q)
    clear = {q for q in strict if skew[q] < 10 and all(count[i] == 1 for i in q)}
    start = seeds | _free(clear, seeds)
    base = seeds | set(_strips(vertices, start, rings, codes, skew, 8, 10, False))
    preferred = _best_shape(_free(strict, base), skew, 45, 3)
    fixed = base | set(_strips(vertices, base | preferred, rings, codes, skew, 6, 45, True))

    # Strong pair boundaries can survive even if corner slots vary. Ignore
    # global phase on files where material sorting or true triangles broke it.
    phase = [sum(len(ids[i] & ids[i+1]) == 2 for i in range(j, len(ids)-1, 2))
             for j in (0, 1)]
    ordered = (max(phase) == len(ids)//2 and abs(phase[0]-phase[1]) >= 2 or
               max(phase) >= .95*(len(ids)//2) and abs(phase[0]-phase[1]) > .10*len(ids))
    first = int(phase[1] > phase[0])
    # If both phases look like continuous strips but neither has reliable
    # boundaries, a single missing record can shift the whole chain.
    if not ordered and min(phase) >= .80*(len(ids)//2):
        return seeds
    shifted = set(_shifted(ids, polygons))

    def consistent(q):
        if q in seeds and q[1] != q[0]+1:
            return True
        if ordered:
            return q[0]%2 == first and q[1] == q[0]+1
        if q not in shifted:
            return True
        i, j = q
        # The shorter phase can be real when the unmatched endpoints are
        # intentional triangles. Demand two much poorer alternatives.
        return skew[q] < 20 and skew[q]+15 < min(skew.get((i-1,i), 0), skew.get((j,j+1), 0))

    fixed = {q for q in fixed if consistent(q)}
    shaped = {q for q in fixed if skew[q] < 45}
    anchors = {q for q in shaped if q[1] == q[0]+1}
    if len(anchors) < max(12, .70*len(shaped)):
        return fixed if ordered else {q for q in base if consistent(q)}
    hist = Counter(codes[q] for q in anchors)
    local = defaultdict(Counter)
    for q in anchors:
        local[polygons[q[0]]['material']][codes[q]] += 1
    runs = _runs(polygons, codes)

    def evidence(q):
        code = codes[q]
        region = local[polygons[q[0]]['material']]
        common = hist[code] >= max(5, .025*len(anchors))
        strong = region[code] >= max(2, .08*sum(region.values()))
        rare = sum(region.values()) >= 12 and region[code] < max(1, .02*sum(region.values()))
        a,b,c,d = rings[q]
        uv = {x['index']: x['uv'] for i in q for x in polygons[i]['corners']}
        points = [uv[k] for k in rings[q]]
        turns_uv = [_cross((*points[k-2],0), (*points[k-1],0), (*points[k],0))[2] for k in range(4)]
        rectangular = (min(turns_uv)>1e-12 or max(turns_uv)<-1e-12) and _skew(points)<30
        return common, strong, rare, abs(a+c-b-d)<=2, rectangular

    def supported(q):
        if not consistent(q):
            return False
        if q in strict:
            return True
        a,b,c,d = rings[q]
        ns = {x['index']: unpack_from('<3f', x['raw'], 4) for i in q for x in polygons[i]['corners']}
        bend = max(turns.get(edge, 0) for edge in _edges(rings[q]))
        return turns[a,c] <= 5 + max(bend, _angle(ns[a], ns[c]), _angle(ns[b], ns[d]))

    def retain(q):
        common, strong, rare, grid, uv = evidence(q)
        if q in runs:
            return strong or (common and not rare) or skew[q]<35
        return grid and uv or skew[q]<35 and (grid or uv and skew[q]<8 or skew[q]<7)

    fixed = {q for q in fixed if retain(q)}
    weights = {}
    incidence = Counter(i for q in rings for i in q)
    for q in _free(runs, fixed):
        if not supported(q):
            continue
        common, strong, rare, grid, uv = evidence(q)
        length = runs[q]
        # A very short run alone cannot distinguish a near-zero corner
        # from a fan spoke. Require local support within one degree of flat.
        if length < 4 and not strong and skew[q] > 89:
            continue
        if codes[q][0] == codes[q][1]:
            repeated = strong or (common or length>=5) and not rare
            # Without local slot support, require a near-rectangle or
            # corroboration from both vertex numbering and UV shape.
            boundary = any(incidence[i] == 1 for i in q)
            single = (strong or common and (skew[q]<20 or grid and uv and boundary)) and not rare and (
                grid and skew[q]<40 or uv and skew[q]<55)
        else:
            repeated = strong and skew[q]<55 and (grid or uv or length>=4)
            single = strong and (grid or uv) and skew[q]<38
        weight = min(length, 12)+2 if length>=2 and repeated else int(single)
        if weight > 0:
            weights[q[0]] = weight
    chosen = fixed | {(i,i+1) for i in _confident(weights)}
    # Only a single generation of copies. An inferred copy cannot seed another.
    scale = max(dist(vertices[a], vertices[b]) for a, b in edges)

    def signature(q):
        return _signature([vertices[k] for k in rings[q]], scale * 2e-6)

    def trusted(q):
        if q not in runs or q in shifted:
            return False
        _, strong, _, grid, uv = evidence(q)
        return q in fixed or strong or runs[q] >= 2 or (grid and uv)

    sources = {q for q in chosen if trusted(q)}
    candidates = {q for q in _free(rings, chosen) if q not in shifted and supported(q)}
    bands = _closed_bands(candidates, rings)
    return chosen | bands | _copies(sources, _free(candidates, bands), signature)



def layout(polygons, pairs):
    """Yield source face numbers and corners in Blender winding, in first-face order."""
    partners = dict(pairs)
    consumed = set(partners.values())
    if len(partners) + len(consumed) != 2 * len(pairs) or consumed.intersection(partners):
        raise ValueError('Overlapping quad pairs')
    for i, j in pairs:
        if not 0 <= i < j < len(polygons):
            raise ValueError('Invalid quad pair')
    for i, poly in enumerate(polygons):
        if i in consumed:
            continue
        if len(poly['corners']) == 4:
            if i in partners:
                raise ValueError('Native quad cannot be paired')
            yield (i,), [poly['corners'][k] for k in (0, 3, 2, 1)]
            continue
        corners = [poly['corners'][k] for k in (1, 0, 2)]
        if i not in partners:
            yield (i,), corners
            continue
        j = partners[i]
        other = polygons[j]['corners']
        ids = {c['index'] for c in corners}
        shared = ids.intersection(c['index'] for c in other)
        if len(shared) != 2 or len(ids) != 3 or len({c['index'] for c in other}) != 3:
            raise ValueError('Stale quad pair')
        extra = next(c for c in other if c['index'] not in ids)
        start = next(k for k in range(3) if corners[k]['index'] in shared
                     and corners[(k+1) % 3]['index'] in shared)
        corners.insert(start+1, extra)
        if corners[0]['index'] not in shared:
            corners = corners[1:] + corners[:1]
        yield (i, j), corners
