import unittest
from tools.x505_verify import verify

class TestX505Admission(unittest.TestCase):
    def test_balanced_receipts_and_format_gate(self):
        rows=[];views=[];preds=[];source=[]
        for domain in ('math','fact'):
            for i in range(32):
                group=f'arith:addition:{i+11}:12' if domain=='math' else f'country:C{i}'
                truth=str(i+23) if domain=='math' else f'Truth{i}'
                kind='addition' if domain=='math' else 'capital'
                if domain=='fact':source.append({'cca2':f'C{i}','capital':[truth]})
                opts=['a','b','c'];opts.insert(i%4,truth)
                rows.append({'group':group,'kind':kind,'options':opts})
                for fmt in ('raw','chat'):
                    for rev in (False,True):
                        choices=opts[::-1] if rev else opts
                        gold=choices.index(truth)+10
                        v={'group':group,'domain':domain,'kind':kind,'format':fmt,'reverse':rev,'candidates':[10,11,12,13]}
                        views.append(v)
                        pred=gold if fmt=='chat' else 10
                        preds.append({**v,'gold':gold,'top':pred,'choice':pred,'scores':[int(k==pred) for k in v['candidates']]})
        r=verify(rows,views,preds,source)
        self.assertEqual(r['recount'],256)
        self.assertEqual(r['mutations_rejected'],1024)
        self.assertEqual(r['admission'],{'raw':False,'chat':True})
        self.assertEqual(r['chosen'],'chat')
        with self.assertRaises(ValueError):verify(rows,views,preds[:-1],source)

if __name__=='__main__':unittest.main()
