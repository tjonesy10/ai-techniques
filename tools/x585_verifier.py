"""Independent closed-catalog analytic verification; no proposer import."""
import hashlib,hmac,itertools,json
from functools import lru_cache

def encode(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def digest(ctx):return hashlib.sha256(encode(ctx).encode()).hexdigest()
def auth(body):return hmac.new(b"X585-public-fixture",encode(body).encode(),hashlib.sha256).hexdigest()
@lru_cache(maxsize=None)
def expected(setting,fn,flags,q):
    p,z,n=setting
    vals=[]
    for i in (0,1):
        a=4*i if flags[0] and q in ("X","J") else p
        b=4*i if flags[1] and q in ("Z","J") else z
        k=a*b if fn=="AND" else 4*a+4*b-(2 if fn=="XOR" else 1)*a*b
        vals.append(16*n+(8-2*n)*k)
    return tuple(vals)

def valid(ctx,r,request):
    if not isinstance(r,dict) or set(r)!={"id","revision","context","q","bounds","mac"}:return False
    if (r["id"],r["revision"],r["context"],r["q"])!=(ctx["id"],ctx["revision"],digest(ctx),request) or request not in ctx["allowed"]:return False
    if not isinstance(r["mac"],str) or not hmac.compare_digest(r["mac"],auth({k:v for k,v in r.items() if k!="mac"})):return False
    bounds=r["bounds"]
    return bounds is None or (isinstance(bounds,list) and len(bounds)==2 and all(isinstance(x,list) and len(x)==2 and all(type(i)==int for i in x) and 0<=x[0]<=x[1]<=128 for x in bounds))

def check(ctx,receipts):
    if len(receipts)>len(ctx["allowed"]) or len({r["q"] for r in receipts})!=len(receipts) or not all(valid(ctx,r,r["q"]) for r in receipts):raise ValueError("invalid evidence")
    flags=[]
    for f in itertools.product((0,1),repeat=2):
        if all(r["bounds"] is None or all(lo<=p<=hi for p,(lo,hi) in zip(expected(tuple(ctx["setting"]),ctx["fn"],f,r["q"]),r["bounds"])) for r in receipts):flags.append(f)
    labels=set()
    for f in flags:
        a,b=expected(tuple(ctx["setting"]),ctx["fn"],f,ctx["target"])
        labels.add((b>a)-(b<a))
    return next(iter(labels)) if ctx["complete"] and len(labels)==1 else None
