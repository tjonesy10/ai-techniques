"""Veto-only structured checks on disjoint SciQ validation proposals."""
import argparse
import json
import re
import time
from pathlib import Path
from tools import x664_sciq as b

ROOT = Path(__file__).resolve().parents[1]
SHA = "455dd9f1d725cd3ecbce369799a2fbbdbbfecf51ab84a86d56ba3370dc847b8a"
SIZE = 338503
SOURCE = "https://huggingface.co/datasets/allenai/sciq/resolve/2c94ad3e1aafab77146f384e23536f97a4849815/data/validation-00000-of-00001.parquet"
NUMBER_WORDS = dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty thirty forty fifty sixty seventy eighty ninety".split(), list(range(21))+list(range(30,100,10))))
ARMS = ("hold_all", "literal", "expanded_veto", "echo_veto", "combined")
RESERVE=48

def token(w):
    if w in NUMBER_WORDS:
        return str(NUMBER_WORDS[w])
    if len(w)>3 and w.isalpha() and w.endswith("s") and not w.endswith(("ss","us","is")):
        return w[:-1]
    return w

def expanded(s):
    return " ".join(map(token,b.words(s)))

def choices(q,s,opts):
    m=b.matches(s,opts)
    if len(m)!=1:
        return dict.fromkeys(ARMS)
    i=m[0]
    passage=" "+expanded(s)+" "
    wider=[j for j,o in enumerate(opts) if " "+expanded(o)+" " in passage]
    a=wider==[i]
    e=not b.matches(q,[opts[i]])
    return dict(zip(ARMS,(None,i,i if a else None,i if e else None,i if a and e else None)))

def benchmark(rows,manifest):
    # Timing only: no target comparisons. Cached input extraction shared by all arms.
    fields=[b.fields(rows[m["row"]]) for m in manifest["rows"] if m["cohort"]=="diagnostic"]
    expected=[m["choices"] for m in manifest["rows"] if m["cohort"]=="diagnostic"]
    times=[]
    def literal(q,s,opts):
        m=b.matches(s,opts)
        return m[0] if len(m)==1 else None
    for repeat in range(5):
        for arm in (("literal","combined") if repeat%2==0 else ("combined","literal")):
            c,t=time.process_time(),time.monotonic()
            out=[literal(*f) if arm=="literal" else choices(*f)["combined"] for f in fields]
            elapsed=dict(arm=arm,repeat=repeat,cpu_s=time.process_time()-c,wall_s=time.monotonic()-t)
            if out!=[m[arm] for m in expected]:raise ValueError("timed output mismatch")
            times.append(elapsed)
    return times

def read_validation(path):
    import pyarrow.parquet as pq
    if path.stat().st_size!=SIZE or b.digest(path)!=SHA:raise ValueError("validation source identity")
    rows=pq.read_table(path).to_pylist()
    if len(rows)!=1000:raise ValueError("validation shape")
    return rows

def roster(test,validation):
    qs={b.norm(x["question"]) for x in test}
    ss={b.norm(x["support"]) for x in test}
    pool=[]; counts=dict(invalid=0,test_overlap=0,duplicate=0)
    for i,r in enumerate(validation):
        f=b.fields(r)
        if f is None:counts["invalid"]+=1;continue
        q,s,opts=f
        if b.norm(q) in qs or b.norm(s) in ss:counts["test_overlap"]+=1;continue
        pool.append((b.canonical(q,s,opts),i,q,s,opts))
    out=[]
    for key,i,q,s,opts in sorted(pool):
        qn,sn=b.norm(q),b.norm(s)
        if qn in qs or sn in ss:counts["duplicate"]+=1;continue
        qs.add(qn);ss.add(sn)
        out.append(dict(row=i,content_sha256=key,question_sha256=b.sha(qn.encode()),support_sha256=b.sha(sn.encode()),choices=choices(q,s,opts),cohort="reserve" if len(out)<RESERVE else "diagnostic"))
    if len(out)<=RESERVE:raise ValueError("insufficient distinct rows")
    return dict(rows=out,exclusions=counts,source_sha256=SHA,test_sha256=b.SHA)

