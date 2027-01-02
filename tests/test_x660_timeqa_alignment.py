import unittest
from tools.x660_timeqa_alignment import offsets, compare, sha, normalize

class TestAlignment(unittest.TestCase):
    def fixture(self):
        ctx="Alpha began in 2000. Beta followed."
        q="Who began in 2000?"
        row={"idx":1,"context":ctx,"question":q,"targets":["Alpha"],"from":[0]}
        # Choose a context with an even qualification digest.
        while int(sha(normalize(row["context"]).encode())[:8],16)%2:
            row["context"]+=" X."
        h=sha(str(row["idx"]).encode())
        panel={"rows":[{"mode":"easy","id_sha256":h,"document_sha256":sha(normalize(row["context"]).encode()),"question_sha256":sha(normalize(q).encode())}]}
        blind=[{"mode":"easy","id_sha256":h,"decision":"candidate","candidate_sha256":[sha(b"alpha")],"support_line":1,"sentence_indices":[1],"support_sentence_sha256":[sha(b"Alpha began in 2000.")]}]
        return panel,blind,{"easy":[row]}
    def test_alignment(self):
        p,b,r=self.fixture()
        self.assertEqual(compare(p,b,r)["classes"],{"aligned":1})
        r["easy"][0]["targets"]=["Beta"]
        self.assertEqual(compare(p,b,r)["classes"],{"mismatch":1})
    def test_hold(self):
        p,b,r=self.fixture()
        b[0].update(decision="hold",candidate_sha256=[])
        self.assertEqual(compare(p,b,r)["classes"],{"hold":1})
    def test_binding(self):
        p,b,r=self.fixture()
        b[0]["support_sentence_sha256"]=["bad"]
        with self.assertRaises(ValueError): compare(p,b,r)
    def test_offsets(self):
        self.assertEqual(offsets({"context":"Alpha","from":[0]},["Alpha"]),["exact"])
        self.assertEqual(offsets({"context":"Alpha","from":[1]},["Al"]),["mismatch"])
        self.assertEqual(offsets({"context":"Alpha","from":[True]},["Al"]),["malformed"])
        self.assertEqual(offsets({"context":"Alpha"},["Al"]),["missing"])
