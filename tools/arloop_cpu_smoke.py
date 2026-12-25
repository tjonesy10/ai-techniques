"""Pinned local CPU readiness; no quality or power claim."""
import argparse, importlib, json, math, os, resource, sys, time, types
from pathlib import Path
from prepare_arloop_assets import verify
def main():
    p=argparse.ArgumentParser()
    for k in ("manifest","root"):p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--model",required=True);a=p.parse_args()
    spec=json.loads(a.manifest.read_text())["models"][a.model]
    root=a.root/a.model
    for file,meta in spec["files"].items():assert verify(root/file,meta),file
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_VISIBLE_DEVICES="")
    import torch,transformers,safetensors,accelerate
    assert torch.__version__=="2.8.0+cpu"
    assert transformers.__version__=="5.22.0"
    assert safetensors.__version__=="0.8.0"
    assert accelerate.__version__=="1.15.0"
    torch.set_num_threads(4)
    # Import reviewed local code under a private module name; no remote code.
    pkg=types.ModuleType("pinned_arloop");pkg.__path__=[str(root)];sys.modules[pkg.__name__]=pkg
    is_ar=a.model=="ARLoop-0.6B"
    suffix="arloop" if is_ar else "baseline"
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
    ids=tok("The capital of France is",return_tensors="pt").input_ids
    assert ids.shape[1]>=2
    rows=[]
    with torch.inference_mode():
        for depth in (3,1,2):
            model.config.loop_count=depth
            st=time.perf_counter();out=model(input_ids=ids,use_cache=False,logits_to_keep=1)
            elapsed=time.perf_counter()-st
            logits=out.logits[0,-1].float()
            assert logits.shape==(49152,) and torch.isfinite(logits).all()
            rows.append(dict(depth=depth,mode="uncached",seconds=elapsed,top_token=int(logits.argmax()),top_text=tok.decode([int(logits.argmax())])))
            if depth==3:
                full=logits.clone()
        model.config.loop_count=3
        st=time.perf_counter()
        pre=model(input_ids=ids[:,:-1],use_cache=True,logits_to_keep=1)
        step=model(input_ids=ids[:,-1:],past_key_values=pre.past_key_values,use_cache=True,logits_to_keep=1)
        elapsed=time.perf_counter()-st
        actual=step.logits[0,-1].float(); assert torch.isfinite(actual).all()
        delta=(actual-full).abs()
        maxd=float(delta.max());meand=float(delta.mean());same=bool(actual.argmax()==full.argmax())
        cache={"max_abs":maxd,"mean_abs":meand,"top1_match":same,"elapsed_seconds":elapsed,
               "accept":maxd<=0.25 and meand<=0.03 and same}
        print(json.dumps({"model":a.model,"quality_claim":False,"device":"cpu","dtype":"bfloat16","threads":4,"tokens":ids.shape[1],"load_seconds":load,"rows":rows,"cache_comparison":cache,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                          "status":"pass" if cache["accept"] else "cache_mismatch"},indent=2,allow_nan=False))
if __name__=="__main__":main()
