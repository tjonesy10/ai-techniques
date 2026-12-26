"""Frozen synthetic local-observation occupancy controller; no external dependencies."""
import argparse
import hashlib
import json
import random
import resource
import time
from collections import deque
from pathlib import Path

D = ((-1,0),(1,0),(0,-1),(0,1))
MODES = ("current","four","all","epoch")
SEEDS = range(26900,26932)
STEPS = 128

def add(p,d):
    return p[0]+d[0],p[1]+d[1]

def fixtures():
    """Separate observations from full-state scoring data."""
    for seed in SEEDS:
        rnd=random.Random(seed)
        initial={(r,c) for r in range(10) for c in range(10) if rnd.random()<.24}
        initial.discard((5,5))
        for dynamic in (False,True):
            walls=initial.copy()
            actions=random.Random(seed+100000)
            edits=random.Random(seed+200000)
            pos=(5,5)
            epoch=0
            for step in range(STEPS):
                if dynamic and step in (32,64,96):
                    choices=[(r,c) for r in range(10) for c in range(10) if (r,c)!=pos]
                    walls.symmetric_difference_update(edits.sample(choices,8))
                    epoch+=1
                def blocked(p):
                    return p in walls or not (0<=p[0]<10 and 0<=p[1]<10)
                act=actions.randrange(4)
                bits=tuple(blocked(add(pos,d)) for d in D)
                newpos=pos if bits[act] else add(pos,D[act])
                obs=dict(seed=seed,dynamic=dynamic,step=step,epoch=epoch,pos=pos,action=act,bits=bits)
                target=dict(pos=newpos,bits=tuple(blocked(add(newpos,d)) for d in D))
                yield obs,target
                pos=newpos

def predict(observations,mode):
    """Only the observation iterator is passed into this controller."""
    history=deque()
    cache={}
    last=None
    for o in observations:
        key=(o["seed"],o["dynamic"])
        if key!=last:
            history.clear();cache.clear()
            epoch=o["epoch"];last=key
        if mode=="epoch" and epoch!=o["epoch"]:
            cache.clear();epoch=o["epoch"]
        p=o["pos"]; t=o["step"]; a=o["action"]
        facts={add(p,d):(w,t) for d,w in zip(D,o["bits"])}
        facts[p]=(False,t)
        if mode in ("current","four"):
            history.append(facts)
            while len(history)>(1 if mode=="current" else 4):
                history.popleft()
            cache={}
            for item in history:cache.update(item)
        else:cache.update(facts)
        q=p if o["bits"][a] else add(p,D[a])
        yield dict(seed=key[0],dynamic=key[1],step=t,pos=q,
                   predictions=[cache.get(add(q,d)) for d in D],entries=len(cache))

def write(path,mode):
    t=time.process_time()
    rows=list(predict((o for o,_ in fixtures()),mode))
    raw=json.dumps(rows,sort_keys=True,separators=(",",":")).encode()
    Path(path).write_bytes(raw)
    return dict(cpu_s=time.process_time()-t,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                sha256=hashlib.sha256(raw).hexdigest(),rows=len(rows))

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=MODES)
    p.add_argument("path")
    a=p.parse_args()
    print(json.dumps(write(a.path,a.mode),sort_keys=True))
if __name__=="__main__":main()
