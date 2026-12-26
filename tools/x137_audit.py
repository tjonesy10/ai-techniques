"""Check typed source spans and complete-call outcomes independently."""
import argparse,copy,hashlib,json,math,pathlib,re,resource,time
NUM=r"(?<![\w.])[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?![\w.])"
BOOL=r"\b(?:true|false)\b"
METHODS=("literal","reader","typed_reader","agreement")
def sha(x):return hashlib.sha256(x).hexdigest()
def read(path):return [json.loads(b) for b in path.read_bytes().splitlines() if b.strip()]
def normalize(s):return " ".join(s.split()).casefold()
def declared(v,t):
    return ((t=="string" and isinstance(v,str) and bool(v.strip())) or (t=="integer" and type(v) is int) or (t=="float" and type(v) in (float,int) and math.isfinite(v)) or (t=="boolean" and type(v) is bool))
def extract(s,t):
    raw=s.strip()
    if t=="string":return normalize(raw) or None
    if t=="integer" and re.fullmatch(r"[+-]?\d+",raw):return int(raw)
    if t=="float" and re.fullmatch(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)",raw):
        n=float(raw);return n if math.isfinite(n) else None
    if t=="boolean" and raw.lower() in ("true","false"):return raw.lower()=="true"
    return None
def gold(v,t):return normalize(v) if t=="string" else v
def recoverable(text,alts,t):
    expected=[gold(v,t) for v in alts]
    if t in ("integer","float","boolean"):
        return any(extract(m[0],t) in expected for m in re.finditer(BOOL if t=="boolean" else NUM,text,re.I))
    n=normalize(text)
    for s in expected:
        for m in re.finditer(re.escape(s),n):
            a,b=m.span()
            if a and s[0].isalnum() and (n[a-1].isalnum() or n[a-1]=="_"):continue
            if b<len(n) and s[-1].isalnum() and (n[b].isalnum() or n[b]=="_"):continue
            return True
    return False
def select(assets,prior,summary):
    raw=prior.read_bytes();assert sha(raw)==json.loads(summary.read_text())["receipt_sha256"]
    blocked={r["id"] for r in json.loads(raw)["methods"]["mini"]["ranked"] if r["target"] is not None}
    assert len(blocked)==384
    a={x["id"]:x["ground_truth"] for x in read(assets/"answers.json")}
    raw=read(assets/"multiple.json");valid=[]
    for r in raw:
        if r["id"] in blocked:continue
        q=r["question"];gt=a.get(r["id"],[])
        if len(q)!=1 or len(q[0])!=1 or q[0][0].get("role")!="user" or type(q[0][0].get("content")) is not str or len(gt)!=1 or len(gt[0])!=1:continue
        name,labels=next(iter(gt[0].items()))
        if not isinstance(labels,dict) or not labels:continue
        matching=[f for f in r["function"] if f.get("name")==name]
        if len(matching)!=1:continue
        p=matching[0].get("parameters",{})
        if not isinstance(p,dict):continue
        props=p.get("properties",{});req=p.get("required",[])
        if not isinstance(req,list) or not isinstance(props,dict) or not set(req)<=set(labels):continue
        types={}
        for k,alts in labels.items():
            schema=props.get(k,{})
            if not isinstance(schema,dict):break
            t=schema.get("type")
            if t not in ("string","integer","float","boolean") or not isinstance(alts,list) or not alts or not all(declared(v,t) for v in alts):break
            types[k]=t
        if len(types)!=len(labels):continue
        valid.append((r["id"],name,q[0][0]["content"],labels,types))
    valid.sort(key=lambda v:sha(("X137:"+v[0]).encode()))
    return valid[:96],dict(raw=len(raw),excluded_prior=len(blocked),eligible=len(valid),excluded_other=len(raw)-len(blocked)-len(valid))
