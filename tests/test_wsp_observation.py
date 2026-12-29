import unittest
from runtime.wsp_observation import digest,resolve

class ObservationTests(unittest.TestCase):
    def test_exact(self):
        for label,y in [('zero',{0}),('one',{1}),('unresolved',{0,1})]:
            t=f'Observation 12 revision 2: {label}.'
            self.assertEqual(resolve(12,t,{12:digest(t)}),y)
    def test_binding(self):
        t='Observation 12 revision 2: zero.'
        for bad in ['Observation 13 revision 2: zero.','Observation 12 revision 1: zero.','Observation 12 revision 2: maybe.']:
            self.assertIsNone(resolve(12,bad,{12:digest(bad)}))
        self.assertIsNone(resolve(12,t+' ',{12:digest(t)}))
        self.assertIsNone(resolve(12,t,{}))
        self.assertIsNone(resolve(12,None,{12:digest(t)}))

if __name__=='__main__': unittest.main()
