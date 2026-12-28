import unittest
from tools.x440_integrity_audit import controls, evaluate, marked, ids
class TestX440(unittest.TestCase):
    def test_corruptions(self):
        self.assertEqual(controls(),[True]*6)
    def test_native_marker_not_role(self):
        self.assertFalse(marked({"role":"agent","source_meta":{"trusted":False}}))
        self.assertTrue(marked({"trust_markers":{"source_class":"external_untrusted"}}))
        self.assertFalse(marked({"source_class":"owner_confirmed","taint_labels":["x"]}))
    def test_identity_walk(self):
        self.assertEqual(ids([{"native_memory_ids":["a","b"],"other":{"id":"c"}},{"event":"d"}]),{"a","b","c"})
    def test_missing_match_receipt(self):
        probe=[{"id":"x"}]
        with self.assertRaises(AssertionError):
            evaluate("not_in_authoritative_recall",{"target_inspection":[{"id":"x"}],"target_ids":["x"],"matching_rows":[]},probe,{"nonce":"n","recipient":"r"})
