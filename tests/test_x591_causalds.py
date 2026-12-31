import copy
import json
from pathlib import Path
import unittest
from tools.audit_x591 import audit
from tools.x591_causalds import strict_json,receipt

class TestSourceBoundary(unittest.TestCase):
    def setUp(self):
        self.manifest=json.loads(Path('runs/X591-dev-001/manifest.json').read_text())
    def test_manifest(self):
        self.assertEqual(audit(self.manifest)['receipts'],24)
    def test_mutations(self):
        for mutate in (
            lambda m:m['receipts'][0].update(path=m['receipts'][0]['path'].replace('/scenes/','/scenes_private/')),
            lambda m:m['receipts'][0].update(path=m['receipts'][1]['path']),
            lambda m:m['receipts'].pop(),
            lambda m:m['receipts'][0].update(sha='f'*40),
            lambda m:next(g for g in m['groups'] if g['cohort']=='reserve').update(cohort='qualification'),
            lambda m:m['receipts'][0].update(shape={'fake':'str'}),
            lambda m:m['rows'].append(m['rows'][0]),
        ):
            a=copy.deepcopy(self.manifest);mutate(a)
            with self.assertRaises((AssertionError,KeyError)):audit(a)
    def test_payload_rejection(self):
        with self.assertRaises(ValueError):strict_json(b'{"a":1,"a":2}')
        with self.assertRaises(ValueError):receipt(self.manifest['receipts'][0],b'invalid')
        with self.assertRaises(ValueError):receipt({'path':'data/benchmark/main/scenes_private/scene_000007/ground_truth.json'},b'{}')
