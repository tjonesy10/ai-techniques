import tempfile
import unittest
from pathlib import Path

from src.workflow_dag import change,initialize,run,release


class WorkflowDAGTest(unittest.TestCase):
    def test_scope_and_authority_are_independent(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.db"
            initialize(p)
            old=run(p,"scoped_revision")
            change(p,{"note":42})
            unchanged=run(p,"scoped_revision")
            self.assertEqual(old["key"],unchanged["key"])
            self.assertEqual(release(p,"scoped_revision","already",old),"released")
            change(p,{},False)
            canceled=run(p,"scoped_revision")
            self.assertEqual(old["key"],canceled["key"])
            self.assertEqual(release(p,"scoped_revision","new",old),"blocked")
            self.assertEqual(release(p,"scoped_revision","already",old),"replay")
            self.assertEqual(release(p,"scoped_revision","new",canceled),"blocked")

    def test_revisions_not_just_values(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.db"
            initialize(p)
            old=run(p,"scoped_revision")
            change(p,{"quantity":9})
            change(p,{"quantity":3})
            refreshed=run(p,"scoped_revision")
            self.assertEqual(old["report"],refreshed["report"])
            self.assertNotEqual(old["key"],refreshed["key"])
            self.assertEqual(release(p,"scoped_revision","old",old),"blocked")
            self.assertEqual(release(p,"scoped_revision","new",refreshed),"released")
