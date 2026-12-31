import unittest
from tools.x575_wsd_admission import corpus,meta
from tools.audit_x575 import read_xml

class WSDAdmissionTests(unittest.TestCase):
    def test_parser_counts_and_rejects_duplicate_or_dtd(self):
        raw=b'<corpus lang="en"><text id="d"><sentence id="s"><wf lemma="a" pos="DET">A</wf><instance id="t" lemma="bank" pos="NOUN">bank</instance></sentence></text></corpus>'
        rows,counts,hashes=corpus(raw)
        self.assertEqual(len(rows),1)
        self.assertEqual(len(hashes),1)
        self.assertEqual(counts,read_xml(raw)[0])
        for bad in (raw.replace(b'id="t"',b'id="s"'), b'<!DOCTYPE corpus>'+raw):
            with self.assertRaises(ValueError):corpus(bad)
            with self.assertRaises(ValueError):read_xml(bad)
    def test_metadata_identity(self):
        self.assertEqual(meta(b'test\n')['git_blob'],'9daeafb9864cf43055ae93beb0afd6c7d144bfa4')
        self.assertNotEqual(meta(b'test\n')['sha256'],meta(b'test')['sha256'])
