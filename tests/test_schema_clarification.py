import unittest
from tools.x526_schema_clarification import identify, outcome, choose


class SchemaClarificationTest(unittest.TestCase):
    def test_balanced_partition(self):
        pool = [(False, False, False), (False, True, False), (True, False, False), (False, True, True)]
        self.assertEqual(choose(pool, range(3), "first_split"), 0)
        self.assertEqual(choose(pool, range(3), "balanced"), 1)

    def test_omitted_gold_false_unique(self):
        gold = (False, False)
        pool = [(False, True), (True, False)]
        steps, queried = identify(pool, [], 2, "first_split", gold.__getitem__)
        self.assertEqual(len(queried), 1)
        self.assertEqual(outcome(steps[-1], gold), "wrong")
        self.assertNotEqual(steps[-1][0], gold)

    def test_complete_pool_and_seed(self):
        gold = (False, False)
        pool = [gold, (False, True), (True, False)]
        steps, queried = identify(pool, [(0, False)], 2, "balanced", gold.__getitem__)
        self.assertEqual(queried, [(1, False)])
        self.assertEqual(outcome(steps[-1], gold), "correct")
        self.assertEqual(len(steps), 5)


if __name__ == "__main__":
    unittest.main()
