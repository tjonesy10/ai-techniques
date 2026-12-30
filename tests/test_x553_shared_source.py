import tempfile
import unittest
from collections import Counter
from pathlib import Path
import json

from tools.x553_shared_source import dialogue
from tools.audit_x553 import oracle


def frame(service, values, slots=None):
    return dict(service=service,state=dict(slot_values=values),slots=slots or [])


def user(turn, *frames):
    return dict(speaker="USER",turn_id=str(turn),frames=list(frames))


class SharedSourceTests(unittest.TestCase):
    def test_shared_source_revision_and_sibling_scope(self):
        source="hotel-name"
        t1="taxi-departure"; t2="taxi-destination"
        a=dict(slot=t1,copy_from=source,value=["x"])
        b=dict(slot=t2,copy_from=source,value=["x"])
        row=dict(dialogue_id="unit",turns=[
            user(0,frame("hotel",{source:["x"]})),
            user(2,frame("taxi",{t1:["x"],t2:["x"]},[a,b])),
            user(4,frame("hotel",{source:["y"]})),
            user(6,frame("hotel",{source:["x"]})),
        ])
        expected=oracle(row)
        with tempfile.TemporaryDirectory() as tmp:
            for indexed in (False,True):
                stats=Counter()
                actual=dialogue(Path(tmp)/f"{indexed}.sqlite",row,indexed,stats)
                self.assertEqual(json.loads(json.dumps(actual)),expected)
                self.assertEqual(stats["natural_shared_sources"],1)
                self.assertEqual(stats["dependent_changes"],2)
                states={e["event"]:dict(e["state"]) for e in expected["events"]}
                self.assertEqual(list(states[4].values()).count("historical"),2)
                self.assertEqual(list(states[6].values()).count("held"),2)
                self.assertEqual(list(states["target:revoke"].values()).count("historical"),1)
                self.assertEqual(list(states["source:restore"].values()).count("held"),4)

    def test_ambiguous_source_and_literal_never_confirm(self):
        target="taxi-departure"; source="hotel-name"
        row=dict(dialogue_id="unit",turns=[
            user(0,frame("hotel",{source:["x","y"]})),
            user(2,frame("taxi",{target:["x"]},[
                dict(slot=target,copy_from=source,value=["x"]),
                dict(slot=target,value="x",start=0,exclusive_end=1)])),
        ])
        with tempfile.TemporaryDirectory() as tmp:
            result=dialogue(Path(tmp)/"run.sqlite",row,True,Counter())
        self.assertEqual(result["obligations"],[])
        self.assertEqual([a[-1] for a in result["annotations"]],["unsupported","literal"])


if __name__=="__main__":
    unittest.main()
