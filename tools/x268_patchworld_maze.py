"""Partial-observation maze prediction from visible history, not a simulator clone."""
import hashlib,json,re,resource,sys,time
from pathlib import Path
from collections import Counter
TRAIN="698ed14f6253bd96fa35d2af10e7ed5ffc59334f7abbe57bab16e43c3b9f797a"
TEST="91bd18cdc86d4f0ff20d66c8429d9862ded834874a25bd9aea4aca94351171f3"
MANIFEST="92c658e60a19af4ea1580db4af2f2eb687e53f3e3fedcc5796484e4d9ecab194"
D={"up":(-1,0),"down":(1,0),"left":(0,-1),"right":(0,1)}
A={"up":"above you","down":"below you","left":"to your left","right":"to your right"}

def read(path,sha):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("digest")
    return raw
def parse(s):
    if s.strip()=="Success":return None
    m=re.search(r"The goal is at position (\d+), (\d+)\. Your current position is at position (\d+), (\d+)\. (There .+?\.)",s)
    if not m:raise ValueError("parse")
    g,p=tuple(map(int,m.groups()[:2])),tuple(map(int,m.groups()[2:4]))
    wall=m[5]
    bits=frozenset(k for k,v in A.items() if v in wall)
    if wall=="There are no walls near you." and bits:raise ValueError("wall grammar")
    if not bits and wall!="There are no walls near you.":raise ValueError("unparsed wall")
    return g,p,bits
def parse_alt(s):
    if s.strip()=="Success":return None
    _,tail=s.split("The goal is at position ",1)
    g,tail=tail.split(". Your current position is at position ",1)
    p,wall=tail.split(". ",1)
    rev={v:k for k,v in A.items()}
    clause=wall.strip().removesuffix(".")
    vals=[] if clause=="There are no walls near you" else clause.removeprefix("There is a wall ").removeprefix("There are walls ").split(", ")
    return tuple(int(x.strip()) for x in g.split(",")),tuple(int(x.strip()) for x in p.split(",")),frozenset(rev[x] for x in vals)
def add(p,d):return p[0]+d[0],p[1]+d[1]
def cases(path,manifest,split):
    m=json.loads(read(manifest,MANIFEST));rows=[json.loads(x) for x in read(path,TRAIN if split=="train" else TEST).splitlines()]
    wanted=set(m["splits"]["train" if split=="train" else "locked_test"])
    if (len(rows),sum(len(r["transitions"]) for r in rows))!=((64,1011) if split=="train" else (200,2570)):raise ValueError("trajectory/transition count")
    if {r["task_idx"] for r in rows}!=wanted or len({r["trajectory_id"] for r in rows})!=len(rows):raise ValueError("census")
    ti=m["task_identities"]
    if len({ti[str(k)]["layout_sha256"] for k in m["splits"]["train"]+m["splits"]["locked_test"]})!=len(m["splits"]["train"]+m["splits"]["locked_test"]):raise ValueError("layout overlap")
    for r in rows:
        ident=ti[str(r["task_idx"])]
        if r["task_id"]!=ident["task_id"] or r["layout_sha256"]!=ident["layout_sha256"] or r["split"]!=split:raise ValueError("task identity")
    return rows

def predict(path,manifest,split,mode):
    receipts=[]
    for r in cases(path,manifest,split):
        poses={};cells={};previous=None
        for step,t in enumerate(r["transitions"]):
            g,p,w=parse(t["observation"])
            if previous is not None and (g,p,w)!=previous:raise ValueError("observation chain")
            if p in poses and poses[p]!=w:raise ValueError("pose conflict")
            poses[p]=w
            if mode=="cell":
                for k,v in [(p,False)]+[(add(p,d),a in w) for a,d in D.items()]:
                    if k in cells and cells[k]!=v:raise ValueError("cell conflict")
                    cells[k]=v
            a=t["action"].removeprefix("move ")
            q=p if a in w else add(p,D[a])
            term=q==g
            bit={}
            if not term:
                for a,d in D.items():
                    bit[a]=(a in w) if mode=="copy" else ((a in poses[q]) if q in poses else None) if mode=="pose" else cells.get(add(q,d))
            receipts.append(dict(trajectory_id=r["trajectory_id"],step=step,pos=q,done=term,walls=bit,memory_entries=len(cells) if mode=="cell" else len(poses) if mode=="pose" else 0))
            # Consume the next observation only for chain integrity, never prediction.
            previous=parse(t["next_observation"])
    return receipts

