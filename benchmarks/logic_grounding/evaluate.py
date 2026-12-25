import argparse
from datetime import datetime,timezone
import hashlib,json,platform,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.external_logic import dimacs,solve,classification
from src.logic_grounding import repair_final_query_header,compile_rule_context

STARTS=(301,1001,1601,2201)
COUNT=128
KINDS=("ordinary","hard")
PREVIOUS=(101,701,1301,1901)


def pair(n,c,q):
    out=[]
    for lit in (q,-q):
        t=time.perf_counter_ns()
        sat,w,nodes=solve(n,c+((lit,),))
        out.append(dict(sat=sat,witness=None if w is None else "".join("1" if w[i] else "0" for i in range(1,n+1)),nodes=nodes,ns=time.perf_counter_ns()-t))
    return out


def main(data,previous,out):
    started=datetime.now(timezone.utc).isoformat()
    out.mkdir(parents=True,exist_ok=True)
    hashes={}; outputs={}; previous_hashes={}
    for kind in KINDS:
        seen_ids=set();seen_theories=set()
        for first in PREVIOUS:
            name=f"{kind}-{first}.jsonl"
            raw=(previous/name).read_bytes()
            previous_hashes[name]=hashlib.sha256(raw).hexdigest()
            for line in raw.decode().splitlines():
                x=json.loads(line)
                seen_ids.add(x['id'])
                seen_theories.add(x['context'].split(' $query$ ')[0])
        for first in STARTS:
            name=f"{kind}-{first}.jsonl"
            raw=(data/name).read_bytes()
            hashes[name]=hashlib.sha256(raw).hexdigest()
            items=raw.decode().splitlines()
            assert len(items)==COUNT
            results=[]
            for i,line in enumerate(items,first):
                x=json.loads(line);meta=x['meta']['dimacs']
                r=dict(kind=kind,line=i,id=x['id'],label=x['answer'],source_sha=hashlib.sha256(line.encode()).hexdigest(),prior_id=x['id'] in seen_ids,prior_theory=x['context'].split(' $query$ ')[0] in seen_theories)
                try:
                    dimacs(meta)
                    r['strict_ok']=True
                except ValueError:
                    r['strict_ok']=False
                try:
                    n,c,q,original_n=repair_final_query_header(meta)
                    r.update(n=n,original_n=original_n,query=q,source_pair=pair(n,c,q))
                except (ValueError,TimeoutError) as e:
                    r['source_error']=str(e)
                try:
                    n,c,q=compile_rule_context(x['context'])
                    r.update(text_n=n,text_pair=pair(n,c,-q))
                except (ValueError,TimeoutError) as e:
                    r['text_error']=str(e)
                results.append(r)
            payload="".join(json.dumps(r,separators=(",",":"))+"\n" for r in results)
            (out/name).write_text(payload)
            outputs[name]=hashlib.sha256(payload.encode()).hexdigest()
    (out/'report.json').write_text(json.dumps(dict(started_at=started,completed_at=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),input_hashes=hashes,prior_hashes=previous_hashes,output_hashes=outputs,rows=len(outputs)*COUNT),indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--previous",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    main(a.data,a.previous,a.out)
