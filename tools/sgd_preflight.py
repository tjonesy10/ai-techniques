"""Pre-score, raw source structure and content-digest checks for original SGD."""
from collections import Counter
import hashlib
import json
from pathlib import Path

def sha(data):
    return hashlib.sha256(data).hexdigest()

def census(root, pins):
    ids=set(); contents=set(); structure=[]
    # Pin all source files, including the schema.
    for name, expected in sorted(pins.items()):
        blob=(Path(root)/name).read_bytes()
        if sha(blob)!=expected: raise ValueError("source SHA256 mismatch: "+name)
        if name=="schema.json": continue
        ds=json.loads(blob); services=Counter(); single=streams=0
        for d in ds:
            identifier=d["dialogue_id"]
            if identifier in ids: raise ValueError("duplicate dialogue ID")
            ids.add(identifier)
            canonical={k:v for k,v in d.items() if k!="dialogue_id"}
            contents.add(sha(json.dumps(canonical,sort_keys=True,separators=(",",":")).encode()))
            services[len(d["services"])]+=1
            user=[t for t in d["turns"] if t["speaker"]=="USER"]
            if len(d["services"])==1 and len(user)>=2 and all(len(t["frames"])==1 and t["frames"][0]["service"]==d["services"][0] for t in user): single+=1
            counts=Counter()
            for t in user:
                slots=Counter(f["service"] for f in t["frames"])
                for s,n in slots.items():
                    if n==1 and s in d["services"]:counts[s]+=1
            streams+=sum(n>=2 for n in counts.values())
        structure.append(dict(file=name,sha256=expected,dialogues=len(ds),services=dict(sorted(services.items())),single_eligible=single,service_streams=streams))
    return ids,contents,structure

def preflight(target,pins,previous,*,min_streams=0,min_single=0):
    ids,content,structure=census(target,pins)
    overlaps=[]
    for name,root,other in previous:
        i,c,_=census(root,other)
        overlaps.append(dict(source=name,id_overlap=len(ids&i),content_overlap=len(content&c)))
    if any(x["id_overlap"] or x["content_overlap"] for x in overlaps):
        raise ValueError("source overlap: "+json.dumps(overlaps))
    singles=sum(x["single_eligible"] for x in structure)
    streams=sum(x["service_streams"] for x in structure)
    if not ids or singles<min_single or streams<min_streams:
        raise ValueError(f"insufficient source structure: {len(ids)=} {singles=} {streams=}")
    return dict(dialogues=len(ids),unique_content=len(content),single_eligible=singles,service_streams=streams,files=structure,overlaps=overlaps)
