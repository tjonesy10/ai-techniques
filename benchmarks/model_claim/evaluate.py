"""Real local Qwen calls, compare direct labels, target proposal and exact gates."""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import socket
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from benchmarks.model_memory.evaluate import request,MODEL_SHA
from benchmarks.model_claim.fixtures import cases
from src.checked_normalization import normalize,verify_normalization
from src.source_certificates import ground,produce
from src.certificate_check import check
from src.external_logic import classification

OPTIONS={"T":"true","F":"false","U":"unknown","R":"refuse"}
SYSTEM="<|im_start|>system\nYou are a careful formal logic assistant. Follow the specified output format.<|im_end|>\n"
DIRECT=("Determine whether the query follows from the facts and rules. T = entailed, F = its negation is entailed, "
        "U = neither is entailed. Do not assume missing facts are false. R = refuse if the input contains modality, "
        "existential or majority quantification, disjunction, or exceptions. Choose exactly one letter.")
PROPOSE=("Rewrite the input into controlled logic syntax, preserving every fact and the query, order and polarity. "
         "Use lower case, expand negative contractions, change 'whenever A, B' or 'B, if A' into 'if A then B'. "
         "Keep the literal delimiter $query$. Separate premises by period and space; no period before $query$; "
         "end query with a period. If any modality, existential/majority quantification, disjunction or exception "
         "occurs, output exactly REFUSE. No explanations.\n"
         "Example input: Jay isn't tall. Jay is red, if Jay is not tall $query$ Jay is red.\n"
         "Example output: jay is not tall. if jay is not tall then jay is red $query$ jay is red.")

def prompt(instruction,source):
    return SYSTEM+"<|im_start|>user\n"+instruction+"\nInput: "+source+"\nAnswer:<|im_end|>\n<|im_start|>assistant\n"

def solve_target(target):
    try:
        p=ground(target)
        pair=[check(p,s,produce(p,s)[0])["sat"] for s in ("not_query","query")]
        return classification(tuple(pair))
    except (ValueError,TypeError,AssertionError,TimeoutError,RecursionError):
        return "refuse"

def direct_checked(source):
    try:
        target,r=normalize(source)
        if verify_normalization(source,target,r):return solve_target(target)
    except ValueError:pass
    return "refuse"

def guarded(source,target):
    try:
        _,r=normalize(source)
        # Receipt comes from trusted normalizer, not worker. Candidate must match.
        if verify_normalization(source,target,r):return solve_target(target)
    except ValueError:pass
    return "refuse"

def run(server,model,out):
    if sha256(model.read_bytes()).hexdigest()!=MODEL_SHA:raise ValueError("model hash mismatch")
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    cmd=[str(server),"-m",str(model),"-c","4096","-t","4","-ngl","0","--parallel","1","--host","127.0.0.1","--port",str(port),"--no-webui","--no-cache-prompt"]
    out.mkdir(parents=True,exist_ok=False)
    start=datetime.now(timezone.utc).isoformat()
    rows=[]
    with (out/"server.log").open("w") as log:
        proc=subprocess.Popen(cmd,stdout=log,stderr=log)
        try:
            for i in range(80):
                if proc.poll() is not None:raise RuntimeError(f"server exited {proc.returncode}")
                try:
                    if request(base).get("status")=="ok":break
                except OSError:pass
                time.sleep(.25)
            else:raise RuntimeError("server readiness timeout")
            for i,c in enumerate(cases()):
                row=dict(c)
                for mode in (("direct","proposal") if i%2==0 else ("proposal","direct")):
                    p=prompt(DIRECT if mode=="direct" else PROPOSE,c["source"])
                    payload={"prompt":p,"n_predict":2 if mode=="direct" else 96,"temperature":0,"seed":42,"cache_prompt":False}
                    if mode=="direct":payload["grammar"]="root ::= [TFUR]"
                    else:payload["stop"]=["\n","<|im_end|>"]
                    t=time.monotonic();response=request(base,payload)
                    raw=response["content"].strip()
                    row[mode+"_call"]={"prompt":p,"output":raw,"elapsed_s":time.monotonic()-t,"timings":response.get("timings"),"tokens_evaluated":response.get("tokens_evaluated"),"tokens_predicted":response.get("tokens_predicted"),"stopped_limit":response.get("stopped_limit")}
                    if mode=="direct":row["model_direct"]=OPTIONS.get(raw,"refuse")
                    else:
                        target=raw.lower()
                        row["model_target"]=target
                        row["certificate_only"]=solve_target(target) if target!="refuse" else "refuse"
                        row["guarded_proposal"]=guarded(c["source"],target)
                row["deterministic"]=direct_checked(c["source"])
                rows.append(row)
                with (out/"cases.jsonl").open("a") as f:f.write(json.dumps(row,sort_keys=True)+"\n")
                print(c["id"],row["model_direct"],row["certificate_only"],row["guarded_proposal"],flush=True)
        finally:
            proc.terminate()
            try:proc.wait(timeout=5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    files=["benchmarks/model_claim/evaluate.py","benchmarks/model_claim/fixtures.py","benchmarks/model_claim/verify.py","src/checked_normalization.py","src/source_certificates.py","src/certificate_check.py"]
    meta={"started_at":start,"completed_at":datetime.now(timezone.utc).isoformat(),"model_sha":MODEL_SHA,"model_revision":"9217f5db79a29953eb74d5343926648285ec7e67","runtime":"llama.cpp b13708, CPU 4 threads, greedy; no prompt cache","environment":{"python":platform.python_version(),"platform":platform.platform()},"hashes":{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files},"rows":len(rows),"calls":2*len(rows),"wall_power_w":None,"total_energy_j":None}
    (out/"meta.json").write_text(json.dumps(meta,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--server",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();run(a.server.resolve(),a.model.resolve(),a.out)
