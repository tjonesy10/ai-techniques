"""Bounded schema-grounded extraction proposal. No memory writes or tools."""
import argparse, hashlib, json, math, pickle, re, resource, time
from collections import defaultdict
from pathlib import Path
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression
from tools.x292_mutation_pins import TRAIN, TEST

STOP = set("a an the of in on for to at with is are you your i me my it and or this that do does can could would like want please what which how be have has".split())
POLICIES = ("lexical", "factorized", "joint")
def h(s): return hashlib.sha256(s.encode()).hexdigest()
def read(p, digest):
    b = p.read_bytes()
    assert hashlib.sha256(b).hexdigest() == digest, p.name
    return json.loads(b)
def tokens(s):
    return re.findall(r"\w+", re.sub(r"([a-z])([A-Z])", r"\1 \2", s.replace("_", " ")).casefold())
def words(s): return set(tokens(s)) - STOP

def load(path, pins, mode):
    schemas = {s["service_name"]: s for s in read(path/"schema.json", pins["schema.json"])}
    result = []
    ids = set()
    for name, digest in sorted(pins.items()):
        if name == "schema.json": continue
        for d in read(path/name, digest):
            did = d["dialogue_id"]
            assert did not in ids
            ids.add(did)
            prev = {}
            split = mode if mode == "test" else ("cal" if int(h("x292-split:"+did),16)%5==0 else "train")
            for i, t in enumerate(d["turns"]):
                if t["speaker"] != "USER": continue
                for f in t["frames"]:
                    ser, st = f["service"], f["state"]
                    now = st["slot_values"]; old = prev.get(ser,{}); prev[ser] = now
                    if i == 0 or len(t["frames"]) != 1: continue
                    schema = schemas[ser]
                    intent = next((x for x in schema["intents"] if x["name"]==st["active_intent"]),None)
                    if not intent: continue
                    names = set(intent["required_slots"]) | set(intent["optional_slots"])
                    fields = {x["name"]:x["description"] for x in schema["slots"] if not x["is_categorical"] and x["name"] in names}
                    if not fields: continue
                    change = [k for k in now if old.get(k)!=now[k]]
                    removed = set(old)-set(now)
                    stratum = "unchanged" if not change and not removed else "unsupported"
                    gold = None
                    if len(change)==1 and not removed and len(f["slots"])==1:
                        a = f["slots"][0]; k=change[0]; start,end=a["start"],a["exclusive_end"]
                        if a["slot"]==k and k in fields and 0<=start<end<=len(t["utterance"]) and t["utterance"][start:end].casefold() in {x.casefold() for x in now[k]}:
                            gold = [k,start,end];stratum="supported"
                    assert d["turns"][i-1]["speaker"]=="SYSTEM"
                    result.append(dict(key=f"{did}|{i}",dialogue=did,split=split,file=name,service=ser,intent=intent["name"],target=t["utterance"],history=d["turns"][i-1]["utterance"],fields=fields,gold=gold,stratum=stratum))
    return sorted(result,key=lambda r:r["key"])

def spans(text):
    ms=list(re.finditer(r"\w+",text))
    if len(ms)>60:return []
    return [(ms[i].start(),ms[j].end()) for i in range(len(ms)) for j in range(i,min(i+8,len(ms)))]

def feat_span(r, sp):
    t=r["target"];a,b=sp;v=t[a:b];ts=tokens(v);before=tokens(t[:a]);after=tokens(t[b:]);hist=sorted(words(r["history"]))[:10]
    f={"bias":1,"length":len(ts),"charlen":min(len(v),80)/20,"position":a/max(1,len(t)),"endposition":b/max(1,len(t)),
       "digits":int(any(c.isdigit() for c in v)),"upper":int(v[:1].isupper()),"allnum":int(v.replace(" ","").isdigit()),
       "punct":int(any(not(c.isalnum() or c.isspace()) for c in v)),"whole":int(a==0 and b==len(t)),
       "hist_overlap":len(words(v)&words(r["history"])),"before_count":min(10,len(before))/10,"after_count":min(10,len(after))/10}
    for w in set(ts[:8]):f["value:"+w]=1
    for j,w in enumerate(before[-3:][::-1]):f[f"before{j}:"+w]=1
    for j,w in enumerate(after[:3]):f[f"after{j}:"+w]=1
    for w in hist:f["hist:"+w]=1
    for w in sorted(words(t)-words(v))[:10]:f["context:"+w]=1
    return f

