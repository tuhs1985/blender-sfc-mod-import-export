import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'addon/io_scene_sfc_mod'))
import material_pack as pack


class PackTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base = self.root / 'Assets/Models/FCA/deck.bmp'
        self.base.parent.mkdir(parents=True)
        self.base.write_bytes(b'classic')
        self.hd = self.root / 'art.png'
        self.hd.write_bytes(b'hd')
        self.rough = self.root / 'map.png'
        self.rough.write_bytes(b'gray')
        self.folder = self.root / 'mods/test'
        self.key = 'assets/models/fca/deck.bmp'
        self.rows = [pack.Binding(self.key, self.base, 'image', self.hd),
                     pack.Binding(self.key, self.base, 'roughness', self.rough)]

    def probe(self, path, gray):
        return (4, 4) if path == self.base else (8, 8)

    def build(self):
        return pack.build(self.folder, '1', self.rows, self.probe)

    def test_shared_and_staged(self):
        self.assertEqual(pack.target(self.base, ''), self.key)
        self.assertEqual(pack.target(Path('deck.bmp'), 'FCA'), self.key)
        self.rows.append(self.rows[0])
        outputs = self.build()
        self.folder.mkdir(parents=True)
        for path, data in outputs.items():
            path.write_bytes(data)
        doc = json.loads(outputs[self.folder/'mod.json'])
        self.assertEqual(doc['schema'], 'sfc.ue.material-mod.v1')
        self.assertEqual(len(doc['overrides']), 2)
        self.assertEqual(doc['overrides'][0]['source'], hashlib.sha256(b'classic').hexdigest())
        matches = pack.read_manifest(self.folder/'mod.json')
        self.assertEqual(matches[self.key, 'image'][1].read_bytes(), b'hd')
        self.assertEqual(list(self.build()), [self.folder/'mod.json'])
        matches[self.key, 'image'][1].write_bytes(b'changed')
        with self.assertRaises(ValueError):
            pack.read_manifest(self.folder/'mod.json')

    def test_conflict(self):
        self.rows.append(pack.Binding(self.key, self.base, 'image', self.rough))
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            self.build()

    def test_wrong_size(self):
        self.rows.pop(0)
        with self.assertRaisesRegex(ValueError, 'dimensions'):
            self.build()

    def test_bad_paths(self):
        for name in ('../a', 'x/../y', 'CON', 'c:/x', '//host', 'x:y', 'a\\..\\b', 'foo.'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                pack.relative(name)
        for name in ('../test', 'a/b', 'CON', '', 'abc.'):
            with self.assertRaises(ValueError):
                pack.pack_folder(self.root, name)

    def test_reject_bad_manifests(self):
        doc = json.loads(self.build()[self.folder/'mod.json'])
        for field, value in [('file','../art.png'), ('kind','normal'), ('source','x'),
                             ('target','not/models/test.bmp')]:
            bad = dict(doc, overrides=[dict(doc['overrides'][0], **{field:value})])
            path = self.root/'mod.json'
            path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):
                pack.read_manifest(path)

    def test_missing_duplicate_and_malformed(self):
        path = self.root / 'mod.json'
        path.write_bytes(b'{')
        with self.assertRaises(ValueError):
            pack.read_manifest(path)
        doc = json.loads(self.build()[self.folder/'mod.json'])
        entry = dict(doc['overrides'][0], file=self.hd.name)
        for rows in ([entry, entry], [dict(entry, file='missing.png')], [dict(entry, sha256='0'*64)]):
            path.write_text(json.dumps(dict(doc, overrides=rows)))
            with self.assertRaises(ValueError):
                pack.read_manifest(path)

    def test_changed_source_and_safe_staging(self):
        self.rows[0] = self.rows[0]._replace(expected_source='0'*64)
        with self.assertRaisesRegex(ValueError, 'source changed'):
            self.build()
        self.assertFalse(self.folder.exists())
        self.rows[0] = self.rows[0]._replace(expected_source='')
        self.folder.mkdir(parents=True)
        staged = self.folder / 'existing.png'
        staged.write_bytes(self.hd.read_bytes())
        self.rows[0] = self.rows[0]._replace(replacement=staged)
        plan = self.build()
        self.assertNotIn(staged, plan)
        self.assertEqual(list(plan)[-1], self.folder / 'mod.json')

    def test_shared_classic_image_has_both_roles(self):
        self.rows.append(self.rows[0]._replace(target=self.key.upper()))
        doc = json.loads(self.build()[self.folder/'mod.json'])
        self.assertEqual([row['kind'] for row in doc['overrides']], ['image', 'roughness'])
