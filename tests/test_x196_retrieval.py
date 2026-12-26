import unittest
from tools.x196_run import Index,top_docs,sentences
from tools.x196_audit import scan_index,independent_docs,independent_sent,complete,compare

class Retrieval(unittest.TestCase):
    def test_independent_equivalence(self):
        docs={1:dict(title='alpha beta',abstract=['alpha repeats alpha','beta gamma','gamma delta']),2:dict(title='delta',abstract=['delta gamma','none']),3:dict(title='alpha',abstract=['beta alpha'])}
        full={i:r['title']+' '+' '.join(r['abstract']) for i,r in docs.items()};title={i:r['title'] for i,r in docs.items()};q='alpha gamma delta'
        a=top_docs(q,Index(full),Index(title));b=independent_docs(q,scan_index(full),scan_index(title))
        x=dict(id=1,docs=a,sentences={str(i):sentences(q,r) for i,r in docs.items()},known_source={})
        y=dict(id=1,docs=b,sentences={str(i):independent_sent(q,r) for i,r in docs.items()},known_source={})
        compare(x,y)
    def test_complete_alternatives(self):
        rs=[dict(sentences=[0,2]),dict(sentences=[3])]
        self.assertFalse(complete(rs,{0}));self.assertTrue(complete(rs,{3}));self.assertTrue(complete(rs,{0,2}))
