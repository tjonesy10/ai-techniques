"""Independent reference transport implementation and exact byte reserialization."""
import argparse,hashlib,json,collections,copy
from pathlib import Path
POLICIES={"full","hash_push","source_push","hash_offer","source_offer"}
def enc(x):return json.JSONEncoder(sort_keys=True,ensure_ascii=False,separators=(",",":")).encode(x).encode("utf-8")
def fid(t):return hashlib.sha256(t.strip().encode()).hexdigest()[:16]
def ref(t,reword,arm,variant,policy):
    k=len(t["hidden_information"]);n={"native":k,"native_plus2":k+2,"eight":8,"seventeen":17}[arm]
    tid="hb%03d"%t["id"]
    ids=[tid+"-s"+str(i) for i in range(len(t["shared_information"]))]+[tid+"-h"+str(i) for i in range(k)]
    sh=len(t["shared_information"]);bodies=[]
    for i in range(n):
        shared=[(u,reword[u][(i-1)%3] if i>0 and variant=="reworded" else t["shared_information"][j]) for j,u in enumerate(ids[:sh])]
        bodies.append(shared+([(ids[sh+i],t["hidden_information"][i])] if i<k else []))
    received=list(bodies[0]);count=0;control=0;messages=0
    index=lambda r:r[0] if policy.startswith("source") else fid(r[1])
    def add(kind,i,j,payload):
        nonlocal count,control,messages
        sz=len(enc(dict(kind=kind,src=i,dst=j,payload=payload)));count+=sz;messages+=1
        if kind=="records":received.extend(payload)
        else:control+=sz
    if policy=="full":
        for i in range(1,n):add("records",i,0,bodies[i])
    elif policy.endswith("push"):
        cat=list(map(index,bodies[0]))
        for i in range(1,n):
            add("catalog",0,i,cat);add("records",i,0,[r for r in bodies[i] if index(r) not in cat])
    else:
        all_keys={}
        orig=set(map(index,bodies[0]))
        for i in range(1,n):
            add("offer",i,0,list(map(index,bodies[i])))
            for j,r in enumerate(bodies[i]):
                f=index(r)
                if f not in orig and f not in all_keys:all_keys[f]=(i,r)
        for i in range(1,n):
            rows=[r for j,r in all_keys.values() if j==i]
            if rows:add("request",0,i,list(map(index,rows)));add("records",i,0,rows)
    actual=sorted(set(r[0] for r in received))
    return {"bytes":count,"messages":messages,"control_bytes":control,"relayed_records":len(received)-len(bodies[0]),"received_ids":actual,"wording_variants":len({r[1] for r in received}),"delivered_digest":hashlib.sha256(enc(received)).hexdigest(),"complete":set(actual)==set(ids)},n,len(ids)
def check(rows,tasks,reword):
    ts={t["id"]:t for t in tasks};assert len(ts)==65
    expected={(i,a,v) for i in ts for a in ("native","native_plus2","eight","seventeen") for v in ("verbatim","reworded")}
    seen=set();stats=collections.defaultdict(collections.Counter)
    for r in rows:
        k=r["id"],r["arm"],r["variant"];assert k in expected and k not in seen;seen.add(k)
        assert set(r["policies"])==POLICIES
        for p,o in r["policies"].items():
            result,n,units=ref(ts[k[0]],reword,k[1],k[2],p);assert result==o
            assert (r["agents"],r["expected_units"])==(n,units)
            if p=="full" or p.startswith("source"):assert o["complete"]
            s=stats[(p,k[1],k[2])];s["cases"]+=1;s["complete"]+=o["complete"]
            for f in ("bytes","messages","control_bytes","relayed_records","wording_variants"):s[f]+=o[f]
    assert seen==expected
    return {"tasks":len(ts),"cases":len(rows),"outcomes":len(rows)*len(POLICIES),"stats":{"|".join(k):dict(v) for k,v in sorted(stats.items())}}
def main():
    p=argparse.ArgumentParser();p.add_argument("receipts");p.add_argument("benchmark");p.add_argument("rewordings");a=p.parse_args()
    rows=json.load(open(a.receipts));tasks=json.load(open(a.benchmark));r=json.load(open(a.rewordings))
    s=check(rows,tasks,r);n=0
    for mut in ("missing","byte","digest","lost_id","variant"):
        b=copy.deepcopy(rows)
        if mut=="missing":b.pop()
        elif mut=="byte":b[0]["policies"]["full"]["bytes"]+=1
        elif mut=="digest":b[0]["policies"]["source_push"]["delivered_digest"]="bad"
        elif mut=="lost_id":b[0]["policies"]["source_offer"]["received_ids"].pop()
        else:b[0]["variant"]="other"
        try:check(b,tasks,r)
        except AssertionError:n+=1
        else:raise AssertionError(mut)
    s["negative_controls_rejected"]=n;print(json.dumps(s,indent=2))
if __name__=="__main__":main()
