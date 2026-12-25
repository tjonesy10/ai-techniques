"""Evaluate pinned ARLoop checkpoints on fixed paired arithmetic renderings."""
import argparse,datetime,importlib,json,math,os,resource,sys,time,types
from pathlib import Path
from cases import CASES,prompt
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from prepare_arloop_assets import verify
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","root","out"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--model",required=True);a=p.parse_args()
    spec=json.loads(a.manifest.read_text())["models"][a.model];root=a.root/a.model
    for file,meta in spec["files"].items():assert verify(root/file,meta),file
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_VISIBLE_DEVICES="")
    import torch,transformers,safetensors,accelerate
    assert (torch.__version__,transformers.__version__,safetensors.__version__,accelerate.__version__)==("2.8.0+cpu","5.22.0","0.8.0","1.15.0")
    torch.set_num_threads(4)
    pkg=types.ModuleType("pinned_arloop");pkg.__path__=[str(root)];sys.modules[pkg.__name__]=pkg
    is_ar=a.model=="ARLoop-0.6B";suffix="arloop" if is_ar else "baseline"
    config_module=importlib.import_module("pinned_arloop.configuration_"+suffix)
    model_module=importlib.import_module("pinned_arloop.modeling_"+suffix)
    cls=getattr(model_module,"ARLoopForCausalLM" if is_ar else "ARLoopBaselineForCausalLM")
    conf=getattr(config_module,"ARLoopConfig" if is_ar else "ARLoopBaselineConfig")
    t=time.perf_counter()
    config=conf.from_pretrained(root,local_files_only=True)
    assert config.loop_count==3 and config.physical_layers==18
    tok=transformers.AutoTokenizer.from_pretrained(root,local_files_only=True,trust_remote_code=False)
    model,info=cls.from_pretrained(root,config=config,local_files_only=True,dtype=torch.bfloat16,output_loading_info=True)
    assert not any(info.get(k) for k in ("missing_keys","unexpected_keys","mismatched_keys","error_msgs")),info
    model.eval();load=time.perf_counter()-t
    digit_ids=[]
    for d in range(10):
        ids=tok.encode(str(d),add_special_tokens=False)
        assert len(ids)==1 and tok.decode(ids)==str(d)
        digit_ids.append(ids[0])
    assert len(set(digit_ids))==10
    a.out.mkdir(parents=True,exist_ok=True)
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    # Counterbalance six (render, depth) arms across cases, rather than always time deepest last.
    arms=[(r,d) for r in ("raw","structured") for d in (1,2,3)]
    with (a.out/(a.model+".jsonl")).open("x") as f,torch.inference_mode():
        for i,(cid,raw,struct,gold) in enumerate(CASES):
            for render,depth in arms[i%6:]+arms[:i%6]:
                text=prompt(raw if render=="raw" else struct)
                ids=tok(text,return_tensors="pt",add_special_tokens=False).input_ids
                # Verify token-boundary for each answer, never condition input on answer.
                prefix=ids[0].tolist()
                for d,token in enumerate(digit_ids):
                    assert tok.encode(text+str(d),add_special_tokens=False)==prefix+[token]
                model.config.loop_count=depth
                st=time.perf_counter()
                out=model(input_ids=ids,use_cache=False,logits_to_keep=1)
                log=out.logits[0,-1].float(); probs=torch.softmax(log[digit_ids],dim=-1).tolist()
                elapsed=time.perf_counter()-st
                assert log.shape==(49152,) and torch.isfinite(log).all()
                assert all(math.isfinite(v) and 0<=v<=1 for v in probs) and abs(sum(probs)-1)<1e-5
                pred=max(range(10),key=probs.__getitem__)
                f.write(json.dumps(dict(model=a.model,id=cid,render=render,depth=depth,prompt=text,gold=gold,prediction=pred,probs=probs,global_top_token=int(log.argmax()),global_top_text=tok.decode([int(log.argmax())]),tokens=len(prefix),seconds=elapsed))+"\n");f.flush()
    (a.out/(a.model+"-runtime.json")).write_text(json.dumps(dict(model=a.model,started_at=started,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),load_seconds=load,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,digit_ids=digit_ids,threads=4,device="cpu",dtype="bfloat16"),indent=2)+"\n")
if __name__=="__main__":main()
