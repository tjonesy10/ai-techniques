"""Independent recursive float reconstruction and post-freeze gold comparison."""
import argparse
import copy
import hashlib
import itertools
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from zipfile import ZipFile

def digest(data):
    return hashlib.sha256(data).hexdigest()

def distribution(model,fixed=None):
    fixed=fixed or {}
    pending={}
    for key,table in model["params"].items():
        target,*parents=key[2:-1].replace("|",",").split(",")
        pending[target.strip()]=(tuple(p.strip() for p in parents),table)
    order=[]
    while pending:
        for name,(parents,table) in list(pending.items()):
            if set(parents)<=set(x[0] for x in order):
                order.append((name,parents,table));del pending[name];break
        else:raise ValueError("cycle")
    rows=[]
    def walk(index,state,mass):
        if index==len(order):
            rows.append((state,mass));return
        var,parents,table=order[index]
        if var in fixed:
            walk(index+1,{**state,var:fixed[var]},mass);return
        for parent in parents:table=table[state[parent]]
        if isinstance(table,list):table=table[0]
        if not 0<=table<=1:raise ValueError("bad audit probability")
        walk(index+1,{**state,var:0},mass*(1-table))
        walk(index+1,{**state,var:1},mass*table)
    walk(0,{},1.0)
    if abs(sum(p for _,p in rows)-1)>1e-12:raise ValueError("audit normalization")
    return rows

def probability(rows,event,condition=None):
    condition=condition or {}
    eligible=[(s,p) for s,p in rows if all(s[k]==v for k,v in condition.items())]
    return sum(p for s,p in eligible if all(s[k]==v for k,v in event.items()))/sum(p for _,p in eligible)

def contrast(i,model):
    rows=distribution(model)
    def p(v,c=None):return probability(rows,{v:1},c)
    def y(do):return probability(distribution(model,do),{"Y":1})
    if i in (321,2695,6441,6610,27209):return y({"X":1})-y({"X":0})
    if i in (15437,23887,27763):
        return p("Y",{"X":1})-p("Y",{"X":0})
    if i==18296:return p("Y")-.5
    if i==2188:return (p("V2",{"X":1})-p("V2",{"X":0}))*(p("Y",{"X":0,"V2":1})-p("Y",{"X":0,"V2":0}))
    if i==24949:
        # Factual X=1 population, mediator intervention (X has no direct Y path).
        return sum(probability(rows,{"V1":h},{"X":1})*(p("V3",{"X":0})-p("V3",{"X":1}))*(p("Y",{"V1":h,"V3":1})-p("Y",{"V1":h,"V3":0})) for h in (0,1))
    if i==26786:
        return sum(probability(rows,{"V2":h,"V3":v},{"X":0})*(p("Y",{"X":1,"V2":h,"V3":v})-p("Y",{"X":0,"V2":h,"V3":v})) for h,v in itertools.product((0,1),repeat=2))
    raise ValueError("unknown row")

def checked_receipt(c,r,model,q):
    if any(r[k]!=c[k] for k in ("id","model","rung","query","prompt_sha256")):raise ValueError("receipt binding")
    if digest("\n\n".join((model["background"],q["given_info"],q["question"])).encode())!=c["prompt_sha256"]:raise ValueError("audit text binding")
    delta=contrast(c["id"],model)
    if abs(delta-r["contrast"])>1e-12:raise ValueError("audit value mismatch")
    if r["decision"]!="hold":
        # Independently read question direction: literal no-effect, positive,
        # or negative contrast; ETT contrast is counterfactual minus factual.
        direction={2188:1,2695:0,6441:1,15437:1,18296:-1,24949:1,27763:-1}[c["id"]]
        if r["direction"]!=direction:raise ValueError("audit polarity")
        expected="yes" if (direction==0 and abs(delta)<1e-12) or delta*direction>0 else "no"
        if r["decision"]!=expected:raise ValueError("audit incorrect decision")
    return delta

def run(source,cohort_path,receipt,out):
    start=time.process_time()
    c=json.loads(cohort_path.read_text());a=json.loads(receipt.read_text())
    if digest(source.read_bytes())!=a["archive_sha256"] or a["archive_sha256"]!=c["archive_sha256"] or digest(cohort_path.read_bytes())!=a["cohort_sha256"]:raise ValueError("manifest mismatch")
    selected={r["id"]:r for r in c["cohort"] if r["split"]=="qualification"}
    if len(a["records"])!=12 or {r["id"] for r in a["records"]}!=set(selected):raise ValueError("cohort mismatch")
    with ZipFile(source) as z:
        models=json.loads(z.read("cladder-v1-meta-models.json"))
        qs=json.loads(z.read("cladder-v1-q-balanced.json"))
    needed={c["model"] for c in selected.values()}
    models={m["model_id"]:m for m in models if m["model_id"] in needed}
    qs={q["question_id"]:q for q in qs if q["question_id"] in selected}
    records=[]
    for r in a["records"]:
        c=selected[r["id"]];m=models[c["model"]];q=qs[c["id"]]
        delta=checked_receipt(c,r,m,q)
        # Gold is accessed only here after frozen proposal and numerical audit.
        gold=q["answer"].strip().casefold()
        if gold not in ("yes","no"):raise ValueError("gold schema")
        records.append({"id":r["id"],"independent_contrast":delta,"gold":gold,"decision":r["decision"],"matches":None if r["decision"]=="hold" else gold==r["decision"]})
    from tools.x581_causal import SCM,load_rows
    def reject(fn):
        try:fn()
        except (ValueError,KeyError):return True
        return False
    base=next(r for r in a["records"] if r["id"]==2188);c=selected[2188];m=models[c["model"]];q=qs[2188]
    with TemporaryDirectory() as td:
        p=Path(td)/"wrong.zip"
        b=bytearray(source.read_bytes());b[-1]^=1;p.write_bytes(b)
        bad_source=reject(lambda:list(load_rows(p,cohort_path)))
        changed=json.loads(cohort_path.read_text())
        next(r for r in changed["cohort"] if r["id"]==2188)["prompt_sha256"]="0"*64
        p=Path(td)/"cohort.json";p.write_text(json.dumps(changed))
        bad_prompt=reject(lambda:list(load_rows(source,p)))
    bad=copy.deepcopy(m);bad["params"]["p(X)"]=2
    mutants={"source_identity":bad_source,"prompt_identity":bad_prompt,
        "invalid_cpt":reject(lambda:SCM(bad)),
        "flipped_polarity":reject(lambda:checked_receipt(c,{**base,"direction":-base["direction"]},m,q)),
        "cross_model_receipt":reject(lambda:checked_receipt(c,{**base,"model":base["model"]+1},m,q))}
    admitted=[r for r in records if r["decision"]!="hold"]
    result={"proposals_sha256":digest(receipt.read_bytes()),"records":records,"mutants":mutants,"admitted":len(admitted),"matches":sum(r["matches"] is True for r in records),"rungs":sorted({selected[r["id"]]["rung"] for r in admitted}),"qualification_gate":len(admitted)>=10 and len({selected[r["id"]]["rung"] for r in admitted})==3,"cpu_s":time.process_time()-start}
    out.write_text(json.dumps(result,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("source","cohort","receipt","output"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();run(a.source,a.cohort,a.receipt,a.output)