def feat_pair(r,sp,k):
    t=r["target"];a,b=sp;v=t[a:b]; fw=words(k+" "+r["fields"][k]); hw=words(r["history"]);tw=words(t);vw=words(v)
    fs=feat_span(r,sp)
    f={"bias":1,"hist_match":len(fw&hw),"target_match":len(fw&tw),"span_match":len(fw&vw),
       "hist_ratio":len(fw&hw)/max(1,len(fw)),"target_ratio":len(fw&tw)/max(1,len(fw))}
    for name in ("length","digits","upper","allnum","punct","whole","position","endposition","hist_overlap"):f["s:"+name]=fs[name]
    for field in sorted(fw)[:12]:
        f["field:"+field]=1
        for name in ("digits","upper","allnum","punct","whole"):f["shape:"+field+":"+name]=fs[name]
        for w in sorted(hw)[:10]:f["h:"+field+"|"+w]=1
        for w in sorted(tw-vw)[:10]:f["t:"+field+"|"+w]=1
    return f

def lex(r,k):return len(words(r["target"]+" "+r["history"])&words(k+" "+r["fields"][k]))

def fit(rows):
    hasher=FeatureHasher(n_features=2**16,input_type="dict")
    sx=[]; sy=[];px=[];py=[]
    for r in rows:
        ss=spans(r["target"]);gold=tuple(r["gold"][1:]) if r["gold"] else None
        neg=sorted((s for s in ss if s!=gold),key=lambda s:h(f"x292-span-negative:{r['key']}|{s[0]}|{s[1]}"))
        positive=[gold] if gold in ss else []
        for s in positive+neg[:12]:
            sx.append((r,s));sy.append(s in positive)
        for s in positive+neg[:2]:
            for k in sorted(r["fields"]):
                px.append((r,s,k));py.append(r["gold"]==[k,*s])
    models=[]
    for x,y,feature in [(sx,sy,feat_span),(px,py,feat_pair)]:
        X=hasher.transform(feature(*row) for row in x)
        m=LogisticRegression(solver="liblinear",C=1,class_weight="balanced",random_state=0,max_iter=200)
        m.fit(X,y);models.append(m)
    return hasher,*models,dict(span_train=len(sy),span_positive=sum(sy),pair_train=len(py),pair_positive=sum(py))

def choices(r, H, sm, pm):
    ss=spans(r["target"]);fields=sorted(r["fields"]);goldsp=r["gold"][1:] if r["gold"] else None
    common=dict(key=r["key"],file=r["file"],service=r["service"],stratum=r["stratum"],gold=r["gold"],
                span_count=len(ss),field_count=len(fields),gold_enumerable=bool(goldsp and tuple(goldsp) in ss))
    if not ss:return dict(**common,top=[],span_digest=h(""),lexical=[],pairs=[],policies={p:None for p in POLICIES})
    sv=sm.decision_function(H.transform(feat_span(r,s) for s in ss))
    # 12 decimal digits make the exact receipt tie rule and repeat explicit.
    ranked=sorted(((round(float(v),12),*s) for s,v in zip(ss,sv)),key=lambda x:(-x[0],x[1],x[2]))
    top=ranked[:3];sp=[(x[1],x[2]) for x in top]
    pkeys=[(s,k) for s in sp for k in fields]
    pv=pm.decision_function(H.transform(feat_pair(r,s,k) for s,k in pkeys))
    pairs=[[s[0],s[1],k,round(float(v),12)] for (s,k),v in zip(pkeys,pv)]
    lexrows=sorted([[k,lex(r,k)] for k in fields],key=lambda x:(-x[1],x[0]))
    ls=lexrows[0][1]-(lexrows[1][1] if len(lexrows)>1 else 0)
    a,b=sp[0]
    f=max((p for p in pairs if p[:2]==[a,b]),key=lambda x:(x[3],-fields.index(x[2])))
    scores={tuple(x[1:]):x[0] for x in top}
    j=min(pairs,key=lambda p:(-round(scores[tuple(p[:2])]+p[3],12),p[0],p[1],p[2]))
    def pred(k,s,v):return dict(value=[k,*s],score=round(v,12),span_sha256=h(r["target"][s[0]:s[1]]))
    pol=dict(lexical=pred(lexrows[0][0],sp[0],top[0][0]+ls),factorized=pred(f[2],f[:2],top[0][0]+f[3]),joint=pred(j[2],j[:2],scores[tuple(j[:2])]+j[3]))
    return dict(**common,top=top,span_digest=h(json.dumps(ranked,separators=(",",":"))),lexical=lexrows,pairs=pairs,policies=pol)

