import unittest
from tools.x658_timeqa_panel import select

class PanelTest(unittest.TestCase):
    def rows(self):
        return [(str(i),f"{i*2:08x}",str(i),100,10,True) for i in range(16)]
    def choose(self, e,h):
        return select({"easy":e,"hard":h},{"easy":{r[0]:["1999"] for r in e},"hard":{r[0]:["1999"] for r in h}})
    def test_unique(self):
        r=self.choose(self.rows(),self.rows())
        self.assertEqual(r["counts"],{"easy":6,"hard":6})
        self.assertEqual(len({s["document_sha256"] for s in r["rows"]}),12)
    def test_order(self):
        self.assertEqual(self.choose(self.rows(),self.rows()),self.choose(self.rows()[::-1],self.rows()[::-1]))
    def test_bounds(self):
        bad=[("a","00000000","q",1201,10,True),("b","00000002","q",100,41,True),("c","00000004","q",100,10,False),("d","00000001","q",100,10,True)]
        self.assertEqual(self.choose(bad,bad)["counts"],{"easy":0,"hard":0})
    def test_shortfall(self):
        self.assertEqual(self.choose(self.rows()[:2],self.rows()[:2])["counts"],{"easy":2,"hard":0})
