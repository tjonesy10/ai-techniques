import hashlib
import unittest
from tools.x656_timeqa_admission import verify, project, census, strict_object

class AdmissionTests(unittest.TestCase):
    def test_blob(self):
        raw=b"abc"
        blob=hashlib.sha1(b"blob 3\0abc").hexdigest()
        self.assertTrue(verify(raw,3,blob))
        self.assertFalse(verify(b"abd",3,blob))
    def test_reject(self):
        row={"idx":1,"context":"doc","question":"question"}
        for rows in ([row,row], [{"idx":1,"context":"","question":"q"}], [{"idx":1,"context":"doc"}]):
            with self.assertRaises(ValueError):
                project(rows)
        with self.assertRaises(ValueError):
            strict_object([("idx",1),("idx",2)])
    def test_labels_do_not_change_projection(self):
        row={"idx":1,"context":"doc","question":"Which in 2000?","answer":"one"}
        self.assertEqual(project([row]),project([dict(row,answer="two")]))
    def test_shared_context_not_split(self):
        a=project([{"idx":1,"context":" Same Doc ","question":"A"}])
        b=project([{"idx":2,"context":"same doc","question":"B"}])
        result=census({"easy":a,"hard":b})
        self.assertTrue(result["disjoint"])
        self.assertEqual(result["overlap"]["documents"],1)
        self.assertEqual([c["rows"]["easy"] for c in result["cohorts"]],[c["rows"]["hard"] for c in result["cohorts"]])

if __name__=="__main__":
    unittest.main()
