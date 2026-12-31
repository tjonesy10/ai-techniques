"""A controlled query proposer; fixture-authorized selection is not inference."""
import argparse,csv,gzip,hashlib,json,re,time,itertools
from pathlib import Path
from tools import x586_factorial as fx
from tools import x586_factorial_verify as vx

NAMES=fx.FACTORS
NAME="(?:"+ "|".join(NAMES)+")"
ARMS=("keyword","grammar","confirmed")
MASKS=("full","minus:0","minus:31","fraction:1:0","fraction:3:1","fraction:31:0")

def canonical(axes,fixed=None):
    a=tuple(sorted(NAMES.index(n) for n in axes))
    if not a or len(set(a))!=len(a): return None
    if fixed is None:return ("global",a,())
    f=tuple(sorted((NAMES.index(n),v) for n,v in fixed))
    if len(f)+len(a)!=5 or len({j for j,_ in f}|set(a))!=5 or len(a)>2:return None
    return ("local",a,f)

def gold(s):
    if s.startswith("H:"):return None
    k,p=s.split(":",1)
    if k=="G":return canonical(p.split(","))
    axes,f=p.split("|")
    return canonical(axes.split(","),[(n,int(v)) for n,v in (z.split("=") for z in f.split(","))])

def keyword(text):
    names=[n for n in NAMES if re.search(r"\b"+n+r"\b",text.lower())]
    return canonical(names)

def grammar(text):
    t=text.lower()
    for pat in (rf"what is the overall effect of ({NAME})(?:, averaging the other factors)?\?",
                rf"report the marginal contrast for ({NAME})\.",
                rf"across every cell, give the ({NAME}) contrast\."):
        m=re.fullmatch(pat,t)
        if m:return canonical([m[1]])
    m=re.fullmatch(rf"what is the global interaction of ({NAME}(?: and {NAME})+)\?",t)
    if m:return canonical(m[1].split(" and "))
    m=re.fullmatch(rf"at ((?:{NAME} (?:high|low), )+)(?:what is the )({NAME}(?: and {NAME})*) (effect|interaction)\?",t)
    if m:
        fixed=[(n,1 if l=="high" else -1) for n,l in re.findall(rf"({NAME}) (high|low)",m[1])]
        axes=m[2].split(" and ")
        if (len(axes)==1)!=(m[3]=="effect"):return None
        return canonical(axes,fixed)
    return None

def stable(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def sha(x):return hashlib.sha256(stable(x).encode()).hexdigest()
def permit(allowed):return sha(sorted(allowed))

def approval(rid,q,d,rev,allowed):
    # This represents a pre-authorized fixture selection, not a real authorization service.
    return dict(request=rid,query=q,digest=d,revision=rev,permission=permit(allowed))

def release(source,rid,q,d,rev,allowed,confirmation,receipt):
    if q is None or q not in CATALOG or confirmation!=approval(rid,q,d,rev,allowed): return False
    return receipt is not None and vx.accept(source,q,allowed,rev,d,receipt)

CATALOG=frozenset(fx.queries())

def load(path):
    rows=list(csv.DictReader(path.read_text().splitlines(),delimiter="\t"))
    return rows

def sources(path):
    s,d=fx.load(path)
    equal={i:(r[0],10000,r[2]) for i,r in s.items()}
    yield 1,s,d
    yield 2,equal,sha(sorted(equal.items()))

def decisions(rows,path,arm):
    t=time.process_time();wall=time.monotonic();out=[]
    ms=dict(fx.masks())
    for rev,source,d in sources(path):
        for r in rows:
            rid=r["id"];q0=gold(r["query"])
            proposed=keyword(r["text"]) if arm=="keyword" else grammar(r["text"])
            for mask in MASKS:
                allowed=ms[mask]
                q=q0 if arm=="confirmed" else proposed
                c=approval(rid,q,d,rev,allowed) if arm=="confirmed" and q is not None else None
                rec=fx.candidate(source,q,allowed,d,rev) if q in CATALOG else None
                if arm=="confirmed":accepted=release(source,rid,q,d,rev,allowed,c,rec)
                else:accepted=rec is not None and vx.accept(source,q,allowed,rev,d,rec)
                out.append(dict(id=rid,revision=rev,mask=mask,proposed=proposed,
                                selected=q,confirmation=c,receipt=rec if accepted else None))
    return dict(rows=out,cpu_s=time.process_time()-t,wall_s=time.monotonic()-wall)

def mutations(path):
    rev,s,d=list(sources(path))[-1]
    allowed=set(s);q=canonical(["speed"]);r=fx.candidate(s,q,allowed,d,rev)
    c=approval("M01",q,d,rev,allowed)
    other=canonical(["rate"]);local=canonical(["speed"],[("rate",1),("grit",1),("direction",1),("batch",1)])
    assert release(s,"M01",q,d,rev,allowed,c,r)
    args=[("axes","M01",other,d,rev,allowed,c,fx.candidate(s,other,allowed,d,rev)),
          ("context","M01",local,d,rev,allowed,c,fx.candidate(s,local,allowed,d,rev)),
          ("orientation","M01",("reverse",q[1],()),d,rev,allowed,c,r),
          ("request","M02",q,d,rev,allowed,c,r),
          ("digest","M01",q,"stale",rev,allowed,c,r),
          ("revision","M01",q,d,1,allowed,c,r),
          ("permission","M01",q,d,rev,allowed-{0},c,r),
          ("unconfirmed","M01",q,d,rev,allowed,None,r)]
    return {name:not release(s,*a) for name,*a in args}

def run(rows,path):
    a={};b={}
    for arm in ARMS:a[arm]=decisions(rows,path,arm)
    for arm in reversed(ARMS):b[arm]=decisions(rows,path,arm)
    return dict(first=a,second=b,mutations=mutations(path))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--questions",type=Path,required=True);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    a.out.write_bytes(gzip.compress(stable(run(load(a.questions),a.source)).encode(),mtime=0))
