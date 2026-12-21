import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon/io_scene_sfc_mod'))
from quads import find_pairs, layout
import mod_format as fmt


def tri(*indices):
    return dict(material=0, corners=[dict(index=i, uv=(0, 0), raw=struct.pack('<I3f2fI', i, 0, 0, 1, 0, 0, 0))
                                     for i in indices])


class QuadTests(unittest.TestCase):
    def test_closed_band_requires_complete_disjoint_cross_edges(self):
        from quads import _closed_bands
        ring = {(2*i, 2*i+1): (i, (i+1)%6, (i+1)%6+6, i+6) for i in range(6)}
        self.assertEqual(_closed_bands(set(ring), ring), set(ring))
        self.assertEqual(_closed_bands(set(ring)-{(0,1)}, ring), set())
        fan = {q: (0, b, c, d) for q, (a,b,c,d) in ring.items()}
        self.assertEqual(_closed_bands(set(fan), fan), set())
    def test_shape_transfer_needs_independent_sources(self):
        from quads import _copies
        candidates = {(1,2), (3,4), (5,6)}
        def signature(pair):
            return 'same'
        self.assertEqual(_copies({(7,8)}, candidates, signature), set())
        self.assertEqual(_copies({(7,8)}, {(1,2)}, signature), {(1,2)})
        self.assertEqual(_copies({(7,8),(9,10)}, {(1,2),(2,3)}, signature), set())
        self.assertEqual(_copies({(7,8),(9,10)}, {(1,2),(3,4)}, signature), {(1,2),(3,4)})
    def test_repeated_geometry(self):
        from quads import _signature
        points = [(0,0,0), (3,0,0), (2,1,0), (0,2,0)]
        reflected = [(y+1,x,3) for x,y,z in points]
        signature = _signature(points, 1e-5)
        self.assertEqual(signature, _signature(reflected[1:]+reflected[:1], 1e-5))
        self.assertEqual(signature, _signature(reflected[::-1], 1e-5))
        reflected[1] = (0,1,1)
        self.assertNotEqual(signature, _signature(reflected, 1e-5))
    def test_ordered_confidence(self):
        from quads import _confident
        self.assertEqual(_confident({0: 8, 1: 10, 2: 8}), {0, 2})
        self.assertEqual(_confident({0: 5, 1: 10, 2: 5}), set())
        self.assertEqual(_confident({0: 7, 1: 7, 4: 6}), {4})

    def test_diagonal_at_loop_zero(self):
        ids = [c['index'] for c in next(layout(self.faces, [(0,1)]))[1]]
        self.assertEqual(set(ids[::2]), {0,2})

    def test_regular_strip(self):
        vertices = [(i, j, 0) for i in range(17) for j in (0,1)]
        faces = [f for a in range(0,32,2) for f in
                 (tri(a,a+2,a+3), tri(a,a+3,a+1))]
        self.assertEqual(sorted(find_pairs(vertices, faces)), [(i,i+1) for i in range(0,32,2)])
        faces[1]['corners'][0]['uv'] = (.2,.2)
        self.assertNotIn((0,1), find_pairs(vertices, faces))
    def setUp(self):
        self.vertices = [(0,0,0), (1,0,0), (1,1,0), (0,1,0), (2,1,0)]
        self.faces = [tri(0,1,2), tri(0,2,3)]

    def pairs(self):
        return find_pairs(self.vertices, self.faces)

    def test_convex(self):
        self.assertEqual(self.pairs(), [(0,1)])

    def test_native_quad_replay(self):
        chunk = fmt.write_chunk
        verts = b''.join(struct.pack('<3f', *v) for v in self.vertices)
        def poly(ids):
            corners = b''.join(struct.pack('<HH3f2fI', i, 7, 0, 1, 0, i, 0, 42) for i in ids)
            return chunk(b'POLY', struct.pack('<II3f', len(ids), 0, 0, 0, -1) + corners)
        geometry = struct.pack('<II', 5, 2) + chunk(b'VTXS', verts) + poly([0,1,2,3]) + poly([2,1,4])
        source = chunk(b'MDLS', bytes(36) + chunk(b'STRS', bytes(4)) +
                       chunk(b'MATS', bytes(28)) + chunk(b'MOD0', geometry))
        meshes = fmt.parse_model(source)['meshes']
        polys = meshes[0]['polygons']
        self.assertEqual(find_pairs(self.vertices, polys), [])
        self.assertEqual([c['index'] for c in next(layout(polys, []))[1]], [0,3,2,1])
        result = fmt.parse_model(fmt.rewrite_geometry(source, meshes))['meshes'][0]
        faces = fmt.group_break_polygons(result)[7]
        self.assertEqual([[c['index'] for c in p['corners']] for p in faces],
                         [[1,2,0], [2,3,0], [2,1,4]])
        for face in faces:
            for c in face['corners']:
                self.assertEqual(c['raw'], struct.pack('<HH3f2fI', c['index'], 7, 0, 1, 0, c['index'], 0, 42))

    def test_interleaved_faces_and_other_diagonal(self):
        polys = [tri(0,1,3), tri(4,5,6), tri(1,2,3)]
        faces = list(layout(polys, [(0,2)]))
        self.assertEqual([ids for ids, _ in faces], [(0,2), (1,)])
        self.assertEqual([c['index'] for c in faces[0][1]], [1,0,3,2])

    def test_competing(self):
        self.faces.append(tri(2,1,4))
        self.assertEqual(self.pairs(), [])

    def examples(self, ac, aa):
        self.faces.append(tri(2,1,4))
        for i in range(ac + aa):
            a = len(self.vertices)
            self.vertices.extend((x + 3*i + 3, y, z) for x,y,z in self.vertices[:4])
            self.faces.extend([tri(a,a+1,a+2), tri(a,a+2,a+3) if i < ac else tri(a+2,a+3,a)])

    def test_local_thresholds(self):
        for ac, aa, join in [(9,0,False), (7,3,False), (8,2,True), (0,10,False)]:
            with self.subTest(ac=ac, aa=aa):
                self.setUp()
                self.examples(ac, aa)
                pairs = self.pairs()
                self.assertEqual((0,1) in pairs, join)
                self.assertEqual(len(pairs), ac + aa + join)
                self.assertEqual(find_pairs(self.vertices, self.faces[:3]), [])

    def test_other_pattern_nonconsecutive(self):
        self.examples(0, 10)
        self.faces.pop(1)
        self.faces.append(tri(2,3,0))
        self.assertIn((0, len(self.faces)-1), self.pairs())

    def test_pattern_respects_seams_and_length(self):
        self.examples(10, 0)
        self.faces[1]['corners'][0]['uv'] = (1, 1)
        self.assertNotIn((0,1), self.pairs())
        self.faces[1] = tri(0,2,3)
        self.vertices[3] = (0,2,0)
        self.assertNotIn((0,1), self.pairs())

    def test_nonmanifold(self):
        self.faces.append(tri(0,2,4))
        self.assertEqual(self.pairs(), [])

    def test_material(self):
        self.faces[0]['material'] = 1
        self.assertEqual(self.pairs(), [])

    def test_seam(self):
        self.faces[0]['corners'][0]['uv'] = (0.25, 0)
        self.assertEqual(self.pairs(), [])

    def test_hard_edge(self):
        self.faces[0]['corners'][0]['raw'] = struct.pack('<I3f2fI', 0, 1,0,0,0,0,0)
        self.assertEqual(self.pairs(), [])

    def test_geometry(self):
        for p in ((1,1,1), (0.25,0.25,0), (0,0,0)):
            self.vertices[2] = p
            self.assertEqual(self.pairs(), [])
        self.vertices[2] = (1,1,0)
        self.faces[1] = tri(2,0,3)
        self.assertEqual(self.pairs(), [])
