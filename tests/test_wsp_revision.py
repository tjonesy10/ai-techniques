import unittest
from runtime.wsp_revision import Receipt,Certificate,trusted,admissible
class RevisionTests(unittest.TestCase):
    def test_revision_binding(self):
        r=Receipt(2,2,0);m={2:(2,r.digest())}
        self.assertTrue(trusted(r,m))
        for x in [Receipt(2,1,0),Receipt(2,2,1),Receipt(3,2,0),Receipt(2,2,False)]:
            self.assertFalse(trusted(x,m))
    def test_gate(self):
        c=Certificate(2,'a')
        self.assertTrue(admissible(c,2,'a',True,True))
        for e,h,b,u in [(1,'a',True,True),(2,'b',True,True),(2,'a',False,True),(2,'a',True,False),(2,'a',1,True)]:
            self.assertFalse(admissible(c,e,h,b,u))
if __name__=='__main__':unittest.main()
