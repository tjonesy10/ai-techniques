import tempfile
import unittest
from pathlib import Path
from runtime import async_review as ar
from runtime import evidence_board as board

class AsyncReviewTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup)
        self.db=Path(d.name)/'board.db';ar.initialize(self.db)
        self.scope=dict(case='c',goal=1,revision=1,expected='a'*64)
        self.do('obs',dict(op='observe',**self.scope,claim='b'*64,observed='a'*64))
        self.do('cfg',dict(op='configure',stage=1,cap=2,required=2))
        self.a=dict(op='assign',**self.scope,ticket='A',group='A')
        self.b=dict(op='assign',**self.scope,ticket='B',group='B')
    def do(self,i,e):return ar.dispatch(self.db,i,e)['outcome']
    def vote(self,e,v,i):return self.do(i,e|{'op':'result','verdict':v})
    def test_unanimous_review_and_duplicate_assign(self):
        self.assertEqual(self.do('a',self.a),'assigned')
        self.assertEqual(self.do('a2',self.a|{'ticket':'different'}),'already-assigned')
        self.assertEqual(self.do('b',self.b),'assigned')
        self.assertEqual(self.vote(self.a,1,'va'),'awaiting-agreement')
        self.assertEqual(self.vote(self.b,1,'vb'),'published')
        self.assertEqual(self.vote(self.b,0,'bad'),'result-conflict')
        self.assertEqual(ar.snapshot(self.db)['dispatch_budget'],[[1,2,2,2]])
        self.assertEqual(len(ar.snapshot(self.db)['publications']),1)
    def test_disagree_is_not_authority(self):
        self.do('a',self.a);self.do('b',self.b)
        self.assertEqual(self.vote(self.a,1,'va'),'awaiting-agreement')
        self.assertEqual(self.vote(self.b,0,'vb'),'disagreement')
        self.assertEqual(board.projection(self.db)[0][-1],'unreviewed')
        self.assertEqual(self.do('direct',dict(op='publish',**self.scope)),'invalid-op')
    def test_stale_result_charged_no_publication(self):
        self.do('a',self.a);self.do('b',self.b);self.vote(self.a,1,'va')
        new=self.scope|{'revision':2,'goal':2}
        self.do('new',dict(op='observe',**new,claim='b'*64,observed='a'*64))
        self.assertEqual(self.vote(self.b,1,'vb'),'stale-result')
        self.assertEqual(ar.snapshot(self.db)['dispatch_budget'],[[1,2,2,2]])
        self.assertEqual(ar.snapshot(self.db)['publications'],[])
    def test_wrong_ticket_scope(self):
        self.do('a',self.a)
        self.assertEqual(self.vote(self.a|{'expected':'0'*64},1,'wrong'),'ticket-conflict')
        self.assertEqual(ar.snapshot(self.db)['tickets'][0][-2],'pending')
