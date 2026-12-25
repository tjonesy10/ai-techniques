"""Two pinned model selector adapters. Both receive six expressions; exact scorer separate."""
import argparse,hashlib,json,os,socket,subprocess,sys,time,urllib.request,platform
from pathlib import Path
from datetime import datetime,timezone
from fixtures import read,selected,fixture,qwen_prompt,MODEL_SHA
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from mdlm_cpu_smoke import verified_assets,adapt
def req(base,path,payload=None):
    r=urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r,timeout=60) as f:return json.load(f)
def cases(data):
    rows,eligible=selected(read(data));print("eligible",eligible,"ids",[r["ID"] for r in rows],flush=True)
    for ix,row in enumerate(rows):
        arms=("full","body") if ix%2==0 else ("body","full")
        for arm in arms:
            orders=("forward","reverse") if ix%4<2 else ("reverse","forward")
            for order in orders:
                p,opts,gold=fixture(row,arm,order)
                yield row,arm,order,p,opts,gold
def emit(out,model,row,arm,order,p,opts,gold,choice,seconds,tokens,extra):
    r=dict(model=model,id=row["ID"],type=row["Type"],arm=arm,order=order,options=opts,gold=gold,choice=choice,correct=choice in gold,prompt_sha256=hashlib.sha256(p.encode()).hexdigest(),input_tokens=tokens,seconds=seconds,**extra)
    assert choice in opts
    out.write(json.dumps(r,separators=(",",":"))+"\n");out.flush()
    print(model,row["ID"],arm,order,choice,r["correct"],flush=True)
def qwen(a):
    with a.qwen_model.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==MODEL_SHA
    with socket.socket() as s:s.bind(("127.0.0.1",0));port=s.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    cmd=[str(a.server),"-m",str(a.qwen_model),"-c","4096","-t","4","-ngl","0","--parallel","1","--host","127.0.0.1","--port",str(port),"--no-webui","--no-cache-prompt"]
    with (a.out/"server.log").open("w") as log,(a.out/"qwen.jsonl").open("w") as out:
        start=time.perf_counter();proc=subprocess.Popen(cmd,stdout=log,stderr=log)
        try:
            for _ in range(120):
                if proc.poll() is not None:raise RuntimeError("server exit")
                try:
                    if req(base,"/health").get("status")=="ok":break
                except OSError:pass
                time.sleep(.25)
            else:raise RuntimeError("server readiness timeout")
            setup=time.perf_counter()-start
            for row,arm,order,p,opts,gold in cases(a.data):
                prompt=qwen_prompt(p);n=len(req(base,"/tokenize",{"content":prompt,"add_special":True})["tokens"]);assert n<4090
                t=time.perf_counter();res=req(base,"/completion",{"prompt":prompt,"grammar":"root ::= [ABCDEF]","n_predict":2,"temperature":0,"seed":50,"cache_prompt":False,"n_probs":6});elapsed=time.perf_counter()-t
                assert not res["truncated"] and res["tokens_evaluated"]==n and res["timings"]["cache_n"]==0
                emit(out,"qwen",row,arm,order,prompt,opts,gold,res["content"].strip(),elapsed,n,dict(tokens_predicted=res["tokens_predicted"],cache_n=res["timings"]["cache_n"],truncated=res["truncated"]))
        finally:
            proc.terminate()
            try:proc.wait(5)
            except subprocess.TimeoutExpired:proc.kill();proc.wait()
    return dict(setup_seconds=setup,model="Qwen2.5-0.5B-Instruct Q4_K_M",runtime="llama.cpp b13708, CPU 4 threads, no cache")
def mdlm(a):
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_VISIBLE_DEVICES="")
    verified_assets(a.mdlm_root,json.loads(a.manifest.read_text()))
    import torch,tokenizers
    from safetensors.torch import load_file
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.manual_seed(50)
    pkg=a.out/"mdlm_cpu_package";pkg.mkdir(exist_ok=True);(pkg/"__init__.py").write_text("")
    root=a.mdlm_root/"mdlm";(pkg/"configuration_mdlm.py").write_bytes((root/"configuration_mdlm.py").read_bytes());source=adapt((root/"modeling_mdlm_2.py").read_text())
    assert hashlib.sha256(source.encode()).hexdigest()=="889a758e546b2ed96f777f6a218e5790d8b9b965256520fdcd2e0374221e72fa"
    (pkg/"modeling_mdlm_2.py").write_text(source);sys.path.insert(0,str(a.out.resolve()))
    import importlib
    mod=importlib.import_module("mdlm_cpu_package.modeling_mdlm_2");start=time.perf_counter()
    model=mod.DITBackbone(mod.MDLMConfig(**json.loads((root/"config.json").read_text()))).eval();state=load_file(str(root/"model.safetensors"),device="cpu");model.load_state_dict({k.removeprefix("backbone."):v for k,v in state.items()},strict=True);del state
    setup=time.perf_counter()-start;tok=tokenizers.Tokenizer.from_file(str(a.mdlm_root/"gpt2"/"tokenizer.json"));labels=[tok.encode(" "+k).ids for k in "ABCDEF"];assert all(len(t)==1 for t in labels);ids=[x[0] for x in labels]
    with torch.inference_mode(),(a.out/"mdlm.jsonl").open("w") as out:
        for row,arm,order,p,opts,gold in cases(a.data):
            inp=tok.encode(p).ids+[50257];assert len(inp)<=1024
            t=time.perf_counter();logits,_=model(torch.tensor([inp]),torch.zeros(1));scores=logits[0,-1,ids].tolist();elapsed=time.perf_counter()-t
            choice="ABCDEF"[max(range(6),key=lambda i:scores[i])]
            emit(out,"mdlm",row,arm,order,p,opts,gold,choice,elapsed,len(inp),dict(label_logits=scores,cache_n=0,truncated=False))
    return dict(setup_seconds=setup,model="MDLM FP32 169.6M",runtime="torch "+torch.__version__+" CPU 4 threads, one masked label forward")
def main():
    p=argparse.ArgumentParser()
    for k in ("data","out","qwen-model","server","mdlm-root","manifest"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--model",choices=("qwen","mdlm"),required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    started=datetime.now(timezone.utc).isoformat();r=(qwen if a.model=="qwen" else mdlm)(a)
    r.update(started_at=started,completed_at=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),calls=96,wall_power_w=None,total_energy_j=None);(a.out/(a.model+"_runtime.json")).write_text(json.dumps(r,indent=2)+"\n")
if __name__=="__main__":main()
