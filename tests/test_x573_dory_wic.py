import tempfile
import unittest
from pathlib import Path
from tools.x573_dory_wic import prompt,lexical,read_raw

class DoryWiCTest(unittest.TestCase):
    def test_views(self):
        r={'word':'bank','sentence1':'The bank is open.','sentence2':'He sat on the bank.'}
        a,b=prompt(r,0),prompt(r,1)
        self.assertIn('Sentence 1: The bank is open.',a)
        self.assertIn('Sentence 1: He sat on the bank.',b)
        self.assertIn('A: Same meaning.',a)
        self.assertIn('A: Different meaning.',b)
        self.assertEqual(lexical(r),lexical(dict(r,sentence1=r['sentence2'],sentence2=r['sentence1'])))
    def test_raw_validation(self):
        row='3-0\t32\t41\tA\t1\t1\t4\t1\t5\n'
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'pred.tsv'
            p.write_text('LOAD\t1\t1\n'+row)
            self.assertEqual(read_raw(p,{'3-0'})[0]['3-0']['choice'],'A')
            for text in (row+row,row.replace('\t4\t1\t5','\tnan\t1\t5'),'',row.replace('\tA\t','\tB\t')):
                p.write_text('LOAD\t1\t1\n'+text)
                with self.assertRaises(ValueError):read_raw(p,{'3-0'})
