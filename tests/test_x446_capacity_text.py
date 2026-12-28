import unittest
from tools.x446_capacity_text import route

class CapacityTextTests(unittest.TestCase):
    def test_unambiguous(self):
        self.assertEqual(route("latest crude capacity utilization in July", True),
                         ("current", ("crude","2026-07","utilization_percent")))
    def test_required_slots(self):
        self.assertIsNone(route("crude capacity use in July",True))
        self.assertIsNotNone(route("crude capacity use in July",False))
    def test_unsupported_and_conflict(self):
        for text in ("latest crude capacity growth in July","latest crude capacity use in July or October",
                     "latest crude or finished capacity use in July","latest crude production in July"):
            self.assertIsNone(route(text, True))

if __name__=="__main__":unittest.main()
