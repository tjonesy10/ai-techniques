"""Audit source joins, route decisions and paired label probabilities without re-running models."""
import argparse,copy,math,json,statistics
from pathlib import Path
from tools.x368_cold_routing import DEST,ORDER,BACKENDS,dirname,read,frozen_mix,sha,prepare,interpreter,js,probe_inputs

def check_arm(source,result,mix,kind,b):
    assert (result["mix"],result["arm"],result["backend"])==(mix,kind,b)
    cases=frozen_mix(source,mix)
    records=result["rows"];routes=result["routes"];proc=result["model_process"]
    assert {m["id_sha256"] for m,_,_,_ in cases}==set(routes)
    pending=[]
    for case in cases:
        m,r,opts,_=case;cid=m["id_sha256"];route=routes[cid]
        expected=interpreter(case) if kind!="eager" else None
        assert route["interpreter"]==expected and route["gold"]==sha(r["output"])
        if kind!="interpreter" and (expected is None or expected["choice"] is None):pending.append(case)
    expected_rows=probe_inputs(pending)
    assert (proc is not None)==bool(expected_rows)
    if proc:
        assert proc["requested"]==len(expected_rows)
        assert sha("".join(k+"\t2\t"+s+"\n" for k,_,_,_,s in expected_rows))==proc["input_sha256"]
        assert set(proc["preflight"])<={x[0] for x in expected_rows}
        if proc["exit"]==0:assert len(records)==len(expected_rows) and proc["load"] is not None
        if records:assert proc["load"] is not None and set(proc["preflight"])=={x[0] for x in expected_rows}
        assert all(math.isfinite(proc[k]) and proc[k]>=0 for k in ("cpu_s","wall_s","peak_rss_kib"))
    assert len(records)<=len(expected_rows)
    groups={}
    for row,(key,cid,i,opts,_) in zip(records,expected_rows):
        assert (row["key"],row["id"],row["order"],row["options"])==(key,cid,i,opts)
        assert row["tokens"]==proc["preflight"][key] and 0<row["tokens"]<=1024
        assert row["chosen"] in opts and row["logits"][opts.index(row["chosen"])]==max(row["logits"])
        assert all(math.isfinite(x) for x in row["logits"]+[row["normalizer"]])
        assert all(math.isfinite(row[k]) and row[k]>=0 for k in ("cpu_s","wall_s"))
        assert len(row["native_sha256"])==64
        groups.setdefault(cid,[]).append(row)
    for cid,route in routes.items():
        rs=groups.get(cid,[]);pred=None
        if route["interpreter"]:pred=route["interpreter"]["choice"]
        if len(rs)==2:
            assert pred is None
            candidate=min(rs[0]["options"]);other=max(rs[0]["options"])
            probabilities=[]
            for row in rs:
                i=row["options"].index(candidate);d=row["logits"][i]-row["logits"][1-i]
                probabilities.append(1/(1+math.exp(-d)) if d>=0 else math.exp(d)/(1+math.exp(d)))
            q=sum(probabilities)/2
            # Check the independently derived logits-to-probabilities; resolve exact numerical ties by digest.
            recorded=route["pair"];assert recorded["candidate"]==candidate
            assert abs(recorded["q"]-q)<1e-12 and abs(recorded["gap"]-abs(probabilities[0]-probabilities[1]))<1e-12
            pred=candidate if q>=.5 else other
            assert recorded["choice"]==pred
        else:assert route["pair"] is None
        assert route["choice"]==pred and route["correct"]==(pred==route["gold"])
    return len(records),len(routes)

def run(source,out):
    manifest,_=prepare(source);assert manifest==read(DEST/"manifest.json")
    stats={};totalrows=totalcases=0
    for mix,kind,b in ORDER:
        name=dirname(mix,kind,b);p=out/name;r=read(p/"result.json");receipt=read(p/"outer.json")
        assert receipt["exit"]==0
        n,k=check_arm(source,r,mix,kind,b);totalrows+=n;totalcases+=k
        route=r["routes"];co=sum(x["correct"] for x in route.values());a=sum(x["choice"] is not None for x in route.values())
        wrong=sum(x["interpreter"] is not None and x["interpreter"]["choice"] is not None and not x["correct"] for x in route.values())
        stats[name]=dict(correct=co,accepted=a,abstained=6-a,wrong_interpreter=wrong,
                         loads=int(r["model_process"] is not None and r["model_process"]["load"] is not None),
                         model_launches=int(r["model_process"] is not None),forwards=n,outer=receipt,model=r["model_process"],
                         complete=r["model_process"] is None or r["model_process"]["exit"]==0,
                         cpu_per_correct=receipt["cpu_s"]/co if co else None)
        bad=copy.deepcopy(r);bad["routes"][next(iter(route))]["correct"]=not bad["routes"][next(iter(route))]["correct"]
        try:check_arm(source,bad,mix,kind,b)
        except AssertionError:pass
        else:raise ValueError("corrupted correctness accepted")
    results={}
    for b in BACKENDS:
        e=[stats[dirname(m,"eager",b)] for m in ("admitted","mixed")]
        l=[stats[dirname(m,"lazy",b)] for m in ("admitted","mixed")]
        i=[stats[dirname(m,"interpreter",None)] for m in ("admitted","mixed")]
        cpu=lambda s:sum(x["outer"]["cpu_s"] for x in s)
        correct=lambda s:sum(x["correct"] for x in s)
        inc=correct(l)-correct(i)
        gates=dict(complete=all(x["complete"] for x in e+l),zero_wrong=all(not x["wrong_interpreter"] for x in l+i),
                   quality=all(x["correct"]>=y["correct"] for x,y in zip(l,e)),cpu=cpu(l)<=.75*cpu(e),
                   no_load=l[0]["model_launches"]==0,audited=True)
        results[b]=dict(eager_correct=correct(e),lazy_correct=correct(l),eager_cpu=cpu(e),lazy_cpu=cpu(l),
                        eager_cpu_per_correct=cpu(e)/correct(e) if correct(e) else None,
                        lazy_cpu_per_correct=cpu(l)/correct(l) if correct(l) else None,
                        incremental_cpu_per_correct=(cpu(l)-cpu(i))/inc if inc>0 else None,
                        matched_complete=all(x["complete"] for x in e+l),gates=gates)
    report=dict(arms=stats,models=results,audit=dict(forwards=totalrows,routes=totalcases,corruption_rejected=len(ORDER)))
    (out/"report.json").write_text(js(report))
    return report

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();print(js(run(a.source,a.output)))
