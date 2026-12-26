"""Source-only bounded read-tool candidate enumeration on disjoint BFCL dialogues."""
import argparse
import collections
import hashlib
import itertools
import json
import re
import time
from pathlib import Path
from tools.x319_bfcl_filesystem_replay import FlatFS, READ, Unsupported, digest, load_reference, parse_call, pinned, reference_snapshot
from tools.x320_bfcl_state_conditioned import SALT as PRIOR_SALT, select as prior_select

CUES = {
 "pwd": ("current directory path","working directory path","where am i","absolute path","present working directory"),
 "ls": ("list","file name","filename","directory content","hidden","system order","files in","contents of this directory"),
 "cat": ("contents","content","display","read","reveal","show","open","view"),
 "find": ("find","locate","search","every","all files","file name","filename","directory tree","recursively"),
 "wc": ("count","number of","tally","how many","word count","characters","lines","words"),
 "sort": ("sort","alphabetical","ascending","descending","order"),
 "grep": ("lines featuring","lines containing","lines with","mention","matching","term","pattern","occurrences","search within","fish out"),
 "du": ("disk usage","disk space","size of","human-readable","storage","space occupied"),
 "tail": ("last","end of","bottom","final lines","recent entries","tail"),
 "diff": ("compare","differences","difference","changes between","contrast","line by line"),
}
FILE=re.compile(r"(?<![\w.])[\w.-]+\.[A-Za-z0-9]{1,8}(?![\w.])")
QUOTE=re.compile(r"""['"“‘`]([^'"”’`\n]{1,100})['"”’`]""")
NUM=re.compile(r"\b(\d{1,3})\s+(?:lines|entries|rows)\b",re.I)
SALT="x322-fresh-read-candidate-v1:"

def words(s):
    return set(re.findall(r"[a-z0-9]+",s.casefold()))
def hits(s, cue):
    return bool(re.search(r"(?<!\w)"+re.escape(cue)+r"(?!\w)", s.casefold()))
def uniq(seq):
    return list(dict.fromkeys(seq))

def pool(source):
    cls,directory=load_reference(source)
    qs=[json.loads(x) for x in pinned(source,"base.json").splitlines()]
    gold={x["id"]:x["ground_truth"] for x in map(json.loads,pinned(source,"base-answers.json").splitlines())}
    prior={c["id"] for c in prior_select(source)[0]}
    cases=[]
    for q in qs:
        ident=q["id"]
        if ident in prior or "GorillaFileSystem" not in q["involved_classes"]:continue
        initial=q["initial_config"]["GorillaFileSystem"]
        ref=cls();ref._load_scenario(initial);flat=FlatFS(initial)
        stop=False;options=[]
        for turn,calls in enumerate(gold[ident]):
            if stop:break
            for raw in calls:
                try:
                    name,args=parse_call(raw,cls)
                    if turn>0 and len(calls)==1 and name in READ:
                        texts=q["question"][:turn+1]
                        if all(len(t)==1 and t[0]["role"]=="user" and isinstance(t[0]["content"],str) for t in texts):
                            usr=[" ".join(t[0]["content"].split()) for t in texts]
                            files=[k for k in flat.children(flat.cwd) if flat.nodes[flat.cwd+(k,)] is not None]
                            options.append({"id":ident,"turn":turn,"history":usr[:-1],"task":usr[-1],"files":files,
                                            "state":flat.snapshot(),"gold":(name,args)})
                    predicted=flat.operation(name,args);expected=getattr(ref,name)(**args)
                    assert predicted==expected and flat.snapshot()==reference_snapshot(ref,directory)
                except (Unsupported,AttributeError,TypeError,SyntaxError):stop=True;break
        if options:
            cases.append(min(options,key=lambda c:hashlib.sha256((SALT+ident+":"+str(c["turn"])).encode()).hexdigest()))
    return sorted(cases,key=lambda c:hashlib.sha256((SALT+c["id"]).encode()).hexdigest())

def candidates(task,history,files):
    prior=" ".join(history)
    quoted=QUOTE.findall(task)
    names=uniq([m.group() for m in FILE.finditer(task)]+[x for x in quoted if x in files]+
               [x for x in files if hits(task,x)]+[x for x in files if hits(prior,x)]+files+
               [m.group() for m in FILE.finditer(prior)])[:8]
    patterns=uniq([x for x in quoted if x not in names]+
                 re.findall(r"(?:term|word|pattern|substring|containing|featuring|called|named)\s+([\w-]{1,50})",task,re.I))[:4]
    # Unspecified search pattern is not invented; find with no name is allowed.
    paths=uniq(["."]+[x for x in quoted if "/" in x and x not in names])[:3]
    numbers=uniq([int(x) for x in NUM.findall(task)]+[10])[:4]
    result=[("pwd",{}),("ls",{"a":False}),("ls",{"a":True}),("du",{"human_readable":False}),("du",{"human_readable":True})]
    for path in paths:
        for n in [None]+patterns:result.append(("find",{"path":path,"name":n}))
    for f in names:
        result.extend([("cat",{"file_name":f}),("sort",{"file_name":f})])
        result.extend(("wc",{"file_name":f,"mode":x}) for x in "lwc")
        result.extend(("tail",{"file_name":f,"lines":x}) for x in numbers)
        result.extend(("grep",{"file_name":f,"pattern":x}) for x in patterns)
    for f,g in itertools.permutations(names,2):
        result.append(("diff",{"file_name1":f,"file_name2":g}))
    assert len(result)<300
    return result

