"""Prepare a compact per-horizon projection plan from already verified X246 scope requests."""
import argparse,json,time,hashlib,resource
from pathlib import Path
from tools.x243_scope_certificate import load,catalog,want
from tools.x244_scope_projection import canonical,sha

def task(req):
    return sha(canonical({**{k:req[k] for k in ("cik","start","end","roles")},"mode":"coherent_latest_filing"}))
def prepare(source,receipt,out):
    start=time.perf_counter();rows=load(source);exact,_,_,_=catalog(rows)
    actual=json.loads(receipt.read_text());stages=[]
    for horizon in ("initial","plus370","final"):
        entries=[r for r in actual if r["horizon"]==horizon]
        envelopes={};registry={};descriptors={};proposals={}
        for r in entries:
            req=r["target"];key=task(req)
            envelope={"request":req,"roles":{role:sorted(exact.get(want(req,role),[]),key=lambda x:x["id"]) for role in req["roles"]}}
            d=sha(canonical(envelope));envelopes[req["id"]]=envelope;registry[req["id"]]=d
            proposal=r["proposals"]["coherent_latest"];descriptors[key]={"cutoff":r["cutoff"],"digest":d,"request_id":req["id"],"complete":int(proposal is not None)}
            proposals[key]=proposal
        stage={"horizon":horizon,"descriptors":descriptors,"envelopes":envelopes,"registry":registry,"proposals":proposals}
        stage["root"]=sha(canonical({"horizon":horizon,"descriptors":descriptors,"registry":registry}));stages.append(stage)
    out.write_bytes(canonical(stages))
    blobs={sha(canonical(e)):canonical(e) for s in stages for e in s["envelopes"].values()}
    return {"stages":len(stages),"task_checkpoints":sum(len(s["descriptors"]) for s in stages),"unique_envelopes":len(blobs),
            "all_envelope_bytes":sum(len(canonical(e)) for s in stages for e in s["envelopes"].values()),"unique_envelope_bytes":sum(map(len,blobs.values())),
            "plan_sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"prepare_wall_s":time.perf_counter()-start,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("receipt",type=Path);p.add_argument("out",type=Path);a=p.parse_args();print(json.dumps(prepare(a.data,a.receipt,a.out),sort_keys=True,indent=2))
