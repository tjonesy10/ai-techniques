"""Actual full unittest failure prioritization; disposable worktree, synthetic mutations only."""
import argparse
import ast
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile
import time
import unittest

BASE="beb5d90cc08c4c441a83dd2a0430ee6f00654141"
EDITS=(
 ("src/retraction.py",'reverse=True','reverse=False','summarize'),
 ("src/proof_depth.py",'depth+=1','depth+=2','profile'),
 ("src/reasoning.py",'else all(premises)','else any(premises)','closure'),
 ("src/memory.py",'"evidence": list(evidence)','"evidence": []','answer'),
 ("src/plan_repair.py",'else a.pre|(req-a.add)','else (req-a.add)','requirements'),
 ("data/preregistration_corrections.jsonl",None,None,None),
)

def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def dg(x):return sha(canon(x).encode())
def cost():
    c=resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time()+c.ru_utime+c.ru_stime

def py_files(root):
    listed=subprocess.check_output(["git","-C",str(root),"ls-files","-z","src","tools","tests","benchmarks","runtime"]).decode().split("\0")
    return sorted(p for p in listed if p.endswith(".py") and (root/p).is_file())

def mod(path):
    p=path[:-3]
    return (p[:-9] if p.endswith("/__init__") else p).replace("/",".")

def declare(raw):
    names=set()
    for n in ast.walk(ast.parse(raw)):
        if isinstance(n,ast.Import):names.update(a.name for a in n.names)
        elif isinstance(n,ast.ImportFrom) and not n.level and n.module:
            names.add(n.module);names.update(n.module+"."+a.name for a in n.names if a.name!="*")
    return sorted(names)

def graph(root,files,cache):
    declarations={};manifest={};misses=0
    for p in files:
        b=(root/p).read_bytes();h=sha(b)
        m=mod(p)
        if m in manifest:raise ValueError("duplicate module")
        manifest[m]=h
        if h not in cache:cache[h]=declare(b);misses+=1
        declarations[m]=cache[h]
    g={m:sorted(set(d).intersection(manifest)) for m,d in declarations.items()}
    return g,manifest,misses

def affected(g,target):
    if target not in g:return []
    reverse=defaultdict(set)
    for src,targets in g.items():
        for other in targets:reverse[other].add(src)
    seen={target};todo=[target]
    while todo:
        for s in reverse[todo.pop()]:
            if s not in seen:seen.add(s);todo.append(s)
    seen.remove(target)
    ref=[]
    for s in sorted(g):
        if s==target:continue
        visited=set();todo=[s]
        while todo:
            x=todo.pop()
            if x in visited:continue
            visited.add(x);todo.extend(g[x])
        if target in visited:ref.append(s)
    assert sorted(seen)==ref
    return sorted(seen)

def ranks(root,files,edit,impacted=None):
    p,_,_,symbol=edit;target=mod(p) if p.endswith(".py") else ""
    stem=Path(p).stem
    output=[]
    for path in files:
        if not path.startswith("tests/test_"):continue
        name=Path(path).stem
        t=(root/path).read_text(encoding="utf-8")
        direct=name=="test_"+stem
        match=p in t or (target and re.search(r"(?<![\w.])"+re.escape(target)+r"(?![\w.])",t))
        sym=symbol and re.search(r"\b"+re.escape(symbol)+r"\b",t)
        impact=impacted is not None and mod(path) in impacted
        output.append((not direct,not bool(match),not impact,not bool(sym),path))
    return [Path(row[-1]).stem for row in sorted(output)]

def flatten(suite):
    for c in suite:
        if isinstance(c,unittest.TestSuite):yield from flatten(c)
        else:yield c

class Result(unittest.TestResult):
    def __init__(self,start):
        super().__init__();self.start=start;self.first=None;self.rank=None;self.ids=[]
    def startTest(self,test):
        super().startTest(test);self.ids.append(test.id())
    def mark(self):
        if self.first is None:self.first=time.perf_counter()-self.start;self.rank=self.testsRun
    def addFailure(self,test,err):
        self.mark();super().addFailure(test,err)
    def addError(self,test,err):
        self.mark();super().addError(test,err)
    def addSubTest(self,test,subtest,err):
        if err:self.mark()
        super().addSubTest(test,subtest,err)

def child(root,rank_path,out,start):
    sys.path.insert(0,str(root))
    os.chdir(root)
    ranks=json.loads(rank_path.read_text())
    suite=unittest.defaultTestLoader.discover("tests")
    tests=list(flatten(suite))
    pos={m:i for i,m in enumerate(ranks)}
    ordered=sorted(tests,key=lambda t:pos.get(t.__class__.__module__,len(pos)))
    result=Result(start);unittest.TestSuite(ordered).run(result)
    rec=dict(total=result.testsRun,ids=sorted(result.ids),failures=sorted(t.id() for t,_ in result.failures),
             errors=sorted(t.id() for t,_ in result.errors),skips=sorted(t.id() for t,_ in result.skipped),
             first_seconds=result.first,first_rank=result.rank,child_full_seconds=time.perf_counter()-start)
    out.write_text(json.dumps(rec))

