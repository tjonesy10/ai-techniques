import unittest
from runtime.wsp_induction import Evidence, first_blocked, probe_active

class InductionTests(unittest.TestCase):
    def test_conflict_and_confirmation(self):
        e=Evidence(3,2,((0,0,1),(0,0,2),(0,0,2),(1,1,2)))
        self.assertEqual(e.table(),((3,3),(3,2),(3,3)))
        self.assertEqual(first_blocked(e.table(),(0,1)),(0,0))
        self.assertEqual(probe_active(e,[(0,1),(0,),(1,)]),(0,0))
        new=e.confirm((0,0),1)
        self.assertEqual(new.table()[0][0],1)
        self.assertEqual(e.table()[0][0],3)
        self.assertEqual(new.program().table[-1],(3,3))
        for cell in ((0,0),(1,1),(9,0)):
            with self.assertRaises(ValueError):new.confirm(cell,1)

    def test_invalid_and_unprovable_singleton(self):
        for rows in (((0,0,True),),((0,2,1),),((0,0,3),)):
            with self.assertRaises(ValueError):Evidence(3,2,rows)
        with self.assertRaises(ValueError):Evidence(3,2,(),((0,0,1),(0,0,2)))
        # This could be false in the real world; a singleton observation alone cannot prove truth.
        e=Evidence(3,2,((0,0,2),))
        self.assertEqual(e.table()[0][0],2)
        self.assertNotEqual(e.table()[0][0],1)
