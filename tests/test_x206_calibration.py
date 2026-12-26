import unittest
from tools.x206_build import select,make_pairs,pack
from tools.x206_audit import calibration_expected

class TinyTokenizer:
    def encode(self,a,b):
        class Enc:pass
        o=Enc();o.ids=[2]+[sum(map(ord,s))%97 for s in (a+' '+b).split()]+[3];return o

class CalibrationTest(unittest.TestCase):
    def test_disjoint_and_audited(self):
        train=[dict(id=i,claim=f'question {i}',cited_doc_ids=[1,i+10]) for i in range(40)]
        dev=[dict(id=0,claim='question 0'),dict(id=99,claim='  QUESTION   1 ')]
        docs={i:dict(abstract=['alpha','  ','beta','gamma','delta']) for i in range(1,60)}
        parent=[dict(doc_id=1),dict(doc_id=12)]
        chosen,n,f=select(train,dev,docs,parent)
        self.assertEqual(n,37);self.assertEqual(f,2)
        self.assertFalse({0,1,2}&{v[1] for v in chosen})
        tok=TinyTokenizer();tokens,rows=make_pairs(chosen,docs,tok);batches=pack(tokens)
        independent=calibration_expected(train,dev,docs,parent,tok)
        self.assertEqual(independent['rows'],rows)
        self.assertEqual(len(batches),12)
        self.assertEqual(independent['eligible'],37)
        self.assertEqual(independent['dispatch'][0]['shape'],list(batches[0]['input_ids'].shape))
        self.assertTrue(all(((x['input_ids']==1)|(x['attention_mask']==1)).all() for x in batches))
