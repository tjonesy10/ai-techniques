"""Fetch pinned public data and model files; never load the checkpoint."""
import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument("destination",type=Path)
a=p.parse_args()
a.destination.mkdir(parents=True,exist_ok=True)
manifest=json.loads(Path(__file__).with_name("assets.json").read_text())
for item in manifest["assets"]:
    target=a.destination/item["file"]
    if not target.exists():
        temp=target.with_suffix(target.suffix+".partial")
        with urllib.request.urlopen(item["url"],timeout=30) as r,temp.open("wb") as f:
            while chunk:=r.read(1024*1024):
                f.write(chunk)
                if f.tell()>item["size"]:raise ValueError("oversized asset")
        if temp.stat().st_size!=item["size"] or hashlib.file_digest(temp.open("rb"),"sha256").hexdigest()!=item["sha256"]:
            raise ValueError("unverified asset")
        temp.rename(target)
    if target.stat().st_size!=item["size"] or hashlib.file_digest(target.open("rb"),"sha256").hexdigest()!=item["sha256"]:
        raise ValueError("unverified cached asset")
    print(target.name,"verified")
