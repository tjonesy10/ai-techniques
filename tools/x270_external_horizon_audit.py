"""Direct evidence scan independent of the candidate occupancy cache."""
import copy,json,sys,time
from collections import Counter
from pathlib import Path
from tools.x268_patchworld_maze import parse_alt,D
from tools.x270_external_horizon import source,MODES

def audit(folder,mode,rows):
    ix={(r["split"],r["trajectory"],r["step"]):r for r in rows}
    if len(ix)!=len(rows):raise ValueError("duplicate")
    scores={};checked=0
    for split,r in source(folder):
        s=scores.setdefault(split,Counter());hist=[]
        for i,t in enumerate(r["transitions"]):
            goal,p,w=parse_alt(t["observation"]);hist.append((p,w))
            obs=parse_alt(t["next_observation"]);act=t["action"].split()[1]
            pos=p if act in w else tuple(x+y for x,y in zip(p,D[act]))
            target=goal if obs is None else obs[1];done=obs is None
            if t["done"]!=done:raise ValueError("terminal metadata")
            row=ix.pop((split,r["trajectory_id"],i))
            if row["pos"]!=list(pos) or row["done"]!=(pos==goal):raise ValueError("pose")
            s.update(steps=1,pos_correct=int(pos==target),done_correct=int(row["done"]==done),revisits=int(any(past==pos for past,_ in hist)))
            if done:
                if row["walls"]:raise ValueError("terminal")
                continue
            if set(row["walls"])!=set(D):raise ValueError("directions")
            eligible=list(enumerate(hist))[-MODES[mode]:] if MODES[mode] else list(enumerate(hist))
            distinct=set()
            for j,(past,walls) in eligible:
                distinct.add(past)
                distinct.update(tuple(x+y for x,y in zip(past,dd)) for dd in D.values())
            if row["entries"]!=len(distinct):raise ValueError("entries")
            s["peak_entries"]=max(s["peak_entries"],len(distinct))
            complete=True;correct_set=True
            for a,d in D.items():
                neighbor=tuple(x+y for x,y in zip(pos,d));evidence=[]
                for j,(past,walls) in eligible:
                    if past==neighbor:evidence.append([False,j])
                    for b,dd in D.items():
                        if tuple(x+y for x,y in zip(past,dd))==neighbor:evidence.append([b in walls,j])
                expected=evidence[-1] if evidence else None
                if row["walls"][a]!=expected:raise ValueError("evidence")
                s["bits"]+=1
                if expected is None:s["unknown"]+=1;complete=False
                else:
                    ok=expected[0]==(a in obs[2])
                    s["correct" if ok else "wrong"]+=1
                    s["older_than_four"]+=int(i-expected[1]>=4)
                    correct_set&=ok
            s["complete_exact"]+=int(complete and correct_set)
        checked+=len(r["transitions"])
    if ix:raise ValueError("extra")
    return dict(scores=scores,checked=checked)

if __name__=="__main__":
    folder=Path(sys.argv[1]);rs={m:json.loads(Path(f).read_bytes()) for m,f in zip(MODES,sys.argv[2:])}
    out={m:audit(folder,m,r) for m,r in rs.items()}
    original=rs["all"];idx=next(i for i,r in enumerate(original) if any(v is not None for v in r["walls"].values()))
    a=next(a for a,v in original[idx]["walls"].items() if v is not None)
    u=next((i,a) for i,r in enumerate(original) for a,v in r["walls"].items() if v is None)
    for mode in ("wrong","future","missing","pose","invented"):
        bad=copy.deepcopy(original)
        if mode=="wrong":bad[idx]["walls"][a][0]=not bad[idx]["walls"][a][0]
        elif mode=="future":bad[idx]["walls"][a][1]=bad[idx]["step"]+1
        elif mode=="missing":bad.pop(idx)
        elif mode=="pose":bad[idx]["pos"][0]+=1
        else:bad[u[0]]["walls"][u[1]]=[False,0]
        try:audit(folder,"all",bad)
        except (ValueError,KeyError):pass
        else:raise AssertionError(mode)
    out["controls"]=5
    print(json.dumps(out,sort_keys=True))
