import unittest
from src.reasoning import certified,classify
class ReasoningTests(unittest.TestCase):
    def test_missing_and_conflicting(self):
        task={"facts":[{"id":"a","literal":"a"},{"id":"n","literal":"~q"}],"rules":[{"id":"r","premises":["a","b"],"head":"q"}],"query":"q"}
        self.assertEqual(classify(task),"refuted")
        self.assertEqual(classify(task,True),"conflict")
        self.assertEqual(certified(task)["positive"]["kind"],"countermodel")
        task["facts"].append({"id":"b","literal":"b"})
        self.assertEqual(certified(task)["status"],"conflict")
