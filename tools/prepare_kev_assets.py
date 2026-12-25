"""Fetch only exact public Kev smoke artifacts, verify every byte; no code execution."""
import argparse,hashlib,json,tarfile
from pathlib import Path
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor

def verify(path,size,expected):
    if not path.is_file() or path.stat().st_size!=size:return False
    h=hashlib.sha256() if len(expected)==64 else hashlib.sha1(b"blob "+str(size).encode()+b"\0")
    with path.open("rb") as f:
        for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
    return h.hexdigest()==expected

def fetch(url,path,size,digest):
    if path.exists():
        if not verify(path,size,digest):raise ValueError(f"Existing artifact mismatch: {path}")
        return
    path.parent.mkdir(parents=True,exist_ok=True)
    part=path.with_suffix(path.suffix+".part")
    with urlopen(url,timeout=25) as response, part.open("wb") as f:
        for b in iter(lambda:response.read(4*1024*1024),b""):
            f.write(b)
            if f.tell()>size:raise ValueError(f"Over expected size: {path}")
    if not verify(part,size,digest):raise ValueError(f"Artifact mismatch: {path}")
    part.rename(path)
    print("verified",path.name,size,flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--root",type=Path,required=True);a=p.parse_args()
    m=json.loads(a.manifest.read_text());root=a.root
    archive=root/"kev-0.8b.tar.gz";ad=m["adapter"]
    fetch(ad["archive_url"],archive,ad["archive_bytes"],ad["archive_sha256"])
    with tarfile.open(archive) as t:
        for name,(size,digest) in ad["files"].items():
            member=t.getmember("kev-0.8b/"+name)
            if not member.isfile() or member.size!=size:raise ValueError(name)
            path=root/"adapter"/name;path.parent.mkdir(parents=True,exist_ok=True)
            if path.exists() and not verify(path,size,digest):raise ValueError(f"Existing adapter mismatch: {path}")
            if not path.exists():path.write_bytes(t.extractfile(member).read())
            if not verify(path,size,digest):raise ValueError(name)
    b=m["base"]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda kv:fetch(f"https://huggingface.co/{b['repo']}/resolve/{b['revision']}/{kv[0]}",root/"base"/kv[0],*kv[1]),b["files"].items()))
    code=m["code"];url=f"https://raw.githubusercontent.com/jaredpalmer/kev/{code['revision']}/kev/model.py"
    fetch(url,root/"source/kev/model.py",35153,code["model_py_git_blob"])
    init=root/"source/kev/__init__.py"
    if init.exists() and init.read_bytes()!=b"":raise ValueError("Expected empty __init__.py")
    init.write_bytes(b"")
if __name__=="__main__":main()
