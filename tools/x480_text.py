"""Reconstruct X479 programs transiently, execute shared recurrent bank and audit."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import resource
import time
import numpy as np
from runtime.wsp_text import compile_program,core,encode,forward
from tools.x479_pbe import eligible,split,synthesize,execute,digest
from tools.audit_x479_pbe import interpret,endpoint

SEED=480412
DTYPES=(np.float32,np.float16)

def fresh():
    rng=random.Random(SEED)
    families=("letters","digits","alnum","nonspace","upper","lower","punct")
    # New contract/length probes, not source gold or PBE induction.
    for k,family in enumerate(families):
        for direction in (0,-1):
            for col in (0,1):
                p=[("lit","["),("slice",col,(family,direction,0),(family,direction,1),("id","upper","lower")[k%3]),
                   ("slice",1-col,("abs",0,0),("abs",-1,0),"lower"),("lit","]")]
                rows=[]
                for j in range(32):
                    n=(0,1,3,8,16,31,64,128)[j%8]
                    m=(128,64,31,16,8,3,1,0)[j%8]
                    alphabet="abXYZ012345 -_.\t\x1c\x00"
                    x="".join(rng.choices(alphabet,k=n))
                    y="".join(rng.choices(alphabet,k=m))
                    rows.append((x,) if j%11==0 else (x+"é",y) if j==15 else (x,y))
                yield f"fresh-{k}-{direction}-{col}",p,rows,None
    # Absolute reversal, absent boundary, empty output and null splittable program.
    extra=[[],None,[("slice",0,("abs",24,0),("abs",-25,0),"upper")],
           [("slice",0,("digits",-4,1),("letters",3,0),"id")],
           [("lit","é")]]
    for i,p in enumerate(extra):
        yield f"fresh-extra-{i}",p,[("",),("x"*128,),("x1b2c3d4e5",),("abcd1",),("é",)],None

def source(root,cohort):
    for path in eligible(root,cohort):
        spec=json.loads((path/"spec.json").read_text())
        s=split(spec["Examples"])
        if s is None:
            continue
        demos,test,_=s
        single,composed=synthesize(demos)
        # Deduplicate equivalent literal/selector programs across policies,
        # but retain all arm memberships and their predicted rows.
        unique={}
        for arm,ps in (("single",single[:1]),("composed",composed[:1]),("agreement",composed[:8])):
            for rank,p in enumerate(ps):
                unique.setdefault(p,[]).append((arm,rank))
        if not unique:
            unique[None]=[]
        for i,(p,membership) in enumerate(unique.items()):
            yield path.name+":"+str(i),p,[x for x,y in test],(membership,[y for x,y in test])

def scope(p,row):
    return (p is not None and 1<=len(row)<=4 and
            all(len(s)<=128 and s.isascii() for s in row) and
            all(a[0]!="lit" or a[1].isascii() for a in p))

def independent(p,row):
    """Separate scanner from the numerical runtime; never uses computed endpoints."""
    in_scope=scope(p,row)
    # Non-ASCII literals invalidate output but don't change endpoint semantics;
    # only row admission suppresses trace lanes.
    state=[None]*4
    if p is not None and 1<=len(row)<=4 and all(len(s)<=128 and s.isascii() for s in row):
        for i,a in enumerate(p):
            if a[0]=="lit" or a[1]>=len(row):
                continue
            vals=[]
            for e in a[2:4]:
                try: vals.append(endpoint(row[a[1]],e))
                except IndexError: vals.append(None)
            state[i]=vals
    return interpret(p,row) if in_scope else None,state

def run(root,cohort,receipts):
    start=time.process_time()
    timings=Counter(); counts=Counter(); cases=[]
    ts=time.process_time()
    tables={str(dtype):core(dtype) for dtype in DTYPES}
    timings["shared_compile"]+=time.process_time()-ts
    for name,p,rows,meta in (fresh() if cohort=="fresh" else source(root,cohort)):
        counts["programs"]+=1
        counts["rows"]+=len(rows)
        counts["out_of_scope_non_null"]+=sum(p is not None and not scope(p,row) for row in rows)
        ts=time.process_time()
        exact=[execute(p,row) if scope(p,row) else None for row in rows]
        timings["exact"]+=time.process_time()-ts
        ts=time.process_time()
        encoded=encode(rows)
        timings["encode"]+=time.process_time()-ts
        predictions={}
        if meta is not None:
            membership,labels=meta
            counts["source_reference_rows"]+=len(rows)
            counts["source_reference_wrong"]+=sum(v is not None and v!=y for v,y in zip(exact,labels))
        for dtype in DTYPES:
            key=dtype.__name__
            ts=time.process_time()
            bank=compile_program(p,dtype)
            timings[key+"_compile"]+=time.process_time()-ts
            ts=time.process_time()
            out,states=forward(tables[str(dtype)],bank,*encoded)
            timings[key+"_forward_decode"]+=time.process_time()-ts
            counts[key+"_bank_bytes"]+=bank.nbytes
            counts[key+"_exact"]+=sum(a==b for a,b in zip(out,exact))
            counts[key+"_held"]+=out.count(None)
            counts[key+"_panels"]+=len(rows)*129
            predictions[key]={"out":out,"state":states,"bank_bytes":bank.nbytes}
        cases.append({"name":name,"program":p,"rows":rows,"exact":exact,"predictions":predictions,
                      "membership":meta[0] if meta else None})
    ts=time.process_time()
    receipts.write_text(json.dumps(cases,ensure_ascii=False,sort_keys=True))
    timings["serialization"]+=time.process_time()-ts
    return {"cohort":cohort,"counts":counts,"timing_s":timings,
            "shared_core_bytes":{dtype.__name__:tables[str(dtype)].nbytes for dtype in DTYPES},
            "cpu_s":time.process_time()-start,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "receipt_sha256":digest(cases)}

def audit(path):
    t=time.process_time()
    counts=Counter()
    cases=json.loads(path.read_text())
    for c in cases:
        p,rows=c["program"],c["rows"]
        for b,row in enumerate(rows):
            value,state=independent(p,row)
            counts["reference_rows"]+=1
            counts["baseline_mismatch"]+=int(value!=c["exact"][b])
            for key,r in c["predictions"].items():
                counts[key+"_output_mismatch"]+=int(value!=r["out"][b])
                counts[key+"_state_mismatch"]+=int(state!=r["state"][b])
                counts[key+"_checked"]+=1
    # Real bank mutations: independent references must not match corrupted tensors.
    p=[("slice",0,("digits",0,0),("digits",0,1),"id"),
       ("lit",":"),("slice",1,("letters",0,0),("letters",0,1),"upper")]
    row=("a12-34","ab")
    value,state=independent(p,row)
    for dtype in DTYPES:
        for mutation in ("ordinal","case","literal","field","release"):
            b=compile_program(p,dtype)
            if mutation=="ordinal": b.index[0,1]=1
            if mutation=="case": b.case[2]=[1,0,0]
            if mutation=="literal": b.literal[1,0]=ord("!")+1
            if mutation=="field": b.field[0]=[0,1,0,0]
            if mutation=="release": b.admitted=False
            outputs,states=forward(core(dtype),b,*encode([row]))
            counts["mutants_detected"]+=int((outputs[0],states[0])!=(value,state))
            counts["mutants_total"]+=1
    return {"counts":counts,"receipt_sha256":digest(cases),
            "cpu_s":time.process_time()-t,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}

def audit_source(root, receipt_path, prior_path):
    """Rebind source rows and each policy to the original independently audited X479 receipt."""
    from tools.audit_x479_pbe import sha, audit_one
    t=time.process_time()
    original=json.loads(prior_path.read_text())
    cases=json.loads(receipt_path.read_text())
    grouped={}
    for c in cases:
        name=c["name"].rsplit(":",1)[0]
        grouped.setdefault(name,[]).append(c)
    counts=Counter()
    assert sha(original)=="8041dbfd8ebd986384e0ce248c72a1909132d19952d488b7a57a2d334f128ab7"
    expected_names=set()
    for r in original:
        path=root/"Transformation.Text"/r["task"]
        audit_one(path,r)
        if r.get("excluded"):
            continue
        expected_names.add(r["task"])
        raw=json.loads((path/"spec.json").read_text())["Examples"]
        rows=[(tuple(e["Input"]),e["Output"]) for e in raw]
        unique=sorted({x for x,y in rows},key=lambda x:(sha(x),x))
        rows=[(x,y) for x,y in rows if x not in unique[:3]]
        row_list=[list(x) for x,y in rows]
        by_member={}
        for c in grouped[r["task"]]:
            assert c["rows"]==row_list
            for arm,k in c["membership"]:
                assert (arm,k) not in by_member
                assert c["program"]==r["programs"][arm][k]
                by_member[(arm,k)]=c
        for arm in ("single","composed","agreement"):
            n=len(r["programs"][arm])
            assert all((arm,j) in by_member for j in range(n))
            for key in ("float32","float16"):
                pred=[]
                for i,(x,y) in enumerate(rows):
                    vs=[by_member[(arm,j)]["predictions"][key]["out"][i] for j in range(n)]
                    value=vs[0] if len(vs)>=(2 if arm=="agreement" else 1) and vs[0] is not None and all(v==vs[0] for v in vs) else None
                    prior=r["predictions"][arm][i]
                    counts[key+"_"+arm+"_changed"]+=int(value!=prior)
                    counts[key+"_"+arm+"_correct"]+=int(value==y)
                    counts[key+"_"+arm+"_wrong"]+=int(value is not None and value!=y)
                    counts[key+"_"+arm+"_held"]+=int(value is None)
                    pred.append(value)
                counts[key+"_"+arm+"_task_exact"]+=int(all(v==y for v,(x,y) in zip(pred,rows)))
        counts["tasks"]+=1
        counts["rows"]+=len(rows)
    assert set(grouped)==expected_names
    return {"counts":counts,"cpu_s":time.process_time()-t,"prior_sha256":sha(original)}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("cohort",choices=("dev","test","fresh","audit","source-audit"))
    p.add_argument("receipts",type=Path)
    p.add_argument("--prior",type=Path)
    a=p.parse_args()
    print(json.dumps(audit(a.receipts) if a.cohort=="audit" else audit_source(a.root,a.receipts,a.prior) if a.cohort=="source-audit" else run(a.root,a.cohort,a.receipts),sort_keys=True,indent=2))
