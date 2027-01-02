"""Natural-coverage transfer; never grade the reserved assessment cohort."""
import argparse
import json
import time
from pathlib import Path
from tools import x664_sciq as base

ROOT=Path(__file__).resolve().parents[1]
DEV=ROOT/"runs/X664-dev-001/manifest.json"
ASSESS=48

def roster(rows, dev_ids, reserve=ASSESS):
    if len(dev_ids)!=len(set(dev_ids)) or any(not 0<=i<len(rows) for i in dev_ids):
        raise ValueError("invalid development IDs")
    qs={base.norm(rows[i]["question"]) for i in dev_ids}
    ss={base.norm(rows[i]["support"]) for i in dev_ids}
    eligible=[]
    counts={"invalid":0,"development_overlap":0,"deduplicated":0}
    for i,r in enumerate(rows):
        f=base.fields(r)
        if f is None:counts["invalid"]+=1;continue
        q,s,opts=f
        if base.norm(q) in qs or base.norm(s) in ss:
            counts["development_overlap"]+=1;continue
        eligible.append((base.canonical(q,s,opts),i,q,s,opts))
    out=[]
    for key,i,q,s,opts in sorted(eligible):
        qn,sn=base.norm(q),base.norm(s)
        if qn in qs or sn in ss:counts["deduplicated"]+=1;continue
        qs.add(qn);ss.add(sn)
        m=base.matches(s,opts)
        out.append(dict(row=i,content_sha256=key,question_sha256=base.sha(qn.encode()),
            support_sha256=base.sha(sn.encode()),
            prompt_sha256=[base.sha(base.prompt(q,s,opts,order).replace("\n"," | ").encode()) for order in ([0,1,2,3],[3,2,1,0])],
            literal=m,cohort="assessment" if len(out)<reserve else "diagnostic"))
    if len(out)<=reserve:raise ValueError("insufficient distinct rows")
    return out,counts

def prepare(source,out):
    rows=base.read_rows(source)
    dev=json.loads(DEV.read_text())
    reconstructed=[]
    for key,i,q,s,opts,m in base.select(rows):
        for rev in (False,True):
            order=[3,2,1,0] if rev else [0,1,2,3]
            p=base.prompt(q,s,opts,order).replace("\n"," | ")
            reconstructed.append(dict(id=f"{i}-{int(rev)}",row=i,content_sha256=key,prompt_sha256=base.sha(p.encode()),order=order,literal=m))
    if reconstructed!=dev:raise ValueError("development replay mismatch")
    result,counts=roster(rows,[m["row"] for m in dev[::2]])
    base.write(out,dict(rows=result,exclusions=counts,source_sha256=base.SHA,development_sha256=base.digest(DEV)))

def evaluate(source,frozen):
    rows=base.read_rows(source)
    manifest=json.loads(frozen.read_text())
    # Source identity and exact reconstruction of every frozen decision first.
    dev=json.loads(DEV.read_text())
    expected,counts=roster(rows,[m["row"] for m in dev[::2]])
    if manifest!=dict(rows=expected,exclusions=counts,source_sha256=base.SHA,development_sha256=base.digest(DEV)):
        raise ValueError("frozen roster mismatch")
    result=dict(correct=0,wrong=0,hold=0,wrong_single=0,wrong_multi=0)
    for m in expected:
        if m["cohort"]!="diagnostic":continue
        if len(m["literal"])!=1:result["hold"]+=1;continue
        r=rows[m["row"]]
        opts=base.fields(r)[2]
        choice=opts[m["literal"][0]]
        if choice==r["correct_answer"]:result["correct"]+=1
        else:
            result["wrong"]+=1
            result["wrong_single" if len(base.words(choice))==1 else "wrong_multi"]+=1
    return result

def audit(source,frozen):
    """Separately implemented sequence matching and source/partition recount."""
    import hashlib,re,unicodedata
    rows=base.read_rows(source);f=json.loads(frozen.read_text())
    tokens=lambda x: tuple(re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",x).casefold()))
    norm=lambda x:" ".join(tokens(x))
    hashtext=lambda x:hashlib.sha256(x.encode()).hexdigest()
    dev=json.loads(DEV.read_text())
    qset={tokens(rows[m["row"]]["question"]) for m in dev[::2]}
    sset={tokens(rows[m["row"]]["support"]) for m in dev[::2]}
    pool=[];counts={"invalid":0,"development_overlap":0,"deduplicated":0}
    for i,r in enumerate(rows):
        q,s=r["question"],r["support"]
        opts=sorted((r[k] for k in ("correct_answer","distractor1","distractor2","distractor3")),key=lambda x:(norm(x),x))
        if not tokens(q) or not tokens(s) or len(q+s)>1800 or sum(len(o) for o in opts)>300 or len({tokens(o) for o in opts})!=4 or any(not tokens(o) for o in opts):
            counts["invalid"]+=1;continue
        if tokens(q) in qset or tokens(s) in sset:
            counts["development_overlap"]+=1;continue
        key=hashtext(json.dumps([norm(q),norm(s),sorted(norm(o) for o in opts)],ensure_ascii=False))
        pool.append((key,i,q,s,opts))
    actual=[];score=dict(correct=0,wrong=0,hold=0,wrong_single=0,wrong_multi=0)
    for key,i,q,s,opts in sorted(pool):
        qt,st=tokens(q),tokens(s)
        if qt in qset or st in sset:counts["deduplicated"]+=1;continue
        qset.add(qt);sset.add(st)
        mask=[]
        for j,o in enumerate(opts):
            ot=tokens(o)
            if any(st[k:k+len(ot)]==ot for k in range(len(st)-len(ot)+1)):mask.append(j)
        cohort="assessment" if len(actual)<ASSESS else "diagnostic"
        actual.append((i,key,hashtext(norm(q)),hashtext(norm(s)),mask,cohort))
        if cohort=="assessment":continue
        if len(mask)!=1:score["hold"]+=1
        elif opts[mask[0]]==rows[i]["correct_answer"]:score["correct"]+=1
        else:
            score["wrong"]+=1;score["wrong_single" if len(tokens(opts[mask[0]]))==1 else "wrong_multi"]+=1
    fields=("row","content_sha256","question_sha256","support_sha256","literal","cohort")
    if actual!=[tuple(m[k] for k in fields) for m in f["rows"]] or counts!=f["exclusions"]:raise ValueError("audit mismatch")
    return score

def main():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("prepare","score"));p.add_argument("source",type=Path);p.add_argument("manifest",type=Path);p.add_argument("result",type=Path)
    a=p.parse_args();c,t=time.process_time(),time.monotonic()
    if a.stage=="prepare":
        prepare(a.source,a.manifest)
        v=json.loads(a.manifest.read_text());counts={k:sum(m["cohort"]==k for m in v["rows"]) for k in ("assessment","diagnostic")}
        result=dict(cohort_counts=counts,exclusions=v["exclusions"],manifest_sha256=base.digest(a.manifest))
    else:
        score=evaluate(a.source,a.manifest);checked=audit(a.source,a.manifest)
        if score!=checked:raise ValueError("independent algorithmic recount mismatch")
        result=dict(score=score,audit=checked,qualification=score["wrong"]==0 and score["correct"]>=20,manifest_sha256=base.digest(a.manifest))
    result.update(cpu_s=time.process_time()-c,wall_s=time.monotonic()-t);base.write(a.result,result)
if __name__=="__main__":main()
