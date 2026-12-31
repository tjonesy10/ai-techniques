"""Independent stdlib audit of X564 input/target/replication receipts."""
import json, hashlib, itertools, math, random, sys, gzip
from pathlib import Path
from collections import Counter
ARMS=("shared","full","local")
SEEDS=(56401,56402,56403)
ORDERS=("forward","reverse")

def key_and_answer(raw):
    x=bytes.fromhex(raw)
    n=len(x)
    assert n in (32,64)
    offsets=(0,8,n-16,n-8)
    pairs=[tuple(x[j:j+2]) for j in offsets]
    assert sorted(k for k,v in pairs)==list(range(4,8))
    assert len(set(v for _,v in pairs))==4 and all(16<=v<32 for _,v in pairs)
    assert all(64<=x[j]<128 for j in range(n-2) if j not in {i for p in offsets for i in (p,p+1)})
    ix=next(i for i,(k,v) in enumerate(pairs) if k==x[-2])
    expected=pairs[ix][1]
    assert x[-1]==expected
    return n,ix,expected

def reconstruct(seed,n,count):
    rng=seed if isinstance(seed,random.Random) else random.Random(seed)
    xs=[]
    for i in range(count):
        keys=rng.sample(range(4,8),4)
        values=rng.sample(range(16,32),4)
        row=bytearray(rng.randrange(64,128) for _ in range(n))
        for slot,(k,v) in zip((0,8,n-16,n-8),zip(keys,values)):
            row[slot:slot+2]=bytes((k,v))
        row[-2:]=bytes((keys[i%4],values[i%4]))
        xs.append(bytes(row))
    return xs

def audit(path):
    d={}
    for a,o in itertools.product(ARMS,ORDERS):
        p=path/f"{a}-{o}.json.gz"
        if not p.exists():
            return {"gates":[False]*6,"adoption":False,"missing":str(p)}
        d[a,o]=json.loads(gzip.decompress(p.read_bytes()))
    gate=[True]*6
    metrics={}
    for seed in SEEDS:
        train=reconstruct(seed,32,2048)
        train_digest=hashlib.sha256(b"".join(train)).hexdigest()
        r=random.Random(seed+100000)
        held=reconstruct(r,32,128)+reconstruct(r,64,128)
        expected_set={x.hex() for x in held}
        assert len(expected_set)==256 and not expected_set.intersection(x.hex() for x in train)
        entries=[next(x for x in d[a,o]["runs"] if x["seed"]==seed) for a,o in itertools.product(ARMS,ORDERS)]
        gate[0]&=len({x["initial"] for x in entries})==1 and all(x["train_sha256"]==train_digest and x["params"]==164432 for x in entries)
        for x in entries:
            gate[1]&=all(math.isfinite(x[k]) and x[k]<=1e-5 for k in ("full_parity","local_parity"))
            gate[2]&=len(x["losses"])==128 and all(math.isfinite(l) and g for l,g in x["losses"])
            counts=Counter()
            stat={}
            for row in x["rows"]:
                n,slot,target=key_and_answer(row["tokens"])
                counts[n,slot]+=1
                assert 0<=row["prediction"]<128 and math.isfinite(row["nll"]) and row["nll"]>=0
                k=f'{n}-{"near" if slot>=2 else "far"}'
                z=stat.setdefault(k,{"correct":0,"n":0,"nll_sum":0.})
                z["correct"]+=row["prediction"]==target; z["n"]+=1; z["nll_sum"]+=row["nll"]
            gate[3]&=len(x["rows"])==256 and {v["tokens"] for v in x["rows"]}==expected_set and sorted(counts.values())==[32]*8
            x["metrics"]=stat
        for a in ARMS:
            f,r=(next(x for x in d[a,o]["runs"] if x["seed"]==seed) for o in ORDERS)
            gate[4]&=f["final"]==r["final"] and f["losses"]==r["losses"] and sorted(f["rows"],key=lambda x:x["tokens"])==sorted(r["rows"],key=lambda x:x["tokens"])
    for a,o in itertools.product(ARMS,ORDERS):
        obj=d[a,o]; runs=obj["runs"]
        gate[5]&=obj["arm"]==a and obj["order"]==o and [r["seed"] for r in runs]==list(SEEDS)
        strata={}
        for x in runs:
            for key,z in x["metrics"].items():
                s=strata.setdefault(key,{"correct":0,"n":0,"nll_sum":0.})
                for f in s:s[f]+=z[f]
        correct=sum(x["correct"] for x in strata.values())
        metrics[a+"-"+o]={"strata":strata,"cpu":obj["cpu"],"rss_kib":obj["rss_kib"],"correct":correct,
            "cpu_per_correct":obj["cpu"]/correct if correct else None,
            "seeds":[{"seed":x["seed"],"stats":x["metrics"],"train_cpu":x["train_cpu"],"eval_cpu":x["eval_cpu"],"first_loss":x["losses"][0][0],"last_loss":x["losses"][-1][0]} for x in runs]}
    def score(a,o,k):
        x=metrics[a+"-"+o]["strata"][k];return x["correct"]/x["n"]
    competence=all(score("full",o,"32-far")>=.5 and score("full",o,"64-far")>=.25 for o in ORDERS)
    quality=all(score("shared",o,k)>=score("full",o,k)-.05 for o in ORDERS for k in metrics["full-"+o]["strata"])
    far_gain=all(score("shared",o,"64-far")-score("local",o,"64-far")>=.10 for o in ORDERS)
    economy=all(metrics["shared-"+o]["cpu_per_correct"] is not None and
        metrics["full-"+o]["cpu_per_correct"] is not None and metrics["shared-"+o]["cpu_per_correct"]<metrics["full-"+o]["cpu_per_correct"] for o in ORDERS)
    return {"gates":gate,"metrics":metrics,"competence":competence,"quality":quality,"far_gain":far_gain,
            "economy":economy,"adoption":all(gate) and competence and quality and far_gain and economy}
if __name__=="__main__":
    print(json.dumps(audit(Path(sys.argv[1])),indent=2,allow_nan=False))
