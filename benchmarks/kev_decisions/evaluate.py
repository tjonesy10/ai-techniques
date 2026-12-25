"""Run pinned, offline Kev in a fixed selection/verification diagnostic."""
import argparse, datetime, json, math, os, resource, sys, time
from pathlib import Path
from cases import cases, prompts
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from kev_cpu_smoke import check_file

def main():
    p=argparse.ArgumentParser()
    for n in ("manifest","base","adapter","source","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args(); m=json.loads(a.manifest.read_text())
    for field in ("base","adapter"):
        for name,(size,digest) in m[field]["files"].items(): check_file(getattr(a,field)/name,size,digest)
    check_file(a.source/"kev/model.py",35153,m["code"]["model_py_git_blob"])
    assert (a.source/"kev/__init__.py").read_bytes()==b""
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_VISIBLE_DEVICES="")
    sys.path.insert(0,str(a.source))
    import torch, transformers, peft, accelerate
    from kev.model import DecisionModel
    for package in (torch,transformers,peft,accelerate): assert package.__version__==m["dependencies"][package.__name__]
    torch.set_num_threads(4)
    t=time.perf_counter()
    head=torch.load(a.adapter/"head.pt",map_location="cpu",weights_only=True)
    assert head["base_revision"]==m["base"]["revision"] and head["weights_dtype"]=="fp32"
    assert head["option_isolation"] is False and head["special_embeddings"] is False
    tok=transformers.AutoTokenizer.from_pretrained(a.base,local_files_only=True,trust_remote_code=False)
    model=DecisionModel(str(a.base),tok,"cpu",head_dim=head["head_dim"],dtype=torch.float32)
    model.lm=peft.PeftModel.from_pretrained(model.lm,str(a.adapter),torch_device="cpu",local_files_only=True).merge_and_unload()
    model.head.load_state_dict(head["head"],strict=True); model.head.temperature=head["temperature"]; model.eval()
    load=time.perf_counter()-t
    a.out.mkdir(parents=True,exist_ok=True)
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (a.out/"predictions.jsonl").open("x") as f:
        for c in cases():
            for arm,candidate,state,instr,opts,gold in prompts(c):
                # Fixed dummy label: no gold index is passed to the model.
                rec={"state":state,"questions":[{"instr":instr,"options":opts,"label":0}]}
                enc=model.encode(tok,rec,strict=True)
                assert not enc["state_truncated"]
                st=time.perf_counter()
                with torch.inference_mode(): probs=torch.softmax(model.forward(enc)[0],-1).tolist()
                elapsed=time.perf_counter()-st
                assert len(probs)==len(opts) and all(math.isfinite(x) and 0<=x<=1 for x in probs) and abs(sum(probs)-1)<1e-5
                f.write(json.dumps(dict(id=c["id"],arm=arm,candidate=candidate,options=opts,gold=gold,prediction=opts[max(range(len(opts)),key=probs.__getitem__)],probs=probs,tokens=len(enc["ids"]),seconds=elapsed))+"\n"); f.flush()
    (a.out/"runtime.json").write_text(json.dumps(dict(started_at=started,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),load_seconds=load,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,threads=4,device="cpu"),indent=2)+"\n")
if __name__=="__main__": main()
