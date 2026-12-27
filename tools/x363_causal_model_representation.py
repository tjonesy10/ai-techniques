"""Frozen model comparison; explicit rule serialization contains no solver output."""
import argparse,collections,hashlib,json,math,statistics
from pathlib import Path
from tools.x362_counterfactual_world import load as source_load,parse,Invalid,solve,audit_solve
from tools.x344_answerability_interface import STATES,BACKENDS
from tools.x363_model_runner import run as run_llm
from tools.x354_probability_forecast import restricted_prob
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/"runs/X363-heldout-001"
SALT="x363-causal:"
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def js(x):return json.dumps(x,indent=2,sort_keys=True)+"\n"
def load(p):return json.loads(p.read_text())
def lit(v):return v[0] if v[1] else "NOT "+v[0]
def structured(p):
    equations=[]
    for name,(op,terms,pos) in sorted(p["rules"].items()):
        value=(" "+op.upper()+" ").join(map(lit,terms)) if len(terms)>1 else lit(terms[0])
        equations.append(name+" = "+(value if pos else "NOT ("+value+")"))
    def pairs(d):return ", ".join(f"{k}={'TRUE' if v else 'FALSE'}" for k,v in sorted(d.items())) or "none"
    priors=", ".join(f"{k} P(TRUE)={v:g}" for k,v in sorted(p["prior"].items())) or "none"
    return ("Free Boolean roots: "+", ".join(p["roots"])+". Equations: "+"; ".join(equations)+
            ". Original observations: "+pairs(p["obs"])+". Root priors: "+priors+
            ". Intervention replaces equations: "+pairs(p["intervention"])+". Query variable: "+p["target"]+".")
def prompt(row,arm,order,p):
    info=row["given_info"] if arm=="verbal" else structured(p)
    options=["yes","no"] if order==0 else ["no","yes"]
    return ("Read the causal rules. Observations describe the original situation; an intervention replaces the corresponding equations. "+
            info+" "+row["question"]+" Choose A) "+options[0].upper()+" or B) "+options[1].upper()+". Answer:"),options
def prepare(source):
    groups=collections.defaultdict(list)
    for row in source_load(source):
        try:p=parse(row["given_info"],row["question"])
        except Invalid:continue
        uid=row["dataset"]+":"+row["question_id"]
        groups[row["type"]].append((uid,row,p))
    assert len(groups)==5
    held=[];rows=[];lines=[]
    for typ,group in sorted(groups.items()):
        for uid,row,p in sorted(group,key=lambda z:sha(SALT+z[0]))[:2]:
            held.append(dict(id=uid,type=typ,question=row["question"],given_info=row["given_info"],gold=row["answer"],structured=structured(p)))
            first=int(sha(SALT+"order:"+uid)[0],16)%2
            for arm in ("verbal","structured"):
                for order in (first,1-first):
                    txt,opts=prompt(row,arm,order,p);key=sha(uid+":"+arm+":"+str(order))
                    rows.append(dict(id=uid,type=typ,arm=arm,order=order,options=opts,key=key,prompt_sha256=sha(txt)))
                    lines.append(key+"\t2\t"+txt)
    assert len(held)==len({r["id"] for r in held})==10 and len(rows)==len({r["key"] for r in rows})==40
    return dict(held=held,rows=rows,model_pins={b:list(STATES[b]) for b in BACKENDS}),"\n".join(lines)+"\n"
def raw(out,b,manifest):
    lines=(out/(b+".tsv")).read_text().splitlines();assert lines[0].startswith("LOAD\t")
    rec=load(out/(b+".receipt.json"));pf=dict(load(out/(b+".preflight.json")))
    assert set(pf)=={r["key"] for r in manifest["rows"]};raw=lines[1:];assert len(raw)<=40
    if rec["exit"]==0:assert len(raw)==40
    result=[];gold={x["id"]:x["gold"] for x in manifest["held"]}
    for row,line in zip(manifest["rows"],raw):
        key,n,hx,ch,ct,wt,z1,z2,zn=line.split("\t");assert key==row["key"]
        z=list(map(float,(z1,z2,zn)));idx=row["options"].index("yes")
        assert all(map(math.isfinite,z)) and ch in "AB" and z["AB".index(ch)]==max(z[:2])
        assert 0<int(n)<=1024 and int(n)==int(pf[key]) and all(math.isfinite(float(x)) and float(x)>=0 for x in (ct,wt))
        result.append(dict(**row,backend=b,q=restricted_prob(z[idx],z[1-idx]),chosen=row["options"]["AB".index(ch)],gold=gold[row["id"]],label_logits=z[:2],normalizer=z[2],cpu_s=float(ct),wall_s=float(wt),tokens=int(n),native_sha256=hashlib.sha256(bytes.fromhex(hx)).hexdigest()))
    return result,rec
