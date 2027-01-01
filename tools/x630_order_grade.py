"""Evaluator only: replay the committed predictions, then grade against source."""
import hashlib
import json
import math
import time
import statistics
import resource
from collections import Counter
from tools.x629_order_assessment import (
    ROOT, FIXED, LABELS, N, load_admitted, predictions, prediction_commitment,
    input_commitment, table_commitments)

PIN = "73e8fa256f97f53a7d1c408ca7ffba64c8eb52c9582bcf3e871d58e90488d7bb"

def validate(rows, expected, commitment):
    seen = set()
    for key,i,j,p in rows:
        coord = key,i
        if coord in seen or coord not in expected:
            raise ValueError("address")
        if (type(j) is not int or not 0<=j<len(LABELS) or len(p)!=len(LABELS)
            or not all(math.isfinite(v) and v>0 for v in p)
            or abs(math.fsum(p)-1)>1e-12 or j!=max(range(len(p)),key=p.__getitem__)):
            raise ValueError("distribution")
        seen.add(coord)
    if seen!=expected or prediction_commitment(rows)!=commitment:
        raise ValueError("commitment")

def labels(records):
    result={}
    for key,n,events in records:
        if n!=N or not events: raise ValueError("boundary")
        for i, (a,_) in enumerate(events[1:],1):
            if (key,i) in result: raise ValueError("duplicate target")
            result[key,i]=LABELS.index(a)
    ref={(key,j):LABELS.index(events[j][0]) for key,_,events in records
         for j in range(len(events)-1,0,-1)}
    if result!=ref: raise ValueError("label traversal")
    return result

def corruptions(rows, expected, commitment):
    k,i,j,p=rows[0]; rest=rows[1:]
    changed=list(p); changed[j]=float("nan")
    controls=[rows[:-1], rows+rows[:1], [(b"wrong",i,j,p)]+rest,
              [(k,i,(j+1)%len(p),p)]+rest, [(k,i,j,tuple(changed))]+rest,
              rows[::-1]]
    # Valid probability but modified commitment (same argmax).
    q=list(p); a=(j+1)%len(p); b=(j+2)%len(p)
    delta=min(q[b]/2,(q[j]-q[a])/2)
    if delta>0:
        q[a]+=delta; q[b]-=delta
        controls.append([(k,i,j,tuple(q))]+rest)
    count=0
    for bad in controls:
        try: validate(bad,expected,commitment)
        except ValueError: count+=1
    return count,len(controls)

def score(rows, targets, base):
    matches=[]; losses=[]; brier=[]; bycase=Counter(); errors=Counter()
    wins=defeats=conf=wrong=0
    for k,i,j,p in rows:
        y=targets[k,i]; good=j==y; prior=base[k,i]==y
        matches.append(good); losses.append(-math.log(p[y]))
        brier.append(sum((v-(v_i==y))**2 for v_i,v in enumerate(p)))
        bycase[k]+=1; errors[k]+=not good
        wins+=good and not prior; defeats+=prior and not good
        conf+=p[j]>=.9; wrong+=p[j]>=.9 and not good
    n=len(rows)
    result=dict(total=n,correct=sum(matches),accuracy=sum(matches)/n,nll=math.fsum(losses)/n,
                brier=math.fsum(brier)/n,high_confidence=conf,high_confidence_errors=wrong,
                wins=wins,losses=defeats,fully_correct_cases=sum(v==0 for v in errors.values()),cases=len(bycase))
    pred={(k,i):(j,p) for k,i,j,p in rows}
    flags={c:(pred[c][0]==y,base[c]==y) for c,y in targets.items()}
    ref=Counter(flags.values())
    check=(result["correct"]==ref[True,True]+ref[True,False]
           and wins==ref[True,False] and defeats==ref[False,True]
           and conf==sum(max(p)>=.9 for j,p in pred.values())
           and wrong==sum(max(pred[c][1])>=.9 and not flags[c][0] for c in targets)
           and abs(result["nll"]+math.fsum(math.log(pred[c][1][y]) for c,y in targets.items())/n)<=1e-12)
    return result,check

def main():
    start,cpu=time.monotonic(),time.process_time()
    out=dict(gates=[False]*6)
    try:
        blob=(ROOT/"runs/X629-dev-001/receipt.json").read_bytes()
        prev=json.loads(blob)
        r,tables,assess,_=load_admitted()
        out["gates"][0]=(hashlib.sha256(blob).hexdigest()==PIN and all(prev["gates"])
            and prev["admission"]=="PREDICTIONS_FROZEN" and all(r["gates"][:4]))
        if not out["gates"][0]: raise ValueError("source replay")
        out["gates"][1]=(r["fit_counts_match"] and all(r[k]==prev[k] for k in
             ("source","input","table_commitments","table_keys","fit_counts_match")))
        if not out["gates"][1]: raise ValueError("table replay")
        expected={(k,i) for k,_,ev in assess for i in range(1,len(ev))}
        frozen={}; times={a:[] for a in FIXED}
        for rep in range(5):
            z=rep%len(FIXED)
            for arm in FIXED[z:]+FIXED[:z]:
                t=time.process_time()
                rows=list(predictions(arm,tables[arm],assess))
                times[arm].append(time.process_time()-t)
                validate(rows,expected,prev["prediction_commitments"][arm])
                if arm in frozen and rows!=frozen[arm]: raise ValueError("repeat")
                frozen[arm]=rows
        out["gates"][2]=len(expected)==10735
        if not out["gates"][2]: raise ValueError("coordinates")
        targets=labels(assess)
        out["gates"][3]=set(targets)==expected and len(targets)==10735
        if not out["gates"][3]: raise ValueError("targets")
        controls={a:corruptions(frozen[a],expected,prev["prediction_commitments"][a]) for a in FIXED}
        out["controls"]=controls
        out["gates"][4]=all(v[0]==v[1] for v in controls.values())
        if not out["gates"][4]: raise ValueError("controls")
        base={(k,i):j for k,i,j,_ in frozen["suffix3"]}
        metrics={}; checks=[]
        for arm in FIXED:
            m,c=score(frozen[arm],targets,base)
            m["prediction_cpu_median_s"]=statistics.median(times[arm])
            m["prediction_cpu_per_correct_s"]=m["prediction_cpu_median_s"]/m["correct"] if m["correct"] else None
            metrics[arm]=m; checks.append(c)
        out["gates"][5]=all(checks) and input_commitment(assess)==r["input"] and table_commitments(tables)==r["table_commitments"]
        out.update(source=r["source"],input=r["input"],fit_cpu_s=r["fit_cpu_s"],prediction_cpu_repeats=times)
        if all(out["gates"]): out["arms"]=metrics
    except (ValueError,KeyError,OSError,TypeError) as e:
        out["hold_reason"]=str(e)
    out.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,
               peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
               raw_rows_published=0,raw_predictions_published=0)
    out["admission"]="GRADED_RETROSPECTIVE_ONLY" if all(out["gates"]) and out["cpu_s"]<=60 and out["wall_s"]<=120 else "HOLD"
    if out["admission"]=="HOLD": out.pop("arms",None)
    print(json.dumps(out,indent=2))

if __name__=="__main__": main()
