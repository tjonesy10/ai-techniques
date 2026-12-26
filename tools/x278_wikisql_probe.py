"""Blind typed candidate generation over pinned WikiSQL, with actual CPU model proposals."""
import argparse, hashlib, json, random, time
from pathlib import Path
import pyarrow.parquet as pq
from benchmarks.wikisql import model as m
from tools.x272_openbook_probe import run

SHA="a42db7189c6923d3c423051845df54502bb85f2af82c14c95cdbc18c80969a7e"
SALT="x278-table-16-v1:"
AGG=("return","max","min","count","sum","mean")

def valid(x,q):
    s,a,c=q
    return 0<=s<len(x["types"]) and 0<=a<6 and 0<=c<len(x["candidates"]) and not(a in (4,5) and x["types"][s]!="real")

def proposals(x):
    # x is stripped of label fields before candidate generation.
    base=m.predict_rule(x);s,a,c=base
    made=[]
    def add(q):
        if valid(x,q) and q not in made:made.append(q)
    add(base)
    f=m.selectfeatures(x,c)
    rank=sorted(range(len(f)),key=lambda i:(f[i][0]+f[i][1]+f[i][3]-1.5*f[i][-1],f[i][4],-i),reverse=True)
    for i in rank:
        if i!=s and valid(x,[i,a,c]):add([i,a,c]);break
    rankc=sorted(range(1,len(x["cf"])),key=lambda i:(x["cf"][i][1],x["cf"][i][6],x["cf"][i][2],-i),reverse=True)+[0]
    for j in rankc:
        if j!=c and valid(x,[s,a,j]):add([s,a,j]);break
    for op in (0,3,1,2,4,5):add([s,op,c])
    for i in rank:
        for j in rankc:
            for op in (0,3,1,2,4,5):
                if len(made)>=3:break
                add([i,op,j])
    assert len(made)>=3
    return base,made[:3]

def choice_text(x,header,q):
    if q is None:return "NONE_MATCHES"
    s,a,c=q; where=x["candidates"][c]
    w="" if where is None else " where "+header[where[0]]+" = "+str(where[1])
    return AGG[a]+" "+header[s]+w

def prompt(raw,x,opts):
    h=raw["table"]["header"]
    one=lambda t:" ".join(str(t).split())
    cols="; ".join(one(v)+" ("+typ+")" for v,typ in zip(h,x["types"]))
    choices=" ".join(l+") "+one(choice_text(x,h,q)) for l,q in zip("ABCD",opts))
    return "Select the query that answers the question. If no query matches, choose NONE_MATCHES. Columns: "+cols+". Question: "+one(x["question"])+" "+choices+" Answer:"

def candidate_rows(source):
    if hashlib.file_digest(source.open("rb"),"sha256").hexdigest()!=SHA:raise ValueError("source hash mismatch")
    strata={0:[],1:[]}; counts={"total":0,"outside_scope":0,"length":0,"eligible":0}
    idx=-1
    for batch in pq.ParquetFile(source).iter_batches(batch_size=512):
        for raw in batch.to_pylist():
            idx+=1; counts["total"]+=1
            try:x=m.parse(raw)
            except (ValueError,TypeError,IndexError,OverflowError):counts["outside_scope"]+=1;continue
            y={k:v for k,v in x.items() if k!="gold"}
            base,cands=proposals(y)
            o=cands+[None]
            random.Random(278000+idx).shuffle(o)
            p=prompt(raw,y,o)
            # Include both orders, though same UTF-8 length.
            if len(p.encode())>1100:counts["length"]+=1;continue
            counts["eligible"]+=1
            strata[int(x["gold"][2]!=0)].append((hashlib.sha256((SALT+str(idx)).encode()).hexdigest(),idx,x["table"]))
    used=set(); selected=[]
    for st in (0,1):
        group=[]
        for _,idx,tab in sorted(strata[st]):
            if tab in used:continue
            used.add(tab);group.append(idx)
            if len(group)==8:break
        assert len(group)==8
        selected+=group
    return selected,counts

def prepare(source,out):
    t=time.process_time(); selected,counts=candidate_rows(source);setup=time.process_time()-t
    wanted=set(selected);allrows={}
    idx=-1
    for batch in pq.ParquetFile(source).iter_batches(batch_size=512):
        for raw in batch.to_pylist():
            idx+=1
            if idx in wanted:allrows[idx]=raw
    manifest=[]; inputs=[]
    for idx in selected:
        raw=allrows[idx];x=m.parse(raw);y={k:v for k,v in x.items() if k!="gold"}
        t=time.process_time();base,cands=proposals(y);cost=time.process_time()-t
        o=cands+[None];random.Random(278000+idx).shuffle(o)
        for arm,opts in (("original",o),("reverse",o[::-1])):
            p=prompt(raw,y,opts);key=f"{idx}-{arm}"
            manifest.append({"key":key,"idx":idx,"table_hash":m.sha(x["table"]),"gold":x["gold"],
                "base":base,"base_valid":valid(y,base),"candidate_cpu_s":cost,
                "choices":opts,"prompt_sha256":hashlib.sha256(p.encode()).hexdigest(),
                "candidate_result_hashes":[m.outcome(q,x) if q is not None else None for q in opts],
                "gold_result_hash":m.outcome(x["gold"],x)})
            inputs.append(key+"\t"+p)
    (out/"manifest.json").write_text(json.dumps({"selection":selected,"counts":counts,"setup_cpu_s":setup,"rows":manifest},indent=2)+"\n")
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")

def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--workspace",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True);prepare(a.source,a.output)
    for backend in ("dory1","inkling3"):print("exit",run(a.workspace,a.output,backend),flush=True)
if __name__=="__main__":main()
