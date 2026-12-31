"""Bounded source-bound CLadder evaluator. Never reads gold in proposal phase."""
import argparse
import itertools as it
import json
import math
import re
import time
from fractions import Fraction as F
from pathlib import Path
from zipfile import ZipFile
from tools.x580_cladder import BLOB, SIZE, sha, unique
import hashlib

# Human-checked bindings of visible percentages in their literal order.
# Direction means whether the question asks for a positive/negative contrast.
BINDINGS = {
 321: (-1, [22,59,49,84,13], "duplicate_condition_text"),
 2188: (1, [76,28,93,47,41,97], None),
 2695: (0, [], None),
 6441: (1, [22,51], None),
 6610: (-1, [40,51,78,37], "iv_ate_not_identified"),
 15437: (1, [14,81,8], None),
 18296: (-1, [90,67,55], None),
 23887: (1, [1,34,1], None),
 24949: (1, [80,84,81,84,99,25], None),
 26786: (1, [69,31,9,64,14,82,3,26,14], "mediator_outcome_confounding"),
 27209: (1, [64,65], None),
 27763: (-1, [16,46,12], None),
}
EPS = F("0.005")
TOL = F("0.0000000001")

def flat(value):
    if isinstance(value, list):
        return [x for v in value for x in flat(v)]
    return [F(value)]

def spec(key):
    left, _, right = key[2:-1].partition("|")
    return left.strip(), tuple(x.strip() for x in right.split(",") if x.strip())

def cells(value, n):
    if n == 0 and isinstance(value,list) and len(value)==1:
        value=value[0]
    if n == 0:
        if isinstance(value,(list,dict)) or not 0<=value<=1: raise ValueError("invalid CPT probability")
        return {(): F(value)}
    if not isinstance(value,list) or len(value)!=2: raise ValueError("CPT shape")
    return {(i,)+k:v for i,x in enumerate(value) for k,v in cells(x,n-1).items()}

class SCM:
    def __init__(self, model):
        self.cpt={}
        for key,value in model["params"].items():
            var,parents=spec(key)
            if var in self.cpt: raise ValueError("duplicate variable")
            self.cpt[var]=(parents,cells(value,len(parents)))
        self.edges={(p,v) for v,(parents,_) in self.cpt.items() for p in parents}
        if self.edges!={tuple(e.split("->")) for e in model["structure"].split(",")}:
            raise ValueError("graph/model mismatch")
        self.order=[]
        while len(self.order)<len(self.cpt):
            ready=[v for v,(ps,_) in self.cpt.items() if v not in self.order and set(ps)<=set(self.order)]
            if not ready: raise ValueError("cyclic or missing mechanism")
            self.order.extend(ready)
        if self.mass({})!=1: raise ValueError("normalization")
    def mass(self,event,do=None):
        do=do or {}
        total=F(0)
        for bits in it.product((0,1),repeat=len(self.order)):
            state=dict(zip(self.order,bits))
            if any(state[k]!=v for k,v in (event|do).items()): continue
            if any(k in event and event[k]!=v for k,v in do.items()): continue
            p=F(1)
            for v,(parents,table) in self.cpt.items():
                if v in do:continue
                value=table[tuple(state[x] for x in parents)]
                p*=value if state[v] else 1-value
            total+=p
        return total
    def prob(self,event,cond=None,do=None):
        cond=cond or {}
        if any(k in cond and cond[k]!=v for k,v in event.items()): return F(0)
        return self.mass(event|cond,do)/self.mass(cond,do)
    def p(self,v,cond=None,do=None):
        return self.prob({v:1},cond,do)
    def ate(self):
        return self.p("Y",do={"X":1})-self.p("Y",do={"X":0})
    def reach(self,src,dst):
        reached={src}
        for v in self.order:
            if any(a in reached and b==v for a,b in self.edges): reached.add(v)
        return dst in reached

def term(s,key):
    left,parents=spec(key)
    def assignments(t):
        return {a.strip():int(b.strip()) for a,b in (x.split("=") for x in t.split(","))}
    if "=" in left: return [s.prob(assignments(left))]
    return [s.p(left,dict(zip(parents,bits))) for bits in it.product((0,1),repeat=len(parents))]