def check(receipt,cases,counts):
    assert receipt["counts"]==counts and len(receipt["rows"])==receipt["cases"]==len(cases)
    stats={k:dict(slots_correct=0,slots_wrong=0,slots_held=0,call_correct=0,call_wrong=0,call_incomplete=0) for k in METHODS}
    types={};oracle_slots=oracle_calls=slots=0
    for row,(id_,tool,text,labels,typemap) in zip(receipt["rows"],cases):
        assert row["id"]==id_ and row["tool"]==tool and [x["key"] for x in row["slots"]]==sorted(labels)
        flags={m:[] for m in METHODS};any_hold={m:False for m in METHODS};oracles=[]
        for slot in row["slots"]:
            k=slot["key"];t=typemap[k];assert slot["type"]==t;slots+=1
            def val(span):
                if span is None:return None
                a,b=span;assert type(a) is int and type(b) is int and 0<=a<b<=len(text)
                x=extract(text[a:b],t);assert x is not None
                return x
            for span in slot["literal_candidates"]:val(span)
            assert len({tuple(x) for x in slot["literal_candidates"]})==len(slot["literal_candidates"])
            for name in ("literal","typed_reader"):
                assert slot[name] is None or slot[name] in slot["literal_candidates"]
            lv,rv=val(slot["literal"]),val(slot["reader"])
            av=lv if lv is not None and lv==rv else None
            assert val(slot["agreement"])==av
            recover=recoverable(text,labels[k],t)
            assert slot["oracle"]==recover
            oracles.append(recover);oracle_slots+=recover
            for name in METHODS:
                v=val(slot[name]);ok=v is not None and v in [gold(x,t) for x in labels[k]]
                cat="slots_held" if v is None else "slots_correct" if ok else "slots_wrong"
                stats[name][cat]+=1;types.setdefault(t,{}).setdefault(name,dict(slots_held=0,slots_correct=0,slots_wrong=0))[cat]+=1
                flags[name].append(ok);any_hold[name]|=v is None
        oracle_calls+=all(oracles)
        for name in METHODS:
            cat="call_correct" if all(flags[name]) else "call_incomplete" if any_hold[name] else "call_wrong"
            stats[name][cat]+=1
    assert receipt["stats"]==stats and receipt["types"]==types and receipt["oracle_slots"]==oracle_slots and receipt["oracle_calls"]==oracle_calls and receipt["slots"]==slots
    return dict(stats=stats,types=types,oracle_slots=oracle_slots,oracle_calls=oracle_calls,slots=slots,cases=len(cases),counts=counts)
def main(assets,prior,summary,model,manifest,out):
    t=time.perf_counter()
    for n,r in json.loads(manifest.read_text()).items():assert sha((model/n).read_bytes())==r["sha256"]
    data_manifest=json.loads(pathlib.Path("runs/X136-heldout-001/assets.json").read_text())
    for name in ("multiple.json","answers.json"):assert sha((assets/name).read_bytes())==data_manifest[name]["sha256"]
    cases,counts=select(assets,prior,summary);receipt=json.loads((out/"receipt.json").read_text());result=check(receipt,cases,counts)
    controls={}
    def reject(label,change):
        r=copy.deepcopy(receipt);change(r)
        try:check(r,cases,counts)
        except AssertionError:controls[label]=True
        else:controls[label]=False
    reject("wrong_offsets",lambda r:r["rows"][0]["slots"][0].update(reader=[-1,0]))
    reject("wrong_slot",lambda r:r["rows"][0]["slots"][0].update(key="wrong"))
    reject("wrong_case",lambda r:r["rows"][0].update(id="wrong"))
    reject("wrong_tool",lambda r:r["rows"][0].update(tool="wrong"))
    reject("missing_slot",lambda r:r["rows"][0]["slots"].pop())
    reject("altered_metric",lambda r:r["stats"]["literal"].update(call_correct=999))
    stats=result["stats"];n=result["cases"];base=stats["literal"]["call_correct"]
    g=stats["agreement"];complete=g["call_correct"]+g["call_wrong"]
    result["gates"]=dict(reader_gain=(stats["reader"]["call_correct"]-base)/n>=.1,typed_gain=(stats["typed_reader"]["call_correct"]-base)/n>=.1,agreement_coverage=complete/n>=.5,agreement_precision=complete>0 and g["call_correct"]/complete>=.9)
    result["controls"]=controls;result["timing"]=dict(wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/"audit.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("assets","prior","summary","model","manifest","out"):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main(a.assets,a.prior,a.summary,a.model,a.manifest,a.out)
