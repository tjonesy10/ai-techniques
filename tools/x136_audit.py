"""Independent source selection, rank/threshold audit, and corruption checks."""
import argparse,copy,hashlib,json,pathlib,resource,time,math
def sha(x):return hashlib.sha256(x).hexdigest()
def records(p):return [json.loads(l) for l in p.read_bytes().splitlines() if l.strip()]
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":")).encode()+b"\n"
def split(assets):
    a={r["id"]:r["ground_truth"] for r in records(assets/"answers.json")}
    selected=[];counts={}
    for cohort,fname in (("relevant","multiple.json"),("irrelevant","irrelevance.json")):
        raw=records(assets/fname);valid=[]
        for r in raw:
            msg=r["question"]
            if len(msg)!=1 or len(msg[0])!=1:continue
            m=msg[0][0]
            if m.get("role")!="user" or type(m.get("content")) is not str:continue
            funcs=r["function"]
            if len(funcs)<(2 if cohort=="relevant" else 1):continue
            names=[]
            for func in funcs:
                if type(func.get("name")) is not str or not func["name"] or type(func.get("description")) is not str or type(func.get("parameters")) is not dict:break
                names.append(func["name"])
            if len(names)!=len(funcs) or len(set(names))!=len(names):continue
            ans=None
            if cohort=="relevant":
                entries=a.get(r["id"],[])
                if len(entries)!=1 or len(entries[0])!=1:continue
                ans=list(entries[0])[0]
                if ans not in names:continue
            valid.append((sha(("X136:"+r["id"]).encode()),r["id"],names,ans))
        valid.sort()
        counts[cohort]=dict(raw=len(raw),eligible=len(valid),excluded=len(raw)-len(valid))
        selected.extend((entry[1],entry[2],entry[3],"calibration" if i<128 else "test") for i,entry in enumerate(valid[:384]))
    return selected,counts
def stats(rows,threshold):
    relevant=[x for x in rows if x["target"] is not None];irrelevant=len(rows)-len(relevant)
    hit=[x for x in relevant if x["top"][0]==x["target"]]
    released=[x for x in rows if threshold is not None and x["score"]>=threshold]
    correct=sum(x in hit for x in released)
    bad=len(released)-correct;false=sum(x["target"] is None for x in released)
    return dict(relevant=len(relevant),irrelevant=irrelevant,top1=len(hit),top3=sum(x["target"] in x["top"][:3] for x in relevant),accepted=len(released),correct_accepted=correct,wrong_accepted=bad,correct_held=len(hit)-correct,irrelevant_accepted=false,precision=correct/len(released) if released else None,irrelevant_rejection=1-false/irrelevant,relevant_correct_coverage=correct/len(relevant))
def verify(scores,receipt,expected,counts,raw):
    assert sha(raw)==receipt["scores_sha256"] and canonical(scores)==raw
    assert len(scores)==len(expected)==768 and receipt["counts"]==counts and receipt["schema_positions"]==sum(len(x[1]) for x in expected)
    cals={f for _,ns,_,sp in expected if sp=="calibration" for f in ns};tests={f for _,ns,_,sp in expected if sp=="test" for f in ns}
    assert receipt["tool_name_overlap"]==[len(cals),len(tests),len(cals&tests)]
    reconstructed={k:[] for k in ("lexical","mini","hybrid")}
    for r,(eid,names,target,part) in zip(scores,expected):
        assert r["id"]==eid and r["names"]==names and set(r["scores"])==set(reconstructed)
        for method in reconstructed:
            vals=r["scores"][method];assert len(vals)==len(names) and all(math.isfinite(v) for v in vals)
            if method=="hybrid":
                assert vals==[(x+y)/2 for x,y in zip(r["scores"]["lexical"],r["scores"]["mini"])]
            order=sorted(range(len(names)),key=lambda i:(-vals[i],i))
            reconstructed[method].append(dict(id=eid,split=part,target=target,top=[names[i] for i in order],score=vals[order[0]]))
    info={}
    for method,rows in reconstructed.items():
        m=receipt["methods"][method];assert rows==m["ranked"]
        cal=[x for x in rows if x["split"]=="calibration"];test=[x for x in rows if x["split"]=="test"]
        valid=[]
        for v in set(x["score"] for x in cal):
            summary=stats(cal,v)
            if summary["accepted"]>=25 and summary["precision"]>=.9 and summary["irrelevant_rejection"]>=.9:valid.append((summary["correct_accepted"],summary["precision"],v))
        threshold=max(valid)[2] if valid else None
        assert threshold==m["threshold"] and stats(cal,threshold)==m["calibration"] and stats(test,threshold)==m["test"]
        info[method]={"threshold":threshold,"calibration":m["calibration"],"test":m["test"]}
    return info
def audit(assets,out,manifest):
    t=time.perf_counter()
    for n,m in json.loads(manifest.read_text()).items():assert sha((assets/n).read_bytes())==m["sha256"]
    scores_raw=(out/"scores.json").read_bytes();scores=json.loads(scores_raw);receipt=json.loads((out/"receipt.json").read_text())
    expected,counts=split(assets);info=verify(scores,receipt,expected,counts,scores_raw)
    controls={}
    def reject(label,sc,r):
        try:verify(sc,r,expected,counts,canonical(sc))
        except AssertionError:controls[label]=True
        else:controls[label]=False
    sc=copy.deepcopy(scores);sc[0]["names"][0]="not-a-tool";r=copy.deepcopy(receipt);r["scores_sha256"]=sha(canonical(sc));reject("wrong_name",sc,r)
    sc=copy.deepcopy(scores);sc[0]["id"]="wrong";r=copy.deepcopy(receipt);r["scores_sha256"]=sha(canonical(sc));reject("wrong_scope",sc,r)
    r=copy.deepcopy(receipt);r["methods"]["mini"]["threshold"]=999;reject("altered_threshold",scores,r)
    sc=copy.deepcopy(scores);sc[0]["scores"]["mini"][0]+=0.001;reject("altered_score",sc,receipt)
    sc=copy.deepcopy(scores);sc[0]["scores"]["mini"].pop();r=copy.deepcopy(receipt);r["scores_sha256"]=sha(canonical(sc));reject("missing_candidate",sc,r)
    r=copy.deepcopy(receipt);r["methods"]["lexical"]["ranked"][0]["target"]="wrong";reject("wrong_reference",scores,r)
    gates={}
    base=info["lexical"]["test"]["top1"]
    for method,m in info.items():
        test=m["test"];gates[method]=dict(top1_gain=(test["top1"]-base)/256>=.05,precision=test["precision"] is not None and test["precision"]>=.9,irrelevance_rejection=test["irrelevant_rejection"]>=.9,coverage=test["relevant_correct_coverage"]>=.5)
    outdata=dict(methods=info,counts=counts,positions=receipt["schema_positions"]*3,name_overlap=receipt["tool_name_overlap"],controls=controls,gates=gates,timing=dict(wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    (out/"audit.json").write_text(json.dumps(outdata,indent=2)+"\n");print(json.dumps(outdata,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("assets",type=pathlib.Path);p.add_argument("out",type=pathlib.Path);p.add_argument("manifest",type=pathlib.Path);a=p.parse_args();audit(a.assets,a.out,a.manifest)
