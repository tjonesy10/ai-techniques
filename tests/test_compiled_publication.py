import tempfile
from pathlib import Path
import unittest
from runtime.compiled_publication import Checked,advance,canonical,connect,initialize,publish

class CompiledPublication(unittest.TestCase):
    def test_history_fence_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'fixture.db'
            db=connect(p);initialize(db,1)
            checked=Checked(canonical(dict(binding=dict(scope='A',depth=1,epoch=1,transform=0),request='r',score=1.,decision=1)))
            first=publish(db,checked)
            self.assertEqual(first[0],'first')
            self.assertTrue(advance(db,'B',1,1))
            self.assertEqual(publish(db,checked),('replay',first[1]))
            self.assertTrue(advance(db,'A',0,1))
            self.assertFalse(advance(db,'A',1,1))
            self.assertEqual(publish(db,checked),('stale',None))
            self.assertEqual(db.execute('SELECT count(*) FROM proposals').fetchone()[0],1)
            db.close()
    def test_unpublished_stale(self):
        with tempfile.TemporaryDirectory() as d:
            db=connect(Path(d)/'fixture.db');initialize(db,2)
            checked=Checked(canonical(dict(binding=dict(scope='A',depth=2,epoch=1,transform=0),request='x')))
            advance(db,'A',1,1)
            self.assertEqual(publish(db,checked),('stale',None))
            self.assertEqual(db.execute('SELECT count(*) FROM proposals').fetchone()[0],0)
            db.close()
