import unittest
from tools.x533_regex_diverse_bank import controls, candidates, allocate, evaluate
from tools.x528_regex_semantic import compile_regex,signature

class TestDiverseBank(unittest.TestCase):
    def test_controls(self):
        self.assertTrue(all(controls()))
    def test_source_only_and_stable(self):
        dev=[(1,"start with 'a'","start with 'a'",'a.*'),
             (2,"end with 'b'","end with 'b'",'.*b'),
             (3,"contains 'c'","contains 'c'",'.*c.*')]
        q=[(4,0,"start with 'd'")]
        a,n=candidates(dev,q)
        b,m=candidates(dev,q,True)
        self.assertEqual((a,n),(b,m))
        pool,banks=allocate(a[0][2])
        self.assertTrue(pool)
        self.assertEqual(len(banks['rank10']),len(banks['diverse10']))
        self.assertEqual(banks['diverse10'][0],0)
        self.assertEqual(len({p[2] for p in pool}),len(pool))
        ref='d.*'
        result=evaluate(a,{4:(ref,signature(compile_regex(ref)))})
        self.assertEqual(result[1]['errors'],0)
        self.assertEqual(result[1]['replay_errors'],0)
        self.assertEqual(result[0]['0:rank10']['correct'],1)
    def test_empty(self):
        self.assertEqual(allocate([])[1],{'rank5':(),'rank10':(),'diverse10':()})