def paired(rows):
    groups=collections.defaultdict(dict)
    for r in rows:groups[r["id"],r["arm"]][r["order"]]=r
    pairs=[]
    for (uid,arm),g in groups.items():
        if set(g)!={0,1}:continue
        x,y=g[0],g[1];q=(x["q"]+y["q"])/2;pred="yes" if q>.5 else "no"
        pairs.append(dict(id=uid,arm=arm,backend=x["backend"],q=q,pred=pred,gold=x["gold"],gap=abs(x["q"]-y["q"]),disagreement=x["chosen"]!=y["chosen"],cpu_s=x["cpu_s"]+y["cpu_s"],wall_s=x["wall_s"]+y["wall_s"],tokens=x["tokens"]+y["tokens"]))
    return pairs
def summary(z):
    n=len(z);c=sum(x["pred"]==x["gold"] for x in z);cpu=sum(x["cpu_s"] for x in z)
    return dict(n=n,correct=c,brier=statistics.fmean((x["q"]-(x["gold"]=="yes"))**2 for x in z) if n else None,gap=statistics.fmean(x["gap"] for x in z) if n else None,disagreement=sum(x["disagreement"] for x in z),cpu_s=cpu,cpu_per_correct=cpu/c if c else None,wall_s=sum(x["wall_s"] for x in z),tokens=sum(x["tokens"] for x in z))
def score(src,out,audit=False):
    m,inp=prepare(src);assert m==load(DEST/"manifest.json") and inp==(out/"inputs.tsv").read_text()
    allrows=[];allpairs=[];report={"models":{},"symbolic":{},"gold":dict(collections.Counter(x["gold"] for x in m["held"]))}
    for x in m["held"]:
        p=parse(x["given_info"],x["question"]);s=solve(p);assert s==audit_solve(p)
        report["symbolic"][x["id"]]=dict(gold=x["gold"],main=s["main"]["answer"],observation_only=s["observation_only"]["answer"])
    for b in BACKENDS:
        rows,rec=raw(out,b,m);pairs=paired(rows);allrows+=rows;allpairs+=pairs
        arms={a:[x for x in pairs if x["arm"]==a] for a in ("verbal","structured")}
        shared=set(x["id"] for x in arms["verbal"])&set(x["id"] for x in arms["structured"])
        result={a:summary(z) for a,z in arms.items()};matched={a:summary([x for x in z if x["id"] in shared]) for a,z in arms.items()}
        v,s=result["verbal"],result["structured"];complete=len(shared)==10
        report["models"][b]=dict(arms=result,matched=matched,process=rec,forwards=len(rows),gates=dict(complete=complete,accuracy=complete and s["correct"]>=v["correct"]+1,efficiency=complete and (v["cpu_per_correct"] is not None and s["cpu_per_correct"] is not None and s["cpu_per_correct"]<=1.1*v["cpu_per_correct"]),order_gap=complete and s["gap"]<=v["gap"]))
    if audit:
        assert report==load(out/"report.json") and allrows==load(out/"rows.json") and allpairs==load(out/"pairs.json")
        # Independent semantic probability from difference, and per-group source join.
        for r in allrows:
            i=r["options"].index("yes");d=r["label_logits"][i]-r["label_logits"][1-i]
            want=1/(1+math.exp(-d)) if d>=0 else math.exp(d)/(1+math.exp(d))
            assert abs(want-r["q"])<1e-12
        (out/"audit.json").write_text(js(dict(forwards=len(allrows),pairs=len(allpairs),labels=2*len(allrows),prompts=40,independent_symbolic_checks=10)))
    else:
        for n,v in (("report",report),("rows",allrows),("pairs",allpairs)):(out/(n+".json")).write_text(js(v))
    return report
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare",action="store_true");p.add_argument("--backend",choices=BACKENDS);p.add_argument("--workspace",type=Path);p.add_argument("--audit",action="store_true");a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    if a.prepare:
        m,inp=prepare(a.source);(a.output/"manifest.json").write_text(js(m));(a.output/"inputs.tsv").write_text(inp);return
    if a.backend:
        m,inp=prepare(a.source);assert m==load(DEST/"manifest.json") and inp==(a.output/"inputs.tsv").read_text();raise SystemExit(run_llm(a.workspace,a.output,a.backend))
    print(js(score(a.source,a.output,a.audit)))
if __name__=="__main__":main()
