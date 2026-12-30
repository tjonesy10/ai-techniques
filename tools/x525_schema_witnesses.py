"""Bounded external schema witnesses; source data only, no upstream code."""
import copy
import datetime
import hashlib
import itertools
import json
from collections import Counter
from importlib.metadata import version
from pathlib import Path
import sys
import time

SOURCE = {
    "if-then-else": "f4eeac98803b521e1a9687f961e29180c85976bbb439cf7ea59a47a1d828f9c9",
    "dependentRequired": "f63e9ec1f55d75c6f18c1edc79205f32d8bd1d88de412f086bfde21579cc6e7e",
    "dependentSchemas": "bdaba8024ec14f532e4999a6f8e40f3d93d32294e59d9a11cff3f6487baaaf3b",
}
SCALARS = [None,False,True,-100,-11,-10,-1,0,1,2,3,"","x","then","else","yes","other","longer",[],{}]
DEPENDENCIES = ("dependentRequired", "dependentSchemas")
SUPPORTED = {"const","exclusiveMaximum","minimum","multipleOf","maxLength","minProperties",
             "type","required","properties","additionalProperties","allOf","if","then","else","not",*DEPENDENCIES}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",",":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def equal(a,b):
    if type(a) is bool or type(b) is bool:
        return type(a) is type(b) and a == b
    return a == b


def accepts(s,x):
    if type(s) is bool:
        return s
    if not isinstance(s,dict) or s.keys()-SUPPORTED:
        raise ValueError(f"unsupported schema: {s!r}")
    numeric=type(x) in (int,float)
    if "const" in s and not equal(s["const"],x): return False
    if "type" in s:
        if s["type"] != "integer": raise ValueError("unsupported type")
        if not numeric or x != int(x): return False
    if numeric:
        if "exclusiveMaximum" in s and x >= s["exclusiveMaximum"]: return False
        if "minimum" in s and x < s["minimum"]: return False
        if "multipleOf" in s and x % s["multipleOf"]: return False
    if isinstance(x,str) and "maxLength" in s and len(x)>s["maxLength"]: return False
    if isinstance(x,dict):
        if len(x)<s.get("minProperties",0): return False
        if any(k not in x for k in s.get("required",[])): return False
        props=s.get("properties",{})
        if any(not accepts(v,x[k]) for k,v in props.items() if k in x): return False
        if any(not accepts(s.get("additionalProperties",True),v) for k,v in x.items() if k not in props): return False
        if any(k in x and not all(d in x for d in ds) for k,ds in s.get("dependentRequired",{}).items()): return False
        if any(k in x and not accepts(v,x) for k,v in s.get("dependentSchemas",{}).items()): return False
    if any(not accepts(v,x) for v in s.get("allOf",[])): return False
    if "not" in s and accepts(s["not"],x): return False
    if "if" in s and not accepts(s.get("then" if accepts(s["if"],x) else "else",True),x): return False
    return True


def keys(s):
    if type(s) is bool: return set()
    out=set(s.get("required",[]))|set(s.get("properties",{}))
    for k,v in s.get("properties",{}).items(): out |= keys(v)
    for k,ds in s.get("dependentRequired",{}).items(): out |= {k,*ds}
    for k,v in s.get("dependentSchemas",{}).items(): out |= {k}|keys(v)
    for k in ("if","then","else","not"):
        if k in s: out |= keys(s[k])
    for v in s.get("allOf",[]): out |= keys(v)
    return out


def domain(s,tests):
    names=sorted(keys(s)|{"__extra__"})
    if len(names)>5: raise ValueError("domain exceeds freeze")
    absent=object()
    values=[*SCALARS,*(t["data"] for t in tests)]
    values.extend({k:v for k,v in zip(names,row) if v is not absent}
                  for row in itertools.product([absent,None,0,1,"x"],repeat=len(names)))
    return [json.loads(v) for v in sorted({canonical(v) for v in values})]


def proposals(s):
    yield "unchanged",s
    for k in s: yield "remove:"+k,{a:b for a,b in s.items() if a!=k}
    if "if" in s: yield "invert:if",dict(s,**{"if":{"not":s["if"]}})
    if "then" in s and "else" in s: yield "swap:branches",dict(s,then=s["else"],**{"else":s["then"]})
    for k in DEPENDENCIES:
        if s.get(k):
            first=next(iter(s[k]))
            for op in ("remove","replace"):
                d=copy.deepcopy(s)
                value=d[k].pop(first)
                if op=="replace": d[k]["__extra__"]=value
                yield f"{op}:{k}:first",d


