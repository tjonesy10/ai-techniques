import argparse
from datetime import datetime,timezone
import hashlib,json,platform,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.source_certificates import ground,produce
from src.external_logic import classification
STARTS=(501,1201,1501,2501)
COUNT=64
KINDS=("ordinary","hard")
SIDES=("not_query","query")


def main(data,out):
    started=datetime.now(timezone.utc).isoformat();out.mkdir(parents=True,exist_ok=True)
    ih={};oh={}
    for kind in KINDS:
        for start in STARTS:
            name=f"{kind}-{start}.jsonl";raw=(data/name).read_bytes();ih[name]=hashlib.sha256(raw).hexdigest()
            rows=raw.decode().splitlines();assert len(rows)==COUNT
            entries=[]
            for i,l in enumerate(rows,start):
                x=json.loads(l);r=dict(kind=kind,line=i,id=x["id"],label=x["answer"],source_sha=hashlib.sha256(l.encode()).hexdigest())
                try:
                    p=ground(x["context"]);certs=[];times=[];nodes=[]
                    for side in SIDES:
                        t=time.perf_counter_ns();cert,n=produce(p,side);times.append(time.perf_counter_ns()-t);certs.append(cert);nodes.append(n)
                    r.update(clauses=len(p.clauses),atoms=len(p.atoms),sentences=len({s for s,_ in p.origins}),claim=classification(tuple(c["kind"]=="sat" for c in certs)),certificates=certs,producer_ns=times,producer_nodes=nodes)
                except (ValueError,TimeoutError) as ex:
                    r.update(error=str(ex))
                entries.append(r)
            payload="".join(json.dumps(r,separators=(",",":"))+"\n" for r in entries)
            (out/name).write_text(payload);oh[name]=hashlib.sha256(payload.encode()).hexdigest()
    (out/"report.json").write_text(json.dumps(dict(started_at=started,completed_at=datetime.now(timezone.utc).isoformat(),python=platform.python_version(),input_hashes=ih,output_hashes=oh,rows=len(oh)*COUNT),indent=2)+"\n")

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--data",type=Path,required=True);a.add_argument("--out",type=Path,required=True);v=a.parse_args();main(v.data,v.out)
