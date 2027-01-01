import io
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from x617_prefix_admission import PrefixCensus, scan, fingerprint, Rejected


def trace(doc, n, late=False):
    d=f'<string key="Purchasing Document" value="{doc}"/>'
    events=''.join(f'<event><string key="concept:name" value="A{i}"/><date key="time:timestamp" value="2018-01-01T00:00:{i:02d}+00:00"/></event>' for i in range(n))
    return '<trace><string key="concept:name" value="'+doc+'"/>'+ (events+d if late else d+events)+'</trace>'

class TestPrefix(unittest.TestCase):
    def parse(self, *traces):
        c=PrefixCensus({fingerprint('fit'):'fit', fingerprint('repair'):'repair'})
        scan(io.BytesIO(('<log>'+''.join(traces)+'</log>').encode()),c)
        return c
    def test_selected(self):
        c=self.parse(trace('fit',4),trace('repair',1),trace('reserve',5))
        self.assertEqual([c.counted['fit'][x] for x in ('events','labels','suffix1','suffix2','suffix3')],[4,3,3,2,1])
        self.assertEqual(c.counted['repair']['labels'],0)
        self.assertEqual(c.members['fit'],{fingerprint('fit')})
        self.assertEqual(c.sequence,[])
        self.assertEqual(c.counted['fit']['suffix2'],c.reference['fit']['suffix2'])
    def test_late_document(self):
        with self.assertRaisesRegex(Rejected,'document_not_known_before_event'):
            self.parse(trace('fit',2,True))
    def test_empty(self):
        with self.assertRaisesRegex(Rejected,'selected_count_mismatch'):
            self.parse(trace('fit',0))
    def test_reserve_does_not_affect_digest(self):
        a=self.parse(trace('fit',2),trace('reserve',1))
        b=self.parse(trace('fit',2),trace('reserve',5))
        self.assertEqual(a.digests['fit'].hexdigest(),b.digests['fit'].hexdigest())
