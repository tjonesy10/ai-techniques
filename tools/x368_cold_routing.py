"""Actual eager/lazy model process comparison. Source payloads remain local."""
from __future__ import annotations
import argparse, hashlib, json, math, resource, statistics, subprocess, sys, time
from pathlib import Path
from tools.x367_livecode_complete_call import load, normalize, outcome
from tools.x359_bounded_python import admission, interpret, literal, strict_eq
from tools.x344_answerability_interface import STATES, BACKENDS
from tools.x354_probability_forecast import restricted_prob
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/"runs/X368-heldout-001"
SALT="x368:"
def sha(x):
    return hashlib.sha256(x.encode() if isinstance(x,str) else x).hexdigest()
def js(x):
    return json.dumps(x,sort_keys=True,indent=2)+"\n"
def typed(text):
    try:return True,literal(text)
    except (ValueError,SyntaxError,TypeError,OverflowError,RecursionError,AttributeError):return False,None
def admitted_value(r):
    c,i,why=normalize(r["code"],r["input"],r["function_name"])
    if c is None or not admission(c):return False,None
    ok,v,steps,reason=interpret(c,i)
    if ok:
        valid,w=typed(repr(v))
        if valid and strict_eq(v,w):return True,v
    return False,None
def prompt(r,options):
    return ("Predict the result of the supplied Python function call. Code (JSON-encoded with escaped newlines): "
        +json.dumps(r["code"],ensure_ascii=True)+". Call: "+json.dumps(r["input"],ensure_ascii=True)
        +". Which output is correct? A) "+json.dumps(options[0],ensure_ascii=True)
        +" B) "+json.dumps(options[1],ensure_ascii=True)+". Answer:")
def prepare(source):
    rows=load(source)
    contests=sorted({r["contest_id"] for r in rows},key=lambda c:sha("x368-contest:"+str(c)))
    held=set(contests[:20]);pool=[]
    for r in rows:
        ok,v=typed(r["output"])
        if r["contest_id"] not in held and ok and len(r["output"])<=250:pool.append((r,v))
    candidates=[]
    for r in rows:
        if r["contest_id"] not in held or len(r["code"])>1000 or len(r["input"])>300 or len(r["output"])>250:continue
        ok,v=typed(r["output"])
        if not ok:continue
        opts=[d for d,w in pool if type(v)==type(w) and not strict_eq(v,w)]
        if not opts:continue
        d=min(opts,key=lambda d:(abs(len(r["output"])-len(d["output"])),sha("x368-distractor:"+r["id"]+":"+d["id"])))
        both=[r["output"],d["output"]]
        if max(len(prompt(r,both)),len(prompt(r,both[::-1])))>2200:continue
        em,_=admitted_value(r)
        candidates.append((r,d,em))
    candidates.sort(key=lambda z:sha(SALT+z[0]["id"]))
    used=set()
    def take(flag,n):
        picks=[]
        for r,d,em in candidates:
            if em==flag and r["question_id"] not in used:
                used.add(r["question_id"]);picks.append((r,d,em))
                if len(picks)==n:return picks
        raise ValueError("insufficient distinct candidates, no substitute")
    groups={"admitted":take(True,6),"mixed":take(True,2)+take(False,4)}
    for name,z in groups.items():z.sort(key=lambda q:sha(SALT+q[0]["id"]))
    def meta(r,d,em):
        vals=[r["output"],d["output"]]
        first=int(sha(SALT+"order:"+r["id"])[0],16)%2
        opts=[vals if o==0 else vals[::-1] for o in (first,1-first)]
        return dict(id_sha256=sha(r["id"]),question_sha256=sha(str(r["question_id"])),contest_sha256=sha(str(r["contest_id"])),
                    distractor_sha256=sha(d["id"]),emitted=em,code_sha256=sha(r["code"]),input_sha256=sha(r["input"]),
                    orders=[first,1-first],option_digests=[[sha(a) for a in q] for q in opts],
                    prompts=[sha(prompt(r,q)) for q in opts])
    manifest=dict(source_rows=479,held_contests=[sha(str(c)) for c in contests[:20]],distractor_contests=[sha(str(c)) for c in contests[20:]],
                  candidates=len(candidates),candidate_emitted=sum(r[2] for r in candidates),
                  mixes={k:[meta(*z) for z in v] for k,v in groups.items()},model_pins={b:list(STATES[b]) for b in BACKENDS})
    return manifest,groups
