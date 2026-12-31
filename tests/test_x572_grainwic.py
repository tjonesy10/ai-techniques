import unittest
from tools import x572_grainwic as m

class TestGrainwic(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(m.controls(),6)
    def test_symmetry_and_linked_components(self):
        def p(i,w,a,b):
            return m.project('fine_grained',i,dict(word=w,sentence1=a,sentence2=b))
        r=[p(0,'bank','one','two'),p(1,'bank','three','four'),
           p(2,'seal','three','five'),p(3,'seal','five','three'),
           p(4,'chair','six','seven')]
        a=m.summarize({},r,[]);b=m.summarize({},list(reversed(r)),[])
        self.assertEqual(a,b)
        self.assertEqual(a['all']['groups'],2)
        self.assertEqual(a['all']['rows'],4)
        self.assertEqual(len(a['duplicates']),1)
