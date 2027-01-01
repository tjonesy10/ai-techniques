import unittest
from pathlib import Path
from tools.x605_bindings import MANIFEST,IDS,hypotheses,run
from tools.x599_inputs import sha

class TestX605(unittest.TestCase):
    def test_scope(self):
        p=Path(__file__).resolve().parents[1]/'runs/X604-dev-001/manifest.json'
        self.assertEqual(sha(p.read_bytes()),MANIFEST)
        self.assertEqual(tuple(hypotheses()),IDS)
        with self.assertRaisesRegex(ValueError,'manifest identity'):
            run(p.read_bytes()+b' ',Path('/nonexistent'))
    def test_receipt_authority(self):
        for proposal in hypotheses().values():
            self.assertEqual(proposal['operational'],'HOLD')
