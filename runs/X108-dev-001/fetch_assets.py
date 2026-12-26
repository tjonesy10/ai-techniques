"""Fetch only pinned public asset URLs from this run's manifest; verify byte length and digest."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

p=argparse.ArgumentParser()
p.add_argument('directory',type=Path)
args=p.parse_args()
args.directory.mkdir(parents=True,exist_ok=True)
manifest=json.loads((Path(__file__).parent/'assets.json').read_text())
for name,entry in manifest.items():
    if Path(name).name!=name:
        raise ValueError('invalid asset name')
    dst=args.directory/name
    if not dst.exists():
        tmp=dst.with_suffix(dst.suffix+'.part')
        with urllib.request.urlopen(entry['url'],timeout=90) as source,tmp.open('wb') as out:
            while chunk:=source.read(1<<20):
                out.write(chunk)
        tmp.replace(dst)
    with dst.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    if dst.stat().st_size!=entry['bytes'] or digest!=entry['sha256']:
        raise ValueError('asset mismatch: '+name)
    print(name, digest)
