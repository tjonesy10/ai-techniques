"""Parse tightly templated English causal rules, enumerate finite worlds: no source execution."""
import argparse,collections,itertools,json,hashlib,math,re,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/"runs/X362-heldout-001"
NAME=r"[A-Za-z][A-Za-z0-9]*"
LIT=rf"(?:not )?{NAME}"
class Invalid(ValueError):pass
def req(ok,why):
    if not ok:raise Invalid(why)
def literal(s):
    s=s.strip();m=re.fullmatch(rf"(not )?({NAME})",s)
    req(m is not None,"literal");return (m[2],not bool(m[1]))
def expr(s):
    s=s.strip().removesuffix(" together")
    req(not (" and " in s and " or " in s),"mixed_operator")
    op="and" if " and " in s else "or" if " or " in s else "single"
    parts=s.split(" "+op+" ") if op!="single" else [s]
    return (op,[literal(x) for x in parts])
def parse(info,query):
    req(info.startswith("We know that "),"prefix")
    rule,sep,suffix=info[len("We know that "):].partition(".")
    req(bool(sep),"rule_terminator")
    chunks=re.split(rf",\s*(?=(?:and )?{LIT}(?:(?: and | or ){LIT})*(?: together)? causes? )",rule)
    rules={}
    for ch in chunks:
        m=re.fullmatch(r"(.+?) causes? (.+)",ch.strip().removeprefix("and "))
        req(m is not None,"clause")
        op,lits=expr(m[1])
        for v in re.split(r",\s*(?:and )?| and ",m[2]):
            name,positive=literal(v);req(name not in rules,"duplicate_effect");rules[name]=(op,lits,positive)
    req(bool(rules),"no_rules")
    obs={};prior={}
    suffix=suffix.strip()
    for m in re.finditer(rf"({NAME})\s*~\s*Bern\((0(?:\.\d+)?|1(?:\.0+)?)\)\s*\.?\s*",suffix):
        p=float(m[2]);req(m[1] not in prior and 0<=p<=1,"prior");prior[m[1]]=p
    suffix=re.sub(rf"({NAME})\s*~\s*Bern\((0(?:\.\d+)?|1(?:\.0+)?)\)\s*\.?\s*","",suffix).strip()
    if suffix:
        req(suffix.startswith("We observed "),"observation_prefix")
        for v in suffix[len("We observed "):].strip().rstrip(".").split(" and "):
            v=v.strip()
            if v.endswith(" not occurs") or v.endswith(" not occur"):v="not "+v.split()[0]
            else:v=re.sub(r" occurs?$","",v)
            name,positive=literal(v);req(name not in obs,"duplicate_observation");obs[name]=positive
    m=re.fullmatch(rf"Would ({NAME}) occur if not ({NAME}) instead of ({NAME})\?",query)
    factual={}
    if m:
        req(m[2]==m[3],"different_treatment")
        target=m[1];intervention={m[2]:False};factual={m[2]:True}
    else:
        m=re.fullmatch(rf"Would ({NAME}) occur if not ({NAME}) and not ({NAME})\?",query)
        if m:target=m[1];intervention={m[2]:False,m[3]:False}
        else:
            m=re.fullmatch(rf"Assume not ({NAME}), and based on this assumption, further suppose not ({NAME})\. Would ({NAME}) occur\?",query)
            req(m is not None,"query");target=m[3];intervention={m[1]:False,m[2]:False}
        req(len(intervention)==2,"duplicate_intervention")
    variables=set(rules)|{n for _,ls,_ in rules.values() for n,_ in ls}
    req(set(obs)|set(prior)|set(intervention)|{target}<=variables,"unknown_variable")
    roots=sorted(variables-set(rules));req(len(roots)<=12 and len(variables)<=16,"world_limit")
    req(set(prior)<=set(roots),"nonroot_prior")
    order=[];known=set(roots)
    while len(known)<len(variables):
        avail=sorted(n for n,(o,ls,pos) in rules.items() if n not in known and all(v in known for v,_ in ls))
        req(bool(avail),"cycle");known.update(avail);order+=avail
    return dict(rules=rules,obs=obs,prior=prior,roots=roots,order=order,target=target,intervention=intervention,factual=factual,variables=sorted(variables))
