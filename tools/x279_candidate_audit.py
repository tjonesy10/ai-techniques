"""Check matched-K retrieval counts and independently reconstruct candidate ranking."""
import argparse,hashlib,json,pickle,copy
from pathlib import Path
import pyarrow.parquet as pq
from benchmarks.wikisql import model as m
from tools.x278_wikisql_audit import derive_candidates
from tools.x279_candidate_pool import PINS

def independent_pool(x,model,learn):
    n=len(x["types"]); conditions=len(x["candidates"])
    if learn:
        w=model["where"].decision_function(x["cf"])
        wr=sorted(range(conditions),key=lambda c:(-w[c],c))
        scores=model["agg"].decision_function([x["question"]])[0]
        ar=[int(model["agg"].classes_[j]) for j in sorted(range(len(scores)),key=lambda j:(-scores[j],j))]
    else:
        wr=sorted(range(1,conditions),key=lambda i:(-x["cf"][i][1],-x["cf"][i][6],-x["cf"][i][2],i))+[0]
        a=m.ruleagg(x["q"]);ar=[a]+[j for j in (0,3,1,2,4,5) if j!=a]
    rankw={c:j for j,c in enumerate(wr)};ranka={a:j for j,a in enumerate(ar)};ranks={}
    for c in range(conditions):
        f=m.selectfeatures(x,c)
        if learn:
            vals=model["select"].decision_function(f)
            order=sorted(range(n),key=lambda s:(-vals[s],s))
        else:
            order=sorted(range(n),key=lambda s:(-(f[s][0]+f[s][1]+f[s][3]-1.5*f[s][-1]),-f[s][4],s))
        ranks[c]={s:j for j,s in enumerate(order)}
    def key(q):
        s,a,c=q;rw=rankw[c];rs=ranks[c][s];ra=ranka[a]
        return rw+rs+ra,rw,rs,ra,q
    order=sorted([[s,a,c] for s in range(n) for a in range(6) for c in range(conditions)
                  if a not in (4,5) or x["types"][s]=="real"],key=key)
    if not learn:
        _,_,first=derive_candidates(x)
        order=first+[q for q in order if q not in first]
    return order[:10]

def mixed(lrn,lex):
    result=[]
    for j in range(10):
        for pool in (lrn,lex):
            if j<len(pool) and pool[j] not in result:result.append(pool[j])
    return result[:10]

def audit(source,out,limit=300,minimum=200,salt="x279-candidate-census-v1:",expected_model_sha=None):
    for name,sha in PINS.items():
        with (source/(name+".parquet")).open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==sha
    r=json.loads((out/"report.json").read_text());b=(out/"model.pkl").read_bytes()
    assert hashlib.sha256(b).hexdigest()==r["fit"]["sha"] and len(b)==r["fit"]["bytes"]
    assert r["selection_config"]=={"limit":limit,"minimum":minimum,"salt":salt}
    if expected_model_sha is not None:assert r["fit"]["sha"]==expected_model_sha
    model=pickle.loads(b) # self-generated frozen artifact checked above
    manifest={row["idx"]:row for row in r["rows"]};assert len(manifest)==len(r["rows"])
    counts={"total":0,"outside_scope":0,"eligible":0};pool={0:[],1:[]};selected_data={};i=-1
    for batch in pq.ParquetFile(source/"test.parquet").iter_batches(batch_size=512):
        for raw in batch.to_pylist():
            i+=1;counts["total"]+=1
            try:x=m.parse(raw)
            except (ValueError,IndexError,OverflowError,TypeError):counts["outside_scope"]+=1;continue
            counts["eligible"]+=1
            pool[int(x["gold"][2]!=0)].append((hashlib.sha256((salt+str(i)).encode()).hexdigest(),i,x["table"]))
            if i in manifest:selected_data[i]=x
    ids=[];used=set();balance=[]
    for st in (0,1):
        n=0
        for _,i,tab in sorted(pool[st]):
            if tab in used:continue
            used.add(tab);ids.append(i);n+=1
            if n==limit:break
        balance.append(n)
    assert min(balance)>=minimum and ids==r["selection"] and set(ids)==set(manifest)==set(selected_data) and counts==r["source_counts"] and balance==r["balance"]
    for name in ("train","validation"):
        for batch in pq.ParquetFile(source/(name+".parquet")).iter_batches(batch_size=512,columns=["table.id"]):
            assert not used&{raw["table"]["id"] for raw in batch.to_pylist()}
    summary={};totals={name:{str(k):0 for k in (1,3,5,10)} for name in ("lexical","learned","hybrid")}
    for i in ids:
        x=selected_data[i];row=manifest[i];g=x["gold"];assert row["gold"]==g and row["table_hash"]==m.sha(x["table"])
        y={k:v for k,v in x.items() if k!="gold"}
        lex=independent_pool(y,model,False);lrn=independent_pool(y,model,True)
        pools={"lexical":lex,"learned":lrn,"hybrid":mixed(lrn,lex)}
        assert row["pools"]==pools
        for name,p in pools.items():
            assert len(p)==len(set(map(tuple,p)))
            for k in (1,3,5,10):
                z=summary.setdefault(name+"/"+str(int(g[2]!=0))+"/"+str(k),{"total":0,"covered":0,"candidates":0})
                z["total"]+=1;z["covered"]+=g in p[:k];z["candidates"]+=len(p[:k]);totals[name][str(k)]+=g in p[:k]
    assert totals==r["totals"] and summary==r["summary"]
    gates={name:totals[name]["3"]>=.8*len(ids) and totals[name]["3"]-totals["lexical"]["3"]>=.1*len(ids) for name in ("learned","hybrid")}
    assert gates==r["gate"]
    # Corruption checks use actual reconstructed row/domain contract, not result equality.
    row=manifest[ids[0]];p=row["pools"];lex=independent_pool(selected_data[ids[0]],model,False)
    changed=copy.deepcopy(p);changed["lexical"][0][0]+=1
    duplicate=copy.deepcopy(p);duplicate["lexical"][1]=duplicate["lexical"][0]
    swapped=copy.deepcopy(p);swapped["lexical"][:2]=swapped["lexical"][:2][::-1]
    assert changed["lexical"]!=lex and duplicate["lexical"]!=lex and swapped["lexical"]!=lex
    assert set(ids[:-1])!=set(manifest)
    return {"rows":len(ids),"pools":len(ids)*3,"counts_checked":len(summary),"top_k":totals,
            "gates":gates,"controls":4,"distinct_tables":len(used)}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--limit",type=int,default=300);p.add_argument("--minimum",type=int,default=200);p.add_argument("--salt",default="x279-candidate-census-v1:");p.add_argument("--expected-model-sha");a=p.parse_args()
    r=audit(a.source,a.output,a.limit,a.minimum,a.salt,a.expected_model_sha);print(json.dumps(r,indent=2));(a.output/"audit.json").write_text(json.dumps(r,indent=2)+"\n")
