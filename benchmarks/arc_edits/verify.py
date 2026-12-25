"""Independent target-centric edit checker and frozen previous bank references."""
import json,sys,time,copy
from collections import Counter
from itertools import product
from pathlib import Path
from benchmarks.arc_programs.verify import reference as grid_reference
from benchmarks.arc_objects.verify import components,object_reference
PAINT="mirror-h mirror-v mirror-180 connect-row connect-col bbox-fill bbox-outline holes extend-row extend-col dilate4 dilate8".split()
OTHER="gravity-down gravity-up gravity-left gravity-right remove-singleton remove-min remove-max".split()
BANK=[(b,op,m) for b in (0,1) for op,m in list(product(PAINT,(0,1)))+[(op,0) for op in OTHER]]

def reference_edit(g,p):
    mode,op,marker=p;h,w=len(g),len(g[0])
    hist=Counter(v for row in g for v in row);bg=min(hist,key=lambda x:(-hist[x],x)) if mode else 0
    if op.startswith("gravity"):
        cols=op.endswith(("up","down"));reverse=op.endswith(("down","right"))
        def stable(line):
            keep=tuple(x for x in line if x!=bg);pad=(bg,)*(len(line)-len(keep))
            return pad+keep if reverse else keep+pad
        lines=tuple(zip(*g)) if cols else g
        result=tuple(map(stable,lines));return tuple(zip(*result)) if cols else result
    if op.startswith(("remove","bbox")):
        _,groups=components(g,(mode,4,0))
        if op.startswith("remove"):
            if not groups:return g
            size=1 if op=="remove-singleton" else min(map(len,groups)) if op=="remove-min" else max(map(len,groups))
            removed=set().union(*(o for o in groups if len(o)==size))
            return tuple(tuple(bg if (y,x) in removed else v for x,v in enumerate(row)) for y,row in enumerate(g))
        boxes=[]
        for s in groups:
            ys,xs=zip(*s);yy,xx=next(iter(s));boxes.append((min(ys),max(ys),min(xs),max(xs),g[yy][xx]))
    holes={}
    if op=="holes":
        mask=tuple(tuple(int(v==bg) for v in row) for row in g)
        _,groups=components(mask,(0,4,0))
        for s in groups:
            if any(y in (0,h-1) or x in (0,w-1) for y,x in s):continue
            boundary={g[y+dy][x+dx] for y,x in s for dy,dx in ((-1,0),(1,0),(0,-1),(0,1)) if 0<=y+dy<h and 0<=x+dx<w and (y+dy,x+dx) not in s}
            if len(boundary)==1:
                c=next(iter(boundary))
                for cell in s:holes[cell]=c
    rows=[]
    for y,row in enumerate(g):
        out=[]
        for x,v in enumerate(row):
            if v!=bg:out.append(v);continue
            choices=set()
            if op.startswith("mirror"):
                sy=h-1-y if op!="mirror-h" else y;sx=w-1-x if op!="mirror-v" else x
                if g[sy][sx]!=bg:choices={g[sy][sx]}
            elif op.startswith(("connect","extend")):
                line=tuple(g[i][x] for i in range(h)) if op.endswith("col") else row
                k=y if op.endswith("col") else x
                if op.startswith("connect"):choices=(set(line[:k])&set(line[k+1:]))-{bg}
                else:
                    colors=set(line)-{bg}
                    if len(colors)==1:choices=colors
            elif op.startswith("bbox"):
                choices={c for y0,y1,x0,x1,c in boxes if y0<=y<=y1 and x0<=x<=x1 and (op=="bbox-fill" or y in (y0,y1) or x in (x0,x1))}
            elif op=="holes":
                if (y,x) in holes:choices={holes[y,x]}
            elif op.startswith("dilate"):
                choices={g[yy][xx] for yy in range(max(0,y-1),min(h,y+2)) for xx in range(max(0,x-1),min(w,x+2)) if (op=="dilate8" or abs(yy-y)+abs(xx-x)<=1) and g[yy][xx]!=bg}
            else:raise ValueError(op)
            if len(choices)>1:return None
            out.append((10 if marker else next(iter(choices))) if choices else bg)
        rows.append(tuple(out))
    return tuple(rows)

