"""X45: projected evidence + adaptive eager/offer transport, deterministic only."""
import hashlib,json,itertools
from collections import defaultdict

def enc(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("utf-8")
def sha(v):return hashlib.sha256(v).hexdigest()
def make(o,rev,side,weight,body,required):
    return {"origin":o,"rev":rev,"side":side,"weight":weight,"required":required,"body_sha":sha(body.encode()) if required else None,"body":body}
def canonical(r):return {k:v for k,v in r.items() if k!="body"}
def key(r):return [r["origin"],r["rev"],sha(enc(canonical(r))),sha(r["body"].encode()) if r["required"] and "body" in r else None]
def project(r):return dict(r) if r["required"] else canonical(r)
def fixture(groups,padding,mix,mode,contract):
    required=contract=="audit"
    def rec(o,rev,side,w,note):return make(o,rev,side,w,note+"x"*padding,required)
    a=rec("common",1,"A",2,"a");b=rec("second",1,"B",2,"b");c=rec("third",1,"B",2,"c")
    workers=[[] for _ in range(2*groups)]
    worlds=[a,b,c];workers[0].append(a);workers[1].append(b);workers[-1].append(c)
    if mix=="overlap":
        for w in workers[1:]:w.append(a)
        for w in workers[2:-1:2]:w.append(b)
    else:
        # Independent sources, not copies. Balanced auxiliary observations.
        for i,w in enumerate(workers):
            x=rec("auxA"+str(i),1,"A",1,"u");y=rec("auxB"+str(i),1,"B",1,"v")
            w.extend([x,y]);worlds.extend([x,y])
    expected="B"
    if mode=="correct":
        replacement=rec("second",2,"A",2,"updated")
        worlds[1]=replacement;workers[-1].append(replacement);expected="A"
    elif mode=="missing":
        workers[-1].remove(c);expected="hold"
    elif mode=="tamper":
        workers[-1].remove(c)
        # For audit contract corrupt only raw body, else corrupt exact claim.
        workers[-1].append(dict(c,body="corrupt"+c["body"]) if required else dict(c,side="A"))
        expected="hold"
    return workers,{r["origin"]:key(r) for r in worlds},expected

class Wire:
    def __init__(self):self.frames=[]
    def send(self,kind,src,dst,payload):
        frame={"kind":kind,"src":src,"dst":dst,"payload":payload}
        self.frames.append(frame)
    def totals(self):
        sizes=[len(enc(x)) for x in self.frames]
        return {"bytes":sum(sizes),"messages":len(sizes),"payload_records":sum(len(x["payload"]) if x["kind"]=="records" else len(x["payload"]["eager"]) if x["kind"]=="mixed" else 0 for x in self.frames),"control_bytes":sum(n for n,x in zip(sizes,self.frames) if x["kind"] in ("manifest","offers","request"))}
def accepted(rows,manifest):
    valid={}
    for r in rows:
        k=key(r)
        if manifest.get(r["origin"])==k:valid[r["origin"]]=r
    if valid.keys()!=manifest.keys():return "hold"
    score=sum(r["weight"]*(1 if r["side"]=="B" else -1) for r in valid.values())
    return "B" if score>0 else "A" if score<0 else "hold"

def run(policy,workers,manifest):
    wire=Wire();wire.send("manifest","authority","D",manifest);received=[]
    def deliver(i,rows):wire.send("records",i,"D",rows);received.extend(rows)
    if policy in ("full","projected"):
        for i,rows in enumerate(workers):deliver(i,rows if policy=="full" else list(map(project,rows)))
    elif policy=="sequential_inventory":
        for i,rs in enumerate(workers):
            rows=list(map(project,rs));keys=[key(r) for r in rows];wire.send("offers",i,"D",keys)
            seen={tuple(key(r)) for r in received};wanted=[]
            for k in keys:
                if tuple(k) not in seen and manifest.get(k[0])==k:wanted.append(k);seen.add(tuple(k))
            wire.send("request","D",i,wanted);by_key={tuple(key(r)):r for r in rows};deliver(i,[by_key[tuple(k)] for k in wanted])
    else:
        # First wave from every holder includes eager records or offers.
        # Threshold uses no knowledge of other holders or unseen outputs.
        all_offers=[];by_sender=[]
        for i,rs in enumerate(workers):
            rows=list(map(project,rs));eager=[];offers=[];by_sender.append({tuple(key(r)):r for r in rows})
            for r in rows:
                k=key(r)
                if policy=="adaptive" and len(enc(r))<=len(enc(k))+128:eager.append(r)
                else:offers.append(k)
            wire.send("mixed",i,"D",{"eager":eager,"offers":offers});received.extend(eager)
            all_offers.extend((i,k) for k in offers)
        # Only request the first offered valid key absent after all eager records.
        seen={tuple(key(r)) for r in received};requests=defaultdict(list)
        for i,k in all_offers:
            if tuple(k) not in seen and manifest.get(k[0])==k:
                requests[i].append(k);seen.add(tuple(k))
        for i,ks in sorted(requests.items()):
            wire.send("request","D",i,ks);deliver(i,[by_sender[i][tuple(k)] for k in ks])
    return accepted(received,manifest),wire

POLICIES=("full","projected","sequential_inventory","batch_inventory","adaptive")
def main():
    rows=[];samples=[]
    for g,p,m,mode,c in itertools.product((3,5,9),(0,48,128,384),("overlap","independent"),("normal","correct","missing","tamper"),("decision","audit")):
        workers,manifest,gold=fixture(g,p,m,mode,c)
        r={"groups":g,"padding":p,"mix":m,"mode":mode,"contract":c,"gold":gold,"policies":{}}
        for policy in POLICIES:
            result,wire=run(policy,workers,manifest)
            r["policies"][policy]={"decision":result,"correct":result==gold,**wire.totals()}
            if g==3 and p in (0,384) and mode in ("normal","tamper"):
                samples.append({"case":[g,p,m,mode,c],"policy":policy,"frames":wire.frames})
        rows.append(r)
    return {"rows":rows,"audit_packets":samples}
if __name__=="__main__":print(json.dumps(main(),separators=(",",":")))
