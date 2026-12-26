"""Independent prior-state joins, prompts, and agreement policy scoring."""
import argparse,hashlib,json,pickle,re
from pathlib import Path
from tools.x292_mutation import load, fit, choices
from tools.x292_mutation_pins import TRAIN,TEST as PREV2
from tools.x292_mutation_audit import reference,file
from tools.x291_slot import FILES as PREV1
from tools.x293_mutation_model import TEST,MODEL_HASH
STRATA=(("supported",8),("unchanged",4),("unsupported",4))
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def js(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def norm(t):return " ".join(t.split())

def get_raw(base,pins):
    result={}
    for n,d in pins.items():
        if n=="schema.json":continue
        for row in file(base/n,d):
            assert row["dialogue_id"] not in result;result[row["dialogue_id"]]=row
    return result

def contexts(ref,raw,source):
    schemas={s["service_name"]:s for s in file(source/"schema.json",TEST["schema.json"])}
    result={}
    for key,r in ref.items():
        did=r["dialogue"];i=int(key.rsplit("|",1)[1]);d=raw[did];turns=d["turns"];f=turns[i]["frames"][0];s=r["service"]
        intent=f["state"]["active_intent"];it={x["name"]:x for x in schemas[s]["intents"]}[intent]
        fields=sorted(set(it["required_slots"]+list(it["optional_slots"])))
        prior={}
        for t in reversed(turns[:i]):
            if t["speaker"]!="USER":continue
            matches=[x["state"]["slot_values"] for x in t["frames"] if x["service"]==s]
            if matches:prior=matches[-1];break
        b=lambda x:len(x.encode())
        bound=sum(b(x) for x in (norm(r["target"]),norm(r["history"]),js(prior),",".join(fields)))+3*(b(norm(r["target"]))+max(b(k+" "+norm(v)) for k,v in r["fields"].items())+20)+420
        if min(3,len(r["spans"]))*len(r["fields"])>=3 and bound<1800:result[key]=(intent,fields,prior)
    return result

def create_prompt(r,ctx,opts,arm):
    intent,fields,prior=ctx
    seg=["Choose one new or changed literal memory field and exact source span only if this user turn supports exactly one such update. Otherwise HOLD (including no change, ambiguity, or multiple changes).",
         f"Service: {r['service']}; intent: {intent}; fields: {','.join(fields)}."]
    if arm=="state":seg.append("Prior known state (missing is unknown): "+js(prior)+".")
    seg.extend(["Previous assistant: "+norm(r["history"])+".","Current user: "+norm(r["target"])+".","Options:"])
    for letter,c in zip("ABCD",opts):
        if c is None:seg.append(letter+") HOLD.")
        else:
            k,a,b=c;seg.append(f"{letter}) {k} ({norm(r['fields'][k])}) = {js(norm(r['target'][a:b]))}.")
    seg.append("Return one letter. Answer:")
    return " ".join(seg)

def release_metrics(cases,values):
    result=dict(correct_decisions=0,correct_releases=0,wrong_releases=0,holds=0,by_stratum={s:dict(total=0,correct=0,wrong_releases=0,holds=0) for s,_ in STRATA})
    ok={}
    for k,c in cases.items():
        v=values[k];gold=c["gold"];yes=v==gold;ok[k]=yes;wrong=v is not None and not yes;met=result["by_stratum"][c["stratum"]]
        result["correct_decisions"]+=yes;result["correct_releases"]+=yes and v is not None;result["wrong_releases"]+=wrong;result["holds"]+=v is None
        met["total"]+=1;met["correct"]+=yes;met["wrong_releases"]+=wrong;met["holds"]+=v is None
    return result,ok

def audit(train,source,prev1,prev2,out):
    ref=reference(source,TEST,True)["test"];raw=get_raw(source,TEST);r1=get_raw(prev1,PREV1);r2=get_raw(prev2,PREV2)
    assert not set(raw)&(set(r1)|set(r2))
    ctx=contexts(ref,raw,source);selected=[];seen=set()
    for s,n in STRATA:
        for k in sorted((k for k in ctx if ref[k]["typ"]==s),key=lambda k:h("x293-case:"+k)):
            if ref[k]["dialogue"] in seen:continue
            selected.append(k);seen.add(ref[k]["dialogue"])
            if sum(ref[x]["typ"]==s for x in selected)==n:break
        assert sum(ref[x]["typ"]==s for x in selected)==n
    m=json.loads((out/"manifest.json").read_text());assert [x["key"] for x in m["cases"]]==selected
    assert m["census"]==len(ref) and m["pool"]=={s:sum(ref[k]["typ"]==s for k in ctx) for s,_ in STRATA}
    tr=load(train,TRAIN,"development");assert not {r["dialogue"] for r in tr}&set(raw)
    H,sm,pm,fc=fit([r for r in tr if r["split"]=="train"])
    assert hashlib.sha256(pickle.dumps((H,sm,pm),protocol=5)).hexdigest()==MODEL_HASH==m["scorer_hash"] and fc==m["training_counts"]
    candidate={x["key"]:x for x in load(source,TEST,"test")}
    cases={x["key"]:x for x in m["cases"]};rows={x["key"]:x for x in m["rows"]}
    inputs=dict(l.split("\t",1) for l in (out/"inputs.tsv").read_text().splitlines())
    assert len(inputs)==len(rows)==len(m["rows"])==64 and set(inputs)==set(rows)
    for k,c in cases.items():
        r=ref[k];prior=ctx[k][2]
        q=choices(candidate[k],H,sm,pm)
        assert c["scores"]==q["pairs"] and c["top_spans"]==[list(x) for x in q["top"]] and c["span_digest"]==q["span_digest"]
        sv={tuple(x[1:]):x[0] for x in q["top"]}
        mat={(a,b,slot):v for a,b,slot,v in q["pairs"]}
        ranked=sorted(mat,key=lambda x:(-round(mat[x]+sv[x[:2]],12),*x))
        v=q["policies"]["factorized"]["value"];oo=[v]
        for a,b,slot in ranked:
            w=[slot,a,b]
            if w not in oo:oo.append(w)
            if len(oo)==3:break
        oo.append(None);assert oo==c["options"]
        f,a,b=v;assert c["factorized"]==v
        assert c["same_value_hold"]==(r["target"][a:b].casefold() in {x.casefold() for x in prior.get(f,[])})
        assert c["prior_sha256"]==h(js(prior))
        assert (c["gold"],c["stratum"],c["service"],c["source_file"])==(r["label"],r["typ"],r["service"],r["file"])
        assert c["candidate_sha256"]==[None if x is None else h(r["target"][x[1]:x[2]]) for x in oo]
        for x in oo:
            if x is not None:assert x[0] in r["fields"] and tuple(x[1:]) in r["spans"]
        initial=sorted(oo,key=lambda x:h("x293-order:"+k+":"+js(x)))
        for arm in ("context","state"):
            for order,o in (("original",initial),("reverse",list(reversed(initial)))):
                key=k+"|"+arm+"|"+order;row=rows[key];p=create_prompt(r,ctx[k],o,arm)
                assert row==dict(key=key,case=k,arm=arm,order=order,options=o,prompt_sha256=h(p)) and p==inputs[key]
    baselines={}
    for p in ("hold","factorized","novel_value"):
        vals={k:(None if p=="hold" or (p=="novel_value" and c["same_value_hold"]) else c["factorized"]) for k,c in cases.items()}
        baselines[p]=release_metrics(cases,vals)[0]
    result=dict(cases=len(cases),census=len(ref),pool=m["pool"],candidate_support=sum(c["gold"] is not None and c["gold"] in c["options"] for c in cases.values()),baselines=baselines,models={})
    for model in ("dory1","inkling3"):
        proc=json.loads((out/(model+".receipt.json")).read_text())
        if proc["exit"]!=0:result["models"][model]={"incomplete":True,"gate":False,"process":proc};continue
        rawval={};restricted={};cost={a:dict(cpu_s=0,wall_s=0,tokens=0) for a in ("context","state")}
        for line in (out/(model+".tsv")).read_text().splitlines():
            if line.startswith("LOAD\t"):continue
            k,n,rawhex,c,cpu,wall=line.split("\t");assert k in rows and k not in restricted and c in list("ABCD") and 0<int(n)<=512
            options=rows[k]["options"];raw=bytes.fromhex(rawhex).decode(errors="replace").strip()
            rawval[k]=(raw in list("ABCD"),options["ABCD".index(raw)] if raw in list("ABCD") else None)
            restricted[k]=options["ABCD".index(c)]
            cc=cost[rows[k]["arm"]];cc["cpu_s"]+=float(cpu);cc["wall_s"]+=float(wall);cc["tokens"]+=int(n)
        assert set(restricted)==set(rows)==set(rawval)
        metrics={};good={}
        for arm in ("context","state"):
            chosen={};raw_correct=restricted_correct=invalid=explicit_hold=disagree=0
            for k,c in cases.items():
                a,b=[k+"|"+arm+"|"+o for o in ("original","reverse")]
                v,w=restricted[a],restricted[b];chosen[k]=v if v==w else None
                explicit_hold+=v is None and w is None;disagree+=v!=w
                for key in (a,b):
                    ok,x=rawval[key];raw_correct+=ok and x==c["gold"];invalid+=not ok;restricted_correct+=restricted[key]==c["gold"]
            metric,good[arm]=release_metrics(cases,chosen)
            metrics[arm]=metric|dict(raw_exact=raw_correct,restricted_exact=restricted_correct,raw_invalid=invalid,explicit_both_hold=explicit_hold,disagreement=disagree,**cost[arm])
        gains=sum(good["state"][k] and not good["context"][k] for k in cases);losses=sum(good["context"][k] and not good["state"][k] for k in cases)
        s=metrics["state"];b=max(x["correct_decisions"] for x in baselines.values() if x["wrong_releases"]==0)
        gates=dict(supported=s["correct_releases"]>=6,zero_wrong=s["wrong_releases"]==0,net_gain=gains-losses>=2,regressions=losses<=1,beats_zero_wrong=s["correct_decisions"]>=b+2)
        result["models"][model]=metrics|dict(gains=gains,losses=losses,gate=all(gates.values()),gates=gates,process=proc)
    # Independent controls: change prompt, order, prior, eligibility, span, cardinality, and agreement abstention.
    key=next(iter(rows));row=rows[key]
    assert h(inputs[key]+" changed")!=row["prompt_sha256"]
    assert row["options"]!=row["options"][::-1]
    c=next(iter(cases.values()));assert h(js(ctx[c["key"]][2])+" modified")!=c["prior_sha256"]
    assert set(selected[:-1])!=set(cases)
    assert (-1,-2) not in ref[c["key"]]["spans"]
    assert set(list(rows)[:-1])!=set(inputs)
    assert release_metrics(cases,{k:None for k in cases})[0]["correct_decisions"]==8
    result["controls"]=7
    (out/"audit.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",type=Path,required=True);p.add_argument("--source",type=Path,required=True);p.add_argument("--prev1",type=Path,required=True);p.add_argument("--prev2",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();audit(a.train,a.source,a.prev1,a.prev2,a.output)
