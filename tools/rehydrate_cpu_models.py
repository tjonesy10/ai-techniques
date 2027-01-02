"""Recreate disposable CPU model-lab dependencies from reviewed, pinned inputs.

No model inference, credentials, paid resources, or GitHub writes.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil
import sys
import time

from tools.x271_model_probe import STATES

CONFIG = {
    "dory": {
        "state": "dory1",
        "weight_url": "https://huggingface.co/maternion/Nemotron-Labs-Dory2.0-4B-GGUF/resolve/82f9f792d1194b9a57a201416a5fd491e70b924f/NVIDIA-Nemotron-Labs-Dory2.0-4B-Q4_K_M.gguf",
        "bytes": 2763124960,
        "repo": "https://github.com/shan18/llama.cpp",
        "extra_flags": ["-DLLAMA_OPENSSL=OFF", "-DGGML_NATIVE=ON", "-DGGML_CCACHE=OFF"],
    },
    "inkling": {
        "state": "inkling3",
        "weight_url": "https://huggingface.co/unsloth/Inkling-2-Mini-GGUF/resolve/8078d149286eec7193795413b9e0643da6d11fa1/Inkling-2-Mini-UD-IQ1_S.gguf",
        "bytes": 7764293056,
        "repo": "https://github.com/ggml-org/llama.cpp",
        "extra_flags": ["-DLLAMA_BUILD_UI=OFF", "-DGGML_VULKAN=OFF", "-DGGML_OPENMP=ON"],
    },
}
BASE_FLAGS = ["-DCMAKE_BUILD_TYPE=Release", "-DLLAMA_BUILD_COMMON=OFF",
              "-DLLAMA_BUILD_SERVER=OFF", "-DLLAMA_BUILD_APP=OFF",
              "-DLLAMA_BUILD_TOOLS=OFF", "-DLLAMA_BUILD_TESTS=OFF",
              "-DLLAMA_BUILD_EXAMPLES=OFF", "-DGGML_CUDA=OFF"]

def checked_weight(path, length, sha):
    if not path.is_file() or path.stat().st_size != length:
        return False
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == sha

def plan(family):
    c = CONFIG[family]
    f, name, rev, sha, _ = STATES[c["state"]]
    assert f == family
    return {"family": f, "filename": name, "sha256": sha, "runtime_revision": rev, **c}

def storage_preflight(workspace, families, *, free_bytes=None):
    """Conservative disk floor for one requested workspace; no network or writes.

    Count remaining model bytes, not a duplicate of a resumable partial.
    Runtime/build headroom is a floor, not a guarantee of sufficient RAM.
    """
    pending = 0
    for f in families:
        p = plan(f)
        weight = workspace / f / p["filename"]
        part = weight.with_suffix(weight.suffix + ".part")
        if weight.exists():
            if not weight.is_file() or weight.stat().st_size != p["bytes"]:
                raise ValueError("Existing weight has the wrong size; inspect before restarting")
            continue
        existing = part.stat().st_size if part.is_file() else 0
        if existing > p["bytes"]:
            raise ValueError("oversized partial weight; inspect before retry")
        pending += p["bytes"] - existing
    # Model bytes plus space for pinned build tools and runtime. The build
    # can still exceed this conservative floor on a different platform.
    required = pending + 512 * 1024 * 1024
    if free_bytes is None:
        parent = workspace
        while not parent.exists():
            parent = parent.parent
        free_bytes = shutil.disk_usage(parent).free
    if free_bytes < required:
        raise ValueError(f"Insufficient storage: need at least {required} free bytes, have {free_bytes}; use a larger writable filesystem")
    return {"pending_model_bytes": pending, "required_free_bytes": required,
            "available_free_bytes": free_bytes}

def call(args, **kwargs):
    subprocess.run(args, check=True, **kwargs)

def restore(workspace, family, threads, env):
    p = plan(family)
    dest = workspace / family
    dest.mkdir(parents=True, exist_ok=True)
    weight = dest / p["filename"]
    runtime = dest / "llama.cpp"
    t = time.monotonic()
    if weight.exists():
        if not checked_weight(weight,p["bytes"],p["sha256"]):
            raise ValueError("Existing weight is corrupt; inspect and move it aside before restarting")
        source = "existing_verified"
    else:
        part = weight.with_suffix(weight.suffix+".part")
        if part.exists() and part.stat().st_size > p["bytes"]:
            raise ValueError("oversized partial weight; inspect before retry")
        if not checked_weight(part,p["bytes"],p["sha256"]):
            if part.exists() and part.stat().st_size == p["bytes"]:
                raise ValueError("full-length partial failed checksum")
            call(["curl","-fL","--connect-timeout","15","--max-time","1200",
                  "--retry","2","-C","-","-o",str(part),p["weight_url"]])
        if not checked_weight(part,p["bytes"],p["sha256"]):
            raise ValueError("download not verified")
        # Same-directory atomic publication, never overwrite a valid weight.
        if weight.exists():
            raise FileExistsError(weight)
        os.link(part,weight)
        part.unlink()
        source = "download_verified"
    weight_seconds = time.monotonic()-t
    t = time.monotonic()
    if not runtime.exists():
        call(["git","clone","--filter=blob:none","--no-checkout",p["repo"],str(runtime)])
        call(["git","-C",str(runtime),"checkout","--detach",p["runtime_revision"]])
    observed = subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()
    if observed != p["runtime_revision"]:
        raise ValueError("runtime revision mismatch; refuse to change existing checkout")
    if subprocess.check_output(["git","-C",str(runtime),"status","--porcelain","--untracked-files=no"],text=True).strip():
        raise ValueError("runtime tracked modifications; refuse to build")
    call(["cmake","-S",str(runtime),"-B",str(runtime/"build"),"-G","Ninja",*BASE_FLAGS,*p["extra_flags"]],env=env)
    call(["cmake","--build",str(runtime/"build"),"--target","llama","--parallel",str(threads)],env=env)
    for name in ("libllama.so","libggml.so","libggml-base.so"):
        if not (runtime/"build/bin"/name).is_file():
            raise FileNotFoundError(name)
    return {"family":family,"sha256":p["sha256"],"runtime_revision":observed,
            "weight_state":source,"weight_setup_wall_s":weight_seconds,
            "runtime_setup_wall_s":time.monotonic()-t}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--workspace",type=Path,required=True)
    parser.add_argument("--backend",choices=tuple(CONFIG)+("both",),required=True)
    parser.add_argument("--threads",type=int,default=6)
    parser.add_argument("--plan",action="store_true")
    args=parser.parse_args()
    families=tuple(CONFIG) if args.backend=="both" else (args.backend,)
    if args.plan:
        print(json.dumps([plan(f) for f in families],indent=2));return
    if not 1<=args.threads<=16:parser.error("threads must be 1..16")
    # Keep dependency installation in the selected workspace, not system Python.
    workspace=args.workspace.resolve()
    print(json.dumps({"storage_preflight": storage_preflight(workspace,families)}),flush=True)
    workspace.mkdir(parents=True,exist_ok=True)
    deps=workspace/"build-deps"
    call([sys.executable,"-m","pip","install","--disable-pip-version-check","--target",str(deps),"cmake==4.3.2","ninja==1.13.0"])
    env=dict(os.environ,PATH=str(deps/"bin")+os.pathsep+os.environ["PATH"],
             PYTHONPATH=str(deps)+os.pathsep+os.environ.get("PYTHONPATH",""))
    print(json.dumps([restore(workspace,f,args.threads,env) for f in families],indent=2))
if __name__=="__main__":main()
