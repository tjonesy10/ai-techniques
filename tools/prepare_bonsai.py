"""Fetch only pinned original assets; no external code installation."""
import argparse, hashlib,json,pathlib,tarfile,tempfile,urllib.request
from tools.prepare_model_runtime import verify
def main(cache):
    manifest=json.loads(pathlib.Path('runs/X147-heldout-001/assets.json').read_text())
    cache.mkdir(parents=True,exist_ok=True)
    for name,r in manifest.items():
        dest=cache/name
        if not verify(dest,r['bytes'],r['sha256']):
            tmp=cache/(name+'.partial')
            try:
                with urllib.request.urlopen(r['url'],timeout=90) as response,tmp.open('wb') as f:
                    count=0
                    while chunk:=response.read(1024*1024):
                        count+=len(chunk)
                        if count>r['bytes']:raise ValueError('oversized')
                        f.write(chunk)
                if not verify(tmp,r['bytes'],r['sha256']):raise ValueError('hash mismatch: '+name)
                tmp.replace(dest)
            finally:tmp.unlink(missing_ok=True)
        print(name,'verified',r['bytes'],r['sha256'],flush=True)
    runtime=cache/'llama-b13708'
    with tarfile.open(cache/'runtime.tar.gz') as tf:
        if not runtime.exists():
            with tempfile.TemporaryDirectory(dir=cache) as staging:
                tf.extractall(staging,filter='data')
                (pathlib.Path(staging)/runtime.name).rename(runtime)
        for member in tf.getmembers():
            p=cache/member.name
            if member.isfile():
                with tf.extractfile(member) as ref,p.open('rb') as f:
                    if hashlib.file_digest(ref,'sha256').digest()!=hashlib.file_digest(f,'sha256').digest():raise ValueError('runtime content mismatch')
            elif member.issym() and (not p.is_symlink() or p.readlink()!=pathlib.Path(member.linkname)):raise ValueError('runtime link mismatch')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cache',type=pathlib.Path);main(p.parse_args().cache.resolve())
