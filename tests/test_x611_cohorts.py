import datetime as dt
import io
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
from x611_cohorts import Group, classify, reference, partition, parse, Rejected


def moment(day):
    return dt.datetime(2020,1,day,tzinfo=dt.timezone.utc)


def group(lo, hi, ambiguous=False):
    return Group(moment(lo), moment(hi), 1, 2, ambiguous)


def trace(ident, stamp, doc="PO"):
    return '<trace><string key="concept:name" value="'+ident+'"/><string key="Purchasing Document" value="'+doc+'"/>' + ''.join('<event><string key="concept:name" value="ACT"/><date key="time:timestamp" value="'+t+'"/></event>' for t in stamp)+'</trace>'


class CohortTest(unittest.TestCase):
    def test_bounds_and_precedence(self):
        a,b = moment(5),moment(8)
        for g, expect in [(group(1,4),"fit"), (group(5,7),"repair"),
                          (group(8,8),"assessment"),(group(4,5),"crossing_hold"),
                          (group(7,8,True),"tie_hold")]:
            self.assertEqual(classify(g,a,b),expect)
            self.assertEqual(reference(g,a,b),expect)

    def test_document_group_and_offset_tie(self):
        x=trace("A",["2020-01-01T00:00:00Z"])
        y=trace("B",["2020-01-05T00:00:00Z","2020-01-05T01:00:00+01:00"])
        c,_,_=parse(io.BytesIO(("<log>"+x+y+"</log>").encode()))
        g=next(iter(c.groups.values()))
        self.assertEqual((g.lo,g.hi,g.traces,g.events,g.ambiguous),(moment(1),moment(5),2,3,True))

    def test_conservation_and_order(self):
        groups={i.to_bytes(32,"big"):group(i,i) for i in range(1,11)}
        r=partition(groups)
        self.assertEqual(r,partition(dict(reversed(list(groups.items())))))
        self.assertTrue(r["conserved"] and r["classification_agreement"] and r["membership_replay"])
        self.assertEqual(sum(c["documents"] for c in r["cohorts"].values()),10)

    def test_bad_timestamp(self):
        x=trace("A",["2020-01-01T00:00:00"])
        with self.assertRaises(Rejected):
            parse(io.BytesIO(("<log>"+x+"</log>").encode()))
