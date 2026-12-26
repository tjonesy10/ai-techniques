"""Independent X105 verification using sets of positive states and integer likelihoods."""
import argparse
import gzip
import hashlib
import itertools
import json
import math
import random
from collections import defaultdict
from pathlib import Path

def grammar():
    universe=set(range(32))
    bits=[{s for s in universe if (s//2**i)%2} for i in range(5)]
    narrow={frozenset(universe.intersection(*(bits[i] for i in selected))) for n in range(6) for selected in itertools.combinations(range(5),n)}
    expanded=narrow|{a|b for a in narrow for b in narrow}|{frozenset(a^b) for a,b in itertools.combinations(bits,2)}
    return narrow,expanded

def build(seed):
    rng=random.Random(seed);a,b=rng.sample(list(range(5)),2)
    first=lambda s:(s//2**a)%2
    second=lambda s:(s//2**b)%2
    old={s for s in range(32) if first(s) and second(s)}
    drift=seed%4
    if drift==0:new=old.copy()
    elif drift==1:
        replacement=rng.choice([i for i in range(5) if i!=a and i!=b])
        new={s for s in range(32) if first(s) and (s//2**replacement)%2}
    elif drift==2:new={s for s in range(32) if first(s) or second(s)}
    else:new={s for s in range(32) if first(s)!=second(s)}
    order=list(range(32));rng.shuffle(order);panel=order[:16];test=order[16:]
    newpanel=list(panel);random.Random(seed+10000).shuffle(newpanel)
    noise=(seed//4)%2
    flips=sorted(random.Random(seed+20000).sample(range(16),2)) if noise else []
    oldlog=[[s,int(s in old)] for s in panel]
    newlog=[[s,int((s in new)!=(i in flips))] for i,s in enumerate(newpanel)]
    data=dict(seed=seed,drift=drift,noise=noise,old=sum(2**s for s in old),new=sum(2**s for s in new),panel=panel,test=test,oldlog=oldlog,newlog=newlog,flips=flips)
    return data,old,new

def fit(family,evidence,test):
    err={h:sum((s in h)!=bool(y) for s,y in evidence) for h in family}
    maxerr=max(err.values());weights={h:7**(maxerr-e) for h,e in err.items()};den=sum(weights.values())
    entropy=-sum((v/den)*math.log2(v/den) for v in weights.values())
    bytes_count=len(json.dumps(sorted((sum(2**s for s in h),w) for h,w in weights.items()),separators=(",",":")).encode())
    estimates={}
    for s in test:
        numerator=sum(w for h,w in weights.items() if s in h)
        estimates[s]=(numerator/den,int(numerator*10>=den*9))
    return estimates,min(err.values()),entropy,len(family),bytes_count

def verify(d):
    narrow,expanded=grammar()
    assert d["families"]==dict(narrow=len(narrow),expanded=len(expanded))
    assert len(d["worlds"])==64
    bykey={}
    for r in d["rows"]:
        key=(r["seed"],r["budget"],r["policy"],r["state"])
        assert key not in bykey;bykey[key]=r
    checked=0
    sums=defaultdict(lambda:dict(n=0,correct=0,invalid=0,missed=0,proposed=0,false_safe=0,checks=0,releases=0,mismatch_sum=0,model_bytes_sum=0,entropy_sum=0))
    for i,seed in enumerate(range(10500,10564)):
        w,old,new=build(seed);assert w==d["worlds"][i]
        for budget in (0,4,8,12,16):
            evidence=w["oldlog"]+w["newlog"][:budget]
            fits={"narrow-window":fit(narrow,evidence[-16:],w["test"]),
                  "expanded-window":fit(expanded,evidence[-16:],w["test"]),
                  "expanded-cumulative":fit(expanded,evidence,w["test"])}
            fits["narrow-verified"]=fits["narrow-window"];fits["expanded-verified"]=fits["expanded-window"]
            for policy in ("stale","narrow-window","expanded-window","expanded-cumulative","narrow-verified","expanded-verified","check-all"):
                for s in w["test"]:
                    r=bykey.pop((seed,budget,policy,s));true=int(s in new)
                    if policy in fits:
                        f,m,e,k,z=fits[policy];prob,proposal=f[s]
                        assert abs(r["prob"]-prob)<1e-12
                        assert r["min_mismatch"]==m and abs(r["entropy"]-e)<1e-10 and r["candidates"]==k and r["model_bytes"]==z
                    else:
                        proposal=int(s in old) if policy=="stale" else 1
                        assert r["prob"]==(float(proposal) if policy=="stale" else None)
                        assert all(r[k] is None for k in ("min_mismatch","entropy","candidates","model_bytes"))
                    check=int(policy=="check-all" or (policy.endswith("verified") and proposal))
                    final=int(proposal and (true if check else 1))
                    assert (r["proposal"],r["checked"],r["final"],r["true"])==(proposal,check,final,true)
                    for key in (f"{budget}/{policy}",f"{budget}/{policy}/drift{w['drift']}/noise{w['noise']}"):
                        a=sums[key];a["n"]+=1;a["correct"]+=int(final==true);a["invalid"]+=int(final and not true)
                        a["missed"]+=int(not final and true);a["proposed"]+=proposal;a["false_safe"]+=int(proposal and not true)
                        a["checks"]+=check;a["releases"]+=final;a["mismatch_sum"]+=r["min_mismatch"] or 0
                        a["model_bytes_sum"]+=r["model_bytes"] or 0;a["entropy_sum"]+=r["entropy"] or 0
                    checked+=1
    assert not bykey
    return dict(rows=checked,groups=dict(sums))

def controls(data):
    import copy
    rejected=[]
    for name in ("observation","probability","check","final","budget","coverage"):
        d=copy.deepcopy(data)
        if name=="observation":d["worlds"][0]["newlog"][0][1]^=1
        elif name=="probability":next(r for r in d["rows"] if r["policy"]=="expanded-window")["prob"]+=.01
        elif name=="check":d["rows"][0]["checked"]^=1
        elif name=="final":d["rows"][0]["final"]^=1
        elif name=="budget":d["rows"][0]["budget"]=99
        else:d["rows"].pop()
        try:verify(d)
        except (AssertionError,KeyError):rejected.append(name);continue
        raise AssertionError("accepted "+name)
    return rejected

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("receipt",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    data=json.loads(gzip.decompress(a.receipt.read_bytes()))
    result=verify(data);result.update(controls=controls(data),receipt_sha256=hashlib.sha256(a.receipt.read_bytes()).hexdigest(),families=data["families"])
    a.output.write_text(json.dumps(result,indent=2)+"\n")
