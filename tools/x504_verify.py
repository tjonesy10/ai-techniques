"""Independent source answer and argmax recount; no model or discovery tuning."""
import argparse,collections,hashlib,json,math,re
from pathlib import Path
from tokenizers import Tokenizer

def verify(cases,results,countries,tokenizer):
    ct={r["cca2"]:r for r in countries}
    held=[r for r in cases if r["split"]=="heldout"]
    gold={}
    for r in held:
        if r["domain"]=="fact":
            c=ct[r["group"].split(":")[1]]
            ans=" "+(c["capital"][0] if r["kind"]=="capital" else c["region"])
        else:
            _,kind,a,b=r["group"].split(":")
            ans=str(int(a)+int(b) if kind=="addition" else int(a)-int(b))
        whole=tokenizer.encode(r["prefix"]+ans,add_special_tokens=False).ids
        prompt=tokenizer.encode(r["prefix"],add_special_tokens=False).ids
        if len(whole)!=len(prompt)+1 or whole[:-1]!=prompt or prompt!=r["input_ids"] or whole[-1]!=r["gold"]:
            raise ValueError("independent gold mismatch")
        gold[r["id"]]=whole[-1]
    def accept(r,p):
        cs=r["candidate_ids"]
        s=p["scores"]
        return (p["id"]==r["id"] and len(cs)==len(s) and all(math.isfinite(v) for v in s)
           and p["prediction"]==cs[max(range(len(s)),key=lambda i:s[i])])
    ct=collections.defaultdict(dict);controls=0;total=0
    for arm,vals in results["arms"].items():
        if len(vals["predictions"])!=len(held):raise ValueError("count")
        for r,p in zip(held,vals["predictions"]):
            if not accept(r,p):raise ValueError("invalid prediction")
            alternatives=[{**p,"id":"invalid"},{**p,"prediction":-1},{**p,"scores":p["scores"][:-1]},{**p,"prediction":next(x for x in r["candidate_ids"] if x!=p["prediction"])}]
            if any(accept(r,a) for a in alternatives):raise ValueError("mutation admitted")
            controls+=len(alternatives);total+=1
            for key in [r["domain"]+"/"+r["variant"],"kind/"+r["kind"]+"/"+r["variant"]]:
                v=ct[arm].get(key,[0,0]);ct[arm][key]=[v[0]+1,v[1]+int(p["prediction"]==gold[r["id"]])]
    if ct["full"]!=results["base_scores"]:raise ValueError("base tally")
    return {"independently_recounted":total,"mutations_rejected":controls,"scores":ct}

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("cases",type=Path);a.add_argument("results",type=Path);a.add_argument("countries",type=Path);a.add_argument("tokenizer",type=Path);a.add_argument("out",type=Path);p=a.parse_args()
    raw=p.countries.read_bytes()
    if hashlib.sha256(raw).hexdigest()!="fac84340c1de7247670d91597a39bce05c82771efd93399581f83a825d1e3cda":raise ValueError("source digest")
    r=verify(json.loads(p.cases.read_text()),json.loads(p.results.read_text()),json.loads(raw),Tokenizer.from_file(str(p.tokenizer)))
    p.out.write_text(json.dumps(r,indent=2)+"\n");print(json.dumps(r))
