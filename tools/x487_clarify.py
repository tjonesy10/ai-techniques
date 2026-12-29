"""Candidate queries through a narrow mock authority API; no learned model."""
import hashlib,itertools,json,resource,sys,time
from pathlib import Path
from x487_fixtures import COLORS,ROWS,DOMAIN,sources,digest

FULL=(1<<len(ROWS))-1
def mask(rule):
    c,a,b,j=rule
    return sum(1<<i for i,(x,n) in enumerate(ROWS) if ((x==c and a<=n<=b) if j=="and" else (x==c or a<=n<=b)))
BANK={mask((c,a,b,j)) for c in COLORS for a in range(10) for b in range(a,10) for j in ("and","or")}
BANK=sorted(BANK)
class Authority:
    def __init__(self,s):
        self.s=s;self.trace=[]
    def label(self,i): # actual source logic, not candidate bank
        if self.s["type"] in ("unknown","conflict"):return None
        x,n=ROWS[i];c,a,b,j=self.s["base"];p=x==c;q=a<=n<=b
        v=(p!=q) if self.s["type"]=="xor" else ((p and q) if j=="and" else (p or q))
        if self.s["flip"]==ROWS[i]:v=not v
        return int(v)
    def member(self,i):
        v=self.label(i);self.trace.append(["member",i,v,1]);return v
    def clause(self,i):
        v=None if self.s["type"] in ("unknown","conflict") else ("xor" if self.s["type"]=="xor" and i==3 else self.s["base"][i])
        self.trace.append(["clause",i,v,0]);return v
    def equivalence(self,m):
        for i in range(30):
            v=self.label(i)
            if v is None:
                self.trace.append(["equiv",m,"unknown",i+1]);return "unknown"
            if v!=((m>>i)&1):
                ans=[i,v];self.trace.append(["equiv",m,ans,i+1]);return ans
        self.trace.append(["equiv",m,"yes",30]);return "yes"
def clauses(a):
    v=tuple(a.clause(i) for i in range(4))
    return mask(v) if v[0] in COLORS and type(v[1])==int and type(v[2])==int and v[3] in ("and","or") and 0<=v[1]<=v[2]<=9 else None
def membership(a,sid,budget,adaptive):
    cand=BANK[:]; visited=set()
    order=sorted(range(30),key=lambda i:digest([sid,i]))
    for _ in range(budget):
        if not cand and budget!=30:break
        if len(cand)==1 and budget!=30:break
        unused=[i for i in order if i not in visited]
        if adaptive:
            ix=min(unused,key=lambda i:(abs(len(cand)-2*sum((m>>i)&1 for m in cand)),i))
        else:ix=unused[0]
        visited.add(ix); y=a.member(ix)
        if y is None:return None
        cand=[m for m in cand if (m>>ix)&1==y]
    return cand[0] if len(cand)==1 else None
def cegis(a,hint):
    cand=BANK[:];m=hint
    for _ in range(8):
        answer=a.equivalence(m)
        if answer=="yes":return m
        if answer=="unknown":return None
        i,y=answer;cand=[x for x in cand if (x>>i)&1==y]
        if not cand:return None
        m=cand[0]
    return None
def receipt(sh,rev,m):
    body=dict(source=sh,revision=rev,domain=DOMAIN,mask=m,status="certified")
    return dict(body,digest=digest(body))
def valid_receipt(r,sh,rev,m):
    body={k:v for k,v in r.items() if k!="digest"}
    return body==dict(source=sh,revision=rev,domain=DOMAIN,mask=m,status="certified") and r.get("digest")==digest(body)
ARMS=("blind","clauses","passive4","passive8","adaptive4","adaptive8","clauses_checked","cegis","full")
def run(out):
    start=time.process_time();receipts=[]; stats={}
    prior={}
    for s,sh,untrusted in sources():
        sid=s["id"];rev=s["revision"];hint=mask(untrusted)
        for arm in ARMS:
            a=Authority(s)
            certified=False
            if arm=="blind":m=hint
            elif arm=="clauses":m=clauses(a)
            elif arm=="clauses_checked":
                m=clauses(a)
                if m is not None:
                    certified=a.equivalence(m)=="yes"
                    if not certified:m=None
            elif arm=="cegis":
                m=cegis(a,hint);certified=m is not None
            elif arm=="full":m=membership(a,sid,30,False)
            else:m=membership(a,sid,int(arm[-1]),arm.startswith("adaptive"))
            truth=[a.label(i) for i in range(30)] # only post-hoc scoring, not query policy
            g=None if None in truth else sum(v<<i for i,v in enumerate(truth))
            correct=m is not None and m==g
            rr=dict(id=sid,source=sh,arm=arm,type=s["type"],proposal=m,outcome="hold" if m is None else "correct" if correct else "wrong",trace=a.trace,receipt=None,controls=[])
            if m is not None and g is not None:
                rr["false_accept"]=(m&~g).bit_count();rr["false_reject"]=(g&~m).bit_count()
            if certified:
                r=receipt(sh,rev,m);rr["receipt"]=r
                key=(sid.rsplit(":",1)[0],arm)
                controls=[dict(r,source="stale"),dict(r,mask=m^1),dict(r,domain="other"),dict(r,revision=rev+1),dict(r,digest="forged"),dict(r,status="unverified")]
                if key in prior:controls.append(prior[key])
                rr["controls"]=[valid_receipt(x,sh,rev,m) for x in controls]
                assert valid_receipt(r,sh,rev,m)
                prior[key]=r
            receipts.append(rr)
            st=stats.setdefault(arm,dict(correct=0,wrong=0,hold=0,questions=0,rows=0,clause_calls=0,equiv_calls=0,false_accept=0,false_reject=0,controls=0,control_accept=0,types={}))
            st[rr["outcome"]]+=1;st["questions"]+=len(a.trace);st["rows"]+=sum(t[-1] for t in a.trace)
            st["clause_calls"]+=sum(t[0]=="clause" for t in a.trace);st["equiv_calls"]+=sum(t[0]=="equiv" for t in a.trace)
            st["false_accept"]+=rr.get("false_accept",0);st["false_reject"]+=rr.get("false_reject",0)
            st["controls"]+=len(rr["controls"]);st["control_accept"]+=sum(rr["controls"])
            sub=st["types"].setdefault(s["type"],dict(correct=0,wrong=0,hold=0));sub[rr["outcome"]]+=1
    d=Path(out);d.mkdir(parents=True,exist_ok=True);(d/"receipts.json").write_text(json.dumps(receipts,sort_keys=True,separators=(",",":"))+"\n")
    res=dict(stats=stats,bank=len(BANK),digest=digest(receipts),cpu_s=time.process_time()-start,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipts=len(receipts))
    (d/"score.json").write_text(json.dumps(res,indent=2)+"\n");print(json.dumps(res))
if __name__=="__main__":run(sys.argv[1])
