"""Frozen X360 interpreter transfer. No changes to parser or runtime."""
import argparse
import collections
import hashlib
import json
import time
from pathlib import Path
from tools import x360_language_semantics as frozen

DEST=frozen.ROOT/"runs/X361-heldout-001"
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_text())
def jwrite(p,v):p.write_text(json.dumps(v,sort_keys=True,ensure_ascii=False,indent=2)+"\n")

def load_cohort(source,checks,only_standard=False):
    import pandas as pd
    result={}
    for name,h in checks.items():
        p=source/name;assert sha(p.read_bytes())==h
        if not only_standard or name=="K_Standard.parquet":
            result[name]=pd.read_parquet(p,columns=["src-filename","program"] if only_standard else None).to_dict("records")
    return result

def ids(rows):
    names={r["src-filename"] for r in rows};programs={sha(r["program"].encode()) for r in rows}
    assert len(names)==len(rows)
    return names,programs

def score(sources):
    manifest=read(DEST/"source-manifest.json");assert sha(Path(frozen.__file__).read_bytes())==manifest["frozen_module_sha256"]
    human=load_cohort(sources["human"],manifest["files"]["human"],True)
    seen_names,seen_programs=ids(human["K_Standard.parquet"])
    rows=[];aud=[];specs={};runs={};overlap={};score_cpu=0.
    for cohort in ("translated","fuzzer"):
        ds=load_cohort(sources[cohort],manifest["files"][cohort])
        t0=time.process_time()
        standard=ds["K_Standard.parquet"];assert len(standard)==165 and len(ds["K_NonStandard.parquet"])==330
        names,programs=ids(standard)
        overlap[cohort]={"filenames":len(seen_names&names),"exact_programs":len(seen_programs&programs),"distinct_programs":len(programs)}
        seen_names|=names;seen_programs|=programs
        fixed=frozen.extract(standard[0]["semantics"])
        for knd in ("Standard","NonStandard"):
            k=ds["K_"+knd+".parquet"];s=ds["S_"+knd+".parquet"]
            peers={(r["src-filename"],r["mutation-pattern"]):r for r in s}
            assert len(peers)==len(s)==len(k)
            for row in k:
                pat=row["mutation-pattern"];uid=row["src-filename"];sem=row["semantics"];h=sha(sem.encode())
                if h not in specs:
                    t=time.process_time();specs[h]={"table":frozen.extract(sem),"cpu_s":time.process_time()-t}
                table=specs[h]["table"]
                pred=frozen.execute(row["mutated-program"],table)
                base=frozen.execute(row["mutated-program"],fixed)
                # Only after predictions, inspect grade and independent form.
                peer=peers[(uid,pat)];same_program=row["mutated-program"]==peer["mutated-program"]
                try:gold=frozen.ground(row["ground-truth"]);valid_ref=True
                except (ValueError,AssertionError,frozen.ET.ParseError):gold=None;valid_ref=False
                try:peer_gold=frozen.ground(peer["ground-truth"]);valid_peer=True
                except (ValueError,AssertionError,frozen.ET.ParseError):peer_gold=None;valid_peer=False
                same_gold=valid_ref and valid_peer and gold==peer_gold
                try:token_equal=frozen.lex(row["mutated-program"],table)==frozen.lex(row["program"],fixed)
                except frozen.Abstain:token_equal=None
                for z in (pred,base):z["correct"]=valid_ref and z["store"]==gold
                rows.append(dict(cohort=cohort,id=row["id"],pattern=pat,file=uid,chars=len(row["mutated-program"]),source_hash=sha(row["mutated-program"].encode()),spec_hash=h,gold=gold,valid_reference=valid_ref,adapted=pred,fixed=base))
                aud.append(dict(cohort=cohort,id=row["id"],same_program=same_program,same_gold=same_gold,token_equal=token_equal,valid_reference=valid_ref))
        score_cpu+=time.process_time()-t0
    for cohort in sources.keys()-{"human"}:
        runs[cohort]={}
        for pat in ("Standard","KeywordSwap","KeywordObf"):
            group=[r for r in rows if r["cohort"]==cohort and r["pattern"]==pat];assert len(group)==165
            arms={}
            for arm in ("adapted","fixed"):
                z=[r[arm] for r in group];emitted=sum(r["store"] is not None for r in z);correct=sum(r["correct"] for r in z)
                arms[arm]=dict(n=len(z),correct=correct,emitted=emitted,wrong=emitted-correct,agreement=correct/emitted if emitted else 0.,cpu_s=sum(r["cpu_s"] for r in z),reasons=dict(collections.Counter(r["reason"] for r in z)))
            runs[cohort][pat]=arms
    gates={}
    for cohort,v in runs.items():
        for pat,z in v.items():
            a,b=z["adapted"],z["fixed"];prefix=cohort+"_"+pat
            gates[prefix+"_agreement"]=a["emitted"]>=20 and a["agreement"]>=.99
            gates[prefix+"_coverage"]=a["correct"]>=(120 if cohort=="translated" else 20)
            if pat!="Standard":gates[prefix+"_gain"]=a["correct"]-b["correct"]>=(50 if cohort=="translated" else 10)
    return rows,aud,dict(results=runs,gates=gates,overlap=overlap,specs=specs,score_cpu_s=score_cpu)
def clean(v):
    if isinstance(v,list):return [clean(x) for x in v]
    if isinstance(v,dict):return {k:clean(x) for k,x in v.items() if k not in ("cpu_s","score_cpu_s")}
    return v
def main():
    p=argparse.ArgumentParser()
    for c in ("human","translated","fuzzer"):p.add_argument("--"+c,type=Path,required=True)
    p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    rows,au,r=score({k:getattr(a,k) for k in ("human","translated","fuzzer")})
    if a.audit:
        for key,val in (("rows",rows),("source-audit",au),("report",r)):assert clean(read(a.output/(key+".json")))==clean(val)
        jwrite(a.output/"audit.json",dict(n=len(rows),same_gold=sum(x["same_gold"] for x in au),same_program=sum(x["same_program"] for x in au),token_equal=sum(x["token_equal"] is True for x in au),token_unequal=sum(x["token_equal"] is False for x in au),token_abstain=sum(x["token_equal"] is None for x in au),valid_reference=sum(x["valid_reference"] for x in au),overlap=r["overlap"],replay=True))
    else:
        for key,val in (("rows",rows),("source-audit",au),("report",r)):jwrite(a.output/(key+".json"),val)
    print(json.dumps(r,ensure_ascii=False))
if __name__=="__main__":main()
