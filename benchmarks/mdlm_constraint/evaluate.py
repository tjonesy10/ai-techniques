"""Actual MDLM proposal plus deterministic constraint filter, with exact witness baseline."""
import argparse, itertools,json,hashlib,importlib,os,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from mdlm_cpu_smoke import adapt,verified_assets
MASK=50257
DOMAIN=tuple(range(10))
def satisfies(v,lines):
    return all(sum(a*b for a,b in zip(row[:4],v))==row[4] for row in lines)
def scan(candidates,lines):
    start=time.perf_counter();checks=0
    for v in candidates:
        checks+=1
        if satisfies(v,lines):return dict(witness=list(v),checks=checks,seconds=time.perf_counter()-start)
    return dict(witness=None,checks=checks,seconds=time.perf_counter()-start)
def prompt(lines,tokenizer):
    ids=[];positions=[]
    for letter in "ABCD":
        ids.extend(tokenizer.encode(f"{letter} =").ids);positions.append(len(ids));ids.append(MASK);ids.extend(tokenizer.encode("; ").ids)
    eq=[]
    for row in lines:
        terms=[]
        for a,k in zip(row[:4],"ABCD"):
            if a:terms.append((" + " if a>0 else " - ")+k)
        expr="".join(terms).lstrip(" +")
        eq.append(f"{expr} = {row[4]}")
    ids.extend(tokenizer.encode("All digits are between 0 and 9. Constraints: "+ "; ".join(eq)+".").ids)
    return ids,positions
def main():
    p=argparse.ArgumentParser()
    for k in ("root","manifest","fixtures","out"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_VISIBLE_DEVICES="")
    verified_assets(a.root,json.loads(a.manifest.read_text()))
    import torch,tokenizers
    from safetensors.torch import load_file
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.manual_seed(49)
    a.out.mkdir(parents=True,exist_ok=True);pkg=a.out/"mdlm_cpu_package";pkg.mkdir(exist_ok=True);(pkg/"__init__.py").write_text("")
    root=a.root/"mdlm";(pkg/"configuration_mdlm.py").write_bytes((root/"configuration_mdlm.py").read_bytes())
    source=adapt((root/"modeling_mdlm_2.py").read_text());assert hashlib.sha256(source.encode()).hexdigest()=="889a758e546b2ed96f777f6a218e5790d8b9b965256520fdcd2e0374221e72fa"
    (pkg/"modeling_mdlm_2.py").write_text(source);sys.path.insert(0,str(a.out.resolve()));mod=importlib.import_module("mdlm_cpu_package.modeling_mdlm_2")
    start=time.perf_counter();model=mod.DITBackbone(mod.MDLMConfig(**json.loads((root/"config.json").read_text()))).eval();state=load_file(str(root/"model.safetensors"),device="cpu");model.load_state_dict({k.removeprefix("backbone."):v for k,v in state.items()},strict=True);del state
    setup=time.perf_counter()-start;tokenizer=tokenizers.Tokenizer.from_file(str(a.root/"gpt2"/"tokenizer.json"));digits=[tokenizer.encode(" "+str(i)).ids for i in DOMAIN];assert all(len(x)==1 for x in digits);digit_ids=[x[0] for x in digits]
    cases=json.loads(a.fixtures.read_text());all_values=list(itertools.product(DOMAIN,repeat=4))
    with torch.inference_mode(),(a.out/"receipts.jsonl").open("w") as out:
        for case in cases:
            lines=case["linear"];inp,positions=prompt(lines,tokenizer)
            t=time.perf_counter();logits,_=model(torch.tensor([inp]),torch.zeros(1));score=logits[0,positions][:,digit_ids].tolist();model_s=time.perf_counter()-t
            ranking=[sorted(DOMAIN,key=lambda d:(-s[d],d)) for s in score]
            top=tuple(r[0] for r in ranking);short=list(itertools.product(*(r[:2] for r in ranking)))
            # Prioritize sums of raw digit logits, ties lexicographic.
            start=time.perf_counter();short.sort(key=lambda v:(-sum(score[i][d] for i,d in enumerate(v)),v));seen=set(short);ordered=itertools.chain(short,(v for v in all_values if v not in seen));rank_setup=time.perf_counter()-start
            brute=scan(all_values,lines);proposed=scan([top],lines);hybrid=scan(ordered,lines)
            # A witness does not certify uniqueness: enumerate separately.
            start=time.perf_counter();solution_count=sum(satisfies(v,lines) for v in all_values);certificate_seconds=time.perf_counter()-start
            receipt=dict(case=case["id"],group=case["group"],prompt_ids=inp,positions=positions,digit_ids=digit_ids,scores=score,model_seconds=model_s,rank_setup_seconds=rank_setup,brute=brute,raw_candidate=list(top),checked_proposal=proposed,hybrid=hybrid,solution_count=solution_count,certificate_seconds=certificate_seconds)
            out.write(json.dumps(receipt,separators=(",",":"))+"\n");out.flush();print(case["id"],solution_count,proposed["witness"],brute["checks"],hybrid["checks"],flush=True)
    (a.out/"runtime.json").write_text(json.dumps(dict(model_forwards=len(cases),load_seconds=setup,device="CPU",threads=4,precision="FP32",wall_power_w=None,total_energy_j=None),indent=2)+"\n")
if __name__=="__main__":main()
