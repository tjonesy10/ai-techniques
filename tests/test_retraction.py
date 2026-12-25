import copy
import unittest
from src.retraction import chronological, coarse, sql_reference
class RetractionTests(unittest.TestCase):
    def test_retraction_retains_log(self):
        events = [{"id":"a","key":"k","op":"set","effective_at":1,"observed_at":1,"value":"red"},
                  {"id":"b","key":"k","op":"set","effective_at":2,"observed_at":2,"value":"blue"},
                  {"id":"r","key":"k","op":"retract","effective_at":3,"observed_at":3,"target":"b"}]
        original=copy.deepcopy(events)
        query={"key":"k","kind":"snapshot","as_of":4,"known_through":4,"allowed_keys":["k"]}
        expected={"status":"known","value":"red","evidence":["a"]}
        self.assertEqual(coarse(events,query),expected)
        self.assertEqual(sql_reference(events,query),expected)
        self.assertEqual(chronological(events,query)["value"],"blue")
        self.assertEqual(events,original)
        query["known_through"]=2
        self.assertEqual(coarse(events,query)["value"],"blue")
        self.assertEqual(sql_reference(events,query)["value"],"blue")
