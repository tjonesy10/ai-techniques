import unittest
from tools.x529_regex_proposals import analyze, template, render, propose, score, controls, compiled


class TestRegexProposals(unittest.TestCase):
    def test_slots_and_render(self):
        _,a,slots=analyze("lines with 'dog' 2 times before a capital letter",'typed')
        _,b,new=analyze("lines with 'cat' three times before a lower-case letter",'typed')
        self.assertEqual(a,b)
        parts=template('(dog){2,}.*[A-Z]',slots)
        self.assertEqual(render(parts,new),'(cat){3,}.*[a-z]')
        self.assertIsNone(template('dog.*[A-Z]',slots))

    def test_query_only_and_replay(self):
        dev=[(1,"lines ending with 'dog'","ends with 'dog'",'.*dog'),
             (2,"lines ending with 'truck'","ends with 'truck'",'.*truck')]
        q=[(99,0,"lines ending with 'cat'")]
        a,counts,_=propose(dev,q)
        b,other,_=propose(dev,q,True)
        self.assertEqual(a,b)
        self.assertEqual(counts,other)
        proposals={row[2]:row[3] for row in a}
        self.assertEqual(proposals['typed'][0][2],'.*cat')
        self.assertNotIn('.*cat',[v[2] for v in proposals['raw']])
        metrics,n,bad,checks,wbad=score(a,{99:('.*cat',compiled('.*cat')[1])})
        self.assertEqual(metrics['typed:0']['top1'],1)
        self.assertEqual(metrics['raw:0']['top5'],0)
        self.assertGreater(n,0)
        self.assertEqual((bad,wbad),(0,0))

    def test_controls(self):
        self.assertTrue(all(controls()))
