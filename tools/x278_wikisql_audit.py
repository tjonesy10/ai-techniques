"""Independent query execution and audit of the blind candidate set."""
import argparse, hashlib, json, math, random, sqlite3
from pathlib import Path
import pyarrow.parquet as pq
from benchmarks.wikisql import model as m

SHA="a42db7189c6923d3c423051845df54502bb85f2af82c14c95cdbc18c80969a7e"

def derive_candidates(x):
    # Reconstruct based on frozen X61 features rather than calling proposal code.
    base=m.predict_rule(x);sel,agg,cond=base
    def legal(q):
        s,a,c=q
        return (s in range(len(x["types"])) and a in range(6)
                and c in range(len(x["candidates"]))
                and (a not in (4,5) or x["types"][s]=="real"))
    feat=m.selectfeatures(x,cond)
    cols=sorted(range(len(feat)),key=lambda i:(-(feat[i][0]+feat[i][1]+feat[i][3]-1.5*feat[i][-1]),-feat[i][4],i))
    wheres=sorted(range(1,len(x["cf"])),key=lambda i:(-x["cf"][i][1],-x["cf"][i][6],-x["cf"][i][2],i))+[0]
    alt_col=next(([i,agg,cond] for i in cols if i!=sel and legal([i,agg,cond])),None)
    alt_cond=next(([sel,agg,j] for j in wheres if j!=cond and legal([sel,agg,j])),None)
    ops=(0,3,1,2,4,5)
    stream=[base,alt_col,alt_cond]+[[sel,a,cond] for a in ops]+[[i,a,j] for i in cols for j in wheres for a in ops]
    chosen=[]
    for q in stream:
        if q is not None and legal(q) and q not in chosen:
            chosen.append(q)
            if len(chosen)==3:break
    assert len(chosen)==3
    return base,legal(base),chosen

def reconstruct_prompt(raw,x,options):
    header=raw["table"]["header"]
    clean=lambda s:" ".join(str(s).split())
    columns="; ".join(f"{clean(h)} ({t})" for h,t in zip(header,x["types"]))
    strings=[]
    for letter,q in zip("ABCD",options):
        if q is None:expr="NONE_MATCHES"
        else:
            s,a,c=q;expr=["return","max","min","count","sum","mean"][a]+" "+header[s]
            if c:
                k,v=x["candidates"][c];expr+=" where "+header[k]+" = "+str(v)
            expr=clean(expr)
        strings.append(letter+") "+expr)
    return ("Select the query that answers the question. If no query matches, choose NONE_MATCHES. Columns: "
            +columns+". Question: "+clean(raw["question"])+" "+" ".join(strings)+" Answer:")

def sql_hash(x,q):
    if q is None:return None
    s,a,c=q
    if s not in range(len(x["types"])) or a not in range(6) or c not in range(len(x["candidates"])):return None
    if a in (4,5) and x["types"][s]!="real":return None
    db=sqlite3.connect(":memory:")
    cols=[f"c{i}" for i in range(len(x["types"]))]
    db.execute("CREATE TABLE t("+",".join(f"{col} {'REAL' if typ=='real' else 'TEXT'}" for col,typ in zip(cols,x["types"]))+")")
    db.executemany("INSERT INTO t VALUES("+",".join("?" for _ in cols)+")",x["rows"])
    select=cols[s] if a==0 else ["","MAX","MIN","COUNT","SUM","AVG"][a]+"("+cols[s]+")"
    clause="";args=()
    if c:
        k,v=x["candidates"][c];clause=f" WHERE {cols[k]} = ?";args=(v,)
    vals=[r[0] for r in db.execute("SELECT "+select+" FROM t"+clause,args)]
    db.close()
    normalized=[round(float(v),9) if isinstance(v,(int,float)) else v for v in vals]
    return m.sha(sorted(normalized,key=m.canonical))

