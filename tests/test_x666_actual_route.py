import unittest
from tools.x666_actual_route import select_views, merge


class TestRoute(unittest.TestCase):
    def setUp(self):
        self.ms=[];self.lines=[]
        for i in range(12):
            for j,order in enumerate(([0,1,2,3],[3,2,1,0])):
                pid=f"{i}-{j}"
                self.ms.append(dict(row=i,id=pid,order=order,literal=[0] if i<6 else [0,1]))
                self.lines.append(pid+"\t4\tprompt")

    def test_exact_batch(self):
        self.assertEqual(len(select_views(self.ms,self.lines,"direct")),24)
        sel=select_views(self.ms,self.lines,"routed")
        self.assertEqual(len(sel),12)
        self.assertTrue(sel[0].startswith("6-0\t"))

    def test_missing(self):
        with self.assertRaises(ValueError):select_views(self.ms,self.lines[:-1],"routed")

    def test_duplicate(self):
        self.ms[2]["row"]=self.ms[3]["row"]=0
        with self.assertRaises(ValueError):select_views(self.ms,self.lines,"routed")

    def test_wrong_manifest(self):
        self.lines[2]=self.lines[0]
        with self.assertRaises(ValueError):select_views(self.ms,self.lines,"routed")

    def test_merge_disagree_and_coverage(self):
        p={m["id"]:{"option":1} for m in self.ms[12:]}
        p["6-1"]["option"]=2
        r=merge(self.ms,p,"routed")
        self.assertEqual(r["0"],0);self.assertIsNone(r["6"]);self.assertEqual(r["7"],1)
        del p["6-0"]
        with self.assertRaises(ValueError):merge(self.ms,p,"routed")

    def test_routed_no_extra_predictions(self):
        p={m["id"]:{"option":1} for m in self.ms}
        with self.assertRaises(ValueError):merge(self.ms,p,"routed")