def value(rule,world):
    op,ls,pos=rule
    b=[world[v]==p for v,p in ls]
    v=all(b) if op in ("single","and") else any(b)
    return v==pos
def forward(p,root,do):
    state={**root,**do}
    for n in p["order"]:
        if n not in do:state[n]=value(p["rules"][n],state)
    return state
def alternative(p,root,do):
    # Independent eager fixed-point evaluation, with alternative De Morgan operator implementation.
    state={**root,**do};remaining=set(p["rules"])-set(do)
    while remaining:
        old=len(remaining)
        for n in sorted(remaining):
            op,ls,pos=p["rules"][n]
            if not all(v in state for v,_ in ls):continue
            true_count=sum(int(state[v])==int(b) for v,b in ls)
            z=int(true_count==len(ls)) if op!="or" else int(true_count>0)
            state[n]=bool(z if pos else 1-z);remaining.remove(n)
        assert len(remaining)<old
    return state
def weights(p,root):
    return math.prod(p["prior"].get(v,.5) if b else 1-p["prior"].get(v,.5) for v,b in root.items())
def summarize(vals):
    if not vals:return dict(answer="inconsistent",weighted=None,p=None,n=0,n1=0)
    n=len(vals);n1=sum(b for b,w in vals);pr=math.fsum(w for b,w in vals if b)/math.fsum(w for b,w in vals)
    return dict(answer="yes" if n1==n else "no" if n1==0 else "unknown",weighted="yes" if pr>0.5+1e-12 else "no",p=pr,n=n,n1=n1)
def solve(p):
    vals={k:[] for k in ("main","observation_only","clamp")}
    for b in itertools.product((False,True),repeat=len(p["roots"])):
        root=dict(zip(p["roots"],b));w=weights(p,root)
        if not w:continue
        fact=forward(p,root,{})
        counter=forward(p,root,p["intervention"])[p["target"]]
        if all(fact[v]==z for v,z in p["obs"].items()):
            vals["observation_only"].append((counter,w))
            if all(fact[v]==z for v,z in p["factual"].items()):vals["main"].append((counter,w))
        # Naive clamp treats observations as direct overrides, preserving intervention priority.
        vals["clamp"].append((forward(p,root,{**p["obs"],**p["intervention"]})[p["target"]],w))
    return {k:summarize(v) for k,v in vals.items()}
def audit_solve(p):
    vals={k:[] for k in ("main","observation_only","clamp")}
    for bits in itertools.product((False,True),repeat=len(p["variables"])):
        fact=dict(zip(p["variables"],bits))
        # Independent complete-world consistency, not the forward constructor.
        if not all(value(rule,fact)==fact[n] for n,rule in p["rules"].items()):continue
        root={n:fact[n] for n in p["roots"]};w=weights(p,root)
        if not w:continue
        cf=alternative(p,root,p["intervention"])[p["target"]]
        if all(fact[v]==z for v,z in p["obs"].items()):
            vals["observation_only"].append((cf,w))
            if all(fact[v]==z for v,z in p["factual"].items()):vals["main"].append((cf,w))
        vals["clamp"].append((alternative(p,root,{**p["obs"],**p["intervention"]})[p["target"]],w))
    return {k:summarize(v) for k,v in vals.items()}
