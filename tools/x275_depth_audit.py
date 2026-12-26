"""Independent main-test scorer and frozen confidence-budget policy simulation."""
import argparse,hashlib,json,math
from collections import Counter
from pathlib import Path
import pyarrow.parquet as pq
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def margin(scores):
    assert len(scores)==4 and all(math.isfinite(x) for x in scores)
    ordered=sorted(scores,reverse=True)
    return ordered[0]-ordered[1]
def label(scores):return "ABCD"[max(range(4),key=lambda i:scores[i])]
def audit(src,out):
    p=src/"main-test.parquet"
    assert hashlib.sha256(p.read_bytes()).hexdigest()=="cd5483e366daa230c1c87bbdc512d8b7229f14f6dd04d19fc8b1a3855aaaa8a3"
    data={r["id"]:r for r in pq.read_table(p).to_pylist()};assert len(data)==500
    old=set()
    for salt,n in [("x272-obqa-first-24-v1:",24),("x273-format-12-v1:",12),("x274-final-8-v1:",8)]:
        old.update(sorted(set(data)-old,key=lambda k:h(salt+k))[:n])
    ids=sorted(set(data)-old,key=lambda k:h("x275-depth-36-v1:"+k))[:36]
    expected={f"{'cal' if i<12 else 'test'}-{i:02d}":k for i,k in enumerate(ids)}
    mf=json.loads((out/"manifest.json").read_text());m={r["key"]:r for r in mf}
    assert len(mf)==len(m)==len(expected)==36 and set(m)==set(expected)
    results={};receipts={}
    for b in ("dory1","dory4"):
        wanted={k:sid for k,sid in expected.items() if b=="dory1" or k.startswith("test-")}
        prompts=dict(line.split("\t",1) for line in (out/(b+".inputs.tsv")).read_text().splitlines())
        assert set(prompts)==set(wanted)
        for k,sid in wanted.items():
            row=data[sid];c=dict(zip(row["choices"]["label"],row["choices"]["text"]))
            q=" ".join(row["question_stem"].split())+" "+" ".join(" ".join(f"{letter}) {c[letter]}".split()) for letter in "ABCD")+" Answer:"
            assert m[k]["source_id"]==sid and m[k]["prompt_sha256"]==h(q) and prompts[k]==q
        parsed={}
        for line in (out/(b+".tsv")).read_text().splitlines():
            if line.startswith("LOAD\t"):continue
            k,n,raw,selected,cpu,wall,*s=line.split("\t")
            assert k in wanted and k not in parsed and 0<int(n)<512
            scores=list(map(float,s));assert selected==label(scores)
            assert all(math.isfinite(float(v)) and float(v)>=0 for v in (cpu,wall))
            try:r=bytes.fromhex(raw).decode().strip()
            except (ValueError,UnicodeDecodeError):r=""
            gold=data[wanted[k]]["answerKey"];assert gold in ("A","B","C","D")
            parsed[k]={"gold":gold,"raw":r if r in ("A","B","C","D") else None,"label":selected,"scores":scores,"margin":margin(scores),"cpu":float(cpu),"wall":float(wall)}
        results[b]=parsed;receipts[b]=json.loads((out/(b+".receipt.json")).read_text())
    shallow,deep=results["dory1"],results["dory4"]
    cal=[k for k in expected if k.startswith("cal-")]
    test=[k for k in expected if k.startswith("test-")]
    missing={b:sorted({k for k in expected if b=="dory1" or k in test}-set(rows)) for b,rows in results.items()}
    # Third order statistic is the predeclared 25% calibration cutoff; no calibration labels are used.
    threshold=sorted(shallow[k]["margin"] for k in cal)[2] if all(k in shallow for k in cal) else None
    route={k for k in test if k in shallow and threshold is not None and shallow[k]["margin"]<=threshold}
    def evaluate(policy,routes):
        c=Counter()
        for k in test:
            a=shallow.get(k);d=deep.get(k)
            if policy=="deep":r=d;work=[d]
            elif policy=="shallow":r=a;work=[a]
            elif k in routes:r=d;work=[a,d]
            else:r=a;work=[a]
            if any(x is None for x in work):c["missing"]+=1
            c["cpu_s"]+=sum(x["cpu"] for x in work if x is not None)
            c["serial_wall_s"]+=sum(x["wall"] for x in work if x is not None)
            ok=bool(r and all(x is not None for x in work) and r["label"]==r["gold"])
            baseline=bool(a and a["label"]==a["gold"])
            c["correct"]+=ok;c["gains"]+=ok and not baseline;c["regressions"]+=baseline and not ok
        c["routes"]=len(routes)
        result=dict(c)
        result["cpu_per_correct"]=c["cpu_s"]/c["correct"] if c["correct"] else None
        return result
    policies={"shallow":evaluate("shallow",set()),"deep":evaluate("deep",set()),"cascade":evaluate("cascade",route)}
    controls=[]
    for seed in range(32):
        random_route=set(sorted(test,key=lambda k:h(f"x275-control-{seed}:"+expected[k]))[:len(route)])
        controls.append(evaluate("cascade",random_route))
    mean=sum(r["correct"] for r in controls)/32
    c=policies["cascade"];s=policies["shallow"];d=policies["deep"]
    gate={"complete":not any(missing.values()) and all(r["exit"]==0 for r in receipts.values()),
          "gain":c.get("correct",0)>=s.get("correct",0)+2,"regressions":c.get("regressions",0)<=1,
          "cost_per_correct":c["cpu_per_correct"] is not None and s["cpu_per_correct"] is not None and c["cpu_per_correct"]<=s["cpu_per_correct"],
          "deep_compared":c.get("correct",0)>=d.get("correct",0)-1 and c.get("cpu_s",0)<d.get("cpu_s",0),
          "matched_route_count":c.get("correct",0)>=mean+1}
    return {"threshold":threshold,"calibration_cpu_s":sum(shallow[k]["cpu"] for k in cal if k in shallow),"calibration_wall_s":sum(shallow[k]["wall"] for k in cal if k in shallow),"calibration_count":len(cal),"test_count":len(test),"route_ids":sorted(route),"policies":policies,"random_controls":controls,"random_mean_correct":mean,"gate":gate,"missing":missing,"receipts":receipts,"rows":results,"audit":{"prompt_hash_checks":60,"score_receipts":sum(map(len,results.values())),"controls":6}}
def controls():
    assert label([1,1,0,0])=="A" and margin([1,1,0,0])==0
    assert label([-10,-9,-8,-7])=="D" and margin([-10,-9,-8,-7])==1
    assert label([0,5,5,4])=="B"
    try:margin([float("nan"),0,0,0])
    except AssertionError:pass
    else:raise AssertionError("nonfinite accepted")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    controls();print(json.dumps(audit(a.source,a.output),indent=2))
