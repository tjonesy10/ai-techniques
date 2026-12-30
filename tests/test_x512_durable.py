import tempfile
import unittest
from pathlib import Path

from tools.x511_journal import fixture
from tools.x512_durable import setup, mutate, refresh, abrupt, state
from tools.x512_audit import reference

class DurableRefreshTests(unittest.TestCase):
    def test_committed_receipt_is_historical_not_current(self):
        seed=512001
        _, _, stages=fixture(seed)
        for arm in ('journal','dirty'):
            with self.subTest(arm=arm), tempfile.TemporaryDirectory() as d:
                path=Path(d)/'test.sqlite'
                setup(path,seed,arm)
                first=refresh(path,arm,seed,0)[0]
                mutate(path,stages[1])
                prior=refresh(path,arm,seed,0)
                self.assertTrue(prior[3])
                self.assertEqual(first,prior[0])
                current=refresh(path,arm,seed,1)
                self.assertFalse(current[3])
                self.assertNotEqual([r[5:] for r in first],[r[5:] for r in current[0]])
                self.assertEqual(current[0],list(reference(seed))[1][0])
    def test_exit_after_ack_does_not_erase_dirty_groups(self):
        seed=512002
        _, _, stages=fixture(seed)
        for arm in ('journal','dirty'):
            with self.subTest(arm=arm), tempfile.TemporaryDirectory() as d:
                path=Path(d)/'test.sqlite'
                setup(path,seed,arm)
                refresh(path,arm,seed,0)
                mutate(path,stages[1])
                before=state(path,arm)
                self.assertEqual(abrupt(path,arm,seed,1,'ack'),72)
                self.assertEqual(state(path,arm),before)
                self.assertEqual(refresh(path,arm,seed,1)[0],list(reference(seed))[1][0])
