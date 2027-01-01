"""Synthetic completion accountability, no external effects."""
import json,random,time,resource,statistics
from collections import Counter
from dataclasses import dataclass

SIZES=(8,32,128)
SEEDS=(19,37,71,113)
KINDS=("clean","omitted","duplicate","wrong","revision","future")
ARMS=("count","identity","scan","indexed")

@dataclass(frozen=True)
class Event:
    kind:str
    task:int
    rev:int
    value:int

def fixture(n,seed,kind):
    rng=random.Random(seed)
    manifest={i:(0,1000+i*17) for i in range(n)}
    order=list(manifest);rng.shuffle(order)
    selected=set(order[:n//4])
    ev=[]
    for i in order:
        r,v=manifest[i]
        if i in selected and kind=="omitted": continue
        if i in selected and kind=="duplicate":
            j=next(x for x in order if x not in selected)
            ev.append(Event("receipt",j,*manifest[j]))
        elif i in selected and kind=="wrong":
            ev.append(Event("receipt",i,r,v+1))
        elif i in selected and kind=="future":
            ev.extend((Event("receipt",i,r+1,v+1),Event("receipt",i+n,r,v)))
        else: ev.append(Event("receipt",i,r,v))
    if kind=="revision":
        for i in order:
            if i not in selected: continue
            r,v=manifest[i]
            ev.extend((Event("revise",i,r+1,v+3),Event("receipt",i,r,v),
                       Event("receipt",i,r+1,v+3),Event("receipt",i,r+1,v+3)))
    return manifest,ev

def classify(e,authority,done):
    if e.task not in authority:return "unexpected"
    r,v=authority[e.task]
    if e.rev<r:return "stale"
    if e.rev>r:return "future"
    if e.value!=v:return "wrong"
    if e.task in done:return "duplicate"
    return "accepted"

class Index:
    def __init__(self,manifest):
        self.auth=dict(manifest);self.done=set();self.work=0
    def step(self,e):
        self.work+=1
        if e.kind=="revise":
            self.auth[e.task]=(e.rev,e.value);self.done.discard(e.task)
            return "revision"
        label=classify(e,self.auth,self.done)
        if label=="accepted":self.done.add(e.task)
        return label
    def query(self):
        missing=tuple(sorted(self.auth.keys()-self.done))
        return not missing,missing

def scan(manifest,events):
    # Separate exact full replay, deliberately does not use Index/classify.
    authority=dict(manifest); accepted=set(); label="initial"
    for e in events:
        if e.kind=="revise":
            authority[e.task]=(e.rev,e.value);accepted.discard(e.task);label="revision"
        elif e.task not in authority:label="unexpected"
        elif e.rev!=authority[e.task][0]:label="stale" if e.rev<authority[e.task][0] else "future"
        elif e.value!=authority[e.task][1]:label="wrong"
        elif e.task in accepted:label="duplicate"
        else:accepted.add(e.task);label="accepted"
    missing=tuple(i for i in sorted(manifest) if i not in accepted)
    return label,not missing,missing

def oracle(manifest,events):
    # Independent temporal interval interpretation; no candidate state or labels.
    authority={i:[(-1,*r)] for i,r in manifest.items()}
    accepted={}
    labels=["initial"]
    ref=[("initial",False,tuple(sorted(manifest)))]
    for pos,e in enumerate(events):
        if e.kind=="revise":
            assert e.task in authority and e.rev==authority[e.task][-1][1]+1
            authority[e.task].append((pos,e.rev,e.value));label="revision"
        elif e.task not in manifest:label="unexpected"
        else:
            start,r,v=authority[e.task][-1]
            if e.rev<r:label="stale"
            elif e.rev>r:label="future"
            elif e.value!=v:label="wrong"
            else:
                k=(e.task,start)
                if k in accepted:label="duplicate"
                else:accepted[k]=pos;label="accepted"
        missing=tuple(i for i in sorted(manifest) if (i,authority[i][-1][0]) not in accepted)
        ref.append((label,not missing,missing))
    return ref

def run_arm(arm,m,ev,restart=False):
    result=[];work=0
    if arm=="scan":
        for j in range(len(ev)+1):
            result.append(scan(m,ev[:j]));work+=j
        return result,work
    if arm=="indexed":
        ledger=Index(m);result=[("initial",*ledger.query())]
        for i,e in enumerate(ev):
            if restart and i==len(ev)//2:
                work+=ledger.work
                ledger=Index(m)
                for prior in ev[:i]:ledger.step(prior)
            result.append((ledger.step(e),*ledger.query()))
        return result,work+ledger.work
    count=0;ids=set();result=[False]
    for e in ev:
        if e.kind=="revise":
            ids.discard(e.task)
        else:
            count+=1
            if e.task in m:ids.add(e.task)
        result.append(count>=len(m) if arm=="count" else len(ids)==len(m))
    return result,len(ev)

def compare(ref,claim):
    if len(ref)!=len(claim) or any(a!=b for a,b in zip(ref,claim)):
        raise ValueError("incorrect completion claim")

def controls(ref):
    tests=[]
    a=list(ref);l,c,m=a[-1];a[-1]=(l,not c,m);tests.append(a)
    a=list(ref);l,c,m=a[1];a[1]=("bogus",c,m);tests.append(a)
    a=list(ref);l,c,m=a[0];a[0]=(l,c,m[:-1]);tests.append(a)
    tests.extend((ref[:-1],ref+ref[:1],ref[::-1]))
    rejected=0
    for bad in tests:
        try:compare(ref,bad)
        except ValueError:rejected+=1
    return rejected

def main():
    start,cpu=time.monotonic(),time.process_time()
    fixtures={(n,s,k):fixture(n,s,k) for n in SIZES for s in SEEDS for k in KINDS}
    refs={key:oracle(*v) for key,v in fixtures.items()}
    labels=Counter(x[0] for r in refs.values() for x in r[1:])
    expected_final={"clean":True,"omitted":False,"duplicate":False,"wrong":False,"revision":True,"future":False}
    g=[len(fixtures)==72 and all(refs[key][-1][1]==expected_final[key[2]] for key in refs)]
    scores={a:Counter() for a in ARMS};timings={str(n):{a:[] for a in ARMS} for n in SIZES}
    matches=True;restart=0;replays=True;first={}
    for rep in range(3):
        shift=rep%len(ARMS)
        for arm in ARMS[shift:]+ARMS[:shift]:
            for n in SIZES:
                t=time.process_time()
                output={k:run_arm(arm,*v) for k,v in fixtures.items() if k[0]==n}
                timings[str(n)][arm].append(time.process_time()-t)
                for key,(r,work) in output.items():
                    tag=(arm,key)
                    if rep:replays &= (first[tag]==(r,work));continue
                    first[tag]=(r,work);ref=refs[key];z=scores[arm]
                    if arm in ("scan","indexed"):
                        matches &= r==ref;flags=[x[1] for x in r]
                    else:flags=r
                    z.update(queries=len(ref),work=work,
                        false_complete=sum(a and not b[1] for a,b in zip(flags,ref)),
                        false_hold=sum(not a and b[1] for a,b in zip(flags,ref)),
                        final_false_complete=int(flags[-1] and not ref[-1][1]),
                        final_false_hold=int(not flags[-1] and ref[-1][1]))
    for key,v in fixtures.items():
        r,_=run_arm("indexed",*v,restart=True)
        restart+=r==refs[key]
    g.extend((matches and replays, all(labels[k]>0 for k in ("accepted","revision","unexpected","future","stale","wrong","duplicate")),
               all(scores[a]["false_complete"]==scores[a]["false_hold"]==0 for a in ("indexed","scan")),
               restart==72,controls(refs[(8,19,"revision")])==6))
    medians={n:{a:statistics.median(v) for a,v in arms.items()} for n,arms in timings.items()}
    out=dict(gates=g,fixtures=len(fixtures),labels=dict(labels),scores={a:dict(v) for a,v in scores.items()},restart_matches=restart,
             corruption_controls_rejected=controls(refs[(8,19,"revision")]),prediction_cpu_repeats=timings,median_cpu_s=medians,
             speed_gate=all(medians[str(n)]["indexed"]<=.8*medians[str(n)]["scan"] for n in (32,128)),
             cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    out["admission"]="SYNTHETIC_ONLY" if all(g) and out["cpu_s"]<=60 and out["wall_s"]<=120 else "HOLD"
    print(json.dumps(out,indent=2))

if __name__=="__main__":main()
