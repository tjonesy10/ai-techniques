"""Source-only restricted single-hop facts; no reference labels in candidate."""
import hashlib
import json
import re
import sys
import time
import resource
from pathlib import Path

# question regex, fact prefix (subject interpolated), canonical predicate
RULES = [
(r"Which sport is (.+) associated with", "{s} is associated with the sport of "),
(r"What is (.+) famous for", "{s} is famous for "),
(r"Which country was (.+) created in", "{s} was created in the country of "),
(r"Which university was (.+) educated at", "The univeristy where {s} was educated is "),
(r"Who is the author of (.+)", "The author of {s} is "),
(r"What is the official language of (.+)", "The official language of {s} is "),
(r"What is the name of the current head of the (.+) government", "The name of the current head of the {s} government is "),
(r"Who performed (.+)", "{s} was performed by "),
(r"What position does (.+) play", "{s} plays the position of "),
(r"What is the country of citizenship of (.+)", "{s} is a citizen of "),
(r"Which continent is (.+) located in", "{s} is located in the continent of "),
(r"Which religion is (.+) affiliated with", "{s} is affiliated with the religion of "),
(r"Who is the developer of (.+)", "{s} was developed by "),
(r"Who is the chief executive officer of (.+)", "The chief executive officer of {s} is "),
(r"Who is the chairperson of (.+)", "The chairperson of {s} is "),
(r"Who founded (.+)", "{s} was founded by "),
(r"Who is the director of (.+)", "The director of {s} is "),
(r"Which city did (.+) die in", "{s} died in the city of "),
(r"What is the capital of (.+)", "The capital of {s} is "),
(r"What type of music does (.+) play", "The type of music that {s} plays is "),
(r"Which city is the headquarter of (.+) located in", "The headquarters of {s} is located in the city of "),
(r"Where was (.+) founded", "{s} was founded in the city of "),
(r"What is the name of the current head of state in (.+)", "The name of the current head of state in {s} is "),
(r"Who is (.+) married to", "{s} is married to "),
(r"What language does (.+) speak", "{s} speaks the language of "),
(r"What kind of work does (.+) do", "{s} works in the field of "),
(r"Who is the employer of (.+)", "{s} is employed by "),
(r"Which company is (.+) produced by", "The company that produced {s} is "),
(r"Who was (.+) created by", "{s} was created by "),
(r"Which city did (.+) work in", "{s} worked in the city of "),
(r"Who is (.+)'s child", "{s}'s child is "),
]
FACT_PATTERNS = [re.compile(re.escape(f).replace(r"\{s\}",r"(.+?)") + r"(.+)\.$") for _, f in RULES]
def prefix(question):
    for q, f in RULES:
        if m := re.fullmatch(q+r"\?", question):
            return f.format(s=m[1])
    return None
def records(context):
    return [(int(m[1]),m[2]) for line in context.splitlines() if (m:=re.fullmatch(r"(\d+)\. (.+)",line))]
def index(rows):
    result={}
    for n,text in rows:
        for pat,f in zip(FACT_PATTERNS, (f for _,f in RULES)):
            if m:=pat.fullmatch(text):
                result[f.format(s=m[1])] = (n,text)
                break
    return result
def packet(row,p):
    if not row or not p: return None
    n,t=row
    ans=t[len(p):-1] if t.startswith(p) and t.endswith(".") else None
    obj={"id":n,"fact":t,"answer":ans}
    return obj if ans and len(json.dumps(obj,ensure_ascii=False,separators=(",",":")).encode())<=512 else None
def main(path,out):
    import pyarrow.parquet as pq
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()=="24d5c3f09ce0ce15625cb9f8a98f44f0d864ca6c94d7b4ad04eb697ca3a5ff45"
    t=pq.read_table(path)
    seen=set(t.slice(4,1).to_pylist()[0]["questions"])
    result=[]; timers={a:0.0 for a in ("first","reverse","projection")}
    setup={}; excluded=[]
    for i in (5,6,7):
        r=t.slice(i,1).to_pylist()[0]; rows=records(r["context"])
        queries=[]
        for j,q in enumerate(r["questions"]):
            if q in seen: excluded.append([i,j]); continue
            queries.append((j,q))
        seen.update(r["questions"])
        start=time.process_time(); idx=index(rows); setup[i]={"rows":len(rows),"keys":len(idx),"cpu":time.process_time()-start}
        timers["projection"]+=setup[i]["cpu"]
        for j,q in queries:
            for arm in ("first","reverse","projection"):
                start=time.process_time(); p=prefix(q)
                if arm=="projection": match=idx.get(p)
                else: match=next((x for x in (rows if arm=="first" else reversed(rows)) if p and x[1].startswith(p)),None)
                obj=packet(match,p); timers[arm]+=time.process_time()-start
                result.append({"row":i,"query":j,"arm":arm,"prefix":p,"packet":obj})
    Path(out).write_text(json.dumps({"receipts":result,"cpu":timers,"setup":setup,"excluded":excluded,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},ensure_ascii=False))
if __name__=="__main__": main(*sys.argv[1:])
