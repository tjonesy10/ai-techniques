"""Data-only JevBench relation transfer: coherent does not mean correct."""
import argparse,collections,gzip,hashlib,json,math,re,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"runs/X355-heldout-001"
RELATIONS=("negation_wrapper","natural_negation","noul_as_choice","compound_negation")
CASES="src/jevbench/suites/jevbench-240/cases.jsonl"
TESTS="src/jevbench/suites/jevbench-240/tests.jsonl.gz"

def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def read(path):return [json.loads(l) for l in path.open()]
def tokens(s):return set(re.findall(r"[a-z0-9]+",s.lower()))
def jaccard(a,b):return len(a&b)/max(1,len(a|b))
def jaccard_audit(a,b):
    n=sum(t in b for t in a); return n/max(1,len(a)+len(b)-n)
def split(source):
    manifest=json.loads((DEST/"source-manifest.json").read_text())
    for name,v in manifest["files"].items():
        x=(source/name).read_bytes()
        assert hashlib.sha256(x).hexdigest()==v["sha256"] and hashlib.sha1(b"blob "+str(len(x)).encode()+b"\0"+x).hexdigest()==v["blob"]
    cases={r["id"]:r for r in read(source/CASES)}
    gold={r["id"]:r["gold"] for r in read(source/"data/gold.jsonl")}
    domains={}
    for d,sg in manifest["splits"].items():
        ordered=sorted((k for k,r in cases.items() if r["domain"]==d),key=lambda k:sha("x355-case-v1:"+k))
        assert sg=={"fit":ordered[:10],"held":ordered[10:]} and len(ordered)==20
        domains[d]=sg
    return cases,gold,domains

def support(cases,gold,ids):
    out=[]
    for cid in ids:
        c=cases[cid];st=tokens(c["state"])
        for k,q in c["questions"].items():
            y=gold[cid].get(k)
            if q["type"]=="noul" and type(y) is bool:
                out.append((sha(cid+":"+k),st,tokens(q["instructions"]),y))
    return out

def prob(train,s,q,audit=False):
    jq=jaccard_audit if audit else jaccard
    s=tokens(s);q=tokens(q)
    ranked=sorted((-(jq(q,qt)*(.2+.8*jq(s,st))),h,y) for h,st,qt,y in train)[:5]
    return (sum(r[2] for r in ranked)+1)/(len(ranked)+2)

def params(t,c,g):
    """Validate typed reduced request; return list (label, instruction, derived gold)."""
    r=t["relation"];v=t["reduced"];ts=v["targets"];req=dict(v["requests"]["variant"])
    assert ts==t["targets"] and len(set(ts))==len(ts)
    if not all(k in c["questions"] and c["questions"][k]["type"]=="noul" for k in ts):return None,"non_noul"
    if not all(type(g.get(k)) is bool for k in ts):return None,"unknown_base_gold"
    if r in ("negation_wrapper","natural_negation"):
        assert len(ts)==1
        k=ts[0];target=v["params"]["negated"];assert set(req)=={k,target} and req[k]=={"@":k}
        q=req[target];assert q["type"]=="noul" and isinstance(q["instructions"],str)
        return [("not",q["instructions"],not g[k])],None
    if r=="noul_as_choice":
        assert len(ts)==1 and set(req)==set(ts)
        q=req[ts[0]];assert q["type"]=="choice" and set(q["criteria"])=={"yes","no"} and isinstance(q["instructions"],str)
        return [("yes",q["instructions"],g[ts[0]])],None
    assert r=="compound_negation" and len(ts)==2
    p=v["params"];assert set(req)==set(ts)|{p[z] for z in ("and","nand","or_not")}
    assert all(req[k]=={"@":k} for k in ts)
    a,b=(g[k] for k in ts);y=a and b
    assert all(req[p[z]]["type"]=="noul" for z in ("and","nand","or_not"))
    return [(z,req[p[z]]["instructions"],y if z=="and" else not y) for z in ("and","nand","or_not")],None

def compose(rel,base,kind):
    p=base[0]
    if rel=="noul_as_choice":return p
    if rel in ("negation_wrapper","natural_negation"):return 1-p
    a,b=base
    return a*b if kind=="and" else 1-a*b

def scores(rows,key):
    if not rows:return None
    return {"n":len(rows),"correct":sum((r[key]>.5)==r["gold"] for r in rows),
            "accuracy":sum((r[key]>.5)==r["gold"] for r in rows)/len(rows),
            "brier":math.fsum((r[key]-r["gold"])**2 for r in rows)/len(rows)}

def aggregate(rows):
    out={}
    for arm in ("independent","typed"):
        out[arm]=scores(rows,arm)
        by=collections.defaultdict(list)
        for r in rows:by[r["test_id"]].append(r)
        coherent=wrong=0;gaps=[];bounds=[];abstained=accepted_correct=0
        for rs in by.values():
            r=rs[0];base=r["base"];kind=r["relation"]
            if kind=="compound_negation":
                a,b=base;lo,hi=max(0,a+b-1),min(a,b);x={v["kind"]:v[arm] for v in rs};assert set(x)=={"and","nand","or_not"}
                bound_error=max(0,lo-x["and"],x["and"]-hi)
                gap=max(abs(x["and"]+x["nand"]-1),abs(x["nand"]-x["or_not"]),bound_error)
                bounds.append(bound_error)
                if lo<=.5<hi:abstained+=1
                else:accepted_correct+=(lo>.5)==rs[0]["gold"]
            elif kind=="noul_as_choice":gap=abs(base[0]-r[arm])
            else:gap=abs(base[0]+r[arm]-1)
            gaps.append(gap)
            if gap<=1e-8:
                coherent+=1;wrong+=sum((v[arm]>.5)!=v["gold"] for v in rs)
        out[arm].update({"coherent_tests":coherent,"tests":len(by),"coherent_wrong_outputs":wrong,
            "mean_relation_gap":math.fsum(gaps)/len(gaps),"joint_bound_violations":sum(v>1e-8 for v in bounds),
            "joint_bound_abstentions":abstained,"joint_bound_accepted_correct":accepted_correct})
    return out

