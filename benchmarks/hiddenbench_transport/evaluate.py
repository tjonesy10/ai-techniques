"""Pinned external text transport only; no model prompts, votes, or correctness claims."""
import argparse,hashlib,json,itertools
from pathlib import Path
B="2815afffca4e470d1dfbc81e625160447df1109ce371968181c9e1e6b90443a3"
R="b56cc183fb0431feda8bed6071a79fd65fabe18db3ed1bb8026d2e0a1638e74b"
POLICIES=("full","hash_push","source_push","hash_offer","source_offer")
def load(p,h):
    data=Path(p).read_bytes();assert hashlib.sha256(data).hexdigest()==h
    return json.loads(data)
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":")).encode()
def fp(text):return hashlib.sha256(text.strip().encode()).hexdigest()[:16]
def setup(t,r,n,variant):
    prefix=f"hb{t['id']:03d}"
    result=[]
    for i in range(n):
        shared=[]
        for j,txt in enumerate(t["shared_information"]):
            ident=f"{prefix}-s{j}"
            shared.append([ident, r[ident][(i-1)%3] if variant=="reworded" and i else txt])
        result.append(shared+([[f"{prefix}-h{i}",t["hidden_information"][i]]] if i<len(t["hidden_information"]) else []))
    return result
def relay(policy,holdings):
    local=holdings[0];received=list(local);frames=[]
    def send(kind,src,dst,payload):
        frames.append({"kind":kind,"src":src,"dst":dst,"payload":payload})
    def key(row):return row[0] if policy.startswith("source") else fp(row[1])
    def records(i,rows):
        send("records",i,0,rows);received.extend(rows)
    if policy=="full":
        for i,rows in enumerate(holdings[1:],1):records(i,rows)
    elif policy.endswith("push"):
        # Decider catalog is sent per recipient (not free multicast).
        keys=[key(x) for x in local];known=set(keys)
        for i,rows in enumerate(holdings[1:],1):
            send("catalog",0,i,keys)
            records(i,[row for row in rows if key(row) not in known])
    else:
        offered=[];lookup={}
        for i,rows in enumerate(holdings[1:],1):
            keys=[key(x) for x in rows];send("offer",i,0,keys);offered.extend((i,k) for k in keys)
            lookup[i]={}
            for x in rows:lookup[i].setdefault(key(x),x)
        seen={key(x) for x in local};requests={}
        for i,k in offered:
            if k not in seen:requests.setdefault(i,[]).append(k);seen.add(k)
        for i,ks in sorted(requests.items()):
            send("request",0,i,ks);records(i,[lookup[i][k] for k in ks])
    byte_count=sum(len(enc(f)) for f in frames)
    control=sum(len(enc(f)) for f in frames if f["kind"]!="records")
    return {"bytes":byte_count,"messages":len(frames),"control_bytes":control,"relayed_records":len(received)-len(local),"received_ids":sorted({x[0] for x in received}),"wording_variants":len({x[1] for x in received}),"delivered_digest":hashlib.sha256(enc(received)).hexdigest()}
def main():
    p=argparse.ArgumentParser();p.add_argument("benchmark");p.add_argument("rewordings");a=p.parse_args()
    tasks=load(a.benchmark,B);r=load(a.rewordings,R);out=[]
    for t in tasks:
        for arm,n in (("native",len(t["hidden_information"])),("native_plus2",len(t["hidden_information"])+2),("eight",8),("seventeen",17)):
            for variant in ("verbatim","reworded"):
                h=setup(t,r,n,variant);expect={x[0] for rows in h for x in rows}
                result={"id":t["id"],"arm":arm,"agents":n,"variant":variant,"expected_units":len(expect),"policies":{}}
                for policy in POLICIES:
                    row=relay(policy,h);row["complete"]=set(row["received_ids"])==expect;result["policies"][policy]=row
                out.append(result)
    print(json.dumps(out,separators=(",",":")))
if __name__=="__main__":main()
