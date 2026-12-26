"""Actual Dory/Inkling reranking after cheap learned candidate retrieval."""
import argparse,base64,gzip,hashlib,json,pickle,random,time
from pathlib import Path
import pyarrow.parquet as pq
from benchmarks.wikisql import model as m
from tools.x271_model_probe import ROOT
from tools.x272_openbook_probe import run
from tools.x278_wikisql_probe import SHA,prompt,valid
from tools.x279_candidate_pool import learned

MODEL_SHA="1ca10b8e8d24aa3abf13140a58f5255b697ca0a7d11fc25af4a9d397e4d77f62"

def read_model(path):
    b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==MODEL_SHA
    return pickle.loads(b) # only self-generated checksum-pinned fit

def exclusions():
    a=json.loads((ROOT/"runs/X278-heldout-001/manifest.json").read_text())
    b=json.loads(gzip.decompress(base64.b64decode((ROOT/"runs/X280-heldout-001/report.json.gz.b64").read_bytes())))
    return {r["table_hash"] for r in a["rows"]}|{r["table_hash"] for r in b["rows"]}

def prepare(source,model,out):
    with source.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==SHA
    ts=time.process_time();excluded=exclusions();strata={0:[],1:[]};counts={"total":0,"outside_scope":0,"prior_tables":0,"eligible":0};idx=-1
    for batch in pq.ParquetFile(source).iter_batches(batch_size=512):
        for raw in batch.to_pylist():
            idx+=1;counts["total"]+=1
            try:x=m.parse(raw)
            except (ValueError,IndexError,TypeError,OverflowError):counts["outside_scope"]+=1;continue
            if m.sha(x["table"]) in excluded:counts["prior_tables"]+=1;continue
            counts["eligible"]+=1
            strata[int(x["gold"][2]!=0)].append((hashlib.sha256(("x281-learned-rank-v1:"+str(idx)).encode()).hexdigest(),idx,raw,x))
    used=set();selected=[];rows=[];inputs=[];too_long=0;rank_cpu=0
    for st in (0,1):
        n=0
        for _,idx,raw,x in sorted(strata[st],key=lambda r:r[0:2]):
            if x["table"] in used:continue
            y={k:v for k,v in x.items() if k!="gold"}
            t=time.process_time();three=learned(y,model)[:3];cost=time.process_time()-t;rank_cpu+=cost
            assert len(three)==3
            opts=three+[None];random.Random(281000+idx).shuffle(opts)
            p=prompt(raw,y,opts)
            if len(p.encode())>1100:too_long+=1;continue
            used.add(x["table"]);selected.append(idx);n+=1;lex=m.predict_rule(y)
            for arm,choices in (("original",opts),("reverse",opts[::-1])):
                p=prompt(raw,y,choices);key=f"{idx}-{arm}"
                rows.append({"key":key,"idx":idx,"table_hash":m.sha(x["table"]),"gold":x["gold"],"learned":three[0],"lexical":lex,
                    "lexical_valid":valid(y,lex),"choices":choices,"prompt_sha256":hashlib.sha256(p.encode()).hexdigest(),
                    "candidate_result_hashes":[m.outcome(q,x) if q is not None else None for q in choices],"gold_result_hash":m.outcome(x["gold"],x)})
                inputs.append(key+"\t"+p)
            if n==8:break
        assert n==8,"insufficient distinct tables; stop before inference"
    (out/"manifest.json").write_text(json.dumps({"model_sha":MODEL_SHA,"selection":selected,"counts":counts,"too_long":too_long,"prior_unique_tables":len(excluded),
        "setup_cpu_s":time.process_time()-ts,"ranking_cpu_s":rank_cpu,"rows":rows},indent=2)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True);prepare(a.source,read_model(a.model),a.output)
    for backend in ("dory1","inkling3"):print("exit",run(a.workspace,a.output,backend),flush=True)
if __name__=="__main__":main()
