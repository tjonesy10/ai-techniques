import unittest
from evaluate import initial, step

class RegistryTests(unittest.TestCase):
    def test_non_audit_does_not_read_oracle(self):
        state=initial("scoped")
        def forbidden():
            raise AssertionError("non-audit exposed label")
        for _ in range(4):
            self.assertEqual(step(state,"scoped","target",forbidden),("hold",None,False,False))
        self.assertEqual(step(state,"scoped","target",lambda: True),("review",True,False,False))

    def test_source_survives_target_quarantine(self):
        state=initial("scoped")
        for _ in range(40):
            step(state,"scoped","target",lambda: False)
        self.assertEqual(step(state,"scoped","source",lambda: False),("unchecked",None,True,True))
        self.assertFalse(state["target"]["trusted"])

    def test_cold_scope_can_reopen(self):
        state=initial("scoped")
        for _ in range(39):
            step(state,"scoped","target",lambda: True)
        self.assertEqual(step(state,"scoped","target",lambda: True),("review",True,False,True))
        self.assertEqual(step(state,"scoped","target",lambda: False),("unchecked",None,True,True))

if __name__=="__main__":
    unittest.main()
