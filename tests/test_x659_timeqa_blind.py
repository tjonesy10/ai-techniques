import unittest
from tools.x659_timeqa_blind import extract
from tools.x656_timeqa_admission import sha,normalize

class BlindTest(unittest.TestCase):
    def setUp(self):
        n=0
        while int(sha(f"context {n}".encode())[:8],16)%2:
            n+=1
        self.row={"idx":"id","context":f"context {n}","question":"q?","targets":["SECRET"],"from":[0]}
        self.item={"mode":"easy","id_sha256":sha(b"id"),"context_words":2,
        "document_sha256":sha(normalize(self.row["context"]).encode()),"question_sha256":sha(b"q?")}
    def test_labels_excluded(self):
        x=extract({"rows":[self.item]},{"easy":[self.row]})
        self.assertEqual(set(x[0]),{"id_sha256","mode","context","question"})
    def test_mismatch(self):
        self.row["context"]="other"
        with self.assertRaises(ValueError):
            extract({"rows":[self.item]},{"easy":[self.row]})
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            extract({"rows":[self.item]},{"easy":[self.row,self.row]})
    def test_order(self):
        other=dict(self.row,idx="extra")
        p={"rows":[self.item]}
        self.assertEqual(extract(p,{"easy":[self.row,other]}),extract(p,{"easy":[other,self.row]}))
