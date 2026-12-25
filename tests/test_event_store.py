import tempfile
import unittest
from pathlib import Path
from src.event_store import EventStore
class StoreTests(unittest.TestCase):
    def test_canonical_idempotency_and_type_collision(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"store.db"
            e={"id":"a","key":"k","op":"set","observed_at":1,"effective_at":1,"value":1}
            store=EventStore(path)
            self.assertEqual(store.append([e]),1)
            self.assertEqual(EventStore(path).append([dict(reversed(list(e.items())))]),0)
            with self.assertRaises(ValueError): store.append([dict(e,id="new"),dict(e,value=True)])
            self.assertEqual(EventStore(path).audit_export(),[e])
            self.assertIs(type(EventStore(path).audit_export()[0]["value"]),int)
