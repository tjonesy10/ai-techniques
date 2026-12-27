"""Frozen text span proposal and selective release; source offsets are not semantic proof."""
import argparse,collections,hashlib,json,math,re,string,time
from pathlib import Path
from tools.x344_answerability_interface import STOP,valid_answer,digest
ROOT=Path(__file__).resolve().parents[1]
SALT="x345-span-evidence-v1:"
SOURCES={"train-v2.0.json":"68dcfbb971bd3e96d5b46c7177b16c1a4e7d4bdef19fb204502738552dede002","dev-v2.0.json":"80a5225e94905956a6446d296ca1093975c4d3b3260f1d6c8f68bc2ab77182d8"}
TOKEN=re.compile(r"\w+(?:[-'’]\w+)*",re.UNICODE)
WH=("who","where","when","what","which","why","how")
def norm(s):
    return " ".join(re.sub(r"\b(a|an|the)\b"," ","".join(c for c in s.lower() if c not in string.punctuation)).split())
def read(src,name):
    b=(src/name).read_bytes();assert hashlib.sha256(b).hexdigest()==SOURCES[name]
    return json.loads(b)["data"]
def choose(rows,n):
    return sorted(rows,key=lambda p:digest(SALT+p["key"]))[:n]
def pairs(articles,exclusions):
    out=[]
    for article in articles:
        for para in article["paragraphs"]:
            c=para["context"];key=digest(c)
            if key in exclusions or not 150<=len(c.encode())<=650:continue
            q=[q for q in para["qas"] if 10<=len(q["question"].encode())<=110]
            pos=[x for x in q if not x["is_impossible"] and valid_answer(c,x)]
            neg=[x for x in q if x["is_impossible"] and not x["answers"]]
            if not pos or not neg:continue
            y,n=(min(a,key=lambda x:digest(SALT+x["id"])) for a in (pos,neg))
            if norm(y["question"])==norm(n["question"]):continue
            out.append(dict(key=key,title=article["title"],ctx=c,qs=[y,n]))
    return out
