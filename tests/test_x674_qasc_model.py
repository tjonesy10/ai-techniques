import unittest
from tools import x674_qasc_model as m


class QascEightChoiceTests(unittest.TestCase):
    def setUp(self):
        self.views = {"row-both-0": {"order": list(range(8))},
                      "row-both-1": {"order": list(reversed(range(8)))}}
        self.line = "row-both-0\t25\t48\tH\t0.5\t0.2\t0\t1\t2\t3\t4\t5\t6\t7\t8"
        self.rev = "row-both-1\t25\t41\tA\t0.5\t0.2\t7\t6\t5\t4\t3\t2\t1\t0\t8"
        self.raw = "LOAD\t1\t1\n" + self.line + "\n" + self.rev + "\n"

    def test_reverse_maps_same_option(self):
        self.assertEqual(m.parse(self.raw, self.views), {"row-both-0": 7, "row-both-1": 7})

    def test_wrong_label(self):
        with self.assertRaises(ValueError):
            m.parse(self.raw.replace("\tH\t", "\tA\t"), self.views)

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            m.parse(self.raw.replace("\t7\t8", "\tNaN\t8"), self.views)

    def test_missing_and_duplicate(self):
        for raw in ("LOAD\t1\t1\n"+self.line, self.raw+self.line+"\n"):
            with self.assertRaises(ValueError):
                m.parse(raw, self.views)

    def test_oversize(self):
        with self.assertRaises(ValueError):
            m.parse(self.raw.replace("\t25\t", "\t1025\t"), self.views)

    def test_hold_when_disagree(self):
        sel=[{"id":"x"}]
        pred={"x-both-0":3,"x-both-1":3,"x-none-0":2,"x-none-1":4}
        self.assertEqual(m.merge(pred,sel),{"x":{"both":3,"none":None}})


if __name__=="__main__":
    unittest.main()
