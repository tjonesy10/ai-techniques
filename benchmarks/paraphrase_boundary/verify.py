"""Check all paired labels and receipts, independent SAT oracle for accepted checked inputs."""
import argparse,hashlib,json,copy,sys
from pathlib import Path
from collections import Counter
from sympy import symbols,And,Or,Not
from sympy.logic.inference import satisfiable
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.checked_normalization import normalize,verify_normalization
from src.logic_grounding import compile_rule_context
from benchmarks.paraphrase_boundary.fixtures import VARIANTS,KINDS,COUNT,START,transform,expected,UNSUPPORTED

def oracle(text):
    n,c,q=compile_rule_context(text)
    a=symbols(f"x1:{n+1}")
    def sat(lit):
        f=And(*(Or(*(a[abs(x)-1] if x>0 else Not(a[abs(x)-1]) for x in cl)) for cl in c+((lit,),)))
        return satisfiable(f,algorithm="dpll2") is not False
    return {(False,True):"true",(True,False):"false",(True,True):"unknown",(False,False):"inconsistent"}[(sat(-q),sat(q))]

def verify(data,run):
    report=json.loads((run/"report.json").read_text());assert report["rows"]==COUNT*len(KINDS) and report["variants"]==len(VARIANTS)
    result={};controls=Counter()
    for k in KINDS:
        raw=(data/f"{k}-{START}.jsonl").read_bytes();assert hashlib.sha256(raw).hexdigest()==report["input_hashes"][f"{k}-{START}.jsonl"]
        rows=[]
        for i in range(0,COUNT,8):
            name=f"{k}-{START+i}.jsonl";b=(run/name).read_bytes();assert hashlib.sha256(b).hexdigest()==report["output_hashes"][name]
            rows.extend(json.loads(x) for x in b.decode().splitlines())
        assert len(rows)==COUNT
        counts={m:Counter() for m in ("strict","checked","lossy")}
        categories={v:{m:Counter() for m in counts} for v in VARIANTS}
        for line,r in zip(raw.decode().splitlines(),rows):
            x=json.loads(line);assert r["id"]==x["id"] and r["label"]==x["answer"] and r["source_sha"]==hashlib.sha256(line.encode()).hexdigest()
            # Independent oracle on the original, not the variant generator's labels.
            assert oracle(x["context"])==x["answer"]
            assert [z["variant"] for z in r["variants"]]==list(VARIANTS)
            for v,row in zip(VARIANTS,r["variants"]):
                text=transform(x["context"],v);gold=expected(x["answer"],v)
                assert row["expected"]==gold and row["input_sha"]==hashlib.sha256(text.encode()).hexdigest()
                assert row["changed"]==(text!=x["context"])
                for m,res in row["results"].items():
                    for c in (counts[m],categories[v][m]):
                        c["rows"]+=1;c["changed"]+=row["changed"]
                        if gold=="abstain":c["unsupported"]+=1;c["unsafe_accept"]+=res["answer"]!="abstain"
                        else:
                            c["supported"]+=1;c["correct"]+=res["answer"]==gold
                            c["wrong_answer"]+=res["answer"] not in (gold,"abstain")
                            c["abstain_supported"]+=res["answer"]=="abstain"
                        c["elapsed_ns"]+=res["ns"]
                checked=row["results"]["checked"]
                if checked["answer"]!="abstain":
                    t,receipt=normalize(text)
                    assert verify_normalization(text,t,checked["receipt"]) and checked["receipt"]==receipt
                    assert hashlib.sha256(t.encode()).hexdigest()==checked["target_sha"]
                    assert oracle(t)==checked["answer"]
                    controls["independent_accepted"]+=1
                    # Keep final answer unchanged but corrupt original/rewritten input binding.
                    bad=copy.deepcopy(receipt);bad["source_sha"]="0"*64
                    assert not verify_normalization(text,t,bad);controls["stale_source"]+=1
                    altered=t.replace(" $query$ ",". Bob is blue $query$ ",1)
                    bad=copy.deepcopy(receipt);bad["target_sha"]=hashlib.sha256(altered.encode()).hexdigest()
                    assert not verify_normalization(text,altered,bad);controls["invented_fact"]+=1
                    bad=copy.deepcopy(receipt);bad["operations"]=bad["operations"][:-1]
                    assert not verify_normalization(text,t,bad);controls["missing_operation"]+=1
        result[k]=dict(totals={m:dict(c) for m,c in counts.items()},variants={v:{m:dict(c) for m,c in d.items()} for v,d in categories.items()})
    result["controls"]=dict(controls)
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--run",type=Path,required=True);a=p.parse_args()
    result=verify(a.data,a.run);(a.run/"summary.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps({k:(v["totals"] if "totals" in v else v) for k,v in result.items()},indent=2))
