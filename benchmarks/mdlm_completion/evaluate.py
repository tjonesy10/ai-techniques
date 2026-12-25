"""Actual model schedule diagnostic; source pinned by manifest and adapted as in readiness."""
import argparse,hashlib,importlib,json,os,sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from mdlm_cpu_smoke import adapt,verified_assets
MASK=50257
ARMS=("parallel4","confidence2","left1","confidence1")
def run(model,ids,positions,arm,torch):
    current=list(ids)
    for pos in positions:current[pos]=MASK
    rounds=[]
    while MASK in current:
        unresolved=[i for i,t in enumerate(current) if t==MASK]
        inp=torch.tensor([current]);start=time.perf_counter()
        logits,_=model(inp,torch.zeros(1))
        # SUBS forbids generating the absorbing mask token. Scores over all GPT2 IDs.
        probs=logits[0,unresolved,:MASK].softmax(dim=-1)
        values,tokens=probs.max(-1)
        elapsed=time.perf_counter()-start
        proposals=[{"position":p,"token":int(t),"confidence":float(v)} for p,t,v in zip(unresolved,tokens,values)]
        ranked=sorted(proposals,key=lambda v:(-v["confidence"],v["position"]))
        take=proposals if arm=="parallel4" else proposals[:1] if arm=="left1" else ranked[:2] if arm=="confidence2" else ranked[:1]
        for item in take:current[item["position"]]=item["token"]
        rounds.append(dict(proposals=proposals,committed=[x["position"] for x in take],seconds=elapsed))
    return current,rounds

def main():
    p=argparse.ArgumentParser()
    for k in ("root","manifest","fixtures","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_VISIBLE_DEVICES="")
    verified_assets(a.root,json.loads(a.manifest.read_text()))
    import torch,tokenizers
    from safetensors.torch import load_file
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.manual_seed(48)
    a.out.mkdir(parents=True,exist_ok=True);pkg=a.out/"mdlm_cpu_package";pkg.mkdir(exist_ok=True);(pkg/"__init__.py").write_text("")
    root=a.root/"mdlm";(pkg/"configuration_mdlm.py").write_bytes((root/"configuration_mdlm.py").read_bytes());source=adapt((root/"modeling_mdlm_2.py").read_text());(pkg/"modeling_mdlm_2.py").write_text(source)
    assert hashlib.sha256(source.encode()).hexdigest()=="889a758e546b2ed96f777f6a218e5790d8b9b965256520fdcd2e0374221e72fa"
    sys.path.insert(0,str(a.out.resolve()));mod=importlib.import_module("mdlm_cpu_package.modeling_mdlm_2")
    start=time.perf_counter();model=mod.DITBackbone(mod.MDLMConfig(**json.loads((root/"config.json").read_text()))).eval()
    state=load_file(str(root/"model.safetensors"),device="cpu");model.load_state_dict({k.removeprefix("backbone."):v for k,v in state.items()},strict=True);del state
    setup=time.perf_counter()-start;tokenizer=tokenizers.Tokenizer.from_file(str(a.root/"gpt2"/"tokenizer.json"))
    cases=json.loads(a.fixtures.read_text())
    count=0
    with torch.inference_mode(),(a.out/"receipts.jsonl").open("w") as out:
        for n,case in enumerate(cases):
            ids=tokenizer.encode(case["text"]).ids;positions=[len(ids)*k//5 for k in range(1,5)]
            assert len(ids)>=8 and len(set(positions))==4 and max(positions)<len(ids)-1
            for arm in ARMS[n%4:]+ARMS[:n%4]:
                final,rounds=run(model,ids,positions,arm,torch)
                correct=sum(final[i]==ids[i] for i in positions)
                r=dict(case=case["id"],group=case["group"],arm=arm,gold=ids,positions=positions,final=final,rounds=rounds,correct_tokens=correct,exact=correct==4)
                out.write(json.dumps(r,separators=(",",":"))+"\n");out.flush();count+=1
                print(case["id"],arm,correct,len(rounds),flush=True)
    (a.out/"runtime.json").write_text(json.dumps(dict(calls=count,setup_seconds=setup,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,torch=torch.__version__,device="CPU",threads=4,precision="FP32",wall_power_w=None,total_energy_j=None),indent=2)+"\n")
if __name__=="__main__":main()
