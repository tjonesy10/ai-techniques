"""Contract tests for X106's independent evaluator (no neural runtime required)."""
import unittest

from tools.few_label_specialization_audit import fixtures,parse,support_ids

class FewLabelContract(unittest.TestCase):
    def test_groups_and_nested_support(self):
        f=fixtures()
        self.assertEqual(len(f['support']),200)
        self.assertEqual(len(f['test']),96)
        self.assertEqual(sum(v[1]=='X' and k.startswith('test:') for k,v in f['test'].items()),16)
        prev=[]
        for n in (10,25,50,100,200):
            s=support_ids(f,n)
            self.assertEqual(len(s),n)
            self.assertEqual(s[:len(prev)],prev)
            self.assertEqual({c:sum(f['support'][i][1]==c for i in s) for c in 'ABCDX'},{c:n//5 for c in 'ABCDX'})
            prev=s
    def test_shared_typed_gate(self):
        self.assertEqual(parse('B','Compare D0002 with D0001.'),('B',('D0002','D0001')))
        for text in ('Compare D0002 and D0002.','Compare D0002.','Compare D0002 and D0001 and D0003.','Compare D000222 and D0001.'):
            self.assertEqual(parse('B',text),('X',()))
        self.assertEqual(parse('A','Summarize D0001.'),('A',('D0001',)))
        self.assertEqual(parse('X','Summarize D0001.'),('X',()))
        self.assertEqual(parse('A','Summarize AD0001.'),('X',()))

if __name__=='__main__': unittest.main()
