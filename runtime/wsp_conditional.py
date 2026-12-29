"""Source-bound finite tensor program, not a learned model or authority oracle."""
from dataclasses import dataclass
import hashlib
import numpy as np
from runtime.wsp_skill_registry import digest, canonical

N=128
CATS=("red","tan","blue")
KINDS=("cat","threshold","has","suffix")
CASES=("id","upper","lower")

def core(dtype):
    table=np.zeros((129,3),dtype=dtype)
    for i in range(128):
        c=chr(i);table[i+1]=[i+1,ord(c.upper())+1,ord(c.lower())+1]
    return table

@dataclass
class Bank:
    field: np.ndarray
    kind: np.ndarray
    target: np.ndarray
    neg: np.ndarray
    logic: np.ndarray
    out_field: np.ndarray
    out_case: np.ndarray
    literal: np.ndarray

    @property
    def nbytes(self):return sum(a.nbytes for a in vars(self).values())

def compile_contract(c,dtype):
    if sorted(c["types"])!=["c","i","t","t"] or len(c["predicates"])!=2 or len(c["branches"])!=2 or c["logic"] not in ("single","and","xor"):
        raise ValueError("contract")
    def z(*s):return np.zeros(s,dtype=dtype)
    b=Bank(z(2,4),z(2,4),z(2),z(2),z(3),z(2,3,4),z(2,3,3),z(2,3,N))
    b.logic[("single","and","xor").index(c["logic"])]=1
    for j,p in enumerate(c["predicates"]):
        k,f,v,neg=p
        if k not in KINDS or type(f)!=int or not 0<=f<4 or c["types"][f]!={"cat":"c","threshold":"i","has":"t","suffix":"t"}[k] or type(neg)!=bool:
            raise ValueError("predicate")
        if k=="cat" and v in CATS:v=CATS.index(v)+1
        elif k=="threshold" and type(v)==int and 0<=v<=15:pass
        elif k in ("has","suffix") and isinstance(v,str) and len(v)==1 and v.isascii():v=ord(v)+1
        else:raise ValueError("target")
        b.field[j,f]=1;b.kind[j,KINDS.index(k)]=1;b.target[j]=v;b.neg[j]=neg
    for branch,atom in enumerate(c["branches"]):
        op,f,*rest=atom
        if type(f)!=int or not 0<=f<4 or c["types"][f]!="t":raise ValueError("atom field")
        b.out_field[branch,0,f]=1
        if op in CASES and not rest:b.out_case[branch,0,CASES.index(op)]=1
        elif op=="join" and len(rest)==1 and type(rest[0])==int and 0<=rest[0]<4 and c["types"][rest[0]]=="t" and f!=rest[0]:
            b.out_case[branch,0,0]=1;b.literal[branch,1,0]=ord(":")+1
            b.out_field[branch,2,rest[0]]=1;b.out_case[branch,2,0]=1
        else:raise ValueError("atom")
    return b

def encode(types,rows,dtype):
    codes=np.zeros((len(rows),4,N),dtype=np.uint8)
    values=np.zeros((len(rows),4),dtype=dtype)
    ok=np.ones(len(rows),dtype=bool)
    for i,row in enumerate(rows):
        if len(row)!=4:ok[i]=False;continue
        for j,(typ,v) in enumerate(zip(types,row)):
            if typ=="c" and isinstance(v,str) and v in CATS:values[i,j]=CATS.index(v)+1
            elif typ=="i" and type(v)==int and 0<=v<=15:values[i,j]=v
            elif typ=="t" and isinstance(v,str) and len(v)<=N and v.isascii():codes[i,j,:len(v)]=[ord(x)+1 for x in v]
            else:ok[i]=False
    codes[~ok]=0;values[~ok]=0
    return codes,values,ok

def eq(a,b):return np.clip(1-np.abs(a-b),0,1)

def forward(table,bank,codes,values,ok):
    # Only raw codepoint tensors, not derived substring flags.
    selected=np.einsum("bft,pf->bpt",codes.astype(table.dtype),bank.field)
    numeric=values@bank.field.T
    last=np.zeros_like(numeric);seen=np.zeros_like(numeric)
    trace=[]
    for t in range(N):
        x=selected[:,:,t];valid=1-eq(x,0)
        last=last*(1-valid)+x*valid
        seen=np.clip(seen+eq(x,bank.target)*valid,0,1)
        trace.append(np.stack((last,seen),axis=-1).astype(np.int16).tolist())
    threshold=np.clip(numeric-bank.target+1,0,1)
    raw=eq(numeric,bank.target)*bank.kind[:,0]+threshold*bank.kind[:,1]+seen*bank.kind[:,2]+eq(last,bank.target)*bank.kind[:,3]
    truth=raw*(1-bank.neg)+(1-raw)*bank.neg
    a,b=truth[:,0],truth[:,1]
    flag=a*bank.logic[0]+a*b*bank.logic[1]+np.abs(a-b)*bank.logic[2]
    obs=table[codes]
    x=np.einsum("bftc,slf->bsltc",obs,bank.out_field)
    y=np.einsum("bsltc,slc->bslt",x,bank.out_case)+bank.literal
    # Branch 0 is false, branch 1 true. No host selection.
    emitted=y[:,0]*(1-flag[:,None,None])+y[:,1]*flag[:,None,None]
    emitted*=ok[:,None,None]
    out=["".join(chr(int(v)-1) for v in r.flat if v) if valid else None for r,valid in zip(emitted,ok)]
    return out,trace,truth.astype(np.int16).tolist(),flag.astype(np.int16).tolist()

def fingerprint(table,bank):
    h=hashlib.sha256()
    for name,a in [("core",table),*vars(bank).items()]:
        h.update(canonical([name,a.dtype.str,list(a.shape)]).encode());h.update(a.tobytes())
    return h.hexdigest()

def allowed(registry,skill,source,contract,token,table,bank):
    row=registry.latest(skill)
    return bool(row and registry.current(skill,token) and row[1]==source==digest(contract) and row[2]==canonical(contract) and row[3]==fingerprint(table,bank))
