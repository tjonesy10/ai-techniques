import unittest
from tools.x549_reference_binding import valid_span,features,choose,guarded,summarize


class ReferenceBindingTests(unittest.TestCase):
    def setUp(self):
        text='Éva met Ana. She smiled.'
        self.r=dict(id='synthetic',text=text,p=text.index('She'),pron='She',
                    candidates=((0,'Éva'),(text.index('Ana'),'Ana')),gold={0},url='fixture')

    def test_unicode_and_wrong_offsets(self):
        self.assertTrue(valid_span(self.r['text'],0,'Éva'))
        self.assertTrue(valid_span(self.r['text'],self.r['p'],'She'))
        self.assertFalse(valid_span(self.r['text'],self.r['p']+1,'She'))

    def test_shared_features_do_not_use_order_or_gold(self):
        r=self.r
        swap=dict(r,candidates=r['candidates'][::-1],gold={r['candidates'][1][0]},url='different')
        for c in r['candidates']:
            for full in (False,True):
                self.assertEqual(features(r,c,full),features(swap,c,full))

    def test_tie_and_guard(self):
        cs=self.r['candidates']
        self.assertEqual(choose(cs,[.5,.5]),0)
        self.assertEqual(choose(cs[::-1],[.5,.5]),0)
        self.assertEqual(guarded(cs,[.9,.1]),0)
        self.assertEqual(guarded(cs[::-1],[.1,.9]),0)
        self.assertIsNone(guarded(cs,[.91,.11]))
        self.assertIsNone(guarded(cs,[.95,.95]))

    def test_none_or_both_is_not_exact_singleton(self):
        cs=self.r['candidates']
        for gold in (set(),set(c[0] for c in cs)):
            c=summarize([(dict(self.r,gold=gold),0,0,[.95,.05])])['counts']
            self.assertEqual(c['forced_wrong'],1)
            self.assertEqual(c['guard_wrong'],1)


if __name__=='__main__':
    unittest.main()
