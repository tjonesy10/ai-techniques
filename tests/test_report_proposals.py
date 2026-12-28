import itertools
import tempfile
import unittest
from pathlib import Path
from runtime import report_proposals as p, schema_reports as g, tabular_views as v
from runtime.persistent_worker import canon
from tools.x454_spider_reports import candidate_pool, lexical


class ProposalTest(unittest.TestCase):
    def test_exact_order(self):
        # Includes tied ranks, canonical escaping, mixed numeric values, nulls,
        # and zero active measures. Compare against original exhaustive order.
        headers = {"a": "city", "b": "total", "c": 'total'}
        for rows in ([], [["A", None, None]], [["A", "2", "3"], ["B", "4", "2"],
                     ['"x"', "-2", "2"], ["é", None, "4"], ["", "0", "1"]]):
            s, r = v.expand("t", [[k, h] for k, h in headers.items()], rows)
            for q, k in itertools.product(("how many A city", "total 2", "?", 'é "x"'), range(1, 9)):
                actual, stats = p.shortlist(q, headers, s, r, k)
                expected = sorted(candidate_pool(s, r), key=lambda x: (lexical(q, headers, x), canon(x)), reverse=True)
                self.assertEqual(actual, expected[:k])
                self.assertEqual(stats["full_candidates"], len(expected))
                self.assertLessEqual(stats["finalists"], k*k)

    def test_absent_literal_is_not_authority(self):
        s, r = v.expand("t", [["a", "instrument"]], [["piano"], ["guitar"]])
        gold = dict(filter="raw:a", value="drums", agg="count", measure=None)
        opts, stats = p.shortlist("how many drums", {"a":"instrument"}, s, r, explicit=[{"filter":"raw:a","value":"drums"}])
        self.assertEqual(opts[0], gold)
        self.assertEqual(stats["explicit_unobserved"], 1)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp)/"reports.db"
            g.install(db, 1, s, r)
            offer = g.open_offer(db, "t", 1, "how many drums", opts)
            self.assertEqual(g.generate(db, "t"), {"status":"held"})
            epoch = g.set_grant(db, "t", True)
            body = dict(task="t", rev=1, offer=offer["digest"], epoch=epoch, mode="select", plan=gold)
            self.assertEqual(g.approve(db, body, g.sign(body)), {"status":"accepted"})
            report = g.generate(db, "t")["report"]
            self.assertEqual(report["value"], 0)
            g.install(db, 2, s, r)
            self.assertFalse(g.read(db, "t", report))

    def test_invalid_explicit(self):
        s,r = v.expand("t", [["a", "a"]], [["1"]])
        for bad in ({"filter":"raw:a","value":1}, {"filter":"int:a","value":True},
                    {"filter":"text:a","value":"x"}, {"filter":"unknown","value":"x"},
                    {"filter":"raw:a","value":"x","extra":1}):
            with self.assertRaises(ValueError):
                p.shortlist("a", {"a":"a"}, s,r,explicit=[bad])
