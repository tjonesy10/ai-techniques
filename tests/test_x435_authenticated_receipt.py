import copy, json, unittest
from pathlib import Path
from tools.x435_authenticated_audit import audit, independent_envelope
from runtime.verified.adapters.authenticated_receipt_fixture import sign

class AuthenticatedReceiptAudit(unittest.TestCase):
    def test_recorded_trace(self):
        trace=json.loads((Path(__file__).resolve().parents[1]/"runs/X435-dev-001/trace.json").read_text())
        audit(trace)
        altered=copy.deepcopy(trace)
        altered[8]["result"]["receipt"]=["unauthorized"]
        with self.assertRaises(ValueError):audit(altered)
    def test_independent_hmac(self):
        for name in ("correct","cross_scope","cross_provider","wrong_payload","competing","missing_observation","wrong_key"):
            env=independent_envelope(name)
            self.assertEqual(sign(env[:5]),env[5])
        forged=independent_envelope("forged")
        self.assertNotEqual(sign(forged[:5]),forged[5])
