"""Independent heldout split and score from exported weights; no candidate import."""
import csv,hashlib,json,sys,copy
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
def main(path,dest,output):
    with open(path,newline="") as f: data=list(csv.reader(f))
    labels=[r[0] for r in data]; features=[tuple(map(int,r[1:])) for r in data]
    h=lambda x:int.from_bytes(hashlib.sha256(",".join(str(i) for i in x).encode()).digest()[:4],"big")%5
    test=[i for i,x in enumerate(features) if h(x)==0];train=[i for i,x in enumerate(features) if h(x)!=0]
    overlap=set(features[i] for i in test)&set(features[i] for i in train);assert not overlap
    y=np.array([ord(labels[i])-65 for i in test]); a=np.array([features[i] for i in test],dtype=np.float32)
    b=a.copy()
    for j,i in enumerate(test):b[j,i%16]=b[j,(i+7)%16]=7
    a=(a-7)/4;b=(b-7)/4
    receipt=json.load(open(Path(dest)/"predictions.json"));assert receipt["test_ids"]==test and receipt["train"]==len(train)
    weights=np.load(Path(dest)/"weights.npz"); rows=receipt["rows"]
    expected={(0,"centroid")}|{(seed,m) for seed in range(930,934) for m in ("teacher","linear","hard","smooth","distill")}
    assert {(r["seed"],r["model"]) for r in rows}==expected and len(rows)==len(expected)
    def check(row):
        name=row["model"];seed=row["seed"]
        keys=sorted(k for k in weights.files if k.startswith(f"{seed}_{name}_"))
        params=[weights[k] for k in keys]
        assert row["bytes"]==sum(w.nbytes for w in params)
        assert row["weights_sha"]==hashlib.sha256(b"".join(w.tobytes() for w in params)).hexdigest()
        if name=="centroid":
            means=np.stack([np.mean(np.array([features[i] for i in train if labels[i]==chr(65+c)],dtype=np.float32),axis=0) for c in range(26)])
            assert np.allclose(params[0],(means-7)/4,atol=1e-6)
        out={}
        for mix,z in [("clean",a),("masked",b)]:
            if name=="centroid":
                pred=np.array([min(range(26),key=lambda c:float(np.dot(v-params[0][c],v-params[0][c]))) for v in z])
            else:
                pred=[]
                for batch in np.array_split(z,19):
                    h=batch
                    for j in range(0,len(params),2):
                        h=np.einsum("ij,jk->ik",h,params[j],optimize=False)+params[j+1]
                        if j+2<len(params):h=np.where(h>0,h,0)
                    pred.extend(np.argmax(h,axis=1).tolist())
                pred=np.array(pred)
            assert np.array_equal(pred,row[mix]),(seed,name,mix,int(np.sum(pred!=row[mix])))
            correct=pred==y; out[mix]=dict(correct=int(correct.sum()),accuracy=float(correct.mean()),per_class=[int(np.sum(correct&(y==k))) for k in range(26)])
        return out
    results={f'{r["seed"]}/{r["model"]}':check(r) for r in rows}
    controls=[]
    for key in ("clean","masked","bytes","weights_sha","seed"):
        r=copy.deepcopy(rows[1])
        if key in ("clean","masked"):r[key][0]=(r[key][0]+1)%26
        elif key=="bytes":r[key]+=4
        elif key=="weights_sha":r[key]="bad"
        else:r[key]=999
        try:check(r)
        except AssertionError:controls.append(key)
        else:raise AssertionError("bad receipt passed: "+key)
    agg={}
    for m in ("centroid","teacher","linear","hard","smooth","distill"):
        rs=[v for k,v in results.items() if k.endswith("/"+m)]
        agg[m]={mix:float(np.mean([r[mix]["accuracy"] for r in rs])) for mix in ("clean","masked")}
    paired={}
    for mix in ("clean","masked"):
        for other in ("hard","smooth","teacher","linear"):
            wins=losses=0
            for seed in range(930,934):
                dr=next(r for r in rows if r["seed"]==seed and r["model"]=="distill")
                ot=next(r for r in rows if r["seed"]==seed and r["model"]==other)
                d=np.array(dr[mix])==y;o=np.array(ot[mix])==y
                wins+=int(np.sum(d&~o));losses+=int(np.sum(o&~d))
            paired[mix+"/"+other]={"wins":wins,"losses":losses}
    json.dump(dict(train=len(train),test=len(test),unique_train=len(set(features[i] for i in train)),unique_test=len(set(features[i] for i in test)),overlap=len(overlap),class_counts=np.bincount(y,minlength=26).tolist(),results=results,aggregate=agg,paired=paired,predictions_checked=len(rows)*2*len(test),controls=controls),open(output,"w"),indent=2)
if __name__=="__main__":main(*sys.argv[1:])
