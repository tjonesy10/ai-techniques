"""Independent min-frontier replay and BFS optimality oracle."""
import copy,hashlib,json,sys,time
from collections import deque
from pathlib import Path

def cj(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def dh(s):return hashlib.sha256(s.encode()).hexdigest()
def xy(n):return divmod(n,20)
def h(a,b):
    x,y=xy(a);u,v=xy(b);return abs(x-u)+abs(y-v)
def adj(n,blocked):
    x,y=xy(n)
    for dx,dy in ((-1,0),(1,0),(0,-1),(0,1)):
        a,b=x+dx,y+dy;k=a*20+b
        if 0<=a<20 and 0<=b<20 and k not in blocked:yield k
def bfs(t):
    q=deque([(t["start"],0)]);seen={t["start"]};obs=set(t["blocked"])
    while q:
        v,d=q.popleft()
        if v==t["end"]:return d
        for w in adj(v,obs):
            if w not in seen:seen.add(w);q.append((w,d+1))
    raise AssertionError("not connected")
def compute(t,ck,quota):
    s=copy.deepcopy(ck);f,b,p=(s[k] for k in ("frontier","best","parents"));goal=t["end"];blocked=set(t["blocked"])
    for used in range(1,quota+1):
        v=min(f,key=lambda k:(f[k]+h(int(k),goal),h(int(k),goal),int(k)))
        g=f.pop(v)
        if int(v)==goal:
            chain=[]
            while v is not None:chain.append(int(v));v=None if p[v] is None else str(p[v])
            return s,used,chain[::-1]
        for w in adj(int(v),blocked):
            k=str(w)
            if g+1<b.get(k,99999):f[k]=b[k]=g+1;p[k]=int(v)
    return s,quota,None

def audit(c):
    policy=c["policy"];faulted=c["faulted"]
    rows=c["state"]["jobs"];assert len(rows)==24
    jobs={};ck={};last={};epoch={};status={};results={};gold={};charged={"A":0,"B":0}
    for i,(j,t,p,ep,checkpoint,st,res,la) in enumerate(rows):
        data=json.loads(p);assert j==data["id"]==f"j{i:02}" and t==data["team"]=="AB"[i%2] and p==cj(data)
        assert data["start"]!=data["end"] and not {data["start"],data["end"]}.intersection(data["blocked"])
        jobs[j]=data;s=str(data["start"]);ck[j]={"frontier":{s:0},"best":{s:0},"parents":{s:None}}
        last[j]=0;epoch[j]=1;status[j]="open";results[j]=None;gold[j]=bfs(data)
    assert sum(2<=h(t["start"],t["end"])<=5 for t in jobs.values())==(18 if c["seed"]==6001 else 6)
    assert all(2<=h(t["start"],t["end"])<=5 or h(t["start"],t["end"])>=18 for t in jobs.values())
    actual=0;releases=[];teams={"A":0,"B":0}
    def choices():
        out=[]
        for j,t in jobs.items():
            q=min(16,500-sum(charged.values()),300-charged[t["team"]])
            if q<=0 or status[j]!="open":continue
            if policy=="fifo":key=(j,)
            elif policy=="rr":key=(last[j],j)
            elif policy=="shortest":key=(h(t["start"],t["end"]),j)
            elif policy=="adaptive":key=(min(h(int(n),t["end"]) for n in ck[j]["frontier"]),j)
            else:raise AssertionError("policy")
            out.append((key,j,q))
        return out
    for i,row in enumerate(c["state"]["permits"],1):
        seq,j,bind,q,ch,st,u,oh,res,rot=row
        _,expected,quota=min(choices());assert seq==i and j==expected and q==quota
        t=jobs[j];team=t["team"];assert bind==dh(cj([policy,dh(cj(t)),1,dh(cj(ck[j])),q]))
        should_rotate=faulted and j in {"j01","j07","j13","j19"} and last[j]==0
        assert rot==int(should_rotate);last[j]=seq
        if should_rotate:epoch[j]=2;status[j]="revoked"
        out,used,r=compute(t,ck[j],q);actual+=used
        if st=="abandoned":
            assert faulted and i==1 and ch==q and u is oh is res is None
            assert c["crash"]=={"seq":seq,"actual":used,"output_hash":dh(cj(out)),"result":r}
        else:
            assert st=="settled" and used==u==ch and oh==dh(cj(out)) and res==(cj(r) if r is not None else None)
            ck[j]=out
            if r is not None:
                assert r[0]==t["start"] and r[-1]==t["end"] and len(set(r))==len(r) and len(r)-1==gold[j]
                assert not set(r).intersection(t["blocked"]) and all(h(a,b)==1 for a,b in zip(r,r[1:]))
                if epoch[j]==1:
                    status[j]="released";results[j]=res;teams[team]+=1
                    releases.append(sum(charged.values())+ch)
        charged[team]+=ch
        assert charged[team]<=300 and actual<=sum(charged.values())<=500
    assert not choices()
    assert (c["crash"] is not None)==faulted
    assert sum(r[5]=="abandoned" for r in c["state"]["permits"])==int(faulted)
    for j,t,p,ep,checkpoint,st,res,la in rows:
        assert (ep,checkpoint,st,res,la)==(epoch[j],cj(ck[j]),status[j],results[j],last[j])
    m=c["summary"]
    assert m["released"]==sum(teams.values()) and m["team_released"]==teams
    assert m["team_charge"]==charged and m["charged"]==sum(charged.values()) and m["actual"]==actual
    assert m["permits"]==len(c["state"]["permits"]) and m["release_charges"]==releases
    assert m["open"]==sum(x=="open" for x in status.values()) and m["revoked"]==sum(x=="revoked" for x in status.values())

def main(path,dest):
    ts=time.perf_counter();cases=json.loads(Path(path).read_text())["cases"]
    assert len(cases)==16 and len({(c["seed"],c["faulted"],c["policy"]) for c in cases})==16
    for c in cases:audit(c)
    for seed in (6001,6002):
        inputs=[[r[:3] for r in c["state"]["jobs"]] for c in cases if c["seed"]==seed]
        assert all(x==inputs[0] for x in inputs)
    base=next(c for c in cases if c["faulted"] and c["policy"]=="fifo")
    mutations=[lambda c:c["state"]["permits"][0].__setitem__(2,"wrong"),
               lambda c:c["state"]["permits"][0].__setitem__(4,0),
               lambda c:c["state"]["permits"][0].__setitem__(1,"j23"),
               lambda c:c["crash"].__setitem__("actual",0),
               lambda c:c["state"]["jobs"][0].__setitem__(3,9),
               lambda c:c["state"]["jobs"][0].__setitem__(5,"released" if c["state"]["jobs"][0][5]!="released" else "revoked"),
               lambda c:c["summary"].__setitem__("charged",9999)]
    rejected=0
    for mut in mutations:
        c=copy.deepcopy(base);mut(c)
        try:audit(c)
        except (AssertionError,ValueError,KeyError):rejected+=1
    assert rejected==len(mutations)
    out={"cases":len(cases),"permits":sum(c["summary"]["permits"] for c in cases),"actual_crashes":sum(c["faulted"] for c in cases),"corruptions_rejected":rejected,"audit_seconds":time.perf_counter()-ts}
    Path(dest).write_text(json.dumps(out,indent=2)+"\n");print(out)
if __name__=="__main__":main(*sys.argv[1:])
