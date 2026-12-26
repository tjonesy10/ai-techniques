"""Actual bounded candidate mutation selection using Dory and Inkling."""
import argparse, hashlib, json, pickle, time
from pathlib import Path
from tools.x292_mutation import load, fit, choices, spans, read, h
from tools.x292_mutation_pins import TRAIN
from tools.x272_openbook_probe import run

TEST={'dialogues_007.json':'24c5c86501aa50d045f4ba8822bf06606967261365fc5ca6ffa8f7375bd54935','dialogues_008.json':'e4ecce8acdd5b3657de7a7660b9bcd339d88a629147711ad2545b695666279c5','dialogues_009.json':'5d30edca006e4b4159a8027d68c3bcd241447d2257deb51b467b9aeefa7b1158','schema.json':'0b4af32e01695aec4788681fe6b22fb7ee908907269f5ac7167d01f4c4132bcb'}
MODEL_HASH="fe87aed188dd5f9e95b9d6ea1f8054543950fd74f713674236c2e4e4e2164c25"
STRATA=(("supported",8),("unchanged",4),("unsupported",4))
def norm(s):return " ".join(s.split())
def js(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def prior_info(source):
    schemas={s["service_name"]:s for s in read(source/"schema.json",TEST["schema.json"])}
    result={}
    for name,sha in TEST.items():
        if name=="schema.json":continue
        for d in read(source/name,sha):
            prev={}
            for i,t in enumerate(d["turns"]):
                if t["speaker"]!="USER":continue
                for f in t["frames"]:
                    ser=f["service"];state=f["state"];p=prev.get(ser,{})
                    intent=next((x for x in schemas[ser]["intents"] if x["name"]==state["active_intent"]),None)
                    if intent:
                        fields=sorted(set(intent["required_slots"])|set(intent["optional_slots"]))
                        result[(d["dialogue_id"]+"|"+str(i),ser)]=(p,fields)
                    prev[ser]=state["slot_values"]
    return result
def admitted(r,info):
    p,fields=info[(r["key"],r["service"])]
    b=lambda t:len(t.encode())
    bound=b(norm(r["target"]))+b(norm(r["history"]))+b(js(p))+b(",".join(fields))+3*(b(norm(r["target"]))+max(b(k+" "+norm(v)) for k,v in r["fields"].items())+20)+420
    return min(3,len(spans(r["target"])))*len(r["fields"])>=3 and bound<1800

def rank_options(q):
    sp={tuple(x[1:]):x[0] for x in q["top"]}
    ranked=sorted(q["pairs"],key=lambda x:(-round(sp[tuple(x[:2])]+x[3],12),x[0],x[1],x[2]))
    opts=[q["policies"]["factorized"]["value"]]
    for a,b,k,_ in ranked:
        v=[k,a,b]
        if v not in opts:opts.append(v)
        if len(opts)==3:break
    assert len(opts)==3
    return opts+[None]

def render(r,info,opts,state):
    prior,fields=info[(r["key"],r["service"])]
    text="Choose one new or changed literal memory field and exact source span only if this user turn supports exactly one such update. Otherwise HOLD (including no change, ambiguity, or multiple changes). Service: "+r["service"]+"; intent: "+r["intent"]+"; fields: "+",".join(fields)+". "
    if state:text+="Prior known state (missing is unknown): "+js(prior)+". "
    text+="Previous assistant: "+norm(r["history"])+". Current user: "+norm(r["target"])+". Options: "
    for l,x in zip("ABCD",opts):
        if x is None:text+=l+") HOLD. "
        else:
            k,a,b=x;text+=l+") "+k+" ("+norm(r["fields"][k])+") = "+js(norm(r["target"][a:b]))+". "
    return text+"Return one letter. Answer:"

def prepare(train,source,out):
    t=time.process_time()
    tr=load(train,TRAIN,"development")
    H,sm,pm,fc=fit([r for r in tr if r["split"]=="train"])
    assert hashlib.sha256(pickle.dumps((H,sm,pm),protocol=5)).hexdigest()==MODEL_HASH
    te=load(source,TEST,"test");assert not {x["dialogue"] for x in te}&{x["dialogue"] for x in tr}
    info=prior_info(source);eligible=[r for r in te if admitted(r,info)]
    selected=[];seen=set()
    for s,n in STRATA:
        for r in sorted((r for r in eligible if r["stratum"]==s),key=lambda r:h("x293-case:"+r["key"])):
            if r["dialogue"] in seen:continue
            selected.append(r);seen.add(r["dialogue"])
            if sum(x["stratum"]==s for x in selected)==n:break
        assert sum(x["stratum"]==s for x in selected)==n
    manifest=[];cases=[];inputs=[]
    for r in selected:
        q=choices(r,H,sm,pm);opts=rank_options(q);initial=sorted(opts,key=lambda x:h("x293-order:"+r["key"]+":"+js(x)))
        prior,fields=info[(r["key"],r["service"])]
        f=q["policies"]["factorized"]["value"];k,a,b=f
        same=r["target"][a:b].casefold() in {v.casefold() for v in prior.get(k,[])}
        cases.append(dict(key=r["key"],source_file=r["file"],stratum=r["stratum"],service=r["service"],gold=r["gold"],options=opts,span_digest=q["span_digest"],scores=q["pairs"],top_spans=q["top"],factorized=f,same_value_hold=same,prior_sha256=h(js(prior)),candidate_sha256=[None if x is None else h(r["target"][x[1]:x[2]]) for x in opts]))
        for arm in ("context","state"):
            for order,o in (("original",initial),("reverse",initial[::-1])):
                key=r["key"]+"|"+arm+"|"+order;p=render(r,info,o,arm=="state");assert len(p.encode())<1900 and "\t" not in p and "\n" not in p
                manifest.append(dict(key=key,case=r["key"],arm=arm,order=order,options=o,prompt_sha256=h(p)))
                inputs.append(key+"\t"+p)
    assert len(inputs)==64
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(dict(pool={s:sum(r["stratum"]==s for r in eligible) for s,_ in STRATA},census=len(te),cases=cases,rows=manifest,scorer_hash=MODEL_HASH,training_counts=fc,setup_cpu_s=time.process_time()-t),indent=2)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",type=Path,required=True);p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True);a=p.parse_args()
    prepare(a.train,a.source,a.output)
    for backend in ("dory1","inkling3"):print("exit",run(a.workspace,a.output,backend),flush=True)
