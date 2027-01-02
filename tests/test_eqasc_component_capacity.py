import copy
import json
import unittest
from tools.eqasc_component_capacity import audit, ROOT, PINS

class Capacity(unittest.TestCase):
    def setUp(self):
        self.p, self.f = [json.loads((ROOT/path).read_bytes()) for path in PINS]
    def test_zero_capacity(self):
        a = audit(self.p, self.f, 926)
        self.assertEqual((a["unoccupied_components"], a["unused_eligible_ids"], a["excluded_ids"]), (0,0,170))
    def test_overlap(self):
        self.f["selected"][0]["component_sha256"] = self.p["selected"][0]["component_sha256"]
        with self.assertRaises(ValueError): audit(self.p, self.f, 926)
    def test_missing(self):
        self.f["selected"].pop()
        with self.assertRaises(ValueError): audit(self.p, self.f, 926)
    def test_size_change(self):
        self.p["selected"][0]["component_size"] += 1
        with self.assertRaises(ValueError): audit(self.p, self.f, 926)
    def test_bad_roster(self):
        with self.assertRaises(ValueError): audit(self.p, self.f, 755)