def base_score(action,task):
    name,args=action
    return len(words(task)&words(name+" "+" ".join(str(x) for x in args.values() if x is not None)))

def cue_score(action,task,history,files):
    name,args=action;prior=" ".join(history)
    matched=[cue for cue in CUES[name] if hits(task,cue)]
    val=5*sum(len(cue.split()) for cue in matched)
    # Prefer current explicit names, then state's known files, then previous request mentions.
    for k,x in args.items():
        if k.startswith("file_name"):
            val+=9*hits(task,x)+3*(x in files)+2*hits(prior,x)
        elif k in ("name","pattern") and x is not None:
            val+=5*hits(task,x)
    if name=="wc":
        mode=args["mode"];units={"l":("line","lines"),"w":("word","words"),"c":("character","characters","letters")}
        val+=7*any(hits(task,x) for x in units[mode])
    if name=="tail":
        val+=7*(args["lines"] in [int(x) for x in NUM.findall(task)])+1*(args["lines"]==10)
    if name=="ls":
        hide=any(hits(task,x) for x in ("don't list out hidden files","exclude hidden","without hidden","non-hidden","no hidden","not hidden"))
        show=hits(task,"hidden") and not hide
        val+=5*(args["a"]==show)
    if name=="du":val+=6*(args["human_readable"]==any(hits(task,x) for x in ("human-readable","human readable","readable","kb","mb")))
    if name=="find":
        val+=2*(args["path"]==".")
        val+=3*(args["name"] is not None and hits(task,args["name"]))
    if name=="diff":
        a,b=args["file_name1"],args["file_name2"]
        val+=3*(hits(task,a) and hits(task,b) and task.casefold().find(a.casefold())<task.casefold().find(b.casefold()))
    return val

def rank(c):
    task,history,files=c["task"],c["history"],c["files"]
    options=candidates(task,history,files)
    # Stable ties retain enumeration order, not gold.
    base=sorted(options,key=lambda a:-base_score(a,task))
    cue=sorted(options,key=lambda a:-cue_score(a,task,history,files))
    return base,cue

def evaluate(source,out,audit=False):
    cases=pool(source); assert len(cases)==18
    rows=[];counts={m:collections.Counter() for m in ("lexical","cue")}
    times=collections.Counter()
    for c in cases:
        t=time.process_time()
        base,cue=rank(c)
        times["candidate_and_rank_cpu_s"]+=time.process_time()-t
        gold=c["gold"]
        # Primary exact action identity. All options are source-only; no candidate executed.
        row={"id":c["id"],"turn":c["turn"],"gold_digest":digest(gold),"task_digest":digest(c["task"]),
             "state_projection_digest":digest(c["files"]),"candidate_count":len(base),"coverage":gold in base}
        for m,opts in (("lexical",base),("cue",cue)):
            counter=counts[m];counter["n"]+=1;counter["cover"]+=gold in opts
            for k in (1,4,8):
                hit=gold in opts[:k];counter[f"top{k}"]+=hit
                row[f"{m}_top{k}"]=hit
            row[m+"_digests"]=[digest(o) for o in opts[:8]]
        rows.append(row)
    b,s=counts["lexical"],counts["cue"]
    gates={"coverage":s["cover"]>=12,"minimum_top4":s["top4"]>=10,
           "top4_gain":s["top4"]>=b["top4"]+3,"top1_no_regression":s["top1"]>=b["top1"]}
    report={"counts":{k:dict(v) for k,v in counts.items()},"gates":gates,"timing":dict(times)}
    out.mkdir(parents=True,exist_ok=True)
    if audit:
        before=[json.loads(x) for x in (out/"rows.jsonl").read_text().splitlines()]
        prev=json.loads((out/"report.json").read_text())
        assert rows==before and all(report[k]==prev[k] for k in ("counts","gates"))
        # Check rank counts using hashed identity rather than tuple membership.
        for row in rows:
            for m in ("lexical","cue"):
                for k in (1,4,8): assert row[f"{m}_top{k}"]==(row["gold_digest"] in row[m+"_digests"][:k])
        (out/"audit.json").write_text(json.dumps({"verified_cases":len(rows),"verified_topk_decisions":len(rows)*6,"alternate_hash_membership":True},indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();evaluate(a.source,a.output,a.audit)
