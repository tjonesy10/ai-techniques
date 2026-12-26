"""Independent SQLite temporal selection, prompt reconstruction, and exact scoring."""
import argparse,hashlib,json,math,sqlite3
from pathlib import Path
from collections import Counter
from tools.x271_model_probe import ROOT
ARMS=("history","projection","tool")
def select(case,db):
    db.execute("delete from log")
    db.executemany("insert into log values(?,?,?,?)",[(e["record"],e["day"],e["key"],e["value"]) for e in case["events"]])
    state={}
    for key in case["keys"]:
        row=db.execute("select value from log where key=? and day<=? and record<=? order by day desc, record desc limit 1",(key,case["day"],case["known"])).fetchone()
        state[key]=row[0] if row else None
    vals=tuple(state.values())
    return state,None if None in vals else sum(vals)
def txt(v):return "unknown" if v is None else str(v)
def render(case,arm,states,answer):
    query="quantity of "+case["keys"][0] if len(case["keys"])==1 else "sum of quantities of "+" and ".join(case["keys"])
    suffix=f"What is the {query} on effective day {case['day']} using only records through {case['known']}? If any requested quantity is unknown, answer unknown. "+" ".join(f"{l}) {txt(v)}" for l,v in zip("ABCD",case["options"]))+" Answer:"
    if arm=="history":
        p="Records list receipt number r and effective day d. Ignore records after known cutoff and days after effective cutoff. For each requested key use the latest effective day, then highest record number on that day. A value unknown retracts that key. "+"; ".join(f"r{r['record']} d{r['day']} {r['key']}={txt(r['value'])}" for r in case["events"])+". "
    elif arm=="projection":p="Verified state at the requested cutoffs: "+", ".join(f"{k}={txt(states[k])}" for k in case["keys"])+". "
    else:p="Verified exact tool result for the requested query and cutoffs: "+txt(answer)+". "
    return p+suffix
def audit(out):
    db=sqlite3.connect(":memory:");db.execute("create table log(record integer primary key,day integer,key text,value integer)")
    cases=json.loads((ROOT/"benchmarks/x276/cases.json").read_text())
    assert len(cases)==len({c["id"] for c in cases})==8
    allcases={};tools={}
    prompts=dict(line.split("\t",1) for line in (out/"inputs.tsv").read_text().splitlines())
    mf=json.loads((out/"manifest.json").read_text());m={r["key"]:r for r in mf}
    assert len(m)==len(mf)==len(prompts)==24
    for case in cases:
        state,answer=select(case,db)
        assert len(set(case["options"]))==4 and answer in case["options"]
        gold="ABCD"[case["options"].index(answer)]
        tools[case["id"]]={"state":state,"answer":answer,"gold":gold}
        for arm in ARMS:
            k=case["id"]+"-"+arm;p=render(case,arm,state,answer)
            assert p==prompts[k] and hashlib.sha256(p.encode()).hexdigest()==m[k]["prompt_sha256"]
            assert all(math.isfinite(m[k][f]) and m[k][f]>=0 for f in ("projection_cpu_s","exact_cpu_s"))
            allcases[k]=gold
    assert set(prompts)==set(m)==set(allcases)
    outputs={}
    for b in ("dory1","inkling3"):
        totals={a:Counter() for a in ARMS};rows={}
        for line in (out/(b+".tsv")).read_text().splitlines():
            if line.startswith("LOAD\t"):continue
            k,n,raw,con,cpu,wall=line.split("\t")
            assert k in allcases and k not in rows and 0<int(n)<512 and con in ("A","B","C","D")
            try:raw=bytes.fromhex(raw).decode().strip()
            except (UnicodeDecodeError,ValueError):raw=""
            raw=raw if raw in ("A","B","C","D") else None
            arm=k.split("-")[1];gold=allcases[k]
            assert all(math.isfinite(float(v)) and float(v)>=0 for v in (cpu,wall))
            adjusted=float(cpu)+m[k]["projection_cpu_s"]+m[k]["exact_cpu_s"]
            totals[arm].update({"attempted":1,"raw_correct":int(raw==gold),"raw_invalid":int(raw is None),"restricted_correct":int(con==gold),"wrong_rejected_by_exact_verifier":int(con!=gold),"prompt_tokens":int(n),"cpu_s":float(cpu),"adjusted_cpu_s":adjusted,"wall_s":float(wall)})
            rows[k]={"gold":gold,"raw":raw,"restricted":con}
        missing=sorted(set(allcases)-set(rows));receipt=json.loads((out/(b+".receipt.json")).read_text())
        comparisons={}
        for arm in ("projection","tool"):
            a=totals[arm];h=totals["history"];gains=regressions=0
            for case in cases:
                old=rows.get(case["id"]+"-history");new=rows.get(case["id"]+"-"+arm)
                if old and new:
                    before=old["restricted"]==old["gold"];after=new["restricted"]==new["gold"]
                    gains+=after and not before;regressions+=before and not after
            ac=a["restricted_correct"];hc=h["restricted_correct"]
            comparisons[arm]={"gains":gains,"regressions":regressions,"cpu_per_correct":a["adjusted_cpu_s"]/ac if ac else None,
                "gate":{"complete":not missing and receipt["exit"]==0,"gain":ac>=hc+2,"regressions":regressions<=1,
                "cpu_per_correct":bool(ac and hc and a["adjusted_cpu_s"]/ac<=h["adjusted_cpu_s"]/hc)}}
        outputs[b]={"totals":totals,"comparisons":comparisons,"missing":missing,"receipt":receipt,"rows":rows}
    return {"models":outputs,"exact_tool_direct_correct":len(tools),"exact_tool_cpu_s":sum(r["projection_cpu_s"]+r["exact_cpu_s"] for r in mf if r["key"].endswith("-tool")),"states":tools,"audit":{"source_cases":8,"prompt_hash_checks":48,"controls":5}}
def controls():
    db=sqlite3.connect(":memory:");db.execute("create table log(record integer primary key,day integer,key text,value integer)")
    events=[{"record":1,"day":1,"key":"A","value":5},{"record":2,"day":3,"key":"A","value":8},{"record":3,"day":2,"key":"A","value":6},{"record":4,"day":3,"key":"A","value":None}]
    for day,known,expected in [(0,4,None),(3,1,5),(3,3,8),(3,4,None),(2,4,6)]:
        assert select({"events":events,"day":day,"known":known,"keys":["A"]},db)[1]==expected
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    controls();print(json.dumps(audit(a.output),indent=2))
