import json
import tempfile
import unittest
from pathlib import Path
from runtime import cldr_source_report as r


class TestClosure(unittest.TestCase):
    def sources(self):
        a=json.dumps({"supplemental":{"version":{"_cldrVersion":"43"},
            "currencyData":{"region":{"AA":[{"OLD":{"_to":"2023-01-01"}},
            {"NEW":{"_from":"2023-01-01"}},{"X":{"_tender":"false"}}]}}}}).encode()
        b=json.dumps({"main":{"en":{"identity":{"version":{"_cldrVersion":"43"},"language":"en"},
            "numbers":{"currencies":{"NEW":{"displayName":"New"},"OLD":{"displayName":"Old"}}}}}}).encode()
        return dict(release=43,commit=r.PINS[43],region=r.sha(a),names=r.sha(b)),a,b

    def test_source_and_dates(self):
        m,a,b=self.sources()
        result=r.acquire(43,m,a,b)
        self.assertEqual(result["rows"][0][3],r.digest([["NEW","New"],["OLD","Old"]]))
        self.assertEqual(result["rows"][1][3],r.digest([["NEW","New"]]))
        for bad in (dict(m,commit="0"*40),dict(m,region="0"*64)):
            with self.assertRaises(ValueError): r.acquire(43,bad,a,b)
        with self.assertRaises(ValueError): r.acquire(43,m,a,None)

    def test_immutable(self):
        m,a,b=self.sources()
        body=r.acquire(43,m,a,b)
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/"r.sqlite"
            self.assertEqual(r.publish(db,body),body)
            self.assertEqual(r.publish(db,body),body)
            bad=dict(body,rows=[])
            bad["digest"]=r.digest({k:bad[k] for k in ("manifest","rows")})
            with self.assertRaises(ValueError): r.publish(db,bad)
