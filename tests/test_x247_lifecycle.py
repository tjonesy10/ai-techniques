"""Source-independent regression checks for authenticated scope/current receipts."""
import copy
import tempfile
import unittest
from pathlib import Path

from tools.x244_scope_projection import ScopeProjection, canonical, sha
from tools.x247_durable import apply, authenticate, init, publish, snapshot


def make_stage(horizon, value, complete=True):
    req = {"id": "req-" + horizon, "roles": ["amount", "unit"], "snapshot": horizon}
    amount = {"id": "a-" + horizon, "value": value}
    unit = {"id": "u-" + horizon, "value": "USD"}
    envelope = {"request": req, "roles": {"amount": [amount], "unit": [unit] if complete else []}}
    digest = sha(canonical(envelope))
    registry = {req["id"]: digest}
    desc = {"cutoff": horizon, "digest": digest, "request_id": req["id"], "complete": int(complete)}
    stage = {"horizon": horizon, "descriptors": {"task": desc}, "envelopes": {req["id"]: envelope},
             "registry": registry, "proposals": {"task": {"request_id": req["id"], "snapshot": horizon,
             "links": [{"role":"amount","fact":amount}, {"role":"unit","fact":unit}]}}}
    stage["root"] = sha(canonical({k: stage[k] for k in ("horizon", "descriptors", "registry")}))
    att = {"horizon": horizon, "root": stage["root"], "registry_root": sha(canonical(registry))}
    return stage, att


class ScopeLifecycle(unittest.TestCase):
    def test_projection_requires_external_registry_root_and_all_roles(self):
        stage, att = make_stage("one", 10)
        p = authenticate(stage, att)
        req = next(iter(stage["envelopes"].values()))["request"]
        proposal = stage["proposals"]["task"]
        self.assertTrue(p.verify(req, proposal))
        missing = copy.deepcopy(proposal)
        missing["links"].pop()
        self.assertFalse(p.verify(req, missing))
        duplicate = copy.deepcopy(proposal)
        duplicate["links"][1] = duplicate["links"][0]
        self.assertFalse(p.verify(req, duplicate))
        forged = copy.deepcopy(stage["envelopes"])
        forged[req["id"]]["roles"]["amount"][0]["value"] = 11
        fake_registry = {req["id"]: sha(canonical(forged[req["id"]]))}
        with self.assertRaises(ValueError):
            ScopeProjection(canonical(forged), canonical(fake_registry), att["registry_root"])

    def test_current_hold_does_not_erase_historical_publication(self):
        a, aa = make_stage("one", 10)
        b, ab = make_stage("two", 10, complete=False)
        c, ac = make_stage("three", 11)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "state.sqlite"
            init(db)
            self.assertEqual(apply(db, a, aa, 0), "ADVANCED")
            self.assertEqual(publish(db, "task", a["descriptors"]["task"], True), "PUBLISHED")
            self.assertEqual(publish(db, "task", a["descriptors"]["task"], True), "CURRENT_REUSE")
            self.assertEqual(apply(db, b, ab, 0), "STALE_TRANSITION")
            self.assertEqual(apply(db, b, ab, 1), "ADVANCED")
            self.assertEqual(publish(db, "task", a["descriptors"]["task"], True), "STALE_HISTORICAL")
            self.assertEqual(publish(db, "task", b["descriptors"]["task"], False), "HOLD")
            self.assertEqual(snapshot(db)["current"][0][-1], "HOLD")
            self.assertEqual(len(snapshot(db)["pubs"]), 1)
            self.assertEqual(apply(db, c, ac, 2), "ADVANCED")
            before = snapshot(db)
            bad = copy.deepcopy(c)
            bad["descriptors"]["task"]["complete"] = 0
            with self.assertRaises(ValueError):
                apply(db, bad, ac, 3)
            self.assertEqual(snapshot(db), before)
            self.assertEqual(publish(db, "task", c["descriptors"]["task"], True), "PUBLISHED")
            self.assertEqual(snapshot(db)["current"][0][-1], "VERIFIED")
            self.assertEqual(len(snapshot(db)["pubs"]), 2)
            self.assertEqual(len(snapshot(db)["history"]), 3)
            self.assertEqual(apply(db, a, aa, 3), "HISTORICAL_TRANSITION")
