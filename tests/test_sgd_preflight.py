import hashlib,json,tempfile,unittest
from pathlib import Path
from tools.sgd_preflight import preflight
class TestSGDPreflight(unittest.TestCase):
    def make(self,root,identity,service='a'):
        r=Path(root);blob=json.dumps([{"dialogue_id":identity,"services":[service],"turns":[{"speaker":"USER","frames":[{"service":service}]},{"speaker":"USER","frames":[{"service":service}]}]}]).encode()
        (r/'dialogues_001.json').write_bytes(blob)
        return {'dialogues_001.json':hashlib.sha256(blob).hexdigest()}
    def test_digest_overlap_even_after_id_rename(self):
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            p=self.make(a,'a');q=self.make(b,'b')
            with self.assertRaisesRegex(ValueError,'content_overlap'):preflight(a,p,[('old',b,q)])
    def test_structure_and_pin(self):
        with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
            p=self.make(a,'a');q=self.make(b,'b','b')
            self.assertEqual(preflight(a,p,[('old',b,q)],min_single=1)['service_streams'],1)
            with self.assertRaisesRegex(ValueError,'insufficient'):preflight(a,p,[],min_single=2)
            with self.assertRaisesRegex(ValueError,'SHA256'):preflight(a,{'dialogues_001.json':'bad'},[])
