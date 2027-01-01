import copy
import json
import unittest
from tools import x648_inference_receipt_binding as x
from tools import claim_expression as ce


class HistoricalInferenceReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pins = json.loads(x.PINS.read_text())
        cls.files = {n:(x.SOURCE/n).read_bytes() for n in cls.pins["files"]}
        cls.points = ce.load_points(x.ROOT/"data/frontier_points.jsonl")
        cls.admitted = x.admit(cls.files, cls.points, cls.pins)

    def test_historical_claims(self):
        self.assertEqual(len(self.admitted),6)
        self.assertEqual(sum(len(r["forwards"]) for r in self.admitted.values()),72)
        for key in self.admitted:
            out=x.bound_compile(x.claim(self.points[key],"quality"),self.points,self.admitted)
            self.assertEqual(out["status"],"VALID")
            self.assertEqual(len(out["inference_receipts"][0]["forwards"]),12)

    def test_repeat_ledger_hash_cannot_substitute_receipt(self):
        points=copy.deepcopy(self.points)
        point=points["FP-X372-dory1-current"]
        point["cost_value"]+=1
        c=x.claim(point,"cost")
        self.assertEqual(ce.compile_claim(c,points)["status"],"VALID")
        self.assertEqual(x.bound_compile(c,points,self.admitted)["status"],"EVIDENCE_HOLD")
        with self.assertRaises(ValueError):
            x.admit(self.files,points,self.pins)

    def test_equal_aggregate_cannot_replace_forward(self):
        files=dict(self.files)
        name="dory1-result.json"
        data=json.loads(files[name])
        x.mutate_result(data,"compensation")
        # A semantic-only aggregate audit cannot recognize the substitution.
        x.derive(json.loads(files["manifest.json"]), data, json.loads(files["checksum.json"]),json.loads(files["report.json"]),"dory1")
        files[name]=json.dumps(data).encode()
        with self.assertRaisesRegex(ValueError,"artifact digest mismatch"):
            x.admit(files,self.points,self.pins)

    def test_missing_artifact_is_not_zero(self):
        files=dict(self.files)
        del files["inkling3-result.json"]
        with self.assertRaisesRegex(ValueError,"missing/extra"):
            x.admit(files,self.points,self.pins)


if __name__ == "__main__":
    unittest.main()
