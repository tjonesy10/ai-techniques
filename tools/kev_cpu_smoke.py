"""Offline CPU readiness smoke, not a quality benchmark."""
import argparse,hashlib,json,os,sys,time,resource,math
from pathlib import Path

def check_file(path, size, expected):
    assert path.is_file() and path.stat().st_size == size, path
    h = hashlib.sha256() if len(expected)==64 else hashlib.sha1(b"blob "+str(size).encode()+b"\0")
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(4*1024*1024),b""):h.update(chunk)
    assert h.hexdigest()==expected, path

def main():
    p=argparse.ArgumentParser()
    for name in ("manifest","base","adapter","source"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();m=json.loads(a.manifest.read_text())
    for field in ("base","adapter"):
        root=getattr(a,field)
        for name,(size,digest) in m[field]["files"].items():check_file(root/name,size,digest)
    check_file(a.source/"kev/model.py",35153,m["code"]["model_py_git_blob"])
    assert (a.source/"kev/__init__.py").read_bytes()==b""
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_VISIBLE_DEVICES="")
    sys.path.insert(0,str(a.source))
    import torch, transformers, peft, accelerate
    from kev.model import DecisionModel
    for package in (torch,transformers,peft,accelerate):
        assert package.__version__==m["dependencies"][package.__name__]
    torch.set_num_threads(4)
    head=torch.load(a.adapter/"head.pt",map_location="cpu",weights_only=True)
    assert head["base_revision"]==m["base"]["revision"] and head["weights_dtype"]=="fp32"
    assert head["option_isolation"] is False and head["special_embeddings"] is False
    t=time.perf_counter()
    tok=transformers.AutoTokenizer.from_pretrained(a.base,local_files_only=True,trust_remote_code=False)
    model=DecisionModel(str(a.base),tok,"cpu",head_dim=head["head_dim"],dtype=torch.float32)
    model.lm=peft.PeftModel.from_pretrained(model.lm,str(a.adapter),torch_device="cpu",local_files_only=True).merge_and_unload()
    model.head.load_state_dict(head["head"],strict=True);model.head.temperature=head["temperature"];model.eval()
    load_seconds=time.perf_counter()-t
    cases=[
       {"state":"The request is for a refund of a duplicate charge.","questions":[{"instr":"Which team handles this request?","options":["Billing: payments and refunds","Shipping: deliveries"],"label":0}]},
       {"state":"A square has four sides.","questions":[{"instr":"How many sides does a square have?","options":["Three","Four","Five"],"label":1}]}
    ]
    rows=[]
    for rec in cases:
        enc=model.encode(tok,rec,strict=True)
        st=time.perf_counter()
        with torch.inference_mode():probs=torch.softmax(model.forward(enc)[0],-1).tolist()
        elapsed=time.perf_counter()-st
        assert len(probs)==len(rec["questions"][0]["options"])
        assert all(math.isfinite(x) and 0<=x<=1 for x in probs) and abs(sum(probs)-1)<1e-5
        rows.append({"record":rec,"probs":probs,"tokens":len(enc["ids"]),"elapsed_seconds":elapsed})
    print(json.dumps({"status":"readiness_pass","quality_claim":False,"device":"cpu","threads":4,"load_seconds":load_seconds,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"rows":rows},indent=2))
if __name__=="__main__":main()
