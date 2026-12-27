"""Compare Rust output with historical Lean digest and arbitrary precision oracle."""
import hashlib
import itertools
import json
import subprocess
import sys
from pathlib import Path
from x399_ledger_audit import check

MAX = 2**64-1
LEAN_SHA = "be8dadd17f59608723d548fa331e0962f6d2e73612099a26ef4409b0d1304a40"

def make_cases(caps, ids, amounts):
    return [(cap,seq) for cap in caps
            for seq in itertools.product(itertools.product(ids,amounts),repeat=3)]

def encode(cases):
    return "".join(f"{cap}|"+",".join(f"{i}:{a}" for i,a in seq)+"\n" for cap,seq in cases).encode()

def oracle(cases):
    output=[]
    counts=dict(fresh=0,retry=0,conflict=0,cap=0,overflow=0)
    for cap, seq in cases:
        ledger={}
        key=",".join(f"{i}:{a}" for i,a in seq)
        for step,(i,a) in enumerate(seq):
            if i in ledger:
                ok=ledger[i]==a
                counts["retry" if ok else "conflict"]+=1
            else:
                candidate=sum(ledger.values())+a
                ok=candidate<=cap
                kind="fresh" if ok else "overflow" if candidate>MAX else "cap"
                counts[kind]+=1
                if ok:
                    ledger[i]=a
            output.append(f"{cap}|{key}|{step}|{str(ok).lower()}|{sum(ledger.values())}|"+
                ",".join(f"{i}:{a}" for i,a in reversed(list(ledger.items())))+"\n")
    return "".join(output).encode(),counts

def sha(b): return hashlib.sha256(b).hexdigest()

def main():
    binary=sys.argv[1]
    cases=make_cases(range(7),range(2),range(1,4))
    boundary=make_cases([0,1,MAX-1,MAX],[0,MAX],[0,1,MAX-1,MAX])
    def launch(c):
        return subprocess.run([binary],input=encode(c),capture_output=True,timeout=60,check=True).stdout
    normal=launch(cases)
    edge=launch(boundary)
    expected,counts=oracle(boundary)
    normal_counts=check(normal.decode().splitlines())
    corrupt={}
    for name,index,value in [("decision",3,"bogus"),("total",4,"999"),("receipt",5,"99:99")]:
        lines=edge.decode().splitlines(True)
        f=lines[len(lines)//2].rstrip("\n").split("|")
        f[index]=value
        lines[len(lines)//2]="|".join(f)+"\n"
        corrupt[name]="".join(lines).encode()!=expected
    invalid=[]
    for b in [b"-1|0:0\n",b"18446744073709551616|0:0\n",b"1|0:18446744073709551616\n",b"1|0:-1\n",b"1|0:\n",b"1|oops\n"]:
        p=subprocess.run([binary],input=b,capture_output=True,timeout=60)
        invalid.append(p.returncode==2 and not p.stdout)
    result=dict(normal_transitions=len(normal.splitlines()),boundary_transitions=len(edge.splitlines()),
      normal_counts=normal_counts,boundary_counts=counts,normal_sha256=sha(normal),expected_lean_sha256=LEAN_SHA,
      boundary_sha256=sha(edge),boundary_oracle_sha256=sha(expected),corruptions=corrupt,invalid_input=invalid,
      gates=dict(lean_digest=sha(normal)==LEAN_SHA,normal_independent=len(normal.splitlines())==4536,
        boundary_exact=edge==expected and len(edge.splitlines())==6144 and counts["overflow"]>0,
        corruptions=all(corrupt.values()),invalid_input=all(invalid)))
    print(json.dumps(result,sort_keys=True,indent=2))
    assert all(result["gates"].values())
if __name__=="__main__": main()
