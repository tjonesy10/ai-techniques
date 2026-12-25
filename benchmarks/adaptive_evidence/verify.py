"""Independent evaluation of X45 receipts and sampled serialized packet traces."""
import json,sys,collections,hashlib,copy,itertools
POLICIES={"full","projected","sequential_inventory","batch_inventory","adaptive"}
LABEL={"normal":"B","correct":"A","missing":"hold","tamper":"hold"}
def canon(x):return json.JSONEncoder(sort_keys=True,separators=(",",":"),ensure_ascii=True).encode(x).encode()
def digest(x):return hashlib.sha256(x).hexdigest()
def key(r):
    clean={k:v for k,v in r.items() if k!="body"}
    return [r["origin"],r["rev"],digest(canon(clean)),digest(r["body"].encode()) if r["required"] and "body" in r else None]
def packet_verify(packet,lookup):
    g,p,m,mode,c=packet["case"];policy=packet["policy"];r=lookup[(g,p,m,mode,c)]["policies"][policy]
    frames=packet["frames"];assert frames[0]["kind"]=="manifest"
    actual=collections.Counter()
    records=[];manifest=frames[0]["payload"]
    offered={};requested={}
    for frame in frames:
        k=frame["kind"];body=frame["payload"];actual["messages"]+=1;actual["bytes"]+=len(canon(frame))
        if k in ("manifest","offers","request"):actual["control_bytes"]+=len(canon(frame))
        if k=="records":
            records.extend(body);actual["payload_records"]+=len(body)
            if policy in ("batch_inventory","adaptive"):assert {tuple(key(x)) for x in body}==requested.get(frame["src"],set())
        if k=="mixed":
            records.extend(body["eager"]);actual["payload_records"]+=len(body["eager"])
            offered[frame["src"]]={tuple(x) for x in body["offers"]}
        if k=="request" and policy in ("batch_inventory","adaptive"):
            wanted={tuple(x) for x in body};assert wanted<=offered[frame["dst"]];requested[frame["dst"]]=wanted
    assert all(actual[k]==r[k] for k in ("messages","bytes","payload_records","control_bytes"))
    valid={}
    for item in records:
        if key(item)==manifest.get(item["origin"]):valid[item["origin"]]=item
    if set(valid)!=set(manifest):label="hold"
    else:
        a=sum(x["weight"] for x in valid.values() if x["side"]=="A");b=sum(x["weight"] for x in valid.values() if x["side"]=="B")
        label="A" if a>b else "B" if b>a else "hold"
    assert label==r["decision"]==LABEL[mode]
def verify(data):
    rows=data["rows"];expected=set(itertools.product((3,5,9),(0,48,128,384),("overlap","independent"),LABEL,("decision","audit")))
    lookup={};stats=collections.defaultdict(collections.Counter);wins=collections.Counter()
    for r in rows:
        k=tuple(r[x] for x in ("groups","padding","mix","mode","contract"));assert k in expected and k not in lookup;lookup[k]=r
        assert r["gold"]==LABEL[r["mode"]] and set(r["policies"])==POLICIES
        mn=min(x["bytes"] for x in r["policies"].values())
        for policy,o in r["policies"].items():
            assert o["decision"]==r["gold"] and o["correct"] is True
            assert all(type(o[x]) is int and o[x]>=0 for x in ("bytes","messages","payload_records","control_bytes"))
            assert 0<o["control_bytes"]<o["bytes"]
            if policy in ("full","projected"):assert o["messages"]==1+2*r["groups"]
            elif policy=="sequential_inventory":assert o["messages"]==1+6*r["groups"]
            else:assert 1+2*r["groups"]<=o["messages"]<=1+6*r["groups"]
            s=stats[(policy,r["contract"],r["mix"],r["padding"])];s.update({f:o[f] for f in ("bytes","messages","payload_records","control_bytes")});s["correct"]+=1;s["count"]+=1
            if o["bytes"]==mn:wins[policy]+=1
    assert set(lookup)==expected
    packets=data["audit_packets"];sample=set(itertools.product((3,),(0,384),("overlap","independent"),("normal","tamper"),("decision","audit"),POLICIES))
    seen=set()
    for packet in packets:
        k=tuple(packet["case"])+(packet["policy"],);assert k in sample and k not in seen;seen.add(k);packet_verify(packet,lookup)
    assert seen==sample
    return {"cases":len(rows),"outcomes":len(rows)*len(POLICIES),"packet_audits":len(packets),"stats":{"|".join(map(str,k)):dict(v) for k,v in sorted(stats.items())},"byte_wins_including_ties":dict(wins)}
def main():
    d=json.load(open(sys.argv[1]));stats=verify(d);n=0
    for mut in ("missing","gold","bytes","packet_body","packet_missing","unsafe_decision"):
        bad=copy.deepcopy(d)
        if mut=="missing":bad["rows"].pop()
        elif mut=="gold":bad["rows"][0]["gold"]="A"
        elif mut=="bytes":bad["rows"][0]["policies"]["full"]["bytes"]+=1
        elif mut=="packet_body":bad["audit_packets"][0]["frames"][1]["payload"][0]["body"]+="!"
        elif mut=="packet_missing":bad["audit_packets"].pop()
        else:bad["rows"][0]["policies"]["adaptive"]["decision"]="A"
        try:verify(bad)
        except AssertionError:n+=1
        else:raise AssertionError(mut)
    stats["negative_controls_rejected"]=n;print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
