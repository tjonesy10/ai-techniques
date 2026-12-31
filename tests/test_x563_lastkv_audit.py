"""Checks for the published native LastKV qualification readout."""
import json
import pathlib
import tempfile
import unittest

from tools.audit_x563 import audit

RUN=pathlib.Path(__file__).resolve().parents[1]/"runs"/"X563-dev-001"

class LastKVReadout(unittest.TestCase):
    def test_original(self):
        self.assertEqual(audit(RUN)["gates"],[True]*6)

    def test_wrong_cache_size(self):
        with tempfile.TemporaryDirectory() as directory:
            p=pathlib.Path(directory)
            for order in ("forward","reverse"):
                r=json.loads((RUN/f"{order}.json").read_text())
                if order=="forward":
                    r["runs"][0]["rows"][0]["storage_bytes"]+=1
                (p/f"{order}.json").write_text(json.dumps(r))
            self.assertFalse(audit(p)["gates"][4])

    def test_future_token_or_replay_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            p=pathlib.Path(directory)
            for order in ("forward","reverse"):
                r=json.loads((RUN/f"{order}.json").read_text())
                if order=="reverse":
                    row=r["runs"][0]["rows"][0]
                    row["prefix_error"]=0.01
                    row["digest"]="0"*64
                (p/f"{order}.json").write_text(json.dumps(r))
            gates=audit(p)["gates"]
            self.assertFalse(gates[3])
            self.assertFalse(gates[5])
