import unittest
from runtime.wsp_hidden import Bank,Machine,distinguishing_word,words

class TestHidden(unittest.TestCase):
    def test_renamed_and_different_states(self):
        a=Machine(((1,0),(0,1),(2,2)),(0,1,1))
        b=Machine(((2,0),(1,1),(0,2)),(0,0,1))
        self.assertIsNone(distinguishing_word(a,b))
        c=Machine(((0,0),),(0,))
        self.assertEqual(distinguishing_word(a,c),(0,))
        self.assertEqual(a.trace((0,1,0)),(0,1,1,0))
    def test_invalid(self):
        with self.assertRaises(ValueError):Machine(((0,1),),(0,))
        with self.assertRaises(ValueError):Machine(((0,0),),(True,))
        with self.assertRaises(ValueError):Machine(((0,0),),(0,)).trace((2,))
    def test_bank_and_observation(self):
        bank=Bank.build()
        self.assertEqual(len(words(5)),63)
        self.assertEqual(bank.total,5832)
        universe=bank.initial()
        q=bank.active(universe,[])
        self.assertEqual(q,0)
        ids=bank.filter(universe,q,1)
        self.assertTrue(all(bank.machines[i].outputs[0]==1 for i in ids))
        self.assertEqual(bank.consensus(ids,()),(1,))
        with self.assertRaises(ValueError):bank.filter(ids,q,False)

if __name__=='__main__':unittest.main()
