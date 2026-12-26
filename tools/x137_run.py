"""Local scalar argument span extraction with a supplied reference tool; no calls."""
import argparse,hashlib,json,math,pathlib,re,resource,time
import numpy as np
import torch
from transformers import AutoModelForQuestionAnswering,AutoTokenizer
METHODS=("literal","reader","typed_reader","agreement")
NUM=r"(?<![\w.])[+-]?(?:\d+(?:\.\d+)?|\.\d+)(?![\w.])"
BOOL=r"\b(?:true|false)\b"
def sha(b):return hashlib.sha256(b).hexdigest()
def records(p):return [json.loads(l) for l in p.read_bytes().splitlines() if l.strip()]
def words(s):return re.sub(r"[^\w]+|_"," ",re.sub(r"([a-z0-9])([A-Z])",r"\1 \2",s)).strip()
def norm(s):return " ".join(s.casefold().split())
def scalar(v,t):
    if t=="string":return type(v) is str and bool(v.strip())
    if t=="integer":return type(v) is int
    if t=="float":return type(v) in (int,float) and math.isfinite(v)
    if t=="boolean":return type(v) is bool
    return False
def parse(s,t):
    s=s.strip()
    if t=="string":return norm(s) or None
    if t=="integer" and re.fullmatch(r"[+-]?\d+",s):return int(s)
    if t=="float" and re.fullmatch(r"[+-]?(?:\d+(?:\.\d+)?|\.\d+)",s):
        v=float(s);return v if math.isfinite(v) else None
    if t=="boolean" and s.casefold() in ("true","false"):return s.casefold()=="true"
    return None
def value(v,t):return norm(v) if t=="string" else v
def source_rows(assets,old,summary):
    prior=old.read_bytes();assert sha(prior)==json.loads(summary.read_bytes())["receipt_sha256"]
    excluded={r["id"] for r in json.loads(prior)["methods"]["lexical"]["ranked"] if r["target"] is not None}
    assert len(excluded)==384
    answers={r["id"]:r["ground_truth"] for r in records(assets/"answers.json")}
    raw=records(assets/"multiple.json");eligible=[]
    for r in raw:
        if r["id"] in excluded:continue
        q=r["question"]
        if len(q)!=1 or len(q[0])!=1 or q[0][0].get("role")!="user" or type(q[0][0].get("content")) is not str:continue
        gt=answers.get(r["id"],[])
        if len(gt)!=1 or len(gt[0])!=1:continue
        target,arguments=next(iter(gt[0].items()))
        funcs=[f for f in r["function"] if f.get("name")==target]
        if len(funcs)!=1 or type(arguments) is not dict or not arguments:continue
        schema=funcs[0].get("parameters",{})
        if type(schema) is not dict:continue
        props=schema.get("properties",{});required=schema.get("required",[])
        if type(props) is not dict or type(required) is not list or not set(required)<=arguments.keys():continue
        slots=[]
        for key,alts in sorted(arguments.items()):
            prop=props.get(key)
            if type(prop) is not dict or type(alts) is not list or not alts:break
            t=prop.get("type")
            if t not in ("string","integer","float","boolean") or not all(scalar(v,t) for v in alts):break
            slots.append(dict(key=key,type=t,alts=alts,desc=prop.get("description","") if isinstance(prop.get("description",""),str) else "",enum=prop.get("enum",[]) if type(prop.get("enum",[])) is list else []))
        if len(slots)==len(arguments):eligible.append(dict(id=r["id"],context=q[0][0]["content"],tool=target,slots=slots))
    eligible.sort(key=lambda r:sha(("X137:"+r["id"]).encode()));assert len(eligible)>=48
    return eligible[:96],dict(raw=len(raw),excluded_prior=len(excluded),eligible=len(eligible),excluded_other=len(raw)-len(excluded)-len(eligible))
def literals(text,slot):
    t=slot["type"];spans=set()
    def add(a,b):
        while a<b and text[a].isspace():a+=1
        while b>a and text[b-1].isspace():b-=1
        if a<b and parse(text[a:b],t) is not None:spans.add((a,b))
    if t=="string":
        for m in re.finditer(r'"([^"\n]+)"|\x27([^\x27\n]+)\x27',text):
            g=1 if m.group(1) is not None else 2;add(*m.span(g))
        for option in slot["enum"]:
            if type(option) is str and option.strip():
                for m in re.finditer(r"(?<!\w)"+re.escape(option)+r"(?!\w)",text,re.I):add(*m.span())
        anchors=[slot["key"],words(slot["key"])]
        for anchor in set(anchors):
            if anchor:
                for m in re.finditer(r"(?<!\w)"+re.escape(anchor)+r"\s*[:=]\s*([^,;\n]+)",text,re.I):
                    add(*m.span(1))
    else:
        for m in re.finditer(BOOL if t=="boolean" else NUM,text,re.I):add(*m.span())
    return sorted(spans)
def choose_literal(text,slot,spans):
    anchors=set([slot["key"],words(slot["key"]),*words(slot["key"]).split()])
    occurrences=[m.start() for a in anchors if a for m in re.finditer(r"(?<!\w)"+re.escape(a)+r"(?!\w)",text,re.I)]
    return min(spans,key=lambda x:(min((abs(x[0]-p) for p in occurrences),default=x[0]),x[0],x[1]-x[0])) if spans else None