def run(root,order,temp,tag):
    rp=temp/(tag+"-rank.json");op=temp/(tag+"-out.json")
    rp.write_text(json.dumps(order))
    exe=Path(__file__).resolve()
    t,c=time.perf_counter(),cost()
    cp=subprocess.run([sys.executable,str(exe),"child",str(root),str(rp),str(op),str(t)],
                      cwd=root,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120)
    if cp.returncode:raise RuntimeError(cp.stderr.decode(errors="replace")[-3000:])
    r=json.loads(op.read_text());r["full_wall"]=time.perf_counter()-t;r["cpu"]=cost()-c
    return r

def mutate(raw,old,new):
    if old is None:
        x=json.loads(raw)
        assert len(x["historical_hash"])==64
        x["historical_hash"]="0"*64
        return (json.dumps(x)+"\n").encode()
    assert raw.count(old.encode())==1
    return raw.replace(old.encode(),new.encode())

def main():
    if sys.argv[1]=="child":
        _,_,root,rp,op,start=sys.argv
        child(Path(root),Path(rp),Path(op),float(start));return
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("output",type=Path);args=p.parse_args()
    repo=args.repo.resolve()
    with tempfile.TemporaryDirectory() as d:
        temp=Path(d);root=temp/"pinned"
        subprocess.run(["git","-C",str(repo),"worktree","add","--detach",str(root),BASE],check=True,stdout=subprocess.DEVNULL)
        try:
            files=py_files(root)
            baseline=run(root,[],temp,"green")
            assert baseline["total"]==554 and len(baseline["skips"])==1 and not baseline["failures"] and not baseline["errors"]
            cache={}
            t,c=time.perf_counter(),cost();g,man,n=graph(root,files,cache);cold=time.perf_counter()-t;coldcpu=cost()-c
            rows=[]
            for i,edit in enumerate(EDITS):
                path=root/edit[0];old=path.read_bytes();new=mutate(old,edit[1],edit[2])
                path.write_bytes(new)
                try:
                    arms={}
                    for arm in (("baseline","graph") if i%2==0 else ("graph","baseline")):
                        t,c=time.perf_counter(),cost()
                        if arm=="graph":
                            g,man,misses=graph(root,files,cache)
                            target=mod(edit[0]) if edit[0].endswith(".py") else ""
                            impact=affected(g,target)
                            receipt={"base":BASE,"source_manifest":dg(man),"changed_file":edit[0],
                                     "changed_sha":sha(new),"graph":dg(g),"impact":impact}
                        else:impact=None;misses=0;receipt=None
                        order=ranks(root,files,edit,impact)
                        prep=time.perf_counter()-t;prepcpu=cost()-c
                        rec=run(root,order,temp,f"{i}-{arm}")
                        rec.update(prep_wall=prep,prep_cpu=prepcpu,parse_misses=misses,receipt=receipt,order=order)
                        arms[arm]=rec
                    assert arms["baseline"]["ids"]==arms["graph"]["ids"]==baseline["ids"]
                    rows.append(dict(edit=edit[0],old_sha=sha(old),new_sha=sha(new),arms=arms))
                finally:
                    path.write_bytes(old)
                    assert sha(path.read_bytes())==sha(old)
            assert not subprocess.check_output(["git","-C",str(root),"status","--porcelain","--untracked-files=no"]).strip()
        finally:subprocess.run(["git","-C",str(repo),"worktree","remove","--force",str(root)],check=True)
    detected=[];wins=0;all_equal=True
    for row in rows:
        b,g=row["arms"]["baseline"],row["arms"]["graph"]
        all_equal &= all(b[k]==g[k] for k in ("ids","failures","errors","skips")) and b["skips"]==baseline["skips"]
        if b["first_seconds"] is not None and g["first_seconds"] is not None:
            first_b=b["first_seconds"]+b["prep_wall"]
            first_g=g["first_seconds"]+g["prep_wall"]+cold/len(EDITS)
            row["first_end_to_end"]={"baseline":first_b,"graph":first_g}
            detected.append((first_b,first_g));wins+=first_g<first_b
    bfull=sum(r["arms"]["baseline"]["full_wall"]+r["arms"]["baseline"]["prep_wall"] for r in rows)
    gfull=cold+sum(r["arms"]["graph"]["full_wall"]+r["arms"]["graph"]["prep_wall"] for r in rows)
    gates=[True,all_equal,len(detected)>=5 and "first_end_to_end" in rows[-1],
           wins>=4 and sum(g for b,g in detected)<=0.8*sum(b for b,g in detected),
           all(g<=2*b for b,g in detected) and gfull<=1.2*bfull]
    for row in rows:
        for arm in row["arms"].values():arm["ids_digest"]=dg(arm.pop("ids"))
    baseline["ids_digest"]=dg(baseline.pop("ids"))
    out=dict(base=BASE,files=len(files),cold_wall=cold,cold_cpu=coldcpu,cold_parses=n,green=baseline,rows=rows,
             detected=len(detected),wins=wins,sum_first_baseline=sum(b for b,g in detected),sum_first_graph=sum(g for b,g in detected),
             full_baseline=bfull,full_graph=gfull,gates=gates)
    args.output.write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k not in ("rows","green")},indent=2))

if __name__=="__main__":main()
