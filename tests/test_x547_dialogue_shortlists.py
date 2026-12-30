import unittest
from tools.x547_dialogue_shortlists import ARMS, windows, propose, covered, qualifies

class DialogueShortlists(unittest.TestCase):
    def test_windows_align_terminal_and_bound(self):
        for n in (384,385,576,577,1000):
            w=windows("a"*n)
            self.assertEqual(w[-1][1],n)
            self.assertTrue(all(b-a==384 for a,b in w))
            self.assertTrue(covered((0,n),w))
    def test_first_turn_identical_and_bounded(self):
        text="wolves howl at night. "*150+"whales swim in the ocean. "*50
        p=[propose(text,["What do whales do?","When?"],arm) for arm in ARMS]
        self.assertEqual(len({x[0] for x in p}),1)
        self.assertTrue(all(sum(b-a for a,b in w)<=1152 for x in p for w in x))
    def test_union_not_gap(self):
        self.assertTrue(covered((5,20),[(0,10),(9,23)]))
        self.assertFalse(covered((5,20),[(0,10),(11,23)]))
    def test_exact_coordinate(self):
        text="one two one CANNOTANSWER"
        a={"answer_start":8,"text":"one"}
        self.assertEqual(qualifies(text,{"answers":[a],"orig_answer":a}),("positive",(8,11,"one")))
        self.assertEqual(qualifies(text,{"answers":[a],"orig_answer":{"answer_start":0,"text":"one"}}),("unsupported",None))