def rounded_interval(vals,fun):
    spans=[(max(F(0),F(n,100)-EPS),min(F(1),F(n,100)+EPS)) for n in vals]
    corners=[fun(*x) for x in it.product(*spans)]
    return min(corners),max(corners)

def classify(dx,direction,lo,hi):
    if direction==0:
        if dx!=0: raise ValueError("not structural zero")
        return "yes"
    if abs(dx)<EPS or not(lo>0 or hi<0): return "hold"
    if (dx>0)!=(lo>0): raise ValueError("exact/rounded sign mismatch")
    return "yes" if dx*direction>0 else "no"

def load_rows(path, cohort_path):
    b=path.read_bytes()
    if len(b)!=SIZE or hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=BLOB:
        raise ValueError("archive identity")
    cohort=json.loads(cohort_path.read_text(),object_pairs_hook=unique)
    if sha(b)!=cohort["archive_sha256"]: raise ValueError("archive SHA256")
    selected={r["id"]:r for r in cohort["cohort"] if r["split"]=="qualification"}
    if set(selected)!=set(BINDINGS): raise ValueError("cohort changed")
    names=["cladder-v1-meta-models.json","cladder-v1-q-balanced.json"]
    with ZipFile(path) as z:
        payload=[z.read(n) for n in names]
    if any(sha(p)!=cohort["members"][n] for n,p in zip(names,payload)): raise ValueError("member digest")
    models,questions=[json.loads(p,parse_float=F,object_pairs_hook=unique) for p in payload]
    required_models={r["model"] for r in selected.values()}
    model_by_id={m["model_id"]:m for m in models if m["model_id"] in required_models}
    seen=set()
    for row in questions:
        qid=row["question_id"]
        if qid not in selected: continue
        if qid in seen: raise ValueError("duplicate question")
        seen.add(qid)
        meta=row["meta"]; c=selected[qid]; m=model_by_id[c["model"]]
        if (meta["model_id"],meta["story_id"],meta["graph_id"],meta["query_type"],meta["rung"])!=(c["model"],c["story"],c["graph"],c["query"],c["rung"]): raise ValueError("row identity")
        if (m["story_id"],m["graph_id"])!=(c["story"],c["graph"]):raise ValueError("model identity")
        prompt="\n\n".join((m["background"],row["given_info"],row["question"]))
        if sha(prompt.encode())!=c["prompt_sha256"]:raise ValueError("prompt identity")
        # These are the only question fields passed to evaluation.
        yield c, m, row["given_info"], row["question"], meta["given_info"]
    if seen!=set(selected):raise ValueError("missing qualification questions")