def receipt(file_hash,index,candidate,witnesses):
    body=dict(file_hash=file_hash,group=index,candidate=digest(candidate),witnesses=witnesses)
    return dict(body,digest=digest(body))


def groups(source):
    for name,sha in SOURCE.items():
        raw=(source/"validation/tests"/(name+".json")).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha: raise ValueError("source hash mismatch")
        for i,g in enumerate(json.loads(raw)["tests"]):
            if name=="if-then-else" or g["compatibility"]=="2019":
                yield name,sha,i,g


def run(source,reverse=False):
    from jsonschema import Draft202012Validator
    if version("jsonschema")!="4.26.0": raise ValueError("wrong reference version")
    start=time.perf_counter()
    c=Counter()
    reference_cpu=custom_cpu=0.
    rows=[]
    gs=list(groups(source))
    for name,sha,index,g in gs[::-1] if reverse else gs:
        s,tests=g["schema"],g["tests"]
        vals=domain(s,tests)
        c["groups"]+=1
        c["domain_rows"]+=len(vals)
        ref=Draft202012Validator(s)
        for t in tests:
            c["labels"]+=1
            c["label_matches"]+=ref.is_valid(t["data"])==accepts(s,t["data"])==t["valid"]
        gold=[ref.is_valid(x) for x in vals]
        # Python equality conflates booleans and integers; use canonical mapping.
        ix={canonical(v):i for i,v in enumerate(vals)}
        official=[ix[canonical(t["data"])] for t in tests]
        ps=list(proposals(s))
        for label,p in ps[::-1] if reverse else ps:
            c["candidates"]+=1
            t=time.process_time()
            actual=[accepts(p,x) for x in vals]
            custom_cpu+=time.process_time()-t
            t=time.process_time()
            other=Draft202012Validator(p)
            expected=[other.is_valid(x) for x in vals]
            reference_cpu+=time.process_time()-t
            c["verdicts"]+=len(vals)
            c["verdict_matches"]+=sum(a==b for a,b in zip(actual,expected))
            missing=next((i for i,(a,b) in enumerate(zip(gold,actual)) if a and not b),None)
            extra=next((i for i,(a,b) in enumerate(zip(gold,actual)) if not a and b),None)
            if missing is extra is None: c["equivalent_in_domain"]+=1
            else:
                c["unequal"]+=1
                c["official_escapes"]+=all(actual[i]==gold[i] for i in official)
                c["positive_only_escapes"]+=missing is None
            for direction,w in (("missing",missing),("extra",extra)):
                if w is not None:
                    c[direction+"_witnesses"]+=1
                    c["witnesses"]+=1
                    c["valid_witnesses"]+=(ref.is_valid(vals[w]) and not other.is_valid(vals[w])) if direction=="missing" else (not ref.is_valid(vals[w]) and other.is_valid(vals[w]))
            witness=[missing,extra]
            rec=receipt(sha,index,p,witness)
            for field,value in (("file_hash","0"*64),("candidate","0"*64),("witnesses",[len(vals),None])):
                body={a:b for a,b in rec.items() if a!="digest"}
                body[field]=value
                mutated=dict(body,digest=digest(body))
                c["mutants_held"]+=mutated!=receipt(sha,index,p,witness)
            rows.append([name,index,label,witness,digest(actual)])
    gates=[c["groups"]==24 and c["labels"]==c["label_matches"],c["verdicts"]==c["verdict_matches"],
           c["official_escapes"]>0 and c["missing_witnesses"]>0 and c["extra_witnesses"]>0,
           c["witnesses"]==c["valid_witnesses"],c["mutants_held"]==3*c["candidates"]]
    return dict(counts=dict(c),gates=gates,digest=digest(sorted(rows)),custom_cpu=custom_cpu,
                reference_cpu=reference_cpu,wall=time.perf_counter()-start)


if __name__=="__main__":
    start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    a,b=[run(Path(sys.argv[1]),r) for r in (False,True)]
    result=dict(started_at=start,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                replays=[a,b],gates=[x and y for x,y in zip(a["gates"],b["gates"])]+[a["digest"]==b["digest"] and a["counts"]==b["counts"]])
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