def evaluate(source,audit=False):
    cases,gold,domains=split(source)
    trains={d:support(cases,gold,v["fit"]) for d,v in domains.items()}
    prior={d:sum(r[-1] for r in t)/len(t) for d,t in trains.items()}
    held={k:d for d,v in domains.items() for k in v["held"]}
    costs={k:{"calls":0,"similarity_evaluations":0,"cpu_s":0.} for k in ("base","independent","typed")}
    def inference(d,st,q,arm):
        start=time.process_time();p=prob(trains[d],st,q,audit=audit);z=costs[arm];z["calls"]+=1;z["similarity_evaluations"]+=len(trains[d]);z["cpu_s"]+=time.process_time()-start;return p
    base={};base_rows=[]
    for cid,d in held.items():
        c=cases[cid]
        for k,q in c["questions"].items():
            y=gold[cid].get(k)
            if q["type"]!="noul" or type(y) is not bool:continue
            p=inference(d,c["state"],q["instructions"],"base")
            base[cid,k]=p;base_rows.append(dict(case_id=cid,key=k,domain=d,gold=y,lexical=p,prior=prior[d]))
    rows=[];ex=collections.Counter();seen=set()
    with gzip.open(source/TESTS,"rt") as f:
        meta=json.loads(next(f));assert len(meta["cases"])==240
        for l in f:
            t=json.loads(l);cid=t["case"];rel=t["relation"]
            if cid not in held or rel not in RELATIONS:continue
            tid=cid+":"+rel;assert tid not in seen;seen.add(tid)
            c=cases[cid];d=held[cid];spec,reason=params(t,c,gold[cid])
            if spec is None:ex[rel+":"+reason]+=1;continue
            pp=[base[cid,k] for k in t["targets"]]
            for kind,instruction,y in spec:
                indep=inference(d,c["state"],instruction,"independent")
                start=time.process_time();typed=compose(rel,pp,kind);costs["typed"]["cpu_s"]+=time.process_time()-start
                # Independent truth-table check: source gold exactly on boolean endpoints.
                if audit:
                    flags=[gold[cid][k] for k in t["targets"]]
                    expected={"not":lambda:not flags[0],"yes":lambda:flags[0],"and":lambda:all(flags),"nand":lambda:not all(flags),"or_not":lambda:any(not f for f in flags)}[kind]()
                    assert y==expected
                    if kind=="and":assert max(0,sum(pp)-1)-1e-10<=typed<=min(pp)+1e-10
                rows.append(dict(test_id=tid,case_id=cid,domain=d,relation=rel,kind=kind,targets=t["targets"],instruction_sha256=sha(instruction),base=pp,gold=y,independent=indep,typed=typed))
    report={"total":aggregate(rows),"base":{k:scores(base_rows,k) for k in ("lexical","prior")},"exclusions":dict(ex),"tests_considered":len(seen),
            "relations":{r:aggregate([v for v in rows if v["relation"]==r]) for r in RELATIONS},
            "domains":{d:aggregate([v for v in rows if v["domain"]==d]) for d in domains},"fit_rows":{d:len(t) for d,t in trains.items()},"cost":costs}
    v=report["total"];report["gates"]={"coverage":len(rows)>=100,"disjoint_all_domains":len(held)==40 and len(domains)==4,
        "typed_coherence":v["typed"]["coherent_tests"]==v["typed"]["tests"],"accuracy":v["typed"]["accuracy"]>=v["independent"]["accuracy"],
        "fewer_similarity_calls":costs["independent"]["similarity_evaluations"]>costs["typed"]["similarity_evaluations"]}
    return rows,base_rows,report

def cmp(a,b):
    a=dict(a);b=dict(b);a.pop("cost",None);b.pop("cost",None);assert a==b

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args()
    rows,base,report=evaluate(a.source,a.audit);a.output.mkdir(parents=True,exist_ok=True)
    if a.audit:
        assert rows==read(a.output/"rows.jsonl") and base==read(a.output/"base.jsonl")
        old=json.loads((a.output/"report.json").read_text());cmp(report,old)
        for arm,v in report["cost"].items():
            assert v["calls"]==old["cost"][arm]["calls"] and v["similarity_evaluations"]==old["cost"][arm]["similarity_evaluations"]
        (a.output/"audit.json").write_text(json.dumps({"verified_base":len(base),"verified_transformed":len(rows),"verified_test_ids":len(set(r["test_id"] for r in rows)),"independent_lexical_and_truth_table":True},indent=2)+"\n")
    else:
        for name,r in (("rows",rows),("base",base)):(a.output/(name+".jsonl")).write_text("".join(json.dumps(q,sort_keys=True)+"\n" for q in r))
        (a.output/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
