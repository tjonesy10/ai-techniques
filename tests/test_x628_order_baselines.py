from unittest import TestCase
from collections import Counter
from datetime import datetime, timedelta, timezone
from tools.x628_order_baselines import *
from tools.x627_order_prefixes import Observation

class Tests(TestCase):
    def test_bins(self):
        self.assertEqual([bucket(v) for v in (0,BINS[0]-1,BINS[0],BINS[-1])],[0,0,1,5])
    def test_fallback(self):
        o=Observation((LABELS[0],),0,0)
        table={("suffix",o.history):Counter({LABELS[1]:4}),("global",):Counter({LABELS[2]:5})}
        i,p=predict("suffix3",table,o,recurrent(o.history))
        self.assertEqual(i,2)
        self.assertAlmostEqual(sum(p),1)
    def test_recurrence(self):
        t=datetime(2020,1,1,tzinfo=timezone.utc)
        events=[(LABELS[i],t+timedelta(seconds=j)) for j,i in enumerate((0,0,0,1,2))]
        for o,_,s in rows([(b"case","fit",events)],"fit"):
            self.assertEqual(s,recurrent(o.history))
            self.assertLessEqual(max(s),2)
        self.assertEqual(list(rows([(b"case","assessment",events)],"repair")),[])
    def test_target_mutation(self):
        t=datetime(2020,1,1,tzinfo=timezone.utc)
        table={("global",):Counter({LABELS[2]:5})}
        def first(target):
            o,y,s=next(rows([(b"case","repair",[(LABELS[0],t),(target,t+timedelta(seconds=1))])],"repair"))
            return predict("both",table,o,s),y
        a,y=first(LABELS[1]); b,z=first(LABELS[3])
        self.assertNotEqual(y,z)
        self.assertEqual(a,b)
