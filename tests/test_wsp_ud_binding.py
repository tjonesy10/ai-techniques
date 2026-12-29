import tempfile
from pathlib import Path
import unittest
from tools.x478_ud_binding import sentences, candidate_slots, predict, targets

SAMPLE = """# sent_id = sample
1\tI\tI\tPRON\t_\t_\t2\tnsubj\t2:nsubj\t_
2\tasked\task\tVERB\t_\t_\t0\troot\t0:root\t_
3\ther\tshe\tPRON\t_\t_\t2\tobj\t2:obj|5:nsubj:xsubj\t_
4\tto\tto\tPART\t_\t_\t5\tmark\t5:mark\t_
5\tleave\tleave\tVERB\t_\t_\t2\txcomp\t2:xcomp\t_

"""
class Binding(unittest.TestCase):
    def test_source_gold_isolated(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            a.write_text(SAMPLE)
            b.write_text(SAMPLE.replace("2:obj|5:nsubj:xsubj","2:obj").replace("2:nsubj\t_","2:nsubj|5:nsubj:xsubj\t_"))
            k,x,g=next(sentences(a)); j,y,h=next(sentences(b))
            self.assertEqual(k,j)
            self.assertEqual(x,y)
            self.assertEqual(targets(g,5),[3])
            self.assertEqual(targets(h,5),[1])
            self.assertEqual(predict(x,5,{},{}),predict(y,5,{},{}))
            self.assertEqual(candidate_slots(x,5)["obj"],[3])
            self.assertEqual(predict(x,5,{},{} )[1]["subject"],1)
            self.assertEqual(predict(x,5,{},{} )[1]["object_first"],3)
    def test_multi_and_absent(self):
        self.assertEqual(targets({1:"5:nsubj:xsubj",3:"5:nsubj:xsubj"},5),[1,3])
        self.assertEqual(targets({1:"5:nsubj"},5),[])
if __name__=="__main__": unittest.main()
