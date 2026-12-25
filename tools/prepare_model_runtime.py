"""Fetch pinned public model/runtime into caller-selected local cache.
Reuses verified files; does not install globally or launch the server.
"""
import argparse
import hashlib
from pathlib import Path
import tarfile
import tempfile
import urllib.request

ARTIFACTS={
 "model.gguf":("https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf",491400032,"74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"),
 "runtime.tar.gz":("https://github.com/ggml-org/llama.cpp/releases/download/b13708/llama-b13708-bin-ubuntu-x64.tar.gz",24833127,"547db3d043ef0ceaebd7cd1712b47fdb7031659474bbc95c065efc0cba1a26b3"),
}
def verify(path,size,digest):
    if not path.is_file() or path.stat().st_size!=size:return False
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()==digest

def prepare(cache):
    cache.mkdir(parents=True,exist_ok=True)
    for name,(url,size,digest) in ARTIFACTS.items():
        path=cache/name
        if not verify(path,size,digest):
            part=cache/(name+".partial")
            count=0
            try:
                with urllib.request.urlopen(url,timeout=60) as resp,part.open("wb") as f:
                    while chunk:=resp.read(1024*1024):
                        count+=len(chunk)
                        if count>size:raise ValueError("download larger than published bytes")
                        f.write(chunk)
                if not verify(part,size,digest):raise ValueError(f"published size/hash mismatch: {name}")
                part.replace(path)
            finally:
                part.unlink(missing_ok=True)
        print(name,"verified",size,digest)
    runtime=cache/"llama-b13708"
    with tarfile.open(cache/"runtime.tar.gz") as tar:
        if runtime.exists():
            for member in tar.getmembers():
                path=cache/member.name
                if member.isfile():
                    with tar.extractfile(member) as f, path.open("rb") as actual:
                        if hashlib.file_digest(f,"sha256").hexdigest()!=hashlib.file_digest(actual,"sha256").hexdigest():
                            raise ValueError("existing runtime differs; stop inference and use a fresh cache")
                elif member.issym() and (not path.is_symlink() or path.readlink()!=Path(member.linkname)):
                    raise ValueError("existing runtime symbolic link differs")
        else:
            with tempfile.TemporaryDirectory(dir=cache) as staging:
                tar.extractall(staging,filter="data")
                (Path(staging)/runtime.name).rename(runtime)
    print("Model:",cache/"model.gguf")
    print("Server:",cache/"llama-b13708/llama-server")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("cache",type=Path)
    prepare(p.parse_args().cache.resolve())