def evaluate(c,m,visible,question,given):
    i=c["id"]
    direction,percent,reason=BINDINGS[i]
    if list(map(int,re.findall(r"(\d+)%",visible)))!=percent:raise ValueError("literal percentage sequence")
    s=SCM(m); bounds=None; checks=0; details={}
    if i==2695:
        px=s.p("X",{"V3":1});py=s.p("Y",{"V3":1});j=s.prob({"X":1,"Y":1},{"V3":1})
        corr=float(j-px*py)/math.sqrt(float(px*(1-px)*py*(1-py)))
        if abs(corr-float(next(iter(given.values()))))>float(TOL) or abs(corr-float(re.search(r"-?\d+\.\d+",visible).group()))>float(EPS):raise ValueError("correlation discrepancy")
        if s.reach("X","Y"):raise ValueError("collider causal path")
        dx=s.ate();checks=1
        details={"pearson":corr,"conditional_risk_difference":float(s.p("Y",{"X":1,"V3":1})-s.p("Y",{"X":0,"V3":1})),"source_key_mislabels_pearson":True}
        lo=hi=F(0)
    else:
        values=[]; metadata_mismatches=[]
        for k,v in given.items():
            calc=term(s,k);metadata=flat(v)
            if len(calc)!=len(metadata):raise ValueError("given probability shape mismatch")
            for j,(a,b) in enumerate(zip(calc,metadata)):
                if abs(a-b)>TOL:metadata_mismatches.append({"term":k,"cell":j,"reconstructed":float(a),"source":float(b)})
            values.extend(metadata);checks+=len(calc)
        exact_values=[a for k in given for a in term(s,k)]
        if metadata_mismatches:
            details["source_probability_mismatches"]=metadata_mismatches
            reason=(reason+"; " if reason else "")+"source_probability_mismatch"
        if len(values)!=len(percent) or any(abs(v-F(p,100))>EPS for v,p in zip(values,percent)):raise ValueError("printed probability mismatch")
        if i==321:
            if visible.count("CEOs who fire employees")!=4: raise ValueError("duplicate text review")
            dx=s.ate()
        elif i==2188:
            y00,y01,_,_,m0,m1=exact_values
            dx=(s.p("V2",do={"X":1})-s.p("V2",do={"X":0}))*(s.p("Y",do={"X":0,"V2":1})-s.p("Y",do={"X":0,"V2":0}))
            fun=lambda a,b,c,d,e,f:(f-e)*(b-a)
            if fun(*exact_values)!=dx:raise ValueError("NIE formula mismatch")
            bounds=rounded_interval(percent,fun)
        elif i==6441:
            dx=s.ate()
            fun=lambda a,b:b-a
            if fun(*exact_values)!=dx:raise ValueError("chain formula mismatch")
            bounds=rounded_interval(percent,fun)
        elif i==6610:
            dx=s.ate()
            details["wald_ratio"]=float((values[1]-values[0])/(values[3]-values[2]))
        elif i in (15437,23887,27763):
            dx=s.p("Y",{"X":1})-s.p("Y",{"X":0})
            fun=lambda p,a,b:b*(1-p)-a*p
            if (fun(*exact_values)>0)!=(dx>0):raise ValueError("association formula mismatch")
            bounds=rounded_interval(percent,fun)
            details["rounding_bound_units"]="cross_multiplied_risk_difference"
        elif i==18296:
            dx=s.p("Y")-F(1,2)
            fun=lambda p,a,b:(1-p)*a+p*b-F(1,2)
            if fun(*exact_values)!=dx:raise ValueError("marginal formula mismatch")
            bounds=rounded_interval(percent,fun)
        elif i==24949:
            dx=sum(s.prob({"V1":h},{"X":1})*(s.p("V3",do={"X":0})-s.p("V3",do={"X":1}))*(s.p("Y",do={"V1":h,"V3":1})-s.p("Y",do={"V1":h,"V3":0})) for h in (0,1))
            fun=lambda a,b,c,d,e,f:(e-f)*(d-c)
            if fun(*exact_values)!=dx:raise ValueError("ETT formula mismatch")
            bounds=rounded_interval(percent,fun)
        elif i==26786:
            dx=sum(s.prob({"V2":h})*s.prob({"V3":v},{"V2":h},do={"X":0})*(s.p("Y",do={"X":1,"V2":h,"V3":v})-s.p("Y",do={"X":0,"V2":h,"V3":v})) for h,v in it.product((0,1),repeat=2))
        elif i==27209:
            dx=s.ate()
            fun=lambda a,b:b-a
            if fun(*exact_values)!=dx:raise ValueError("ATE formula mismatch")
            bounds=rounded_interval(percent,fun)
        else:raise ValueError("unsupported ID")
        lo,hi=bounds or (F(0),F(0))
    decision="hold" if reason else classify(dx,direction,lo,hi)
    if decision=="hold" and reason is None:reason="rounding_or_near_zero"
    return {"id":i,"rung":c["rung"],"model":c["model"],"prompt_sha256":c["prompt_sha256"],"query":c["query"],"direction":direction,"contrast_exact":str(dx),"contrast":float(dx),"rounding_bounds":[float(lo),float(hi)] if bounds else None,"probability_checks":checks,"decision":decision,"hold_reason":reason,**details}

def run(path,cohort,out):
    start=time.process_time()
    records=sorted([evaluate(*r) for r in load_rows(path,cohort)],key=lambda r:r["id"])
    output={"schema":"x581-proposal-v1","cohort_sha256":sha(cohort.read_bytes()),"archive_sha256":sha(path.read_bytes()),"records":records,"cpu_s":time.process_time()-start}
    out.write_text(json.dumps(output,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--cohort",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();run(a.input,a.cohort,a.output)
