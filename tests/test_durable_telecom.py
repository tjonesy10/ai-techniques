import tempfile,unittest
from pathlib import Path
from src.durable_telecom import Executor

class DurableTelecomTests(unittest.TestCase):
    def test_goal_version_even_when_scope_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            e=Executor(Path(d)/"db");p=e.plan("one","goal_setter_receipt")
            e.user("cancel")
            self.assertEqual(e.read()[1],p["scope_rev"])
            self.assertEqual(e.dispatch(p),"stale_goal")
            e.user("renew")
            new=e.plan("two","goal_setter_receipt")
            self.assertEqual(e.dispatch(new),"applied")
            e.user("cancel")
            self.assertEqual(e.dispatch(new),"replay_applied")
            self.assertEqual(e.read()[0],0)
            self.assertEqual(e.dispatch({**new,"goal_epoch":100}),"collision")
