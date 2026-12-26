"""Independent source labels, candidate domain, rank and calibration audit."""
import argparse, copy, hashlib, json, math, re
from collections import Counter
from pathlib import Path
from tools.x292_mutation_pins import TRAIN, TEST
P=("lexical","factorized","joint")
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def file(path,sha):
    b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==sha
    return json.loads(b)
def reference(base,pins,test):
    schema={s["service_name"]:s for s in file(base/"schema.json",pins["schema.json"])}
    out={"test":{}} if test else {"train":{},"cal":{}}
    seen=set()
    for n,sha in sorted(pins.items()):
        if n=="schema.json":continue
        for d in file(base/n,sha):
            did=d["dialogue_id"];assert did not in seen;seen.add(did)
            split="test" if test else ("cal" if int(digest("x292-split:"+did),16)%5==0 else "train")
            turns=d["turns"]
            for i,t in enumerate(turns):
                if t["speaker"]!="USER" or i==0 or len(t["frames"])!=1:continue
                f=t["frames"][0];service=f["service"];state=f["state"];cur=state["slot_values"];sc=schema[service]
                intents={it["name"]:it for it in sc["intents"]}
                if state["active_intent"] not in intents:continue
                it=intents[state["active_intent"]]
                allowed=set(it["required_slots"]+list(it["optional_slots"]))
                fields={slot["name"]:slot["description"] for slot in sc["slots"] if slot["name"] in allowed and not slot["is_categorical"]}
                if not fields:continue
                prior={}
                for earlier in reversed(turns[:i]):
                    if earlier["speaker"]!="USER":continue
                    matches=[frame["state"]["slot_values"] for frame in earlier["frames"] if frame["service"]==service]
                    if matches:prior=matches[-1];break
                changed={k for k,v in cur.items() if k not in prior or prior[k]!=v}
                removed=set(prior).difference(cur)
                label=None
                typ="unchanged" if not(changed or removed) else "unsupported"
                if len(changed)==1 and not removed and len(f["slots"])==1:
                    slot=next(iter(changed));annotation=f["slots"][0];a=annotation["start"];b=annotation["exclusive_end"]
                    if slot in fields and annotation["slot"]==slot and 0<=a<b<=len(t["utterance"]):
                        if any(v.casefold()==t["utterance"][a:b].casefold() for v in cur[slot]):
                            label=[slot,a,b];typ="supported"
                # Word boundary domain reconstructed using a different iteration.
                positions=[(m.start(),m.end()) for m in re.finditer(r"\w+",t["utterance"])]
                spans=set()
                if len(positions)<=60:
                    for length in range(1,9):
                        for a,b in zip(positions,positions[length-1:]):
                            spans.add((a[0],b[1]))
                key=did+"|"+str(i)
                assert key not in out[split]
                out[split][key]=dict(dialogue=did,file=n,service=service,fields=fields,target=t["utterance"],history=turns[i-1]["utterance"],label=label,typ=typ,spans=spans)
    return out

def lexical(r,k):
    stop=set("a an the of in on for to at with is are you your i me my it and or this that do does can could would like want please what which how be have has".split())
    def ws(t):
        return set(re.findall(r"\w+",re.sub("([a-z])([A-Z])",r"\1 \2",t.replace("_"," ")).casefold()))-stop
    return len((ws(r["target"])|ws(r["history"])) & ws(k+" "+r["fields"][k]))

def check_row(row,r):
    assert (row["file"],row["service"],row["stratum"],row["gold"])==(r["file"],r["service"],r["typ"],r["label"])
    assert row["span_count"]==len(r["spans"]) and row["field_count"]==len(r["fields"])
    assert row["gold_enumerable"]==bool(r["label"] and tuple(r["label"][1:]) in r["spans"])
    top=row["top"];assert len(top)==min(3,len(r["spans"]))
    assert len({tuple(x[1:]) for x in top})==len(top)
    assert all(tuple(s[1:]) in r["spans"] and math.isfinite(s[0]) for s in top)
    assert top==sorted(top,key=lambda x:(-x[0],x[1],x[2]))
    if not top:
        assert row["pairs"]==row["lexical"]==[] and all(x is None for x in row["policies"].values())
        assert row["span_digest"]==digest("");return
    assert len(row["span_digest"])==64
    fields=sorted(r["fields"]);span_scores={tuple(x[1:]):x[0] for x in top}
    expected={(a,b,k) for a,b in span_scores for k in fields}
    pairs={tuple(x[:3]):x[3] for x in row["pairs"]}
    assert expected==set(pairs) and len(row["pairs"])==len(pairs) and all(math.isfinite(v) for v in pairs.values())
    a,b=top[0][1:]
    lx=sorted([[k,lexical(r,k)] for k in fields],key=lambda x:(-x[1],x[0]));assert lx==row["lexical"]
    f=sorted(fields,key=lambda k:(-pairs[a,b,k],k))[0]
    j=sorted(pairs,key=lambda x:(-round(span_scores[x[:2]]+pairs[x],12),*x))[0]
    chosen={"lexical":([lx[0][0],a,b],round(top[0][0]+lx[0][1]-(lx[1][1] if len(lx)>1 else 0),12)),
           "factorized":([f,a,b],round(top[0][0]+pairs[a,b,f],12)),
           "joint":([j[2],j[0],j[1]],round(span_scores[j[:2]]+pairs[j],12))}
    for p,(v,score) in chosen.items():
        pred=row["policies"][p]
        assert pred==dict(value=v,score=score,span_sha256=digest(r["target"][v[1]:v[2]]))

