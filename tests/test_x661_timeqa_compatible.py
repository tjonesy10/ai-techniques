import unittest
from tools.x661_timeqa_compatible import shape,audit
from tests.test_x660_timeqa_alignment import TestAlignment

class TestCompatible(unittest.TestCase):
    def test_shapes(self):
        for r,s in [({},'missing'),({'targets':None},'not-list'),({'targets':[]},'empty-list'),({'targets':[1]},'non-string-member'),({'targets':[' ']},'empty-normalized-member'),({'targets':['a']},'compatible')]:
            self.assertEqual(shape(r),s)
    def test_incompatible(self):
        p,b,r=TestAlignment().fixture()
        r['easy'][0]['targets']=['']
        out=audit(p,b,r)
        self.assertEqual(out['classes'],{'incompatible-hold':1})
        self.assertNotIn('target_hashes',out['rows'][0])
    def test_compatible(self):
        p,b,r=TestAlignment().fixture()
        self.assertEqual(audit(p,b,r)['classes'],{'aligned':1})
    def test_incompatible_binding(self):
        p,b,r=TestAlignment().fixture()
        r['easy'][0]['targets']=[]
        b[0]['support_sentence_sha256']=['bad']
        with self.assertRaises(ValueError): audit(p,b,r)
