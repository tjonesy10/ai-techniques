"""One shared bidirectional recurrent scan; bounded ASCII slice/literal programs.

The only per-program changes are selector/constant banks. No regex, endpoint
lookup, slicing of source strings, or case conversion in the numerical forward.
"""
from dataclasses import dataclass
import numpy as np

FAMILIES = ("letters", "digits", "alnum", "nonspace", "upper", "lower", "punct")
CASES = ("id", "upper", "lower")
N, A, F = 128, 4, 4


def core(dtype):
    # Symbol embedding: 0 is padding, 1..128 are ASCII codepoint+1.
    table = np.zeros((129, 10), dtype=dtype)
    for i in range(128):
        c = chr(i)
        letter = 'a' <= c <= 'z' or 'A' <= c <= 'Z'
        digit = '0' <= c <= '9'
        table[i+1] = (letter, digit, letter or digit, not c.isspace(),
                      'A' <= c <= 'Z', 'a' <= c <= 'z',
                      not (letter or digit or c.isspace()),
                      i+1, ord(c.upper())+1, ord(c.lower())+1)
    return table


@dataclass
class Bank:
    field: np.ndarray
    family: np.ndarray
    start: np.ndarray
    reverse: np.ndarray
    index: np.ndarray
    absolute: np.ndarray
    case: np.ndarray
    literal: np.ndarray
    slice: np.ndarray
    admitted: bool

    @property
    def nbytes(self):
        return sum(x.nbytes for x in vars(self).values() if isinstance(x,np.ndarray))+1


def compile_program(program, dtype=np.float32):
    def z(*shape): return np.zeros(shape, dtype=dtype)
    bank = Bank(z(A,F),z(A,2,7),z(A,2),z(A,2),z(A,2),z(A,2),
                z(A,3),z(A,N),z(A),program is not None)
    if program is None:
        return bank
    if len(program)>A:
        raise ValueError("atom count")
    for a,atom in enumerate(program):
        if atom[0]=="lit":
            v=atom[1]
            if not 1<=len(v)<=8:
                raise ValueError("literal length")
            if not v.isascii():
                bank.admitted=False
                continue
            bank.literal[a,:len(v)] = [ord(c)+1 for c in v]
            continue
        kind,col,left,right,case=atom
        if kind!="slice" or not 0<=col<F or case not in CASES:
            raise ValueError("slice shape")
        bank.slice[a]=1
        bank.field[a,col]=1
        bank.case[a,CASES.index(case)]=1
        for e,(family,n,side) in enumerate((left,right)):
            if family=="abs":
                if not -25<=n<=24 or side!=0:
                    raise ValueError("abs selector")
                bank.absolute[a,e]=1
            else:
                if family not in FAMILIES or not -4<=n<=3 or side not in (0,1):
                    raise ValueError("run selector")
                bank.family[a,e,FAMILIES.index(family)]=1
                bank.start[a,e]=1-side
            bank.reverse[a,e]=n<0
            bank.index[a,e]=n if n>=0 else -n-1
    return bank


def encode(rows):
    # Encode only symbols and a present-field mask. Unsupported rows are held.
    codes=np.zeros((len(rows),F,N),dtype=np.uint8)
    fields=np.zeros((len(rows),F),dtype=np.float32)
    admitted=np.ones(len(rows),dtype=bool)
    for b,row in enumerate(rows):
        if not 1<=len(row)<=F or any(len(s)>N or not s.isascii() for s in row):
            admitted[b]=False
            continue
        for f,s in enumerate(row):
            fields[b,f]=1
            codes[b,f,:len(s)]=[ord(c)+1 for c in s]
    return codes,fields,admitted


def eq(a,b):
    return np.clip(1-np.abs(a-b),0,1)


def forward(table,bank,codes,fields,admitted):
    dtype=table.dtype
    # Weight-addressed observations, not host-computed token boundaries.
    obs=table[codes]
    selected=np.einsum("bftc,af->batc",obs,bank.field)
    classes=np.einsum("batc,aec->bate",selected[...,:7],bank.family)
    classes=np.pad(classes,((0,0),(0,0),(1,1),(0,0)))
    present=fields.astype(dtype)@bank.field.T
    lens=np.sum(selected[...,7]!=0,axis=2,dtype=dtype)[...,None]
    shape=(len(codes),A,2)
    left_count=np.zeros(shape,dtype=dtype)
    right_count=np.zeros_like(left_count)
    pos=np.zeros_like(left_count)
    hits=np.zeros_like(left_count)
    reverse=bank.reverse
    absolute=bank.absolute
    for t in range(N+1):
        r=N-t
        # Same arithmetic each step, two scan directions. Count selected edges,
        # select zero-based ordinal, then accumulate coordinate and match count.
        dl=classes[:,:,t+1,:]-classes[:,:,t,:]
        dr=classes[:,:,r+1,:]-classes[:,:,r,:]
        el=np.clip(dl,0,1)*bank.start+np.clip(-dl,0,1)*(1-bank.start)
        er=np.clip(dr,0,1)*bank.start+np.clip(-dr,0,1)*(1-bank.start)
        lh=el*eq(left_count,bank.index)
        rh=er*eq(right_count,bank.index)
        left_count+=el
        right_count+=er
        h=(lh*(1-reverse))*(1-absolute)
        j=rh*reverse*(1-absolute)
        # Absolute boundaries measured from start/end, but never beyond length.
        h+=absolute*(1-reverse)*eq(t,bank.index)*(t<=lens)
        j+=absolute*reverse*eq(r,lens-bank.index)*(r<=lens)
        hits+=h+j
        pos+=h*t+j*r
    valid=(hits==1).all(axis=-1)&(pos[...,0]<=pos[...,1])&(present==1)
    row_ok=admitted & bank.admitted & np.all(valid | (bank.slice==0),axis=1)
    coordinates=np.arange(N,dtype=dtype)[None,None,:]
    copy_mask=(coordinates>=pos[...,0,None])&(coordinates<pos[...,1,None])
    copy_mask=copy_mask*bank.slice[None,:,None]
    case_codes=np.einsum("batc,ac->bat",selected[...,7:],bank.case)
    emitted=case_codes*copy_mask+bank.literal
    # Padding code 0 is removed; codepoint 0 is represented by 1.
    # Mutated or unadmitted program/row must not silently publish.
    emitted=emitted*row_ok[:,None,None]
    outputs=["".join(chr(int(c)-1) for c in row.flat if c) if ok else None
             for row,ok in zip(emitted,row_ok)]
    # Independently auditable post-scan boundary state, None for a missing edge.
    states=[]
    for b in range(len(codes)):
        states.append([[int(pos[b,a,e]) if hits[b,a,e]==1 else None for e in range(2)]
                       if bank.slice[a] and admitted[b] and present[b,a]==1 else None
                       for a in range(A)])
    return outputs,states
