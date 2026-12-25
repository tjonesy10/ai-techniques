"""Replay certificates, independently check full formula and cited UNSAT subset."""
import argparse
from collections import Counter
import copy,hashlib,json,sys,time
from pathlib import Path
from sympy import symbols,And,Or,Not
from sympy.logic.inference import satisfiable
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.source_certificates import ground,formula
from src.certificate_check import check,InvalidCertificate
from src.logic_grounding import compile_rule_context
from benchmarks.source_certificate.evaluate import STARTS,COUNT,KINDS,SIDES

def oracle(n,clauses):
    xs=symbols(f"x1:{n+1}")
    return satisfiable(And(*(Or(*(xs[abs(x)-1] if x>0 else Not(xs[abs(x)-1]) for x in c)) for c in clauses)),algorithm="dpll2") is not False

def classify(pair):
    return {(False,True):"true",(True,False):"false",(True,True):"unknown",(False,False):"inconsistent"}[pair]

def rejected(p,side,cert):
    try:check(p,side,cert)
    except InvalidCertificate:return
    raise AssertionError("accepted mutated certificate")

def branch(node):
    if "split" in node:return node
    return None

def verify(run,data):
    report=json.loads((run/"report.json").read_text());metrics={}
    for kind in KINDS:
        c=Counter();ids=set()
        for start in STARTS:
            name=f"{kind}-{start}.jsonl";raw=(data/name).read_bytes();out=(run/name).read_bytes()
            assert hashlib.sha256(raw).hexdigest()==report["input_hashes"][name]
            assert hashlib.sha256(out).hexdigest()==report["output_hashes"][name]
            lines=raw.decode().splitlines();rows=out.decode().splitlines();assert len(lines)==len(rows)==COUNT
            for i,(l,y) in enumerate(zip(lines,rows),start):
                x=json.loads(l);r=json.loads(y);c["rows"]+=1;ids.add(x["id"])
                assert r["kind"]==kind and r["line"]==i and r["id"]==x["id"] and r["label"]==x["answer"] and r["source_sha"]==hashlib.sha256(l.encode()).hexdigest()
                try:p=ground(x["context"])
                except ValueError:assert "error" in r;c["unsupported"]+=1;continue
                assert "error" not in r and len(r["certificates"])==2
                # Check clause-index provenance against exact nonempty source sentences.
                body=x["context"].split(" $query$ ")[0]
                sentences=[s for s in body.split(".") if s.strip()]
                assert len(sentences)==r["sentences"] and all(1<=s<=len(sentences) for s,_ in p.origins)
                n,raw_c,q=compile_rule_context(x["context"])
                booleans=[];c["supported"]+=1
                for idx,(side,cert) in enumerate(zip(SIDES,r["certificates"])):
                    t=time.perf_counter_ns();v=check(p,side,cert);c["check_ns"]+=time.perf_counter_ns()-t
                    cs,origins=formula(p,side);expected=oracle(n,raw_c+(((-q if side=="not_query" else q),),))
                    assert v["sat"]==expected
                    booleans.append(expected);c["formula_sides"]+=1
                    c["producer_ns"]+=r["producer_ns"][idx];c["proof_nodes"]+=v["nodes"];c["unit_steps"]+=v["unit_steps"]
                    c["certificate_bytes"]+=len(json.dumps(cert,separators=(",",":")).encode())
                    # Label-only baseline would accept exactly same correct answer despite these mutations.
                    bad=copy.deepcopy(cert);bad["context_sha"]="0"*64;rejected(p,side,bad);c["stale_rejected"]+=1
                    bad=copy.deepcopy(cert);bad["side"]="query" if side=="not_query" else "not_query";rejected(p,side,bad);c["swap_rejected"]+=1
                    if expected:
                        c["sat_models"]+=1
                        bits=list(cert["bits"]);bits[abs(p.query)-1]="0" if bits[abs(p.query)-1]=="1" else "1"
                        bad=copy.deepcopy(cert);bad["bits"]="".join(bits);rejected(p,side,bad);c["model_rejected"]+=1
                    else:
                        c["unsat_proofs"]+=1
                        # Cited clauses alone must be unsatisfiable. Test at original-sentence granularity too.
                        indices=[z[0] for z in cert["cites"]];assert not oracle(n,tuple(cs[j] for j in indices))
                        selected=set(v["cited_sentences"])
                        assert not oracle(n,tuple(cl for cl,origin in zip(cs,origins) if origin[0] in selected or origin[0]==0))
                        c["cited_subset_unsat"]+=1;c["cited_sentences"]+=len(selected);c["full_sentences_unsat"]+=len(sentences)
                        bad=copy.deepcopy(cert);bad["cites"][0][1]=-1;rejected(p,side,bad);c["citation_rejected"]+=1
                        bad=copy.deepcopy(cert);a=bad["proof"]
                        while "conflict" not in a:a=a["false"]
                        a["conflict"]=len(cs);rejected(p,side,bad);c["conflict_rejected"]+=1
                        if "split" in cert["proof"]:
                            bad=copy.deepcopy(cert);del bad["proof"]["true"];rejected(p,side,bad);c["missing_branch_rejected"]+=1
                        # Change an implied literal's sign, if proof has a unit.
                        bad=copy.deepcopy(cert);node=bad["proof"]
                        while not node["u"] and "split" in node:node=node["false"]
                        if node["u"]:
                            node["u"][0][0]*=-1;rejected(p,side,bad);c["unit_rejected"]+=1
                claim=classify(tuple(booleans));assert claim==r["claim"]
                c["label_match"]+=claim==x["answer"]
        c["unique_ids"]=len(ids);metrics[kind]=dict(c)
    # Non-grammar inputs must fail on the compiler, rather than fabricate proof.
    invalid=["Some dog is red $query$ The dog is red.","If someone sees it then it is big $query$ The dog is big.","The dog is probably red $query$ The dog is red.","Bob is red $query$ Someone is red.","Bob is red $query$ Bob could be red.","If someone is big or nice then they are red $query$ Bob is red."]
    for text in invalid:
        try:ground(text)
        except ValueError:continue
        raise AssertionError("unsupported syntax accepted")
    metrics["unsupported_controls"]=len(invalid)
    return metrics

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--data",type=Path,required=True);a.add_argument("--run",type=Path,required=True);v=a.parse_args()
    counts=verify(v.run,v.data);print(json.dumps(counts,indent=2));(v.run/"summary.json").write_text(json.dumps(counts,indent=2)+"\n")
