"""Independently reconstruct X281 model options, selection, SQL and scores."""
import argparse,base64,gzip,hashlib,json,pickle,random,copy
from pathlib import Path
import pyarrow.parquet as pq
from benchmarks.wikisql import model as m
from tools.x271_model_probe import ROOT
from tools.x278_wikisql_audit import sql_hash,reconstruct_prompt
from tools.x279_candidate_audit import independent_pool

SOURCE_SHA="a42db7189c6923d3c423051845df54502bb85f2af82c14c95cdbc18c80969a7e"
MODEL_SHA="1ca10b8e8d24aa3abf13140a58f5255b697ca0a7d11fc25af4a9d397e4d77f62"

def audit(source,model_path,out):
    with source.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==SOURCE_SHA
    b=model_path.read_bytes();assert hashlib.sha256(b).hexdigest()==MODEL_SHA;model=pickle.loads(b)
    prior278=json.loads((ROOT/"runs/X278-heldout-001/manifest.json").read_text())
    prior280=json.loads(gzip.decompress(base64.b64decode((ROOT/"runs/X280-heldout-001/report.json.gz.b64").read_bytes())))
    previous={q["table_hash"] for r in (prior278,prior280) for q in r["rows"]}
    manifest=json.loads((out/"manifest.json").read_text()); rows={r["key"]:r for r in manifest["rows"]}
    inputs=dict(line.split("\t",1) for line in (out/"inputs.tsv").read_text().splitlines())
    assert len(rows)==len(inputs)==32 and manifest["model_sha"]==MODEL_SHA and len(previous)==manifest["prior_unique_tables"]
    st={0:[],1:[]};counts={"total":0,"outside_scope":0,"prior_tables":0,"eligible":0};idx=-1
    for batch in pq.ParquetFile(source).iter_batches(batch_size=512):
        for raw in batch.to_pylist():
            idx+=1;counts["total"]+=1
            try:x=m.parse(raw)
            except (ValueError,IndexError,TypeError,OverflowError):counts["outside_scope"]+=1;continue
            if m.sha(x["table"]) in previous:counts["prior_tables"]+=1;continue
            counts["eligible"]+=1
            st[int(x["gold"][2]!=0)].append((hashlib.sha256(("x281-learned-rank-v1:"+str(idx)).encode()).hexdigest(),idx,raw,x))
    assert counts==manifest["counts"]
    used=set();ids=[];data={};too_long=0
    for group in (0,1):
        n=0
        for _,idx,raw,x in sorted(st[group],key=lambda r:r[:2]):
            if x["table"] in used:continue
            y={k:v for k,v in x.items() if k!="gold"}
            pool=independent_pool(y,model,True)[:3];opts=pool+[None];random.Random(281000+idx).shuffle(opts)
            if len(reconstruct_prompt(raw,x,opts).encode())>1100:too_long+=1;continue
            used.add(x["table"]);ids.append(idx);data[idx]=(raw,x,opts,pool[0]);n+=1
            for arm,choices in (("original",opts),("reverse",opts[::-1])):
                k=f"{idx}-{arm}";r=rows[k]
                assert r["choices"]==choices and r["learned"]==pool[0] and r["gold"]==x["gold"] and r["table_hash"]==m.sha(x["table"])
                assert r["lexical"]==m.predict_rule(y) and r["lexical_valid"]==(sql_hash(x,r["lexical"]) is not None)
                p=reconstruct_prompt(raw,x,choices)
                assert p==inputs[k] and hashlib.sha256(p.encode()).hexdigest()==r["prompt_sha256"]
                assert r["gold_result_hash"]==sql_hash(x,x["gold"])
                assert r["candidate_result_hashes"]==[sql_hash(x,q) for q in choices]
            if n==8:break
        assert n==8
    assert ids==manifest["selection"] and too_long==manifest["too_long"]
    gold_in={i:x["gold"] in opts for i,(_,x,opts,_) in data.items()}
    def score(decisions):
        totals=dict.fromkeys(("exact","correct_release","wrong_release","correct_reject","unnecessary_reject","invalid","execution_match","false_match"),0);by={}
        for k,(q,bad) in decisions.items():
            i=rows[k]["idx"];x=data[i][1];g=x["gold"]
            release=not bad and q is not None and sql_hash(x,q) is not None
            correct=release and q==g;exact=not bad and (q==g or (q is None and not gold_in[i]))
            ex=release and sql_hash(x,q)==rows[k]["gold_result_hash"]
            for name,val in zip(totals,(exact,correct,release and not correct,not bad and q is None and not gold_in[i],not bad and q is None and gold_in[i],bad,ex,ex and not correct)):totals[name]+=val
            by.setdefault(i,[]).append((q,bad,exact,correct,release))
        totals["both_order_exact"]=sum(v[0][2] and v[1][2] for v in by.values())
        totals["both_order_correct_release"]=sum(v[0][3] and v[1][3] for v in by.values())
        totals["order_consistent"]=sum(v[0][:2]==v[1][:2] for v in by.values())
        agree=[v for v in by.values() if v[0][:2]==v[1][:2] and v[0][4] and v[1][4]]
        totals["agreement_only"]={"released":len(agree),"correct":sum(v[0][3] for v in agree),"wrong":sum(not v[0][3] for v in agree)}
        return totals
    base=score({k:(r["learned"],False) for k,r in rows.items()})
    lex=score({k:(r["lexical"] if r["lexical_valid"] else None,not r["lexical_valid"]) for k,r in rows.items()})
    result={"source_counts":counts,"candidate_recall":sum(gold_in.values()),"learned_top1":base,"lexical":lex,"uniform_expected_exact":8,"models":{},
            "rank_cpu_s":manifest["ranking_cpu_s"],"setup_cpu_s":manifest["setup_cpu_s"]}
    for backend in ("dory1","inkling3"):
        proc=json.loads((out/(backend+".receipt.json")).read_text())
        if proc["exit"]!=0:result["models"][backend]={"process":proc,"incomplete":True,"gate":False};continue
        raw={};restricted={}; cpu=wall=tokens=0
        for ln in (out/(backend+".tsv")).read_text().splitlines():
            if ln.startswith("LOAD\t"):continue
            k,n,h,l,c,w=ln.split("\t");assert k in rows and k not in raw and l in "ABCD" and len(l)==1
            opts=rows[k]["choices"];a=bytes.fromhex(h).decode(errors="replace").strip()
            raw[k]=(opts["ABCD".index(a)] if a in ("A","B","C","D") else None,a not in ("A","B","C","D"))
            restricted[k]=(opts["ABCD".index(l)],False);cpu+=float(c);wall+=float(w);tokens+=int(n)
        assert set(raw)==set(rows)==set(restricted)
        s=score(restricted);gate=s["both_order_correct_release"]>=base["both_order_correct_release"]+2 and s["wrong_release"]<=base["wrong_release"] and s["both_order_exact"]>=12
        result["models"][backend]={"raw":score(raw),"restricted":s,"case_cpu_s":cpu,"case_wall_s":wall,"prompt_tokens":tokens,"process":proc,"gate":gate}
    # Mutation controls on a verified candidate receipt, text SUM, and hash.
    i=ids[0];raw,x,choices,_=data[i];r=rows[f"{i}-original"]
    for slot in range(3):
        altered=copy.deepcopy(r);next(q for q in altered["choices"] if q is not None)[slot]+=1
        assert altered["choices"]!=choices
    text_case=next(x for _,x,_,_ in data.values() if "text" in x["types"])
    assert sql_hash(text_case,[text_case["types"].index("text"),4,0]) is None
    assert hashlib.sha256((inputs[f"{i}-original"]+" altered").encode()).hexdigest()!=r["prompt_sha256"]
    result["controls"]=5
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--model",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    r=audit(a.source,a.model,a.output);print(json.dumps(r,indent=2));(a.output/"audit.json").write_text(json.dumps(r,indent=2)+"\n")
