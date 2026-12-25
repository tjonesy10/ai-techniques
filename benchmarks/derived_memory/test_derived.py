import unittest
from derived_memory import DerivedMemory,View,digest
class TestDerived(unittest.TestCase):
    def test_phantom_insert(self):
        for p in ("global","scan","indexed"):
            m=DerivedMemory({1:(0,3,0)},[View(1,"sum")],p)
            self.assertEqual(m.read(0)["answer"],digest(None))
            m.apply([(2,None,(1,8,0))])
            self.assertEqual(m.read(0)["answer"],digest(8))
    def test_count_and_metadata(self):
        m=DerivedMemory({1:(0,3,0)},[View(0,"count"),View(0,"sum")],"indexed")
        m.read(0);m.read(1);m.apply([(1,(0,3,0),(0,4,0))])
        self.assertTrue(m.read(0)["hit"]);self.assertFalse(m.read(1)["hit"])
        m.apply([(1,(0,4,0),(0,4,1))])
        self.assertTrue(m.read(1)["hit"])
    def test_bad_batch(self):
        m=DerivedMemory({1:(0,3,0)},[View(0,"sum")],"indexed")
        m.read(0)
        with self.assertRaises(ValueError):m.apply([(1,(0,3,0),(0,4,0)),(1,(0,3,0),None)])
        self.assertEqual(m.revision,0);self.assertEqual(m.read(0)["answer"],digest(3))
    def test_move(self):
        m=DerivedMemory({1:(0,3,0)},[View(0,"count"),View(1,"sum"),View(None,"sum")],"indexed")
        for i in range(3):m.read(i)
        m.apply([(1,(0,3,0),(1,3,0))])
        self.assertEqual(m.read(0)["answer"],digest(0));self.assertEqual(m.read(1)["answer"],digest(3))
        self.assertTrue(m.read(2)["hit"])
if __name__=="__main__":unittest.main()