def check(path,manifest,split,files):
    started=time.process_time();rows=cases(path,manifest,split)
    preds={mode:json.loads(Path(f).read_bytes()) for mode,f in zip(("copy","pose","cell"),files)}
    ix={k:{(r["trajectory_id"],r["step"]):r for r in vs} for k,vs in preds.items()}
    n=sum(len(r["transitions"]) for r in rows)
    if any(len(v)!=n or len(preds[k])!=n for k,v in ix.items()):raise ValueError("receipt census")
    scores={k:Counter() for k in ix};band=Counter();contradictions=0
    for r in rows:
        hist=[]
        for step,t in enumerate(r["transitions"]):
            g,p,w=parse_alt(t["observation"]);hist.append((p,w))
            target=parse_alt(t["next_observation"]);act=t["action"].split()[1]
            # Compute explicit trial destination and blocked move independently.
            q=add(p,D[act]) if act not in w else p
            actual_done=target is None
            actual_pos=g if actual_done else target[1]
            if t["done"]!=actual_done:raise ValueError("terminal metadata")
            for mode in ix:
                row=ix[mode][(r["trajectory_id"],step)]
                s=scores[mode]
                if row["pos"]!=list(q) or row["done"]!=(q==g):raise ValueError("position receipt")
                s.update(n=1,pos_correct=int(tuple(row["pos"])==actual_pos),done_correct=int(row["done"]==actual_done))
                if row["done"]: 
                    if row["walls"]:raise ValueError("terminal wall receipt")
                    continue
                if actual_done or set(row["walls"])!=set(D):raise ValueError("wall receipt")
                for direction,delta in D.items():
                    neighbor=add(q,delta)
                    if mode=="copy":want=direction in w
                    elif mode=="pose":
                        prev=[direction in obs for pos,obs in hist if pos==q]
                        want=prev[-1] if prev else None
                    else:
                        evidence=set()
                        for pos,obs in hist:
                            if pos==neighbor:evidence.add(False)
                            for a,d in D.items():
                                if add(pos,d)==neighbor:evidence.add(a in obs)
                        if len(evidence)>1:raise ValueError("cell contradiction")
                        want=next(iter(evidence)) if evidence else None
                    got=row["walls"][direction]
                    if got is not want:raise ValueError("wall bit receipt")
                    s.update(wall_bits=1,known=int(got is not None),correct=int(got is not None and got==(direction in target[2])),wrong=int(got is not None and got!=(direction in target[2])))
                    if mode=="cell":
                        old=ix["pose"][(r["trajectory_id"],step)]["walls"][direction]
                        if old is not None and got!=old:raise ValueError("lost pose fact")
                s["complete_wall_sets"]+=all(v is not None for v in row["walls"].values())
                s["exact_wall_sets"]+=all(v is not None and v==(a in target[2]) for a,v in row["walls"].items())
    return dict(scores=scores,trajectories=len(rows),steps=n,independent_receipts_equal=True,pose_facts_preserved=True,audit_cpu_s=time.process_time()-started,audit_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)

def main():
    mode,split,path,manifest,*args=sys.argv[1:]
    if mode=="audit":print(json.dumps(check(path,manifest,split,args),sort_keys=True));return
    start=time.process_time()
    rows=predict(path,manifest,split,mode)
    raw=json.dumps(rows,sort_keys=True,separators=(",",":")).encode()
    Path(args[0]).write_bytes(raw)
    print(json.dumps(dict(cpu_s=time.process_time()-start,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=hashlib.sha256(raw).hexdigest(),peak_memory_entries=max(r["memory_entries"] for r in rows))))
if __name__=="__main__":main()
