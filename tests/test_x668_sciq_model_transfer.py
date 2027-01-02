import unittest
from tools.x668_sciq_model_transfer import merged

class TestMerge(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(row=i,literal=[1] if i<42 else []) for i in range(48)]
        self.views=[dict(id=f"{i}-{j}") for i in range(48) for j in range(2)]
        self.pred={v["id"]:dict(option=1) for v in self.views}
    def test_direct(self):
        self.assertEqual(set(merged(self.rows,self.views,self.pred,"direct").values()),{1})
    def test_disagree(self):
        self.pred["0-1"]["option"]=2
        self.assertIsNone(merged(self.rows,self.views,self.pred,"direct")["0"])
    def test_route(self):
        vs=self.views[84:];p={v["id"]:dict(option=3) for v in vs}
        out=merged(self.rows,vs,p,"routed")
        self.assertEqual(out["0"],1);self.assertEqual(out["47"],3)
    def test_missing(self):
        self.pred.pop("0-1")
        with self.assertRaises(ValueError):merged(self.rows,self.views,self.pred,"direct")
    def test_extra(self):
        self.pred["invalid"]=self.pred.pop("0-1")
        with self.assertRaises(ValueError):merged(self.rows,self.views,self.pred,"direct")
if __name__=="__main__":unittest.main()
