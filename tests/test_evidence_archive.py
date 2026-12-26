import tempfile
import unittest
from pathlib import Path
from runtime import evidence_archive as arc
from runtime import async_review as auth
class ArchiveTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name);self.db=self.root/'a.db';arc.initialize(self.db)
        self.scope=dict(case='c',goal=1,revision=1,expected=arc.sha(b''))
    def test_empty_distinct_from_missing_and_replay(self):
        e=dict(op='observe',**self.scope)
        self.assertEqual(arc.dispatch(self.db,'missing',e,b'claim',None,'source')['outcome'],'observed-unavailable')
        self.assertEqual(arc.dispatch(self.db,'empty',e,b'claim',b'','source')['outcome'],'observed-verified')
        arc.replay(self.db,self.root/'replayed.db')
        self.assertEqual(auth.snapshot(self.db),auth.snapshot(self.root/'replayed.db'))
    def test_source_provenance_is_event_identity(self):
        e=dict(op='observe',**self.scope)
        self.assertEqual(arc.dispatch(self.db,'obs',e,b'claim',b'','source')['outcome'],'observed-verified')
        self.assertEqual(arc.dispatch(self.db,'obs',e,b'claim',b'','another')['outcome'],'event-conflict')
        self.assertEqual(len(arc.archive_manifest(self.db)['journal']),2)
