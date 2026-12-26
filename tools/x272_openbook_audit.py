"""Independent main-file scorer for X272; no source labels reach the candidate runner."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import pyarrow.parquet as pq

MAIN_SHA="cd5483e366daa230c1c87bbdc512d8b7229f14f6dd04d19fc8b1a3855aaaa8a3"
EXTRA_SHA="33b318ea8e2354484868bc601c1b30a58149e9deb93162ff422bb8de980c7105"
TRAIN_SHA="d16d719e87efb86ed0a2ac4c8cdf380f7bfb94b602088393674c0a64ce9ed3d3"
def label(s):
    try: x=bytes.fromhex(s).decode("utf8").strip()
    except (UnicodeError,ValueError): return None
    return x if x in ("A","B","C","D") else None
def audit(src,out):
    for name,expected in [("main-test",MAIN_SHA),("additional-test",EXTRA_SHA),("additional-train",TRAIN_SHA)]:
        assert hashlib.sha256((src/(name+".parquet")).read_bytes()).hexdigest()==expected
    main={r["id"]:r for r in pq.read_table(src/"main-test.parquet").to_pylist()}
    add={r["id"]:r for r in pq.read_table(src/"additional-test.parquet",columns=["id","question_stem","choices","fact1"]).to_pylist()}
    assert len(main)==len(add)==500 and set(main)==set(add)
    for k,v in main.items():
        assert v["question_stem"]==add[k]["question_stem"] and v["choices"]==add[k]["choices"]
        assert v["answerKey"] in ("A","B","C","D")
    pool={" ".join(r["fact1"].split()).casefold() for r in pq.read_table(src/"additional-train.parquet",columns=["fact1"]).to_pylist() if r["fact1"].strip()}
    fact_by_hash={hashlib.sha256(f.encode()).hexdigest():f for f in pool}
    ids=sorted(main,key=lambda x:hashlib.sha256(("x272-obqa-first-24-v1:"+x).encode()).digest())[:24]
    manifest=json.loads((out/"manifest.json").read_text())
    expected={f"{i:02d}-{arm}":k for i,k in enumerate(ids) for arm in ("direct","bm25","oracle","control")}
    rows={r["key"]:r for r in manifest["rows"]}
    assert len(rows)==len(manifest["rows"])==96 and set(rows)==set(expected)
    prompts={}
    for l in (out/"inputs.tsv").read_text().splitlines():
        key,prompt=l.split("\t",1); assert key not in prompts; prompts[key]=prompt
    assert set(prompts)==set(expected)
    for key,k in expected.items():
        row=rows[key]; assert row["source_id"]==k
        assert hashlib.sha256(prompts[key].encode()).hexdigest()==row["prompt_sha256"]
        arm=key.split("-")[1]
        oracle=" ".join(add[k]["fact1"].split()).casefold()
        assert row["oracle_sha256"]==hashlib.sha256(oracle.encode()).hexdigest() and row["oracle_in_train"]==(oracle in pool)
        c=main[k]["choices"]; choices=dict(zip(c["label"],c["text"]))
        tail=" ".join(main[k]["question_stem"].split())+" "+" ".join(" ".join(f"{letter}) {choices[letter]}" for letter in "ABCD").split())+" Answer:"
        if arm=="direct":
            assert row["fact_sha256"]==hashlib.sha256(b"").hexdigest() and prompts[key]==tail
        else:
            evidence=oracle if arm=="oracle" else fact_by_hash[row["fact_sha256"]]
            assert prompts[key]=="Fact: "+evidence+" "+tail
        if arm=="oracle":
            assert row["fact_sha256"]==row["oracle_sha256"]
        if arm=="control":
            assert row["fact_sha256"]!=row["oracle_sha256"]
    retrieval={"oracle_in_train":sum(rows[f"{i:02d}-oracle"]["oracle_in_train"] for i in range(24)),
       "bm25_exact_oracle_matches":sum(rows[f"{i:02d}-bm25"]["fact_sha256"]==rows[f"{i:02d}-bm25"]["oracle_sha256"] for i in range(24))}
    result={"source_identity_checks":500,"prompt_hash_checks":96,"retrieval":retrieval,"models":{}}
    for model in ("dory1","inkling3"):
        seen=set(); totals={a:Counter() for a in ("direct","bm25","oracle","control")}; records=[]
        receipt=json.loads((out/(model+".receipt.json")).read_text())
        for line in (out/(model+".tsv")).read_text().splitlines():
            if line.startswith("LOAD\t"): continue
            key,n,h,guess,cpu,wall=line.split("\t")
            assert key in expected and key not in seen; seen.add(key)
            assert len(guess)==1 and guess in "ABCD" and int(n)>0
            assert math.isfinite(float(cpu)) and math.isfinite(float(wall)) and float(cpu)>=0 and float(wall)>=0
            gold=main[expected[key]]["answerKey"]; raw=label(h); arm=key.split("-")[1]
            totals[arm].update({"attempted":1,"constrained_correct":int(guess==gold),"raw_correct":int(raw==gold),
                "raw_invalid":int(raw is None),"prompt_tokens":int(n),"cpu_s":float(cpu),"wall_s":float(wall)})
            records.append({"key":key,"gold":gold,"raw":raw,"constrained":guess})
        missing=sorted(set(expected)-seen)
        pairs={arm:{"gains":0,"regressions":0} for arm in totals if arm!="direct"}
        predictions={r["key"]:r for r in records}
        for i in range(24):
            base=predictions.get(f"{i:02d}-direct")
            if not base: continue
            for arm in pairs:
                candidate=predictions.get(f"{i:02d}-{arm}")
                if not candidate: continue
                b=base["constrained"]==base["gold"]; c=candidate["constrained"]==candidate["gold"]
                pairs[arm]["gains"]+=int(c and not b)
                pairs[arm]["regressions"]+=int(b and not c)
        result["models"][model]={"receipt":receipt,"totals":totals,"pairs":pairs,"missing":missing,"rows":records}
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    assert label("2041")=="A" and label("42")=="B"
    assert label("4142") is None and label("ff") is None and label("0a") is None
    print(json.dumps(audit(a.source,a.output),indent=2))
