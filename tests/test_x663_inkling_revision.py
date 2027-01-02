import hashlib,json,tempfile,unittest
from pathlib import Path
from tools.x663_inkling_revision import SOURCE,STATES,digest,score,write
from tools.audit_x663 import audit
class TestScore(unittest.TestCase):
    def make(self,out,wrong=False,missing=False):
        tasks=json.loads((SOURCE/"contracts.json").read_text()); manifest=json.loads((SOURCE/"manifest.json").read_text())
        rows=[]
        for i,m in enumerate(manifest):
            if missing and i==0:continue
            j=m["options"].index(tasks[m["task"]]["target"])
            if wrong and i==0:j=(j+1)%4
            vals=["0"]*6;vals[j]="1"
            rows.append("\t".join([m["id"],"44","41","ABCD"[j],"1","1",*vals]))
        raw=out/"raw.tsv";raw.write_text("LOAD\t1\t1\n"+"\n".join(rows)+"\n")
        write(out/"process.json",dict(exit_code=0 if not missing else 124,cpu_s=25,raw_sha256=digest(raw),input_sha256=digest(SOURCE/"inputs.tsv"),runtime_rev=STATES["inkling3"][2],weight_sha256=STATES["inkling3"][3],loop_override=0))
    def test_exact(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);self.make(out);score(out);s=audit(out);self.assertEqual(s["both_correct"],12)
    def test_wrong(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);self.make(out,wrong=True);score(out);s=audit(out);self.assertEqual(s["both_correct"],11);self.assertEqual(s["wrong_nonhold"],1)
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);self.make(out,missing=True);score(out);s=audit(out);self.assertEqual(s["actual_forwards"],23);self.assertFalse(json.loads((out/"score.json").read_text())["qualification"])
    def test_digest_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);self.make(out);(out/"raw.tsv").write_text("bad")
            with self.assertRaises(AssertionError):score(out)
    def test_recount_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d);self.make(out);score(out);p=out/"score.json";s=json.loads(p.read_text());s["both_correct"]=11;write(p,s)
            with self.assertRaises(AssertionError):audit(out)
if __name__=="__main__":unittest.main()