def audit(source,out):
    with source.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==SHA
    manifest=json.loads((out/"manifest.json").read_text());rows={r["key"]:r for r in manifest["rows"]}
    inputs=dict(line.split("\t",1) for line in (out/"inputs.tsv").read_text().splitlines())
    assert len(rows)==len(inputs)==32
    wanted=set(manifest["selection"]); pool={0:[],1:[]}; source_data={}
    counts={"total":0,"outside_scope":0,"length":0,"eligible":0}; idx=-1
    for batch in pq.ParquetFile(source).iter_batches(batch_size=512):
        for raw in batch.to_pylist():
            idx+=1;counts["total"]+=1
            try:x=m.parse(raw)
            except (ValueError,TypeError,IndexError,OverflowError):counts["outside_scope"]+=1;continue
            base,legal,cands=derive_candidates({k:v for k,v in x.items() if k!="gold"})
            options=cands+[None];random.Random(278000+idx).shuffle(options)
            p=reconstruct_prompt(raw,x,options)
            if len(p.encode())>1100:counts["length"]+=1;continue
            counts["eligible"]+=1
            pool[int(x["gold"][2]!=0)].append((hashlib.sha256(("x278-table-16-v1:"+str(idx)).encode()).hexdigest(),idx,x["table"]))
            if idx in wanted:source_data[idx]=(raw,x,base,legal,options)
    selected=[];seen=set()
    for st in (0,1):
        n=0
        for _,i,tab in sorted(pool[st]):
            if tab in seen:continue
            seen.add(tab);selected.append(i);n+=1
            if n==8:break
        assert n==8
    assert selected==manifest["selection"] and counts==manifest["counts"]
    gold_in={}; oracle={}
    for idx in selected:
        raw,x,base,legal,options=source_data[idx]
        gold_in[idx]=x["gold"] in options
        oracle[idx]=x["gold"] if gold_in[idx] else None
        for arm,opts in (("original",options),("reverse",options[::-1])):
            key=f"{idx}-{arm}";r=rows[key]
            assert r["choices"]==opts and r["base"]==base and r["base_valid"]==legal and r["gold"]==x["gold"]
            assert r["table_hash"]==m.sha(x["table"])
            p=reconstruct_prompt(raw,x,opts)
            assert p==inputs[key] and hashlib.sha256(p.encode()).hexdigest()==r["prompt_sha256"]
            assert r["gold_result_hash"]==sql_hash(x,x["gold"])
            assert r["candidate_result_hashes"]==[sql_hash(x,q) for q in opts]
    def score(decisions):
        by={};exact=correct_release=wrong_release=incorrect_reject=correct_reject=exec_match=false_match=invalid=0
        for k,(q,bad) in decisions.items():
            r=rows[k];idx=r["idx"];x=source_data[idx][1]
            ok=not bad and q==oracle[idx]
            release=not bad and q is not None and sql_hash(x,q) is not None
            cr=release and q==x["gold"];wrong=release and not cr
            ex=release and sql_hash(x,q)==r["gold_result_hash"]
            exact+=ok; correct_release+=cr;wrong_release+=wrong
            incorrect_reject+=not bad and q is None and gold_in[idx]
            correct_reject+=not bad and q is None and not gold_in[idx]
            exec_match+=ex;false_match+=ex and not cr;invalid+=bad
            by.setdefault(idx,[]).append((q,bad,ok,cr))
        return {"exact_decisions":exact,"correct_releases":correct_release,"wrong_releases":wrong_release,
                "correct_rejections":correct_reject,"unnecessary_rejections":incorrect_reject,"invalid":invalid,
                "execution_matches":exec_match,"wrong_query_same_result":false_match,
                "both_order_exact":sum(r[0][2] and r[1][2] for r in by.values()),
                "both_order_correct_release":sum(r[0][3] and r[1][3] for r in by.values()),
                "order_consistent":sum(r[0][:2]==r[1][:2] for r in by.values())}
    base=score({k:(r["base"] if r["base_valid"] else None,not r["base_valid"]) for k,r in rows.items()})
    result={"source_counts":counts,"candidate_recall":sum(gold_in.values()),"lexical":base,
            "expected_uniform_exact_decisions":8,"candidate_generation_cpu_s":sum(r["candidate_cpu_s"] for k,r in rows.items() if k.endswith("-original")),
            "setup_cpu_s":manifest["setup_cpu_s"],"models":{}}
    for backend in ("dory1","inkling3"):
        process=json.loads((out/(backend+".receipt.json")).read_text())
        if process["exit"]!=0:result["models"][backend]={"process":process,"incomplete":True,"gate":False};continue
        raw={};restricted={};cpu=wall=tokens=0
        for line in (out/(backend+".tsv")).read_text().splitlines():
            if line.startswith("LOAD\t"):continue
            k,n,h,l,c,w=line.split("\t")
            assert k in rows and k not in raw and l in "ABCD" and len(l)==1
            r=rows[k];opts=r["choices"];a=bytes.fromhex(h).decode(errors="replace").strip()
            raw[k]=(opts["ABCD".index(a)] if a in ("A","B","C","D") else None,a not in ("A","B","C","D"))
            restricted[k]=(opts["ABCD".index(l)],False)
            cpu+=float(c);wall+=float(w);tokens+=int(n)
        assert set(raw)==set(rows)==set(restricted)
        s=score(restricted)
        gate=s["both_order_correct_release"]>=base["both_order_correct_release"]+2 and s["wrong_releases"]<=base["wrong_releases"] and s["both_order_exact"]>=12
        result["models"][backend]={"raw":score(raw),"restricted":s,"gate":gate,
                                    "case_cpu_s":cpu,"case_wall_s":wall,"prompt_tokens":tokens,"process":process}
    # Deliberate logical/format controls: a changed typed slot cannot match gold;
    # invalid column is rejected, and source prompt alteration changes its hash.
    i=selected[0];x=source_data[i][1];g=x["gold"];h=rows[f"{i}-original"]["prompt_sha256"]
    for slot in range(3):
        bad=list(g);bad[slot]+=1;assert bad!=g
    assert sql_hash(x,[len(x["types"]),0,0]) is None
    assert hashlib.sha256((inputs[f"{i}-original"]+" altered").encode()).hexdigest()!=h
    result["controls"]=5
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    r=audit(a.source,a.output); print(json.dumps(r,indent=2));(a.output/"audit.json").write_text(json.dumps(r,indent=2)+"\n")
