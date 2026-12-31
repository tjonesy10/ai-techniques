"""Label-free CLadder archive admission. No upstream code execution."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time
import unicodedata
import zipfile

BLOB="6e575fdb82e617103a60bc8ecc1a8a9ce4957d57"
SIZE=7168720
VARIANTS=("aggregate","anticommonsense","balanced","commonsense","easy","hard","noncommonsense")
SALT="X580|"

def sha(b):return hashlib.sha256(b).hexdigest()

def unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:raise ValueError("duplicate member "+k)
        obj[k]=v
    return obj

def norm(s):
    return " ".join(unicodedata.normalize("NFKC",s).casefold().split())

def read_archive(path):
    b=path.read_bytes()
    if len(b)!=SIZE or hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=BLOB:
        raise ValueError("archive identity")
    names=["cladder-v1-meta-models.json"]+["cladder-v1-q-"+v+".json" for v in VARIANTS]
    with zipfile.ZipFile(path) as z:
        info=z.infolist()
        if len({x.filename for x in info})!=len(info) or set(x.filename for x in info)!=set(names+["README.md"]) or sum(x.file_size for x in info)>200_000_000:
            raise ValueError("archive member")
        payload={n:z.read(n) for n in names}
    data={n:json.loads(p,object_pairs_hook=unique) for n,p in payload.items()}
    return sha(b),{n:sha(p) for n,p in payload.items()},data

def rows(data):
    ms=data["cladder-v1-meta-models.json"]
    models={}
    for m in ms:
        k=m["model_id"]
        if type(k)!=int or k in models:raise ValueError("model identity")
        models[k]=m
    all_rows={}
    for v in VARIANTS:
        result=[]
        seen=set()
        for row in data["cladder-v1-q-"+v+".json"]:
            qid=row["question_id"]
            meta=row["meta"]
            mid=meta["model_id"]
            m=models[mid]
            if type(qid)!=int or qid in seen or type(mid)!=int or type(meta["rung"])!=int or meta["rung"] not in (1,2,3):
                raise ValueError("row identity/rung")
            seen.add(qid)
            for k in ("story_id","graph_id"):
                if meta[k]!=m[k] or not isinstance(meta[k],str) or not meta[k]:raise ValueError("model join "+k)
            if not isinstance(meta["query_type"],str) or not meta["query_type"]:raise ValueError("query type")
            triple=[m["background"],row["given_info"],row["question"]]
            if any(not isinstance(s,str) for s in triple) or not triple[0].strip() or not triple[2].strip():
                raise ValueError("prompt schema")
            # Empty given_info is valid for some graph-only queries.
            prompt="\n\n".join(triple)
            result.append({"id":qid,"model":mid,"story":meta["story_id"],"graph":meta["graph_id"],"query":meta["query_type"],
                "rung":meta["rung"],"prompt_sha256":sha(prompt.encode()),"normalized_sha256":sha(norm(prompt).encode())})
        all_rows[v]=result
    return all_rows,len(models)

def freeze(rows):
    counts=Counter(r["normalized_sha256"] for r in rows)
    chosen=[];used_m=set();used_s=set();used_p=set()
    eligible=[r for r in rows if counts[r["normalized_sha256"]]==1]
    ordered=sorted(eligible,key=lambda r:sha((SALT+str(r["id"])).encode()))
    for split in ("qualification","reserved"):
        for rung in (1,2,3):
            n=0
            for r in ordered:
                if r["rung"]!=rung or r["model"] in used_m or r["story"] in used_s or r["normalized_sha256"] in used_p:continue
                chosen.append({**r,"split":split})
                used_m.add(r["model"]);used_s.add(r["story"]);used_p.add(r["normalized_sha256"])
                n+=1
                if n==4:break
    return chosen, len(rows)-len(eligible)

def inventory(variants):
    base=variants["balanced"]
    b_ids={r["id"] for r in base}
    b_norm={r["normalized_sha256"] for r in base}
    out={}
    for v,rs in variants.items():
        n={r["normalized_sha256"] for r in rs};q={r["id"] for r in rs}
        out[v]={"rows":len(rs),"models":len({r["model"] for r in rs}),"stories":len({r["story"] for r in rs}),
          "graph_families":len({r["graph"] for r in rs}),"query_types":dict(Counter(r["query"] for r in rs)),
          "rungs":dict(Counter(r["rung"] for r in rs)), "distinct_normalized":len(n),"balanced_id_overlap":len(q&b_ids),"balanced_prompt_overlap":len(n&b_norm)}
    return out

def run(path,out):
    start,cpu=time.perf_counter(),time.process_time()
    digest, members,data=read_archive(path)
    vs,n=rows(data)
    cohort,excluded=freeze(vs["balanced"])
    result={"archive_sha256":digest,"members":members,"model_count":n,"inventory":inventory(vs),
      "balanced_prompt_inventory_sha256":sha(json.dumps(vs["balanced"],sort_keys=True,separators=(",",":")).encode()),
      "excluded_duplicate_prompt_rows":excluded,"cohort":cohort,
      "cpu_s":time.process_time()-cpu,"wall_s":time.perf_counter()-start}
    out.write_text(json.dumps(result,indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--input",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();run(a.input,a.output)
