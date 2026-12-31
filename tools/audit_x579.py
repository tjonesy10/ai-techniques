"""Recount token IDs, independently replay the pinned reviewed serialization."""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
from tools.x578_eos import PIN
from tools.x579_tokenizer import inputs

PATHS = ("raw", "default", "fixed")
ALL = PATHS + ("raw_special","default_special")

def audit(rows, prior, expected):
    ids = [r["id"] for r in rows]
    if ids != list(expected) or len(ids) != len(set(ids)):
        raise ValueError("cohort identity")
    mismatch = { "default": [], "fixed": [], "special": [], "prior": []}
    for row in rows:
        label = row["id"]
        parts = row["segments"]
        exp = expected[label]
        if len(parts)!=len(exp["parts"]):
            raise ValueError("segment count")
        for i,(seg,s) in enumerate(zip(parts,exp["parts"])):
            if seg["text_sha256"] != hashlib.sha256(s.encode()).hexdigest():
                raise ValueError("text identity")
            for path in ALL:
                v=seg[path]
                if not v or any(type(n) is not int or n<0 or n>=exp["vocab"] for n in v):
                    raise ValueError("token identities")
            if seg["raw"] != seg["default"]:
                mismatch["default"].append([label,i])
            if seg["raw"] != seg["fixed"]:
                mismatch["fixed"].append([label,i])
            if seg["raw_special"] != seg["default_special"]:
                mismatch["special"].append([label,i])
        for path in PATHS:
            flat=[]
            endpoints=[]
            for i,p in enumerate(parts):
                flat+=p[path]
                if 0<i<len(parts)-1:
                    endpoints.append(len(flat)-1)
            if (row[path+"_count"],row[path+"_query"],row[path+"_endpoints"]) != (len(flat),len(flat)-1,endpoints):
                raise ValueError("endpoint arithmetic")
            if path=="default" and (flat,endpoints,len(flat)-1)!=(exp["ids"],exp["positions"],exp["query"]):
                raise ValueError("reviewed runtime replay")
        if label in prior and row["default_count"] != prior[label]:
            mismatch["prior"].append(label)
    return mismatch

def replay(source,repo):
    from transformers import AutoTokenizer
    import tokenizers
    for n in ("config.json","tokenizer_config.json","tokenizer.json","decision1_qwen.py","decision1_system_one.py"):
        if hashlib.sha256((source/n).read_bytes()).hexdigest()!=PIN[n]:
            raise ValueError("source pin")
    # Only the previously reviewed pure formatting/encoding methods are compiled.
    qwen=ast.parse((source/"decision1_qwen.py").read_text())
    sysone=ast.parse((source/"decision1_system_one.py").read_text())
    methods=next(x for x in qwen.body if isinstance(x,ast.ClassDef) and x.name=="QwenRuntime")
    funcs=[x for x in methods.body if isinstance(x,ast.FunctionDef) and x.name in ("segments","encode")]
    helpers=[x for x in sysone.body if isinstance(x,ast.FunctionDef) and x.name in ("canonical_json","content_text")]
    suffix=next(x for x in qwen.body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="SUFFIX" for t in x.targets))
    ns={"json":json}
    # Avoid importing torch or executing other release code.
    import __future__
    exec(compile(ast.Module(body=helpers+[suffix]+funcs,type_ignores=[]),"<reviewed serializer>","exec",flags=__future__.annotations.compiler_flag,dont_inherit=True),ns)
    tok=AutoTokenizer.from_pretrained(str(source),trust_remote_code=False)
    vocab=tokenizers.Tokenizer.from_file(str(source/"tokenizer.json")).get_vocab_size(with_added_tokens=True)
    runtime=SimpleNamespace(tokenizer=tok,choice_null_description="preserve_json_null",max_input_tokens=16384)
    runtime.segments=lambda row:ns["segments"](runtime,row)
    out={}
    for r in inputs(repo):
        row=SimpleNamespace(type="choice",question_id=r["id"],state=r["state"],instructions=r["instructions"],
             candidates=[SimpleNamespace(key=k,description=v) for k,v in r["options"]])
        prefix, options=runtime.segments(row)
        result=ns["encode"](runtime,row,{})
        out[r["id"]]={**result,"parts":[prefix,*options,ns["SUFFIX"]],"vocab":vocab}
    return out

def controls(rows, prior, expected):
    bad=[]
    bad.append(rows[:-1])
    bad.append(rows+[rows[0]])
    x=copy.deepcopy(rows);x[0]["segments"][0]["text_sha256"]="0"*64;bad.append(x)
    x=copy.deepcopy(rows);x[0]["default_endpoints"][0]+=1;bad.append(x)
    x=copy.deepcopy(rows);v=x[0]["segments"][0]["default"];v[0]=(v[0]+1)%expected[x[0]["id"]]["vocab"];bad.append(x)
    rejected=0
    for candidate in bad:
        try:audit(candidate,prior,expected)
        except ValueError:rejected+=1
    return rejected

if __name__=="__main__":
    import time
    p=argparse.ArgumentParser()
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("--results",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();repo=Path(__file__).resolve().parents[1]
    start,cpu=time.perf_counter(),time.process_time()
    expected=replay(a.source,repo)
    prior={r["id"]:r["tokens"] for r in json.loads((repo/"runs/X578-dev-001/results.json").read_text())["records"]}
    receipt=json.loads(a.results.read_text())
    rows=receipt["records"]
    diff=audit(rows,prior,expected)
    rejected=controls(rows,prior,expected)
    a.output.write_text(json.dumps({"rows":len(rows),"segments":sum(len(r["segments"]) for r in rows),
       "mismatches":diff,"mutants_rejected":rejected,"prior_count":len(prior),
       "primary_gate":not(diff["default"] or diff["prior"]),
       "gates":[True,True,True,True,True,rejected>=4],
       "cpu_s":time.process_time()-cpu,"wall_s":time.perf_counter()-start},indent=2)+"\n")
