"""Local CPU inference over fixed paired HiddenBench scenarios."""
import argparse,hashlib,json,socket,subprocess,time,urllib.request,platform
from datetime import datetime,timezone
from pathlib import Path
from fixtures import data,fixture,MODEL_SHA,IDS,ARMS,ORDERS
def req(base,path,payload=None):
    r=urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r,timeout=90) as f:return json.load(f)
def main(a):
    rows=data(a.data)
    with a.model.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==MODEL_SHA
    with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    a.out.mkdir(parents=True,exist_ok=True);start=datetime.now(timezone.utc).isoformat()
    cmd=[str(a.server),"-m",str(a.model),"-c","4096","-t","4","-ngl","0","--parallel","1","--host","127.0.0.1","--port",str(port),"--no-webui","--no-cache-prompt"]
    with (a.out/"server.log").open("w") as log:
        proc=subprocess.Popen(cmd,stdout=log,stderr=log)
        try:
            t0=time.monotonic()
            for _ in range(120):
                if proc.poll() is not None:raise RuntimeError("server exit")
                try:
                    if req(base,"/health").get("status")=="ok":break
                except OSError:pass
                time.sleep(.25)
            else:raise RuntimeError("server readiness timeout")
            load=time.monotonic()-t0
            plan=[]
            for ix,i in enumerate(IDS):
                # Rotate arm ordering by task, alternate option sequence.
                ordering=ARMS[ix%3:]+ARMS[:ix%3]
                for order in (ORDERS if ix%2==0 else ORDERS[::-1]):
                    for arm in ordering:
                        p,opts,gold=fixture(rows[i],arm,order)
                        tok=req(base,"/tokenize",{"content":p,"add_special":True})["tokens"]
                        assert len(tok)<4090
                        plan.append((i,arm,order,p,opts,gold,len(tok)))
            print("preflight",len(plan),"max tokens",max(x[-1] for x in plan),flush=True)
            for i,arm,order,p,opts,gold,n in plan:
                ts=time.monotonic()
                resp=req(base,"/completion",{"prompt":p,"grammar":"root ::= ["+"".join(opts)+"]","n_predict":2,"temperature":0,"seed":47,"cache_prompt":False,"n_probs":len(opts)})
                sec=time.monotonic()-ts;choice=resp["content"].strip()
                row={"id":i,"arm":arm,"order":order,"gold":gold,"choice":choice,"options":opts,"correct":choice==gold,"prompt_sha256":hashlib.sha256(p.encode()).hexdigest(),"preflight_tokens":n,"tokens_evaluated":resp.get("tokens_evaluated"),"tokens_predicted":resp.get("tokens_predicted"),"timings":resp.get("timings"),"wall_seconds":sec,"truncated":resp.get("truncated"),"stop_type":resp.get("stop_type")}
                with (a.out/"receipts.jsonl").open("a") as f:f.write(json.dumps(row,sort_keys=True)+"\n")
                print(i,arm,order,choice,"correct",row["correct"],"sec",round(sec,2),flush=True)
        finally:
            proc.terminate()
            try:proc.wait(5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    (a.out/"runtime.json").write_text(json.dumps({"started_at":start,"completed_at":datetime.now(timezone.utc).isoformat(),"readiness_seconds":load,"python":platform.python_version(),"model_sha256":MODEL_SHA,"runtime":"llama.cpp b13708 CPU four threads, 4096 context, no cache, greedy constrained generation","calls":len(plan),"wall_power_w":None,"total_energy_j":None},indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for k in ("data","model","server","out"):p.add_argument("--"+k,type=Path,required=True)
    main(p.parse_args())
