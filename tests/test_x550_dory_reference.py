import unittest
from tools.x550_dory_reference import prompt,mapped,correct,parse,metrics

class ReferenceTests(unittest.TestCase):
    def test_swaps_preserve_source_and_coordinate(self):
        t='Éva saw Jo. She waved.'
        r=dict(id='x',text=t,p=t.index('She'),pron='She',candidates=((0,'Éva'),(t.index('Jo'),'Jo')),gold={0})
        a,ca=prompt(r,False);b,cb=prompt(r,True)
        self.assertIn('[A]Éva[/A]',a);self.assertIn('[B]Éva[/B]',b)
        self.assertIn('[P]She[/P]',a);self.assertIn('[P]She[/P]',b)
        self.assertEqual(mapped('A',ca),mapped('B',cb))
        ix=[('x-0',r,0,a,ca),('x-1',r,1,b,cb)]
        self.assertEqual(metrics(ix,{'x-0':'A','x-1':'B'})['both_correct'],1)
        self.assertEqual(metrics(ix,{'x-0':'A','x-1':'A'})['both_correct'],0)
    def test_output_gate(self):
        self.assertEqual(parse('{"reference":"neither"}','brace'),'neither')
        self.assertFalse(correct('hold',set()))
        self.assertTrue(correct('neither',set()))
        self.assertIsNone(parse('{"reference":"A"}','cap'))
        self.assertIsNone(parse('{"reference":"A","x":0}','brace'))
        self.assertIsNone(parse('{"reference":"X"}','brace'))

if __name__=='__main__':unittest.main()
