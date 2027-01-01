import unittest
from tools.x604_inputs import SELECTION,SELECTION_SHA,sha,strict_json,admitted

class AdmissionTest(unittest.TestCase):
    def test_pinned_serialized_selection(self):
        b=SELECTION.read_bytes();self.assertEqual(sha(b),SELECTION_SHA)
        c=strict_json(b);self.assertEqual(len(c['selected']),4)
        self.assertEqual(set(c['prior_hashes']),{'591','595','599','601'})
    def test_bad_tree(self):
        c=strict_json(SELECTION.read_bytes())
        with self.assertRaises(ValueError):admitted({'sha':'incorrect','truncated':False},b'',c)
