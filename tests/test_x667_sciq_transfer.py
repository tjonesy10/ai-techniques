import unittest
from tools.x667_sciq_transfer import roster
from tools.x664_sciq import matches

def item(q,s,options=("cat","red dog","fish","bird")):
    return dict(question=q,support=s,correct_answer=options[0],distractor1=options[1],distractor2=options[2],distractor3=options[3])

class TestTransfer(unittest.TestCase):
    def setUp(self):
        self.rows=[item("dev","dev passage"),item("DEV!","new support"),item("other","dev passage"),item("novel1","a cat sat"),item("novel2","red dog ran"),item("novel3","the fish swam"),item("novel4","a bird flew")]
    def test_disjoint_natural(self):
        result,counts=roster(self.rows,[0],2)
        self.assertEqual({r["row"] for r in result},{3,4,5,6})
        self.assertEqual(counts["development_overlap"],3)
        self.assertEqual([r["cohort"] for r in result],["assessment"]*2+["diagnostic"]*2)
    def test_label_permutation(self):
        r,c=roster(self.rows,[0],2)
        for x in self.rows:x["correct_answer"],x["distractor1"]=x["distractor1"],x["correct_answer"]
        self.assertEqual((r,c),roster(self.rows,[0],2))
    def test_invalid_dev(self):
        for ids in ([0,0],[100],[-1]):
            with self.assertRaises(ValueError):roster(self.rows,ids,2)
    def test_duplicate_support(self):
        self.rows.append(item("brand new","A CAT SAT!"))
        r,c=roster(self.rows,[0],2)
        self.assertEqual(len(r),4);self.assertEqual(c["deduplicated"],1)
    def test_word_boundary(self):
        self.assertEqual(matches("cattle and red dogs",["cat","red dog","dogs"]),[2])
        self.assertEqual(matches("red, dog",["red dog","cat"]),[0])
    def test_insufficient(self):
        with self.assertRaises(ValueError):roster(self.rows,[0],4)
if __name__=="__main__":unittest.main()
