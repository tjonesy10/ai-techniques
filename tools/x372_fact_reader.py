"""Actual readers on frozen current/refresh evidence; only hashes and logits published."""
from __future__ import annotations
import argparse,hashlib,json,math,statistics,subprocess,time
from pathlib import Path
from tools.x370_fact_closure import load,norm,tokens,sha,js,Graph
from tools.x368_cold_routing import STATES,BACKENDS,forward,pair
ROOT=Path(__file__).resolve().parents[1];DEST=ROOT/"runs/X372-heldout-001"
MODES=("none","current","refresh")
def read(p):return json.loads(p.read_text())
def prompt(question,facts,answers):
    return "Answer the question using the supplied facts if present. Facts (JSON-encoded): "+json.dumps(facts,ensure_ascii=True)+". Question: "+json.dumps(question,ensure_ascii=True)+". Which answer is correct? A) "+json.dumps(answers[0],ensure_ascii=True)+" B) "+json.dumps(answers[1],ensure_ascii=True)+". Answer:"
def first(aliases):
    return next((x for x in aliases if isinstance(x,str) and norm(x) and len(x)<=100),None)
def prepare(source,evidence):
    raw=(evidence/"evidence.jsonl").read_bytes();frozen=read(ROOT/"runs/X370-heldout-001/manifest.json")
    assert sha(raw)==frozen["evidence_sha256"] and read(evidence/"manifest.json")==frozen
    rows=[json.loads(x) for x in raw.splitlines()]
    data={r["metadata"]["source"]:r for r in load(source,labels=True)}
    chosen=[];seen=set();eligible={}
    pool=[(i,a) for i,x in enumerate(data["factconsolidation_mh_6k"]["answers"]) if (a:=first(x)) is not None]
    for length in ("32k","64k","262k"):
        key="factconsolidation_mh_"+length;d=data[key];g=Graph(d["context"])
        rows1=[x for x in rows if x["source"]==key and x["anchors"] and x["key_changed"]]
        valid=[]
        for x in rows1:
            question=d["questions"][x["index"]]
            assert sha(question)==x["question_sha256"]
            if len(question)>400:continue
            if not all(x["packets"][m]["bytes"]<=1600 and x["packets"][m]["records"]<=18 for m in MODES[1:]):continue
            valid.append(x)
        eligible[length]=len(valid);count=0
        for x in sorted(valid,key=lambda x:sha("x372:case:"+x["id"])):
            question=d["questions"][x["index"]]
            if norm(question) in seen:continue
            seen.add(norm(question))
            aliases=d["answers"][x["index"]];ref=first(aliases)
            assert ref is not None, "missing selected answer"
            allaliases={norm(v) for v in aliases if isinstance(v,str)}
            dd=[(i,v) for i,v in pool if norm(v) not in allaliases]
            assert dd
            di,distractor=min(dd,key=lambda q:(len(tokens(q[1]))!=len(tokens(ref)),abs(len(q[1])-len(ref)),sha("x372:distractor:"+x["id"]+":"+str(q[0]))))
            order=int(sha("x372:order:"+x["id"]),16)%2
            opts=[ref,distractor] if order==0 else [distractor,ref]
            packets={"none":""}
            for mode in MODES[1:]:
                z=x["packets"][mode];positions=z["positions"]
                assert [sha(g.lines[i]) for i in positions]==z["digests"]
                packets[mode]="\n".join(g.lines[i] for i in positions)
            record=dict(case=x["id"],source=key,index=x["index"],question_sha256=sha(question),distractor_index=di,
                        answer_digest=sha(ref),distractor_digest=sha(distractor),aliases=sorted(sha(a) for a in allaliases),
                        first_order=order,packets={mode:sha(v) for mode,v in packets.items()},packet_bytes={mode:len(v.encode()) for mode,v in packets.items()})
            chosen.append((record,question,opts,packets));count+=1
            if count==2:break
        assert count==2, "insufficient structurally eligible cohort"
    pending=[];cases=[]
    for record,q,opts,packets in chosen:
        for mode in MODES:
            cid=sha("x372:pair:"+record["case"]+":"+mode)
            options=[opts,opts[::-1]];ps=[prompt(q,packets[mode],a) for a in options]
            meta=dict(id_sha256=cid,case=record["case"],mode=mode,option_digests=[[sha(x) for x in a] for a in options],
                      prompts=[sha(s) for s in ps])
            pending.append((meta,record,options,ps));cases.append(meta)
    pending.sort(key=lambda z:sha("x372:sequence:"+z[0]["id_sha256"]));cases.sort(key=lambda z:sha("x372:sequence:"+z["id_sha256"]))
    manifest=dict(source_evidence_sha256=frozen["evidence_sha256"],eligible=eligible,chosen=[z[0] for z in chosen],pairs=cases,model_pins={k:list(STATES[k]) for k in BACKENDS})
    return manifest,pending,chosen

def verify_bins(workspace,binpath,out):
    receipts={}
    for b in BACKENDS:
        t=time.process_time();start=time.perf_counter()
        family,filename,rev,digest,loops=STATES[b];runtime=workspace/family/"llama.cpp";path=workspace/family/filename
        assert subprocess.check_output(["git","-C",str(runtime),"rev-parse","HEAD"],text=True).strip()==rev
        with path.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==digest
        pin=read(binpath/(b+".pin.json"));assert pin==read(ROOT/"runs/X368-heldout-001"/(b+".pin.json"))
        assert sha((binpath/(b+".bin")).read_bytes())==pin["exe_sha256"]
        receipts[b]=dict(pin=pin,cpu_s=time.process_time()-t,wall_s=time.perf_counter()-start)
    out.mkdir(parents=True,exist_ok=True);(out/"checksum.json").write_text(js(receipts))

def run(source,evidence,workspace,binpath,out,b):
    manifest,pending,_=prepare(source,evidence);assert manifest==read(DEST/"manifest.json")
    out.mkdir(parents=True,exist_ok=True)
    proc,rows=forward(workspace,binpath,out,b,pending)
    pairs=pair(rows);results={}
    for meta,r,opts,ps in pending:
        cid=meta["id_sha256"];z=pairs.get(cid)
        gold=r["answer_digest"]
        results[cid]=dict(case=r["case"],mode=meta["mode"],gold=gold,pair=z,correct=z is not None and z["choice"]==gold,
                          gold_prob=None if z is None else z["q"] if z["candidate"]==gold else 1-z["q"])
    (out/"result.json").write_text(js(dict(backend=b,model_process=proc,rows=rows,results=results)))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path);p.add_argument("--evidence",type=Path);p.add_argument("--workspace",type=Path);p.add_argument("--binpath",type=Path);p.add_argument("--output",type=Path,required=True);p.add_argument("--backend",choices=BACKENDS);p.add_argument("--prepare",action="store_true");p.add_argument("--checksum",action="store_true");a=p.parse_args()
    if a.prepare:
        mf,_,_=prepare(a.source,a.evidence);a.output.mkdir(parents=True,exist_ok=True);(a.output/"manifest.json").write_text(js(mf))
    elif a.checksum:verify_bins(a.workspace,a.binpath,a.output)
    else:run(a.source,a.evidence,a.workspace,a.binpath,a.output,a.backend)