def oracle(text,slot):
    t=slot["type"];alts={value(v,t) for v in slot["alts"]}
    if t=="string":
        z=norm(text)
        for v in alts:
            pattern=(r"(?<!\w)" if v[0].isalnum() else "")+re.escape(v)+(r"(?!\w)" if v[-1].isalnum() else "")
            if re.search(pattern,z):return True
        return False
    return any(parse(m.group(),t) in alts for m in re.finditer(BOOL if t=="boolean" else NUM,text,re.I))
def score_span(text,slot,span):
    if span is None:return None
    return parse(text[span[0]:span[1]],slot["type"])
def main(assets,prior,summary,model,manifest,out):
    t0=time.perf_counter()
    for n,r in json.loads(manifest.read_text()).items():assert sha((model/n).read_bytes())==r["sha256"],n
    data_manifest=json.loads(pathlib.Path("runs/X136-heldout-001/assets.json").read_text())
    for name in ("multiple.json","answers.json"):assert sha((assets/name).read_bytes())==data_manifest[name]["sha256"]
    cases,counts=source_rows(assets,prior,summary);tasks=[];rows=[]
    for r in cases:
        d=dict(id=r["id"],tool=r["tool"],slots=[])
        for s in r["slots"]:
            spans=literals(r["context"],s);baseline=choose_literal(r["context"],s,spans)
            item=dict(key=s["key"],type=s["type"],literal_candidates=spans,literal=baseline,oracle=oracle(r["context"],s))
            d["slots"].append(item);tasks.append((r["context"],s,item))
        rows.append(d)
    prep=time.perf_counter()-t0;t=time.perf_counter();torch.set_num_threads(1);torch.set_num_interop_threads(1)
    tok=AutoTokenizer.from_pretrained(model,local_files_only=True,trust_remote_code=False)
    net=AutoModelForQuestionAnswering.from_pretrained(model,local_files_only=True,trust_remote_code=False,use_safetensors=True).eval()
    model_s=time.perf_counter()-t;forward=0;post=0;tokens=0
    for i in range(0,len(tasks),12):
        batch=tasks[i:i+12];qs=["What is the "+words(s["key"])+" ("+s["type"]+")? "+" ".join(s["desc"].split()[:40]) for _,s,_ in batch]
        enc=tok(qs,[x[0] for x in batch],padding=True,truncation=True,max_length=256,return_offsets_mapping=True,return_tensors="pt")
        offsets=enc.pop("offset_mapping").numpy();seq=[enc.sequence_ids(j) for j in range(len(batch))];tokens+=int(enc["attention_mask"].sum())
        t=time.perf_counter()
        with torch.inference_mode():pred=net(**enc)
        forward+=time.perf_counter()-t;t=time.perf_counter()
        start=pred.start_logits.numpy();end=pred.end_logits.numpy()
        for j,(text,s,item) in enumerate(batch):
            eligible=[k for k,v in enumerate(seq[j]) if v==1 and offsets[j,k,1]>offsets[j,k,0]]
            candidates=[]
            for a in eligible:
                for b in eligible:
                    if b<a or b-a>=24:continue
                    x,y=map(int,(offsets[j,a,0],offsets[j,b,1]))
                    candidates.append((float(start[j,a]+end[j,b]),x,y))
            candidates.sort(key=lambda v:(-v[0],v[1],v[2]))
            best=candidates[0] if candidates else None
            plain=(best[1],best[2]) if best and parse(text[best[1]:best[2]],s["type"]) is not None else None
            valid=set(item["literal_candidates"])
            typed=next(((a,b) for _,a,b in candidates if (a,b) in valid),None)
            item["reader"]=plain;item["typed_reader"]=typed
            l=item["literal"]
            item["agreement"]=l if l is not None and plain is not None and score_span(text,s,l)==score_span(text,s,plain) else None
        post+=time.perf_counter()-t
    stats={k:dict(slots_correct=0,slots_wrong=0,slots_held=0,call_correct=0,call_wrong=0,call_incomplete=0) for k in METHODS}
    types={};oracle_slots=oracle_calls=0
    for r,row in zip(cases,rows):
        oracle_calls+=all(item["oracle"] for item in row["slots"]);oracle_slots+=sum(item["oracle"] for item in row["slots"])
        for k in METHODS:
            correct=[];complete=True
            for slot,item in zip(r["slots"],row["slots"]):
                span=item[k];v=score_span(r["context"],slot,span)
                ok=v is not None and v in [value(x,slot["type"]) for x in slot["alts"]]
                if span is None:complete=False
                cat="slots_held" if span is None else "slots_correct" if ok else "slots_wrong"
                stats[k][cat]+=1;types.setdefault(slot["type"],{}).setdefault(k,dict(slots_held=0,slots_correct=0,slots_wrong=0))[cat]+=1
                correct.append(ok)
            stats[k]["call_correct" if all(correct) else "call_wrong" if complete else "call_incomplete"]+=1
    result=dict(counts=counts,cases=len(rows),slots=len(tasks),oracle_slots=oracle_slots,oracle_calls=oracle_calls,stats=stats,types=types,rows=rows)
    out.mkdir(parents=True,exist_ok=True);(out/"receipt.json").write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    (out/"timing.json").write_text(json.dumps(dict(prep_s=prep,model_load_s=model_s,forward_s=forward,post_s=post,tokens=tokens,wall_s=time.perf_counter()-t0,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ["assets","prior","summary","model","manifest","out"]:p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main(a.assets,a.prior,a.summary,a.model,a.manifest,a.out)