def edit_reference(t):
    tup=lambda g:tuple(tuple(r) for r in g);demos=[(tup(d["input"]),tup(d["output"])) for d in t["train"]];tests=list(map(tup,t["test"]))
    candidates=[];calls=0;cost=[]
    for i,p in enumerate(BANK,1):
        pairs=set();identity=True;ok=True
        for x,y in demos:
            calls+=1;a=reference_edit(x,p)
            if a is None or (len(a),len(a[0]))!=(len(y),len(y[0])):ok=False;break
            identity=identity and a==y;pairs.update((u,v) for rr,ss in zip(a,y) for u,v in zip(rr,ss))
            if len(pairs)!=len({u for u,v in pairs}):ok=False;break
        fit=dict(pairs);pred=[]
        if ok:
            for x in tests:
                calls+=1;a=reference_edit(x,p)
                if a is None:ok=False;break
                vals={v for row in a for v in row}
                if (identity and any(v>9 for v in vals)) or (not identity and not vals<=fit.keys()):ok=False;break
                pred.append([list(r) if identity else [fit[v] for v in r] for r in a])
        if ok:candidates.append(dict(attempt=i,program=list(p),mapping=None if identity else sorted([u,v] for u,v in pairs),prediction=pred))
        cost.append(calls)
    return dict(candidates=candidates,calls=cost)

def expected(t,g,o,e):
    gc,oc,ec=(x["candidates"] for x in (g,o,e));prior=gc+oc
    gn,on,en=(len(x["calls"]) for x in (g,o,e))
    gf=next(iter(gc),None);of=next(iter(oc),None);ef=next(iter(ec),None)
    def consensus(bank):
        return bank[0] if len({json.dumps(c["prediction"]) for c in bank})==1 else None
    def pack(c,i,j,k):
        return dict(prediction=c["prediction"] if c else None,grid_attempts=i,object_attempts=j,edit_attempts=k,grid_calls=g["calls"][i-1] if i else 0,object_calls=o["calls"][j-1] if j else 0,edit_calls=e["calls"][k-1] if k else 0,parser_builds=o["parses"][j-1] if j else 0)
    i=gf["attempt"] if gf else gn;j=0 if gf else of["attempt"] if of else on;k=ef["attempt"] if ef else en
    p=gf or of
    return {"copy":{**pack(None,0,0,0),"prediction":t["test"]},"prior_first":pack(p,i,j,0),
            "prior_consensus":pack(consensus(prior),gn,on,0),"edit_first":pack(ef,0,0,k),
            "edit_consensus":pack(consensus(ec),0,0,en),"prior_then_edit":pack(p,i,j,0) if p else pack(ef,gn,on,k),
            "edit_then_prior":pack(ef,0,0,k) if ef else pack(p,i,j,en),"union_consensus":pack(consensus(prior+ec),gn,on,en)}

def check(row,t,g,o,e):
    assert row["id"]==t["id"] and row["grid"]==g and row["object"]==o and row["edit"]==e
    assert row["policies"]==expected(t,g,o,e)

def main(rows,inputs,labels):
    assert len(rows)==len(inputs)==120 and set(labels)=={t["id"] for t in inputs}
    stats={};coverage=Counter();total_candidates=Counter();rejected=0;tests=0
    for row,t in zip(rows,inputs):
        gc,cost=grid_reference(t);g=dict(candidates=gc,calls=cost);o=object_reference(t);e=edit_reference(t);check(row,t,g,o,e)
        prior=gc+o["candidates"];ec=e["candidates"];gold=labels[t["id"]];tests+=len(gold)
        coverage["edit_only"]+=bool(ec and not prior);coverage["prior_only"]+=bool(prior and not ec)
        for label,bank in (("prior",prior),("edit",ec),("union",prior+ec)):
            coverage[label]+=bool(bank);coverage[label+"_gold"]+=any(c["prediction"]==gold for c in bank)
            coverage[label+"_ambiguous"]+=len({json.dumps(c["prediction"]) for c in bank})>1;total_candidates[label]+=len(bank)
        for k,r in row["policies"].items():
            s=stats.setdefault(k,Counter());p=r["prediction"]
            s["correct"]+=p==gold;s["wrong"]+=p is not None and p!=gold;s["abstained"]+=p is None
            for key in ("grid_attempts","object_attempts","edit_attempts","grid_calls","object_calls","edit_calls","parser_builds"):s[key]+=r[key]
        if row is rows[0]:
            for mut in ("id","grid","object","edit","cost","prediction"):
                m=copy.deepcopy(row)
                if mut=="id":m["id"]="bad"
                elif mut in ("grid","object","edit"):m[mut]["candidates"].append({})
                elif mut=="cost":m["edit"]["calls"][0]=-1
                else:m["policies"]["copy"]["prediction"]=None
                try:check(m,t,g,o,e)
                except AssertionError:rejected+=1
                else:raise AssertionError("accepted corruption")
    return dict(policies=stats,coverage=coverage,total_candidates=total_candidates,task_count=120,test_grids=tests,verified_trials=120*(307+216+62),corruptions_rejected=rejected,candidate_seconds=sum(r["elapsed"] for r in rows))
if __name__=="__main__":
    start=time.monotonic();a,b,c=(json.loads(Path(p).read_text()) for p in sys.argv[1:4]);r=main(a,b,c);r["audit_seconds"]=time.monotonic()-start;print(json.dumps(r,indent=2))