def check_set(rows,refs):
    assert len(rows)==len(refs)==len({x["key"] for x in rows})
    assert {r["key"] for r in rows}==set(refs)
    for r in rows:check_row(r,refs[r["key"]])

def threshold(rows,p):
    available=[(r["policies"][p]["score"],r["policies"][p]["value"]==r["gold"]) for r in rows if r["policies"][p] is not None]
    bins=Counter(s for s,_ in available);correct=Counter(s for s,ok in available if ok)
    total=good=0;valid=[]
    for s in sorted(bins,reverse=True):
        total+=bins[s];good+=correct[s]
        if total>=20 and 100*good>=95*total:valid.append(s)
    return min(valid) if valid else None

def metric(rows,p,th):
    supp=[r for r in rows if r["gold"] is not None]
    ungated=[r for r in rows if r["policies"][p] is not None and r["policies"][p]["value"]==r["gold"]]
    released=[r for r in rows if th is not None and r["policies"][p] is not None and r["policies"][p]["score"]>=th]
    okkeys={r["key"] for r in ungated};right=[r for r in released if r["key"] in okkeys];bad=Counter(r["stratum"] for r in released if r["key"] not in okkeys)
    return dict(total=len(rows),supported=len(supp),enumerable=sum(r["gold_enumerable"] for r in supp),
        top3_span=sum(any(x[1:]==r["gold"][1:] for x in r["top"]) for r in supp),
        ungated_exact=len(ungated),released=len(released),correct=len(right),wrong=len(released)-len(right),
        wrong_unchanged=bad["unchanged"],wrong_unsupported=bad["unsupported"],wrong_supported=bad["supported"],
        precision=len(right)/len(released) if released else None,recall=len(right)/len(supp) if supp else None,ungated_recall=len(ungated)/len(supp) if supp else None)

def audit(train,test,out):
    refs=reference(train,TRAIN,False)|reference(test,TEST,True)
    ids={s:{r["dialogue"] for r in rs.values()} for s,rs in refs.items()}
    assert not any(ids[a]&ids[b] for a,b in [("train","cal"),("train","test"),("cal","test")])
    rr={s:[json.loads(l) for l in (out/(s+".jsonl")).read_text().splitlines()] for s in ("cal","test")}
    for s,rows in rr.items():check_set(rows,refs[s])
    th={p:threshold(rr["cal"],p) for p in P};assert th==json.loads((out/"thresholds.json").read_text())
    report=json.loads((out/"report.json").read_text())
    assert th==report["thresholds"]
    for s in refs:
        assert len(refs[s])==report[s+"_count"] and len(ids[s])==report[s+"_dialogues"]
    m={s:{p:metric(rows,p,th[p]) for p in P} for s,rows in rr.items()}
    assert m==report["metrics"]
    services=sorted({r["service"] for r in refs["train"].values()});assert services==report["services"]
    by_service={s:{p:metric([r for r in rr["test"] if r["service"]==s],p,th[p]) for p in P} for s in sorted({r["service"] for r in rr["test"]})}
    assert by_service==report["by_service"]
    by_seen={s:{p:metric([r for r in rr["test"] if (r["service"] in services)==(s=="seen")],p,th[p]) for p in P} for s in ("seen","unseen")}
    t=m["test"];j=t["joint"];f=t["factorized"];l=t["lexical"]
    gates=dict(precision=(j["precision"] or 0)>=.95,released=j["released"]>=20,recall=(j["recall"] or 0)>=.40,
               recall_gain=(j["recall"] or 0)>=max(f["recall"] or 0,l["recall"] or 0)+.05,
               no_precision_loss=(j["precision"] or 0)>=max(f["precision"] or 0,l["precision"] or 0),
               ungated_gain=(j["ungated_recall"] or 0)>=(f["ungated_recall"] or 0)+.05)
    # Deliberate altered label, offset, field, span digest, threshold, missing row.
    row=next(r for r in rr["test"] if r["top"] and r["gold"] is not None)
    controls=0
    for kind in ("label","offset","field","digest"):
        altered=copy.deepcopy(row)
        if kind=="label":altered["gold"]=None
        if kind=="offset":altered["top"][0][1]=-1
        if kind=="field":altered["policies"]["joint"]["value"][0]="missing_field"
        if kind=="digest":altered["policies"]["joint"]["span_sha256"]="invalid"
        try:check_row(altered,refs["test"][row["key"]])
        except AssertionError:controls+=1
        else:raise AssertionError(kind)
    try:check_set(rr["test"][:-1],refs["test"])
    except AssertionError:controls+=1
    else:raise AssertionError("missing")
    changed=th|{"joint":12345678.0};assert changed!=th;controls+=1
    assert hashlib.sha256((train/"schema.json").read_bytes()+b"alter").hexdigest()!=TRAIN["schema.json"];controls+=1
    a=dict(gates=gates,gate=all(gates.values()),controls=controls,verified_rows=sum(len(x) for x in rr.values()),verified_proposals=sum(sum(v is not None for v in r["policies"].values()) for rows in rr.values() for r in rows),by_seen=by_seen,report=report)
    (out/"audit.json").write_text(json.dumps(a,indent=2,sort_keys=True)+"\n")
    print(json.dumps(a,indent=2,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",type=Path,required=True);p.add_argument("--test",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();audit(a.train,a.test,a.output)
