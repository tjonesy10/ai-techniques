"""Fetch pinned public model files, verify length/hash, never import model code."""
import argparse, concurrent.futures, hashlib, json, subprocess
from pathlib import Path
def verify(p, meta):
    if not p.is_file() or p.stat().st_size!=meta["size"]: return False
    h=hashlib.sha256() if meta["digest_type"]=="sha256" else hashlib.sha1(f"blob {meta['size']}\0".encode())
    with p.open("rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
    return h.hexdigest()==meta["digest"]
def main():
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--root",type=Path,required=True);p.add_argument("--model",action="append");a=p.parse_args()
    models=json.loads(a.manifest.read_text())["models"]
    selected=a.model or list(models)
    def fetch(item):
        name,model,f,meta=item
        assert Path(f).name==f
        path=a.root/name/f;path.parent.mkdir(parents=True,exist_ok=True)
        if verify(path,meta):return name,f,"already verified"
        temp=path.with_suffix(path.suffix+".partial")
        url=f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/{f}"
        subprocess.run(["curl","-fLsS","--retry","1","--max-time","180",url,"-o",str(temp)],check=True)
        if not verify(temp,meta):raise ValueError(f"Hash mismatch: {name}/{f}")
        temp.replace(path)
        return name,f,"verified"
    items=[(name,models[name],f,meta) for name in selected for f,meta in models[name]["files"].items()]
    # Download large files first, bounded concurrency; the caller sets total time budget.
    items.sort(key=lambda x:-x[3]["size"])
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        for result in pool.map(fetch,items):print(*result,flush=True)
if __name__=="__main__": main()
