import copy
import unittest
from src.source_certificates import ground,produce
from src.certificate_check import check,InvalidCertificate

class SourceCertificateTest(unittest.TestCase):
    def test_true_and_countermodel(self):
        p=ground("The dog is red. All red things are big $query$ The dog is big.")
        for side,expected in [("not_query",False),("query",True)]:
            c,_=produce(p,side)
            self.assertEqual(check(p,side,c)["sat"],expected)
            c["context_sha"]="0"*64
            with self.assertRaises(InvalidCertificate):check(p,side,c)

    def test_open_world(self):
        p=ground("The dog is red $query$ The dog is big.")
        for side in ("query","not_query"):
            x,_=produce(p,side)
            self.assertTrue(check(p,side,x)["sat"])

    def test_citation(self):
        p=ground("The dog is red. All red things are big $query$ The dog is big.")
        c,_=produce(p,"not_query")
        self.assertEqual(check(p,"not_query",c)["cited_sentences"],[1,2])
        c["cites"][0][1]=999
        with self.assertRaises(InvalidCertificate):check(p,"not_query",c)
