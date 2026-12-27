import collections as c
import copy
import hashlib
import json
import sys
import time
from pathlib import Path

def opaque(key):
    return hashlib.sha256(key.encode()).hexdigest()[:24]

def packet(key,msgs):
    return {"id":opaque(key),"messages":msgs}

def enc(x):
    return json.dumps(x,ensure_ascii=False,separators=(",",":")).encode()

def role(r,txt):
    return {"role":r,"content":txt}

def load(src):
    distract={}
    for a,h in enumerate(json.loads((src/"filtered_inter_turns.json").read_text())):
        for j in range(0,len(h["conversation"]),2):
            if len(distract)==300:break
            x,y=h["conversation"][j:j+2]
            p=packet(f"d:{a}:{j}",[role("user",x["content"]),role("assistant",y["content"])]);distract[p["id"]]=p
    gold={}
    for name,sub in [("explicit","explicit_preference"),("choice","implicit_preference/choice-based"),("persona","implicit_preference/persona-driven")]:
        for f in (src/sub).glob("*.json"):
            for i,r in enumerate(json.loads(f.read_text())):
                if name=="explicit":msgs=[role("user",r["preference"])]
                elif name=="choice":
                    cv=r["conversation"];msgs=[role("user",cv["query"]),role("assistant",cv["assistant_options"]),role("user",cv["user_selection"]),role("assistant",cv["assistant_acknowledgment"])]
                else:
                    msgs=[]
                    for k in range(len(r["conversation"])):
                        cv=r["conversation"][str(k)]
                        msgs.extend([role("user",cv["user"]),role("assistant",cv["assistant"])])
                gold[(name,f.stem,i)]=packet(f"g:{name}:{f.stem}:{i}",msgs)
    return distract,gold

def check(p,d,g):
    ids=p["ids"];assert len(ids)==len(set(ids))<=5
    entries=[g if ident==g["id"] else d[ident] for ident in ids]
    data=enc(entries)
    assert len(data)==p["bytes"]<=8192
    assert hashlib.sha256(data).hexdigest()==p["digest"]
    hit=g["id"] in ids
    assert hit==p["hit"] and 1<=p["gold_rank"]<=301
    return hit

def main(src,result,dest):
    t=time.process_time();d,gold=load(src)
    data=json.loads(Path(result).read_text())
    assert len(d)==300 and len(gold)==3000
    counts=c.defaultdict(lambda:c.defaultdict(lambda:c.Counter()))
    too_big=c.Counter();seen=set();receipts=[]
    for r in data["records"]:
        key=(r["form"],r["topic"],r["row"]);assert key not in seen;seen.add(key)
        g=gold[key];assert r["gold"]==g["id"] and r["gold_bytes"]==len(enc(g))
        too_big[r["form"]]+=int(len(enc([g]))>8192)
        assert set(r["packets"])=={"full","user","fusion","cue"}
        for a,p in r["packets"].items():
            hit=check(p,d,g)
            for grp in ("all",r["form"],"topic:"+r["topic"]):
                x=counts[grp][a];x["n"]+=1;x["hit"]+=hit;x["bytes"]+=p["bytes"];x["rank_sum"]+=p["gold_rank"]
            receipts.append((key,a,p["digest"],hit))
    assert seen==set(gold)
    r=data["records"][0];g=gold[(r["form"],r["topic"],r["row"])]
    corrupt={}
    for name in ("digest","bytes","hit"):
        p=copy.deepcopy(r["packets"]["cue"])
        p[name]=not p[name] if name=="hit" else p[name]+1 if name=="bytes" else "0"*64
        try:check(p,d,g)
        except (AssertionError,KeyError):corrupt[name]=True
        else:corrupt[name]=False
    a=counts["all"]
    gates={"gain":a["cue"]["hit"]>=max(a[k]["hit"] for k in ("full","user","fusion"))+90,"form_noninferior":all(counts[f]["cue"]["hit"]>=counts[f]["fusion"]["hit"]-20 for f in ("explicit","choice","persona")),"cpu":data["arm_cpu"]["cue"]<=2.5*min(data["arm_cpu"][x] for x in ("full","user")),"budget":True,"audit":len(receipts)==12000 and all(corrupt.values())}
    out={k:v for k,v in data.items() if k!="records"};out.update({"counts":counts,"gates":gates,"too_big":too_big,"audited":len(receipts),"corruptions":corrupt,"receipt_digest":hashlib.sha256(enc(receipts)).hexdigest(),"audit_cpu":time.process_time()-t})
    Path(dest).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")

if __name__=="__main__":
    main(Path(sys.argv[1]),sys.argv[2],sys.argv[3])
