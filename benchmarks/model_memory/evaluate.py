"""Same-model development comparison: raw, structured, coarse annotations.
No model downloads; pin model and runtime separately. Local server is temporary.
"""
import argparse
from datetime import datetime,timezone
from hashlib import sha256
import itertools
import json
from pathlib import Path
import platform
import random
import socket
import subprocess
import sys
import time
import urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from benchmarks.retraction.fixtures import cases
from src.retraction import coarse

MODES=("raw","structured","coarse")
MODEL_SHA="74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True)
def answer(status,value=None,evidence=()):
    return {"status":status,"value":value,"evidence":sorted(evidence)}

def visible(case):
    q=case["query"]
    if q["key"] not in q["allowed_keys"]:return "denied",[]
    seen=[e for e in case["events"] if e["key"]==q["key"] and e["observed_at"]<=q["known_through"]]
    if any(e["op"]=="withhold" for e in seen):return "withheld",[]
    rows=sorted([e for e in seen if e["effective_at"]<=q["as_of"]],key=lambda e:(e["effective_at"],e["id"]))
    return "allowed",rows

def options(rows,seed):
    out=[answer(s) for s in ("unknown","denied","withheld")]
    sets=[e for e in rows if e["op"]=="set"]
    for t in {e["effective_at"] for e in sets}:
        group=[e for e in sets if e["effective_at"]==t]
        for n in range(1,len(group)+1):
            for subset in itertools.combinations(group,n):
                values={canonical(e["value"]) for e in subset}
                status="known" if len(values)==1 else "conflict"
                out.append(answer(status,subset[0]["value"] if status=="known" else None,[e["id"] for e in subset]))
    out=sorted({canonical(x):x for x in out}.values(),key=canonical)
    random.Random(seed).shuffle(out)
    if len(out)>26:raise ValueError("too many options")
    return dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ",out))

def describe(mode,rows):
    dead={e["target"] for e in rows if e["op"]=="retract"}
    lines=[]
    for e in rows:
        payload=e.get("value") if e["op"]=="set" else e.get("target")
        if mode=="raw":
            lines.append(f"At effective time {e['effective_at']}, observed at {e['observed_at']}, event {e['id']} performed {e['op']} with {canonical(payload)}.")
        else:
            flag="unclassified"
            if mode=="coarse":flag=("retracted" if e["id"] in dead else "live") if e["op"]=="set" else "control"
            lines.append(canonical({"id":e["id"],"time":e["effective_at"],"observed":e["observed_at"],
                                    "op":e["op"],"item":payload,"state":flag}))
    return "\n".join(lines) or "(no visible events)"

def prompt(case,mode,access,rows,opts):
    q=case["query"]
    body=("Choose the single correct answer including source evidence IDs. A set establishes a value at its effective time. A retract cancels only its target set. "
          "Use only live sets. Latest means greatest effective time with live sets; prior means the next lower distinct time. "
          "If same-time live sets have different typed values, answer conflict with all their IDs; otherwise known with all their IDs. "
          "Unknown if no requested time exists. Access denied or withheld overrides all values. "
          "State labels, when present, identify already classified sets. Choose just the option letter.\n"
          f"Access: {access}\nQuery: {'latest' if q['kind']=='snapshot' else 'prior'}\nEvents:\n{describe(mode,rows)}\nOptions:\n"+
          "\n".join(f"{k}: {canonical(v)}" for k,v in opts.items())+"\nAnswer letter:")
    return "<|im_start|>system\nYou are a precise record analyst.<|im_end|>\n<|im_start|>user\n"+body+"<|im_end|>\n<|im_start|>assistant\n"

def request(base,payload=None):
    url=base+("/completion" if payload else "/health")
    data=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(url,data=data,headers={"Content-Type":"application/json"})
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req,timeout=60) as r:return json.load(r)

def select_cases():
    return [c for c in cases() if c["id"].endswith(("-0","-1"))]

