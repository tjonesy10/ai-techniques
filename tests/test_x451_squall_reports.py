import unittest
from tools.x451_squall_reports import propose, audit

class SquallProjection(unittest.TestCase):
    def test_question_links_binary_scope_without_labels(self):
        rows=[["A","open"],["B","closed"],["C","open"]]
        self.assertEqual(propose("how many open tickets?",["name","status"],rows),(1,["closed","open"],1))
    def test_no_binary_scope_does_not_guess(self):
        self.assertIsNone(propose("how many A?",["name"],[["A"],["B"],["C"]]))
    def test_held_case_requires_reason(self):
        audit({"supported":False,"report":None,"projection_missing":True})
        with self.assertRaises(AssertionError):
            audit({"supported":False,"report":None,"none_held":False})
