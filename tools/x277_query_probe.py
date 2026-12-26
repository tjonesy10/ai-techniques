"""Frozen choice-based typed query proposal, not free-form extraction."""
import argparse, hashlib, json, random, re, time
from pathlib import Path
from tools.x271_model_probe import ROOT
from tools.x272_openbook_probe import run

FIXTURE=ROOT/"benchmarks/x277/cases.json"

def execute(events,query):
    if query is None: return None
    keys,day,receipt=query
    vals=[]
    for key in keys.split("+"):
        rows=[r for r in events if r[0]==key and r[1]<=day and r[2]<=receipt]
        vals.append(max(rows,key=lambda r:(r[1],r[2]))[3] if rows else None)
    return None if any(x is None for x in vals) else sum(vals)

def baseline(request,options):
    t=request.lower()
    mentioned=set(re.findall(r"\b(?:oak|ash|elm)\b",t)); keys=[k for k in ("oak","ash","elm") if k in mentioned]
    days=set(map(int,re.findall(r"\bday (\d+)\b",t)))
    receipts=set(map(int,re.findall(r"\b(?:receipt |records through |receipts up to )(\d+)\b",t)))
    if not keys or len(days)!=1 or len(receipts)!=1: return None
    q=["+".join(keys),next(iter(days)),next(iter(receipts))]
    return q if q in options else None

def options(case):
    o=[case["gold"]]+case["distractors"]
    if case["gold"] is not None:o.append(None)
    assert len(o)==4 and len({str(x) for x in o})==4
    random.Random(277100+int(case["id"][1:])).shuffle(o)
    return o

def render(request,choices):
    labels=[]
    for letter,q in zip("ABCD",choices):
        name="CLARIFY missing field(s)" if q is None else f"query({q[0]}, day={q[1]}, receipt={q[2]})"
        labels.append(f"{letter}) {name}")
    return ("Choose the typed query matching the request. day is effective day; receipt is maximum receipt number. "
            "If any required field is missing, choose CLARIFY. A plus sign means sum. "
            f"Request: {request} "+" ".join(labels)+" Answer:")

def prepare(out):
    f=json.loads(FIXTURE.read_text()); rows=[]; prompts=[]
    for c in f["cases"]:
        o=options(c)
        for arm,choices in (("original",o),("reverse",o[::-1])):
            p=render(c["request"],choices); key=c["id"]+"-"+arm
            start=time.process_time(); base=baseline(c["request"],choices); cost=time.process_time()-start
            rows.append({"key":key,"choices":choices,"baseline":base,"baseline_cpu_s":cost,
                         "prompt_sha256":hashlib.sha256(p.encode()).hexdigest(),
                         "execution_values":[execute(f["events"],q) for q in choices]})
            prompts.append(key+"\t"+p)
    (out/"inputs.tsv").write_text("\n".join(prompts)+"\n")
    (out/"manifest.json").write_text(json.dumps(rows,indent=2)+"\n")

def main():
    p=argparse.ArgumentParser(); p.add_argument("--workspace",type=Path,required=True); p.add_argument("--output",type=Path,required=True)
    a=p.parse_args(); a.output.mkdir(parents=True,exist_ok=True); prepare(a.output)
    for b in ("dory1","inkling3"):print("exit",run(a.workspace,a.output,b),flush=True)
if __name__=="__main__":main()
