import copy
import json
import unittest
from pathlib import Path
from tools.audit_x590 import audit

class Qualification(unittest.TestCase):
    def setUp(self):
        self.args = [json.loads(Path(p).read_text()) for p in (
            'runs/X588-dev-001/manifest.json', 'runs/X589-dev-001/manifest.json',
            'runs/X590-dev-001/projection.json', 'runs/X590-dev-001/review.json')]
    def test_review(self):
        self.assertFalse(audit(*self.args)['coverage_gate'])
        self.assertEqual(audit(*self.args)['admitted_rows'], 0)
    def test_mutations(self):
        for mut in (
            lambda a: a[2][0].update(index=12),
            lambda a: a[2][0].update(doi=a[2][1]['doi']),
            lambda a: a[3][0]['rows'][0].pop('outcome'),
            lambda a: a[3][0]['rows'][0].update(disposition='admit'),
            lambda a: a[3][0].update(rights=True),
            lambda a: a[3][0]['rows'][0].update(data_identity=True),
            lambda a: a[3][0].update(ids=[14]),
            lambda a: a[3][0]['rows'][0].update(contrast=''),
        ):
            a = copy.deepcopy(self.args); mut(a)
            with self.assertRaises((AssertionError, KeyError)):
                audit(*a)
