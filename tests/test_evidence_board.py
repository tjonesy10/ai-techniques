"""Boundary tests for the reusable local evidence authority."""
import tempfile
import unittest
from pathlib import Path
from runtime import evidence_board as board

class EvidenceBoardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'board.db';board.initialize(self.path)
        self.s={'case':'c','goal':1,'revision':1,'expected':'a'*64}
        self.review=dict(op='review',**self.s,stage=1,verdict=1,reviewer='trusted')
        self.pub=dict(op='publish',**self.s)
    def do(self,i,e):
        return board.dispatch(self.path,i,e)['outcome']
    def observe(self,scope=None,observed='a'*64,i='observe'):
        return self.do(i,dict(op='observe',**(scope or self.s),claim='c'*64,observed=observed))
    def budget(self,cap=1):
        return self.do('budget',{'op':'budget','stage':1,'cap':cap})
    def test_source_recovery_and_request_idempotent(self):
        self.assertEqual(self.observe(observed=None),'observed-unavailable')
        r=dict(op='request',**self.s)
        self.assertEqual(self.do('request',r),'requested')
        self.assertEqual(self.do('request-new',r),'already-requested')
        self.assertEqual(self.do('review',self.review),'unavailable')
        self.assertEqual(self.observe(i='recovery'),'observed-verified')
        self.assertEqual(self.do('request-newer',r),'not-needed')
        self.assertEqual(self.observe(i='late-corrupt',observed='b'*64),'verified-source-protected')
    def test_proposal_never_authorizes(self):
        self.observe();p=dict(op='propose',**self.s,model='b'*64,receipt='c'*64,verdict=1,confidence=.99)
        self.assertEqual(self.do('proposal',p),'proposed')
        self.assertEqual(self.do('publish',self.pub),'unreviewed')
    def test_review_budget_and_immutable_receipts(self):
        self.observe();self.budget()
        self.assertEqual(self.do('review',self.review),'reviewed')
        self.assertEqual(self.do('review2',self.review),'already-reviewed')
        self.assertEqual(self.do('review',self.review|{'verdict':0}),'event-conflict')
        self.assertEqual(self.do('pub',self.pub),'published')
        self.assertEqual(self.do('pub2',self.pub),'already-published')
        self.assertEqual(board.dump(self.path)['stages'],[[1,1,1]])
        self.assertEqual(len(board.dump(self.path)['publications']),1)
    def test_new_goal_and_revision_invalidates_current_release(self):
        self.observe();self.budget();self.do('review',self.review);self.do('pub',self.pub)
        scope=self.s|{'goal':2,'revision':2,'expected':'b'*64}
        self.observe(scope,'b'*64,'new')
        self.assertEqual(self.do('old-review',self.review),'stale')
        self.assertEqual(self.do('old-pub',self.pub),'stale')
        self.assertEqual(self.do('pub',self.pub),'published') # historical acknowledgment only
        self.assertEqual(board.projection(self.path)[0][-1],'unreviewed')
        self.assertEqual(len(board.dump(self.path)['publications']),1)
    def test_nei_is_not_source_unavailable(self):
        self.observe();self.budget()
        self.assertEqual(self.do('review',self.review|{'verdict':2}),'reviewed')
        self.assertEqual(self.do('publish',self.pub),'insufficient')
        self.assertEqual(board.projection(self.path)[0][-1],'insufficient')
        self.assertEqual(board.dump(self.path)['requests'],[])
    def test_budget_and_wrong_scope(self):
        self.observe();self.budget(0)
        self.assertEqual(self.do('review',self.review),'budget-exhausted')
        self.assertEqual(self.do('review-other-source',self.review|{'expected':'b'*64}),'scope-conflict')
        self.assertEqual(self.observe(self.s|{'expected':'b'*64},'b'*64,'wrong'),'scope-conflict')
        self.assertEqual(self.do('pub',self.pub),'unreviewed')
