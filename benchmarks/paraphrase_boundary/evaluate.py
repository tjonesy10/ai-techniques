import argparse,hashlib,json,sys,platform,time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.checked_normalization import normalize,verify_normalization,lossy_baseline
from src.source_certificates import ground,produce
from src.certificate_check import check
from src.external_logic import classification
from benchmarks.paraphrase_boundary.fixtures import VARIANTS,KINDS,COUNT,START,transform,expected

def decide(text,mode):
    before=time.perf_counter_ns()
    try:
        if mode=="strict":target=text;receipt=None
        elif mode=="checked":target,receipt=normalize(text)
        else:target=lossy_baseline(text);receipt=None
        if receipt is not None:
            assert verify_normalization(text,target,receipt),"normalizer/checker disagreement"
        p=ground(target);pair=[]
        for side in ("not_query","query"):
            cert,_=produce(p,side);result=check(p,side,cert);pair.append(result["sat"])
        result=dict(answer=classification(tuple(pair)),target_sha=hashlib.sha256(target.encode()).hexdigest())
        if receipt is not None:result["receipt"]=receipt
    except (ValueError,TimeoutError) as e:
        result=dict(answer="abstain",error=type(e).__name__+":"+str(e))
    result["ns"]=time.perf_counter_ns()-before
    return result

def main(data,out):
    start=datetime.now(timezone.utc).isoformat();out.mkdir(parents=True,exist_ok=True);ih={};oh={}
    for kind in KINDS:
        name=f"{kind}-{START}.jsonl";raw=(data/name).read_bytes();ih[name]=hashlib.sha256(raw).hexdigest();lines=raw.decode().splitlines();assert len(lines)==COUNT
        rows=[]
        for i,l in enumerate(lines,START):
            x=json.loads(l)
            r=dict(kind=kind,line=i,id=x["id"],label=x["answer"],source_sha=hashlib.sha256(l.encode()).hexdigest(),variants=[])
            for v in VARIANTS:
                t=transform(x["context"],v)
                results={m:decide(t,m) for m in ("strict","checked","lossy")}
                r["variants"].append(dict(variant=v,changed=t!=x["context"],expected=expected(x["answer"],v),input_sha=hashlib.sha256(t.encode()).hexdigest(),results=results))
            rows.append(r)
        payload="".join(json.dumps(r,separators=(",",":"))+"\n" for r in rows)
        # Per 8 rows keeps proof receipt files manageable.
        for j in range(0,len(rows),8):
            fn=f"{kind}-{START+j}.jsonl";part="".join(json.dumps(r,separators=(",",":"))+"\n" for r in rows[j:j+8])
            (out/fn).write_text(part);oh[fn]=hashlib.sha256(part.encode()).hexdigest()
    (out/"report.json").write_text(json.dumps(dict(started_at=start,completed_at=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),input_hashes=ih,output_hashes=oh,rows=COUNT*len(KINDS),variants=len(VARIANTS)),indent=2)+"\n")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();main(a.data,a.out)