def sha(b):return hashlib.sha256(b).hexdigest()
def load(source):
    pin=json.loads((DEST/"source-manifest.json").read_text())
    for name,h in pin["files"].items():assert sha((source/name).read_bytes())==h
    rows=[]
    for key in ("alpha_V1","backdoor_V2"):
        data=json.loads((source/f"data_balanced_{key}.json").read_text());meta=json.loads((source/f"meta_model_{key}.json").read_text())
        ids={r["model_id"] for r in meta}
        assert len(ids)==len(meta)==len(data) and {r["meta"]["model_id"] for r in data}==ids
        assert len({r["question_id"] for r in data})==len(data)
        rows.extend(dict(dataset=key,**r) for r in data)
    assert len(rows)==1200
    return rows
def score(source,audit=False):
    source_rows=load(source);rs=[];t0=time.process_time()
    for row in source_rows:
        p=None;start=time.process_time()
        try:
            p=parse(row["given_info"],row["question"]);pred=solve(p)
            if audit:
                other=audit_solve(p)
                assert pred==other,(row["question_id"],pred,other)
            why="ok"
        except Invalid as e:
            pred={k:dict(answer="abstain",weighted=None,p=None,n=0,n1=0) for k in ("main","observation_only","clamp")};why=str(e)
        rs.append(dict(id=row["dataset"]+":"+row["question_id"],type=row["type"],graph=row["meta"]["graph_id"],gold=row["answer"],prompt_sha256=sha((row["given_info"]+"\n"+row["question"]).encode()),reason=why,predictions=pred,cpu_s=time.process_time()-start))
    groups={}
    for g in ["all"]+sorted({r["type"] for r in rs})+sorted({r["graph"] for r in rs}):
        z=[r for r in rs if g=="all" or g in (r["type"],r["graph"])]
        result={"n":len(z),"parsed":sum(r["reason"]=="ok" for r in z),"reasons":dict(collections.Counter(r["reason"] for r in z)),"always_no":sum(r["gold"]=="no" for r in z)}
        for arm in ("main","observation_only","clamp"):
            q=[(r["gold"],r["predictions"][arm]) for r in z];e=[(a,b) for a,b in q if b["answer"] in ("yes","no")]
            correct=sum(a==b["answer"] for a,b in q)
            result[arm]=dict(determinate=len(e),correct=correct,wrong_determinate=len(e)-correct,agreement=correct/len(e) if e else 0,weighted_correct=sum(a==b["weighted"] for a,b in q),outcomes=dict(collections.Counter(b["answer"] for a,b in q)))
        result["interpretation_changes"]=sum(r["predictions"]["main"]["answer"]!=r["predictions"]["observation_only"]["answer"] for r in z)
        groups[g]=result
    g=groups["all"];m=g["main"];o=g["observation_only"]
    gates=dict(parsed=g["parsed"]>=1100,determinate=m["determinate"]>=800,conditional_agreement=m["agreement"]>=.95,main_accuracy=m["correct"]>=1080,observation_only_accuracy=o["correct"]>=1080)
    return rs,dict(groups=groups,gates=gates,cpu_s=time.process_time()-t0)
def clean(v):
    if isinstance(v,list):return [clean(x) for x in v]
    if isinstance(v,dict):return {k:clean(x) for k,x in v.items() if k!="cpu_s"}
    return v
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--source",type=Path,required=True);ap.add_argument("--output",type=Path,required=True);ap.add_argument("--audit",action="store_true");a=ap.parse_args();a.output.mkdir(exist_ok=True,parents=True)
    rows,rep=score(a.source,a.audit)
    if a.audit:
        assert clean(rows)==clean(json.loads((a.output/"rows.json").read_text()))
        assert clean(rep)==clean(json.loads((a.output/"report.json").read_text()))
        (a.output/"audit.json").write_text(json.dumps(dict(rows=len(rows),independent_complete_world_checks=rep["groups"]["all"]["parsed"],source_join=True),indent=2)+"\n")
    else:
        for n,v in (("rows",rows),("report",rep)):(a.output/(n+".json")).write_text(json.dumps(v,indent=2,sort_keys=True)+"\n")
    print(json.dumps(rep))
if __name__=="__main__":main()
