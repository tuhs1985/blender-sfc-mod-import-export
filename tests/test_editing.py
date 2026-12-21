import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon/io_scene_sfc_mod'))
import editing as ed


def tri(*ids):
    return dict(material=0, corners=[dict(index=i, uv=(0, 0)) for i in ids])


class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.faces = [tri(3, 2, 0), tri(2, 1, 0), tri(4, 5, 6)]
        self.vertices = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 0), (1, 1, 0), (0, 1, 1)]
        self.parts = {0: (self.vertices, self.faces)}
        self.rows = [ed.Row((0, 1, 2), 9, 1), ed.Row((1, 3, 2), 8, 0), ed.Row((2, 1, 4), 0)]
        self.data = b'MOD bytes'
        self.meta = ed.encode(self.data, False, {0: self.rows})

    def parse(self, blob):
        return ed.decode(blob, self.data, False, self.parts)

    def test_binding_and_framing(self):
        self.assertEqual(self.parse(self.meta), {0: self.rows})
        for blob in (
            b'',
            b'bad!' + self.meta[4:],
            self.meta[:4] + b'\x02' + self.meta[5:],
            self.meta[:7] + b'\xff' * 4 + self.meta[11:],
            self.meta[:-1],
            self.meta + b'\0',
            self.meta[:-1] + b'x',
            ed.encode(self.data, True, {0: self.rows}),
            ed.encode(self.data, False, {1: self.rows}),
            ed.encode(self.data, False, {0: self.rows[:2]}),
        ):
            with self.assertRaises(ValueError):
                self.parse(blob)
        with self.assertRaises(ValueError):
            ed.decode(self.meta, self.data + b' ', False, self.parts)

    def test_untrusted_records(self):
        for row in (
            ed.Row((1, 3, 0), 8, 0),
            ed.Row((1, 3, 2), 8, 99),
            ed.Row((1, 3, 2), 8),
            ed.Row((1, 3, 2), 8, 1),
            ed.Row((1, 3, 2), 0, 0),
            ed.Row((1, 3, 2), 12, 0),
            ed.Row((1, 0xFFFFFFFF, 2), 8, 0),
            ed.Row((1, 3, 2), 255, 0),
        ):
            with self.assertRaises(ValueError):
                self.parse(ed.encode(self.data, False, {0: [self.rows[0], row, self.rows[2]]}))
        for value in (float('inf'), float('nan'), 4.0):
            rows = [r._replace(normals=((0.0, 0.0, value),) * 3) for r in self.rows]
            with self.assertRaises(ValueError):
                self.parse(ed.encode(self.data, False, {0: rows}))

    def test_no_guessing_and_no_ambiguous_diagonals(self):
        detached = self.rows[:2] + [ed.Row((4, 5, 6), 0)]
        self.assertEqual(self.parse(ed.encode(self.data, False, {0: detached}))[0], detached)
        self.vertices[4] = (0.00001, 0, 0)
        with self.assertRaises(ValueError):
            self.parse(self.meta)

    def test_repeated_corner_in_replayed_triangle(self):
        # Import visits MOD slot 1 first. Slot 0 gets a private coincident vertex.
        parts = {0: (self.vertices, [tri(0, 1, 2), tri(0, 0, 3)])}
        rows = [ed.Row((0, 1, 2), 8), ed.Row((3, 0, 4), 8)]
        data = ed.encode(self.data, False, {0: rows})
        self.assertEqual(ed.decode(data, self.data, False, parts)[0], rows)
        rows[1] = ed.Row((0, 3, 4), 8)
        with self.assertRaises(ValueError):
            ed.decode(ed.encode(self.data, False, {0: rows}), self.data, False, parts)
        self.vertices[4] = self.vertices[0]
        for face in (tri(0, 1, 2), tri(5, 1, 0), dict(tri(2, 1, 0), material=1)):
            self.faces[1] = face
            with self.assertRaises(ValueError):
                self.parse(self.meta)
        self.faces[1] = tri(2, 1, 0)
        self.faces[1]['corners'][0]['uv'] = (1, 0)
        with self.assertRaises(ValueError):
            self.parse(self.meta)