def audit_choices(q,s,opts):
    """Independent sliding-sequence matching instead of string containment."""
    import unicodedata
    def split(x):
        return re.findall(r"[^\W_]+",unicodedata.normalize("NFKC",x).casefold())
    def find(t,u):
        return bool(u) and any(t[k:k+len(u)]==u for k in range(len(t)-len(u)+1))
    t=split(s); o=[split(x) for x in opts]
    present=[j for j,x in enumerate(o) if find(t,x)]
    ret=dict.fromkeys(ARMS)
    if len(present)!=1:return ret
    i=present[0];ret["literal"]=i
    def transform(xs):
        z=[]
        for x in xs:
            if x in NUMBER_WORDS:z.append(str(NUMBER_WORDS[x]))
            elif len(x)>3 and x.isalpha() and x[-1]=="s" and x[-2:] not in {"ss","us","is"}:z.append(x[:-1])
            else:z.append(x)
        return z
    if [j for j,x in enumerate(o) if find(transform(t),transform(x))]==[i]:ret["expanded_veto"]=i
    if not find(split(q),o[i]):ret["echo_veto"]=i
    if ret["expanded_veto"] is not None and ret["echo_veto"] is not None:ret["combined"]=i
    return ret

def score(test,validation,frozen):
    if frozen!=roster(test,validation):raise ValueError("frozen roster/choice mismatch")
    totals={a:dict(correct=0,wrong=0,hold=0) for a in ARMS}; veto=dict(expanded_only=0,echo_only=0,both=0)
    diagnostic=0; audit={a:[0,0,0] for a in ARMS}
    for m in frozen["rows"]:
        q,s,opts=b.fields(validation[m["row"]])
        other=audit_choices(q,s,opts)
        if other!=m["choices"]:raise ValueError("audit mismatch")
        if m["cohort"]!="diagnostic":continue
        diagnostic+=1
        target=opts.index(validation[m["row"]]["correct_answer"])
        for a,i in m["choices"].items():
            if i is None:totals[a]["hold"]+=1
            elif i==target:totals[a]["correct"]+=1
            else:totals[a]["wrong"]+=1
        for a,i in other.items():
            audit[a][2 if i is None else 0 if i==target else 1]+=1
        x=m["choices"]
        if x["literal"] is not None and x["combined"] is None:
            k="both" if x["expanded_veto"] is None and x["echo_veto"] is None else "expanded_only" if x["expanded_veto"] is None else "echo_only"
            veto[k]+=1
    if any(list(totals[a].values())!=audit[a] for a in ARMS):raise ValueError("recount mismatch")
    base=totals["literal"];candidate=totals["combined"]
    retention=candidate["correct"]/base["correct"] if base["correct"] else 0
    return dict(counts=totals,veto_counts=veto,correct_retention=retention,diagnostic=diagnostic,reserve=RESERVE,qualification=candidate["wrong"]==0 and candidate["correct"]>=20 and retention>=.70 and base["wrong"]>0,checked_rows=len(frozen["rows"]))

def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("prepare","score"));p.add_argument("test",type=Path);p.add_argument("validation",type=Path);p.add_argument("run",type=Path);a=p.parse_args()
    c,t=time.process_time(),time.monotonic()
    test=b.read_rows(a.test);val=read_validation(a.validation);f=a.run/"manifest.json"
    if a.stage=="prepare":
        x=roster(test,val);b.write(f,x)
        result=dict(rows=len(x["rows"]),exclusions=x["exclusions"],paired_decision_timings=benchmark(val,x))
    else:
        result=score(test,val,json.loads(f.read_text()))
    result.update(cpu_s=time.process_time()-c,wall_s=time.monotonic()-t,manifest_sha256=b.digest(f))
    b.write(a.run/f"{a.stage}.json",result)
if __name__=="__main__":main()