def fixture(src):
    # Exclude all X344 paragraphs including its fit examples; source articles also disjoint between train/cal/held.
    prior=ROOT/"runs/X344-heldout-001"
    excl={r["source"] for f in ("manifest.json","fit-manifest.json") for r in json.loads((prior/f).read_text())}
    train=read(src,"train-v2.0.json");dev=read(src,"dev-v2.0.json")
    dt={a["title"] for a in dev};train=[a for a in train if a["title"] not in dt]
    titles=sorted({a["title"] for a in train},key=lambda t:digest(SALT+t));ct=set(titles[:len(titles)//4])
    parts={"train":choose(pairs([a for a in train if a["title"] not in ct],excl),256),
           "cal":choose(pairs([a for a in train if a["title"] in ct],excl),96),
           "held":choose(pairs(dev,excl),128)}
    assert [len(x) for x in parts.values()]==[256,96,128]
    assert len({p["key"] for rows in parts.values() for p in rows})==480
    assert len({q["id"] for rows in parts.values() for p in rows for q in p["qs"]})==960
    t=[{p["title"] for p in rows} for rows in parts.values()]
    assert not any(t[i]&t[j] for i in range(3) for j in range(i))
    return parts
def manifest(parts):
    return [dict(split=s,source=p["key"],title=digest(p["title"]),ids=[q["id"] for q in p["qs"]]) for s,rows in parts.items() for p in rows]
def words(s):return [m.group().casefold() for m in TOKEN.finditer(s)]
def proposals(c,question):
    qt=set(words(question))-STOP;w=words(question);head=w[0] if w else "";total=max(1,len(qt))
    spans=[]
    for sentence in re.finditer(r"[^.!?\n]+(?:[.!?]+|$)",c):
        matches=list(TOKEN.finditer(sentence.group()))
        if not matches:continue
        ts=[m.group() for m in matches];ws=[m.casefold() for m in ts]
        anchors=[i for i,x in enumerate(ws) if x in qt]
        overlap=len(set(ws)&qt)/total
        for i in range(len(ts)):
            for j in range(i,min(i+8,len(ts))):
                start=sentence.start()+matches[i].start();end=sentence.start()+matches[j].end()
                text=c[start:end];key=norm(text)
                if not key:continue
                ln=j-i+1;near=set(ws[max(0,i-8):i]+ws[j+1:j+9]);local=len(near&qt)/total
                gap=min([min(abs(i-k),abs(j-k)) for k in anchors] or [len(ts)])
                repeat=sum(x in qt for x in ws[i:j+1])/ln
                digits=sum(any(z.isdigit() for z in x) for x in ts[i:j+1])/ln
                cap=sum(x[0].isupper() for x in ts[i:j+1])/ln
                firststop=float(ws[i] in STOP);laststop=float(ws[j] in STOP)
                f=[overlap,local,1/(1+gap),repeat,digits,cap,firststop,laststop,ln/8,i/max(1,len(ts)),start/len(c),float(i==0),float(j==len(ts)-1)]
                f += [float(head==x) for x in WH]+[float(question.lower().startswith(("how many","how much"))),float(head=="when")*digits,float(head=="who")*cap]
                # Fixed lexical heuristic, no learned weights.
                type_match=(digits if head=="when" or question.lower().startswith(("how many","how much")) else cap if head in ("who","where") else 0)
                score=2*overlap+local+1/(1+gap)+.5*type_match-repeat-.3*(firststop+laststop)-.04*ln
                spans.append((start,end,key,f,score))
    return spans
def labels(ctx,q):
    # Source normalization is identical to official exact-match convention; offsets validated separately.
    return {norm(a["text"]) for a in q["answers"] if ctx[a["answer_start"]:a["answer_start"]+len(a["text"])]==a["text"]} if not q["is_impossible"] else set()
def rank(rows,scores,k=5):
    out=[];seen=set()
    for i in sorted(range(len(rows)),key=lambda i:(-float(scores[i]),rows[i][0],rows[i][1])):
        start,end,key,_,_=rows[i]
        if key in seen:continue
        seen.add(key);out.append((start,end,float(scores[i]),key))
        if len(out)==k:break
    return out
def cut(rows):
    # Independently fitted operating point, empirical only (not a certificate).
    ts=sorted({r["score"] for r in rows});c=[]
    for t in ts:
        a=[r for r in rows if r["score"]>=t];good=sum(r["exact"] for r in a);wrong=len(a)-good
        if good>=12 and 5*good>=4*len(a):c.append((good,-wrong,t))
    return max(c)[2] if c else None
def metrics(rows,t):
    a=[r for r in rows if t is not None and r["score"]>=t]
    good=sum(r["exact"] for r in a);wrong=len(a)-good
    return dict(correct=good,wrong=wrong,accepted=len(a),hold=len(rows)-len(a),precision=good/len(a) if a else None,
         impossible_accepted=sum(not r["answerable"] for r in a),answerable_held=sum(r["answerable"] for r in rows)-sum(r["answerable"] for r in a))
def run(parts):
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    fit_start=time.process_time();X=[];y=[];candidate_counts=collections.Counter();missing=collections.Counter()
    for p in parts["train"]:
        for q in p["qs"]:
            r=proposals(p["ctx"],q["question"]);g=labels(p["ctx"],q);pos=[i for i,a in enumerate(r) if a[2] in g]
            if g and not pos:missing["train"]+=1
            candidate_counts["train"]+=len(r)
            negatives=[i for i,a in enumerate(r) if a[2] not in g]
            hard=sorted(negatives,key=lambda i:(-r[i][4],r[i][0],r[i][1]))[:32];seen=set(hard)
            rest=sorted((i for i in negatives if i not in seen),key=lambda i:digest(SALT+q["id"]+str(r[i][:2])))[:32]
            for i in pos+hard+rest:X.append(r[i][3]);y.append(int(i in pos))
    model=LogisticRegression(C=1.,class_weight="balanced",solver="liblinear",random_state=0,max_iter=200).fit(np.array(X),y)
    assert int(model.n_iter_[0])<200
    training_cpu=time.process_time()-fit_start
    rows=[];timings={}
    for s in ("cal","held"):
        totals=collections.Counter()
        for p in parts[s]:
            for q in p["qs"]:
                tick=time.process_time();r=proposals(p["ctx"],q["question"]);g=labels(p["ctx"],q);totals["common"]+=time.process_time()-tick
                assert r
                candidate_counts[s]+=len(r)
                if g and not any(x[2] in g for x in r):missing[s]+=1
                for arm in ("lexical","learned"):
                    tick=time.process_time()
                    scores=[a[4] for a in r] if arm=="lexical" else model.decision_function(np.array([a[3] for a in r]))
                    top=rank(r,scores);totals[arm]+=time.process_time()-tick
                    a,b,score,key=top[0];assert norm(p["ctx"][a:b])==key
                    rows.append(dict(split=s,arm=arm,source=p["key"],qid=q["id"],answerable=bool(g),start=a,end=b,span_sha256=digest(p["ctx"][a:b]),score=score,exact=key in g,top5=any(x[3] in g for x in top),top5_offsets=[[x[0],x[1],x[2]] for x in top],candidates=len(r)))
        timings[s]=dict(totals)
    arms={}
    for a in ("lexical","learned"):
        cal=[r for r in rows if r["split"]=="cal" and r["arm"]==a];held=[r for r in rows if r["split"]=="held" and r["arm"]==a];t=cut(cal)
        arms[a]=dict(threshold=t,cal=metrics(cal,t),held=metrics(held,t),always=metrics(held,-float("inf")),top5=sum(r["top5"] for r in held))
    l,h=arms["lexical"],arms["learned"];m=h["held"]
    gates=dict(gain=h["always"]["correct"]>=l["always"]["correct"]+12,recall=h["top5"]>=l["top5"],precision=m["precision"] is not None and m["precision"]>=.8,coverage=m["correct"]>=32,false_impossible=m["impossible_accepted"]<=6,cpu=timings["held"]["common"]+timings["held"]["learned"]<=3*(timings["held"]["common"]+timings["held"]["lexical"]))
    report=dict(arms=arms,gates=gates,fit_samples=len(y),fit_positive=sum(y),feature_count=len(X[0]),parameter_bytes=model.coef_.nbytes+model.intercept_.nbytes,candidates=dict(candidate_counts),missing_gold=dict(missing),rows=len(rows),training_cpu_s=training_cpu,timings=timings,coef=model.coef_.tolist(),intercept=model.intercept_.tolist())
    return rows,report
def verify(parts,rows,report):
    import numpy as np
    source={(s,q["id"]):(p,q) for s,ps in parts.items() if s!="train" for p in ps for q in p["qs"]}
    assert len(rows)==2*len(source)==896
    assert len({(r["split"],r["qid"],r["arm"]) for r in rows})==len(rows)
    for r in rows:
        p,q=source[r["split"],r["qid"]];c=p["ctx"];g=labels(c,q);a,b=r["start"],r["end"]
        assert r["source"]==p["key"] and 0<=a<b<=len(c) and r["span_sha256"]==digest(c[a:b])
        assert r["exact"]==(norm(c[a:b]) in g) and r["answerable"]==bool(g)
        top=r["top5_offsets"];assert top[0]==[a,b,r["score"]] and all(0<=x<y<=len(c) and math.isfinite(z) for x,y,z in top)
        assert r["top5"]==any(norm(c[x:y]) in g for x,y,_ in top)
        proposals_=proposals(c,q["question"]);assert len(proposals_)==r["candidates"]
        scores=[a[4] for a in proposals_] if r["arm"]=="lexical" else np.array([a[3] for a in proposals_]) @ np.array(report["coef"])[0]+report["intercept"][0]
        recomputed=rank(proposals_,scores)
        assert len(recomputed)==len(top) and all((i,j)==(x,y) and math.isclose(score,z,rel_tol=1e-10,abs_tol=1e-10) for (i,j,score,_),(x,y,z) in zip(recomputed,top))
    for arm,a in report["arms"].items():
        cal=[r for r in rows if r["arm"]==arm and r["split"]=="cal"];held=[r for r in rows if r["arm"]==arm and r["split"]=="held"]
        assert a["threshold"]==cut(cal) and a["cal"]==metrics(cal,a["threshold"]) and a["held"]==metrics(held,a["threshold"]) and a["always"]==metrics(held,-float("inf")) and a["top5"]==sum(r["top5"] for r in held)
    return dict(verified_rows=len(rows),verified_spans=sum(len(r["top5_offsets"]) for r in rows),source_cases=len(source),verified_calibration_arms=2)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare-only",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    parts=fixture(a.source);m=manifest(parts);a.output.mkdir(parents=True,exist_ok=True)
    frozen=ROOT/"runs/X345-heldout-001/manifest.json"
    if a.prepare_only:(a.output/"manifest.json").write_text(json.dumps(m,indent=2)+"\n")
    else:
        assert m==json.loads(frozen.read_text())
        if a.audit:
            rows=[json.loads(l) for l in (a.output/"rows.jsonl").read_text().splitlines()];r=json.loads((a.output/"report.json").read_text())
            v=verify(parts,rows,r);(a.output/"audit.json").write_text(json.dumps(v,indent=2)+"\n");print(v)
        else:
            rows,r=run(parts);verify(parts,rows,r)
            (a.output/"rows.jsonl").write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in rows));(a.output/"report.json").write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r,indent=2))