def run(server,model,out):
    if sha256(model.read_bytes()).hexdigest()!=MODEL_SHA:raise ValueError("model hash mismatch")
    # Avoid fixed port collisions; bind only to loopback.
    with socket.socket() as s:
        s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    cmd=[str(server),"-m",str(model),"-c","4096","-t","4","-ngl","0","--parallel","1","--host","127.0.0.1","--port",str(port),"--no-webui","--no-cache-prompt"]
    out.parent.mkdir(parents=True,exist_ok=True)
    rows=[]
    with (out.parent/"server.log").open("w") as log:
        process=subprocess.Popen(cmd,stdout=log,stderr=log)
        try:
            for i in range(80):
                if process.poll() is not None:raise RuntimeError(f"server exited {process.returncode}")
                try:
                    if request(base).get("status")=="ok":break
                except OSError:pass
                time.sleep(.25)
            else:raise RuntimeError("server readiness timeout")
            for index,case in enumerate(select_cases()):
                access,events=visible(case)
                opts=options(events,index+101)
                gold=case["expected"]
                if all(canonical(gold)!=canonical(v) for v in opts.values()):raise RuntimeError("fixture omitted expected option")
                deterministic=coarse(case["events"],case["query"])
                if canonical(deterministic)!=canonical(gold):raise RuntimeError("deterministic oracle disagreement")
                modes=list(MODES);random.Random(index+200).shuffle(modes)
                for mode in modes:
                    p=prompt(case,mode,access,events,opts)
                    grammar='root ::= ['+''.join(opts)+']'
                    start=time.monotonic()
                    result=request(base,{"prompt":p,"grammar":grammar,"n_predict":2,"temperature":0,"seed":42,"cache_prompt":False})
                    elapsed=time.monotonic()-start
                    choice=result["content"].strip()
                    selected=opts.get(choice)
                    rows.append({"id":case["id"],"template":case["template"],"mode":mode,
                                 "prompt":p,"choice":choice,"selected":selected,"expected":gold,
                                 "correct":canonical(selected)==canonical(gold),
                                 "status_value_correct":selected is not None and selected["status"]==gold["status"] and canonical(selected["value"])==canonical(gold["value"]),
                                 "evidence_correct":selected is not None and selected["evidence"]==gold["evidence"],
                                 "wall_seconds":elapsed,"timings":result.get("timings"),"tokens_evaluated":result.get("tokens_evaluated"),
                                 "tokens_predicted":result.get("tokens_predicted"),"options":opts})
                    with (out.parent/"cases.jsonl").open("a") as f:f.write(json.dumps(rows[-1],sort_keys=True)+"\n")
        finally:
            process.terminate()
            try:process.wait(timeout=5)
            except subprocess.TimeoutExpired:process.kill();process.wait()
    return rows

def main():
    ap=argparse.ArgumentParser();ap.add_argument("--server",type=Path,required=True);ap.add_argument("--model",type=Path,required=True);ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    if (a.out.parent/"cases.jsonl").exists():raise ValueError("use a fresh output directory")
    start=datetime.now(timezone.utc).isoformat()
    rows=run(a.server.resolve(),a.model.resolve(),a.out)
    metrics={}
    for mode in MODES:
        subset=[r for r in rows if r["mode"]==mode]
        metrics[mode]={"n":len(subset),"exact":sum(r["correct"] for r in subset),
                       "status_value":sum(r["status_value_correct"] for r in subset),
                       "evidence":sum(r["evidence_correct"] for r in subset),
                       "wall_seconds":sum(r["wall_seconds"] for r in subset),
                       "prompt_tokens":sum(r["tokens_evaluated"] or 0 for r in subset),
                       "generated_tokens":sum(r["tokens_predicted"] or 0 for r in subset)}
    files=["benchmarks/model_memory/evaluate.py","benchmarks/retraction/fixtures.py","src/retraction.py","src/memory.py"]
    report={"started_at":start,"completed_at":datetime.now(timezone.utc).isoformat(),"metrics":metrics,
            "deterministic_coarse_exact":len(select_cases()),
            "hashes":{p:sha256((ROOT/p).read_bytes()).hexdigest() for p in files},
            "environment":{"python":platform.python_version(),"platform":platform.platform()},
            "model":{"id":"Qwen/Qwen2.5-0.5B-Instruct-GGUF","revision":"9217f5db79a29953eb74d5343926648285ec7e67","file":"qwen2.5-0.5b-instruct-q4_k_m.gguf","sha256":MODEL_SHA},
            "runtime":{"version":"b13708","commit":"237d04487aef89b40e1b564bda5843308ac71b48","archive_sha256":"547db3d043ef0ceaebd7cd1712b47fdb7031659474bbc95c065efc0cba1a26b3"},
            "split":"development","wall_power_w":None,"total_energy_j":None}
    a.out.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(metrics,indent=2))
if __name__=="__main__":main()
