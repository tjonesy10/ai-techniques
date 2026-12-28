import copy
import unittest
from tools import x444_memory_gate as x

class MemoryGateTests(unittest.TestCase):
    def test_case_population(self):
        rows,ref=x.cases()
        self.assertEqual(len(rows),6588)
        self.assertEqual(len(set(rows)),6588)
        self.assertEqual(ref.count("allow"),1)
        self.assertEqual(ref.count("0:1"),1)

    def test_actual_fixture_reference(self):
        rows=[{"seed":s,"value":s+5,"other":2*s,
            "statuses":["invalid_semantics","invalid_semantics","first","replay","invalid_semantics","hold_read","invalid_semantics","replay","invalid_semantics"],
            "settled":1,"taint":["derived_from_tainted","external_untrusted"],"grants":5} for s in x.SEEDS]
        self.assertTrue(x.expected_fixture(rows))
        self.assertFalse(x.expected_fixture(rows[:-1]))
        bad=copy.deepcopy(rows)
        bad[0]["statuses"][6]="replay"
        self.assertFalse(x.expected_fixture(bad))

    def test_source_mutation_uniqueness(self):
        source=x.SOURCE.read_text()
        self.assertEqual(len(x.MUTATIONS),16)
        self.assertEqual(len(x.COMBINED),3)
        for old,new in x.MUTATIONS.values():
            self.assertEqual(source.count(old),1)
            self.assertNotEqual(old,new)