def threshold(rows,p):
    scored=sorted((x for x in rows if x["policies"][p] is not None),key=lambda x:-x["policies"][p]["score"])
    correct=n=0;best=None;i=0
    while i<len(scored):
        s=scored[i]["policies"][p]["score"]
        while i<len(scored) and scored[i]["policies"][p]["score"]==s:
            r=scored[i];correct+=r["policies"][p]["value"]==r["gold"];n+=1;i+=1
        if n>=20 and correct/n>=.95:best=s
    return best

def metric(rows,p,th):
    m=dict(total=len(rows),supported=0,enumerable=0,top3_span=0,ungated_exact=0,released=0,correct=0,wrong=0,wrong_unchanged=0,wrong_unsupported=0,wrong_supported=0)
    for r in rows:
        gold=r["gold"];pred=r["policies"][p]
        if gold is not None:
            m["supported"]+=1;m["enumerable"]+=r["gold_enumerable"]
            m["top3_span"]+=any(list(x[1:])==gold[1:] for x in r["top"])
        if pred is None:continue
        ok=pred["value"]==gold;m["ungated_exact"]+=ok
        if th is not None and pred["score"]>=th:
            m["released"]+=1;m["correct"]+=ok;m["wrong"]+=not ok
            if not ok:m["wrong_"+r["stratum"]]+=1
    m["precision"]=m["correct"]/m["released"] if m["released"] else None
    m["recall"]=m["correct"]/m["supported"] if m["supported"] else None
    m["ungated_recall"]=m["ungated_exact"]/m["supported"] if m["supported"] else None
    return m

def run(train,test,out):
    start=time.perf_counter();cpu=time.process_time();out.mkdir(parents=True,exist_ok=True)
    tr=load(train,TRAIN,"development")
    a=[r for r in tr if r["split"]=="train"];b=[r for r in tr if r["split"]=="cal"]
    t=time.perf_counter();c=time.process_time();H,sm,pm,fitcounts=fit(a)
    fitcost=dict(cpu_s=time.process_time()-c,wall_s=time.perf_counter()-t)
    serialized=pickle.dumps((H,sm,pm),protocol=5);fitcost["serialized_bytes"]=len(serialized);fitcost["sha256"]=hashlib.sha256(serialized).hexdigest()
    sets={};costs={}
    for split in ("cal","test"):
        if split=="test":
            te=load(test,TEST,"test");assert not {r["dialogue"] for r in tr}&{r["dialogue"] for r in te}
        rs=b if split=="cal" else te
        t=time.perf_counter();c=time.process_time();rows=[choices(r,H,sm,pm) for r in rs];sets[split]=rows
        costs[split]=dict(cpu_s=time.process_time()-c,wall_s=time.perf_counter()-t,spans=sum(x["span_count"] for x in rows),pairs=sum(len(x["pairs"]) for x in rows))
        if split=="cal":
            # Persist calibration decisions before scoring heldout source.
            th={p:threshold(rows,p) for p in POLICIES}
            (out/"thresholds.json").write_text(json.dumps(th,sort_keys=True)+"\n")
        (out/(split+".jsonl")).write_text("".join(json.dumps(r,separators=(",",":"),sort_keys=True)+"\n" for r in rows))
    metrics={s:{p:metric(rs,p,th[p]) for p in POLICIES} for s,rs in sets.items()}
    learned_services=sorted({r["service"] for r in a})
    report=dict(train_count=len(a),cal_count=len(b),test_count=len(te),train_dialogues=len({r["dialogue"] for r in a}),cal_dialogues=len({r["dialogue"] for r in b}),test_dialogues=len({r["dialogue"] for r in te}),services=learned_services,fit=fitcounts,fitcost=fitcost,costs=costs,thresholds=th,metrics=metrics,by_service={s:{p:metric([r for r in sets["test"] if r["service"]==s],p,th[p]) for p in POLICIES} for s in sorted({r["service"] for r in te})},cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,indent=2,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",type=Path,required=True);p.add_argument("--test",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();run(a.train,a.test,a.output)
