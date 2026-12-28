"""Independent exact comparison to upstream raw evidence; no model judge."""
import argparse, hashlib, json, time
from pathlib import Path
from tools.x431_span_probe import SOURCE,FIELDS,candidates

def strict(raw,arm,c):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate")
            d[k]=v
        return d
    try:
        obj=json.loads(raw,object_pairs_hook=unique)
        if type(obj)!=dict or set(obj)!=set(FIELDS):return None
        for k,v in obj.items():
            if arm=="raw":
                if v is not None and (type(v)!=str or not v):return None
            elif type(v)!=int or not 0<=v<=len(c[k]):return None
        return obj
    except (ValueError,TypeError):return None
def decode(obj,c):
    return None if obj is None else {k:c[k][n-1]["value"] if n else None for k,n in obj.items()}
def baseline(c):
    return {k:xs[0]["value"] if xs else None for k,xs in c.items()}
def safe_agreement(obj,c):
    return obj is not None and obj==baseline(c) and all(not xs or len(xs)==1 or xs[0]["grade"]>xs[1]["grade"] for xs in c.values())
def exact(obj,gold):return obj is not None and obj==gold
def audit(source,run):
    start=time.process_time(); b=source.read_bytes();assert hashlib.sha256(b).hexdigest()==SOURCE
    logs={};load=None
    for line in (run/"model.tsv").read_text().splitlines():
        a=line.split("\t")
        if a[0]=="LOAD":load=[float(v) for v in a[1:]];continue
        key,arm=a[0].rsplit("-",1);assert (key,arm) not in logs and len(a)==7
        logs[key,arm]=(a[2],int(a[1]),int(a[3]),a[4],float(a[5]),float(a[6]))
    names=("raw","index","parser")
    counts={k:dict(cases=0,exact=0,fields=0,well_typed=0,grounded=0,grounded_wrong=0,strong=0,strong_wrong=0,cpu_s=0.0,input_tokens=0,output_tokens=0) for k in names}
    totals=dict(candidate_fields=0,all_candidates=0,non_null_fields=0,non_null_covered=0,controls=0,weak_accepted=0,strong_accepted=0,strict_rejected=0,invalid_indices_rejected=0,duplicate_rejected=0,regressions=0,gains=0)
    cases={}
    for row in map(json.loads,b.splitlines()):
        key=row["id"];text=json.loads(row["input"])["TEXT"];g=json.loads(row["reference_output"])["evidence"];assert set(g)==set(FIELDS)
        assert all(v is None or isinstance(v,str) and v in text for v in g.values())
        _,c=candidates(text);assert all(text[x["start"]:x["end"]]==x["value"] for xs in c.values() for x in xs)
        covered={k:v is None or any(x["value"]==v for x in c[k]) for k,v in g.items()}
        totals["candidate_fields"]+=sum(covered.values());totals["all_candidates"]+=all(covered.values())
        totals["non_null_fields"]+=sum(v is not None for v in g.values());totals["non_null_covered"]+=sum(v is not None and covered[k] for k,v in g.items())
        objs={}; flags={}
        for arm in names:
            if arm=="parser":
                t=time.process_time();obj=baseline(c);counts[arm]["cpu_s"]+=time.process_time()-t
            else:
                rec=logs.pop((key,arm));raw=bytes.fromhex(rec[0]).decode("utf-8","replace");obj=strict(raw,arm,c)
                if arm=="index":obj=decode(obj,c)
                for field,value in zip(("input_tokens","output_tokens","cpu_s"),(rec[1],rec[2],rec[4])):counts[arm][field]+=value
            a=counts[arm];a["cases"]+=1;eq=exact(obj,g);a["exact"]+=eq;a["well_typed"]+=obj is not None
            n=sum(obj[k]==g[k] for k in FIELDS) if obj else 0;a["fields"]+=n
            grounded=obj is not None and all(v is None or v in text for v in obj.values());strong=safe_agreement(obj,c)
            a["grounded"]+=grounded;a["grounded_wrong"]+=grounded and not eq;a["strong"]+=strong;a["strong_wrong"]+=strong and not eq
            flags[arm]=dict(exact=eq,fields=n,grounded=grounded,strong=strong)
        totals["regressions"]+=flags["raw"]["exact"] and not flags["index"]["exact"]
        totals["gains"]+=flags["index"]["exact"] and not flags["raw"]["exact"]
        for k in FIELDS:
            for x in c[k]:
                if x["value"]!=g[k]:
                    mutant={**g,k:x["value"]};totals["controls"]+=1;totals["weak_accepted"]+=all(v is None or v in text for v in mutant.values());totals["strong_accepted"]+=safe_agreement(mutant,c);totals["strict_rejected"]+=not exact(mutant,g)
        invalid={k:0 for k in FIELDS};invalid[FIELDS[0]]=len(c[FIELDS[0]])+1
        totals["invalid_indices_rejected"]+=strict(json.dumps(invalid),"index",c) is None
        totals["duplicate_rejected"]+=strict('{"email":0,'+json.dumps({k:0 for k in FIELDS})[1:],"index",c) is None
        cases[key]={"covered":covered,"candidate_counts":{k:len(xs) for k,xs in c.items()},"scores":flags}
    assert not logs
    a,b,p=[counts[k] for k in names]
    gates={"candidate_coverage":totals["non_null_covered"]>=.95*totals["non_null_fields"],"index_gain":b["exact"]>=a["exact"]+2,"no_regression":totals["regressions"]==0,"cpu":bool(a["exact"] and b["exact"] and b["cpu_s"]/b["exact"]<=1.5*a["cpu_s"]/a["exact"]),"parser_beaten":b["exact"]>p["exact"],"controls":totals["controls"]>0 and totals["strict_rejected"]==totals["controls"] and totals["invalid_indices_rejected"]==totals["duplicate_rejected"]==18,"strong_gate":b["strong_wrong"]==0 and b["strong"]>=12 and totals["strong_accepted"]==0}
    return dict(arms=counts,totals=totals,gates=gates,cases=cases,load_cpu_wall=load,audit_cpu_s=time.process_time()-start,**json.loads((run/"receipt.json").read_text()))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("source",type=Path);p.add_argument("run",type=Path);a=p.parse_args()
    result=audit(a.source,a.run);(a.run/"audit.json").write_text(json.dumps(result,indent=2)+"\n");print(json.dumps({k:v for k,v in result.items() if k!="cases"},indent=2))
