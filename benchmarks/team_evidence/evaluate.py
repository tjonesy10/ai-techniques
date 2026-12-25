"""X44 deterministic transport-only simulator, no LLM calls."""
import hashlib,json,itertools
from dataclasses import dataclass

def pack(x): return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def digest(r): return hashlib.sha256(pack({k:r[k] for k in ("origin","revision","vote","weight","active")})).hexdigest()
def record(origin,rev,vote,weight=1,active=True,note=""):
    return dict(origin=origin,revision=rev,vote=vote,weight=weight,active=active,note=note)
def fixture(groups,mode,size):
    # Manual expected values, separate from simulation decision.
    shared=record("shared",1,"A",2,note="shared evidence "+"a"*size)
    b=record("b",1,"B",2,note="independent observation "+"b"*size)
    c=record("c",1,"B",2,note=b["note"] if mode=="same_text" else "other observation "+"c"*size)
    current=[shared,b,c]; expected="B"
    workers=[[[dict(shared,note=shared["note"]+(str(g) if mode=="paraphrase" else ""))] for _ in range(2)] for g in range(groups)]
    workers[0][0].append(b);workers[-1][1].append(c)
    if mode=="retract":
        new=record("b",2,"B",2,False,note="withdrawal")
        current=[shared,new,c];workers[0][1].append(new);expected="hold" # 2 vs 2
    elif mode=="reverse":
        new=record("b",2,"A",2,note="correction")
        current=[shared,new,c];workers[-1][0].append(new);expected="A"
    elif mode=="missing":
        workers[-1][1].remove(c);expected="hold"
    elif mode=="tamper":
        workers[-1][1][-1]=dict(c,vote="A");expected="hold"
    elif mode=="equivocation":
        workers[-1][0].append(dict(c,vote="A"));expected="B" # valid c survives invalid copy
    return workers,{r["origin"]:[r["revision"],digest(r)] for r in current},expected
def signed(r):return (r["origin"],r["revision"],digest(r))
def decide(rows,manifest,exact):
    if exact:
        chosen={}
        for r in rows:
            if manifest.get(r["origin"])==[r["revision"],digest(r)]:chosen[r["origin"]]=r
        if chosen.keys()!=manifest.keys():return "hold"
        rows=list(chosen.values())
    s={v:sum(r["weight"] for r in rows if r["active"] and r["vote"]==v) for v in ("A","B")}
    return "hold" if s["A"]==s["B"] else max(s,key=s.get)
@dataclass
class Wire:
    bytes:int=0
    messages:int=0
    records:int=0
    inventory_bytes:int=0
    def send(self,kind,payload):
        n=len(pack({"kind":kind,"payload":payload}));self.bytes+=n;self.messages+=1
        if kind=="records":self.records+=len(payload)
        else:self.inventory_bytes+=n
def relay(senders,receiver,wire,inventory):
    # Request is the exact authenticated manifest supplied separately to every policy.
    # At each edge, sender announces actual holdings; receiver requests only missing
    # matching content keys; hash includes structured fields, not note.
    for rows in senders:
        if not inventory:
            wire.send("records",rows);receiver.extend(rows);continue
        keys=[list(signed(r)) for r in rows];wire.send("holdings",keys)
        seen={signed(r) for r in receiver};wanted=[]
        for k in keys:
            tup=tuple(k)
            if tup not in seen:wanted.append(tup);seen.add(tup)
        wire.send("request",[list(k) for k in wanted])
        selected={signed(r):r for r in rows}
        result=[selected[k] for k in wanted]
        wire.send("records",result);receiver.extend(result)
    return receiver
def run_world(groups,mode,size):
    workers,manifest,gold=fixture(groups,mode,size)
    flat=list(itertools.chain.from_iterable(workers))
    out={}
    for policy in ("naive_full","text_dedup","exact_flat","inventory_flat","exact_nested","inventory_nested"):
        wire=Wire();inventory=policy.startswith("inventory");nested=policy.endswith("nested")
        # All policies receive same trusted authority manifest and count its delivery.
        wire.send("manifest",manifest)
        if nested:
            coll=[relay(group,[],wire,inventory) for group in workers]
            rows=relay(coll,[],wire,inventory)
        else:rows=relay(flat,[],wire,inventory)
        if policy=="text_dedup":rows=list({r["note"]:r for r in rows}.values())
        decision=decide(rows,manifest,policy not in ("naive_full","text_dedup"))
        out[policy]={"decision":decision,"correct":decision==gold,"wire_bytes":wire.bytes,"messages":wire.messages,"record_deliveries":wire.records,"control_bytes":wire.inventory_bytes}
    return {"groups":groups,"mode":mode,"padding":size,"gold":gold,"policies":out}
def main():
    worlds=[run_world(g,m,p) for g in (2,4,8,16) for m in ("plain","paraphrase","same_text","retract","reverse","missing","tamper","equivocation") for p in (0,256)]
    print(json.dumps(worlds,indent=2))
if __name__=="__main__":main()
