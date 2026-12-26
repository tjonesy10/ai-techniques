"""Direct reverse-history oracle, independent of candidate update logic."""
import copy
import json
import sys
from collections import Counter
from pathlib import Path
from tools.x269_memory_horizon import fixtures, D, MODES

def audit(rows,mode):
    source=list(fixtures())
    if len(rows)!=len(source):raise ValueError("census")
    scores={False:Counter(),True:Counter()}
    hist=[];seen=set();key=None
    seeds={}
    for row,(obs,truth) in zip(rows,source):
        k=(obs["seed"],obs["dynamic"])
        if k!=key:hist=[];seen=set();key=k
        hist.append(obs)
        if (row["seed"],row["dynamic"],row["step"])!=(*k,obs["step"]):raise ValueError("identity")
        if row["pos"]!=list(truth["pos"]):raise ValueError("position")
        active=hist[-1:] if mode=="current" else hist[-4:] if mode=="four" else hist
        if mode=="epoch":active=[o for o in active if o["epoch"]==obs["epoch"]]
        s=scores[k[1]]; ss=seeds.setdefault(k,Counter())
        seen.add(obs["pos"]);s["revisits"]+=truth["pos"] in seen
        candidate=row["predictions"]
        if len(candidate)!=4:raise ValueError("width")
        if row["entries"]<0:raise ValueError("entries")
        # Independent reverse search based on relative coordinates.
        cells=set()
        for past in active:
            pr,pc=past["pos"]
            cells.add((pr,pc));cells.update((pr+dr,pc+dc) for dr,dc in D)
        if len(cells)!=row["entries"]:raise ValueError("cache entries")
        s["peak_entries"]=max(s["peak_entries"],row["entries"])
        nr,nc=truth["pos"]
        complete=True;exact=True
        for j,(dr,dc) in enumerate(D):
            target=(nr+dr,nc+dc);want=None
            for past in reversed(active):
                pr,pc=past["pos"]
                rel=(target[0]-pr,target[1]-pc)
                if rel==(0,0):
                    want=[False,past["step"]];break
                if rel in D:
                    want=[past["bits"][D.index(rel)],past["step"]];break
            got=candidate[j]
            if got!=want:raise ValueError("fact or provenance")
            for out in (s,ss):
                out["bits"]+=1
                if got is None:out["unknown"]+=1
                else:
                    out["known"]+=1
                    out["correct" if got[0]==truth["bits"][j] else "wrong"]+=1
                    out["older_than_four"]+=obs["step"]-got[1]>=4
            complete &= got is not None
            exact &= got is not None and got[0]==truth["bits"][j]
        s["complete"]+=complete;s["complete_exact"]+=exact;s["steps"]+=1
    return dict(scores={"dynamic" if k else "static":dict(v) for k,v in scores.items()},
                seed_scores={f"{k[0]}-{int(k[1])}":dict(v) for k,v in seeds.items()})

def main():
    files=sys.argv[1:]
    rows={m:json.loads(Path(f).read_bytes()) for m,f in zip(MODES,files)}
    result={m:audit(rows[m],m) for m in MODES}
    original=rows["epoch"];idx=next(i for i,r in enumerate(original) if any(v is not None for v in r["predictions"]))
    j=next(j for j,v in enumerate(original[idx]["predictions"]) if v is not None)
    controls=[]
    for name in ("wrong_bit","stale_source","future_source","missing_row","wrong_position"):
        bad=copy.deepcopy(original)
        if name=="wrong_bit":bad[idx]["predictions"][j][0]=not bad[idx]["predictions"][j][0]
        elif name=="stale_source":bad[idx]["predictions"][j][1]-=1
        elif name=="future_source":bad[idx]["predictions"][j][1]+=1
        elif name=="missing_row":bad.pop(idx)
        else:bad[idx]["pos"][0]+=1
        try:audit(bad,"epoch")
        except ValueError:controls.append(name)
        else:raise AssertionError(name)
    result["controls_rejected"]=controls
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
