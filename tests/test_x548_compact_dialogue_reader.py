import unittest
from types import SimpleNamespace
from tools.x347_neural_span_transfer import span
from tools.x548_compact_dialogue_reader import independent

class CompactDialogueReader(unittest.TestCase):
    def test_independent_coordinate_decoding(self):
        text="  one two one  "
        e=SimpleNamespace(ids=list(range(5)),sequence_ids=[None,1,1,1,None],
                          offsets=[(0,0),(0,5),(5,9),(9,15),(0,0)])
        start=[0,1,1,4,0];end=[0,1,1,5,0]
        a,b,i,j,s,n=span(e,start,end,text)
        self.assertEqual((a,b,s-n),independent(e,start,end,text))
        self.assertEqual(text[a:b],"one")
        self.assertEqual(a,10)
    def test_earliest_tie_and_null(self):
        text="ab cd"
        e=SimpleNamespace(ids=list(range(4)),sequence_ids=[None,1,1,None],
                          offsets=[(0,0),(0,2),(3,5),(0,0)])
        start=[10,1,1,0];end=[10,1,1,0]
        self.assertEqual(independent(e,start,end,text),(0,2,-18))
