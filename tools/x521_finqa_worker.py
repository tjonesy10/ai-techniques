"""Publisher-table qualification of X520; no candidate has signature authority."""
import collections
import hashlib
import itertools
import json
import operator
import re
import sqlite3
import sys
import tempfile
import time
from decimal import Decimal
from pathlib import Path

from runtime import schema_reports as base, compound_reports as comp
from runtime.persistent_worker import hash_of, canon

PIN = "831dbfb2e785dbc227f895ce3f24046433467aec67b09db2bd6ac7692a8a30dc"
OPS = ("add", "subtract", "multiply")
MATH = dict(add=operator.add, subtract=operator.sub, multiply=operator.mul)
SCHEMA = {"table":"publisher_cells","columns":[["cell","text"],["row","text"],["column","text"],["value","int"]]}
STOP = set("what was were is are the of in for and a an to from by on at as how much many did does do between total sum difference change increase decrease multiplied product times combined".split())
PROGRAM = re.compile(r"(add|subtract|multiply)\((-?\d+),\s*(-?\d+)\)")

def number(text):
    s = text.strip().replace("$","").replace(",","").replace(" ","")
    if s.startswith("(") and s.endswith(")"):
        s = "-" + s[1:-1]
    return int(s) if re.fullmatch(r"-?\d+",s) and abs(int(s)) <= 10**9 else None

def independent_number(text):
    s = "".join(c for c in text if c not in "$, \t")
    if s[:1] == "(" and s[-1:] == ")": s = "-" + s[1:-1]
    if not s or not s.lstrip("-").isascii() or not s.lstrip("-").isdigit(): return None
    v = Decimal(s)
    return int(v) if abs(v) <= 10**9 else None

def cells(table):
    return [[f"{i}:{j}",str(row[0])[:1000],str(table[0][j])[:1000],v]
            for i,row in enumerate(table[1:],1) for j,s in enumerate(row[1:],1)
            if j < len(table[0]) and (v:=number(s)) is not None]

def canonical(op,a,b):
    return (op,*sorted((a,b))) if op != "subtract" else (op,a,b)

def admit(item, rows):
    q=item["qa"]; m=PROGRAM.fullmatch(q.get("program",""))
    if not m: return "unsupported_program",None
    op,a,b=m.group(1),int(m.group(2)),int(m.group(3))
    if a==b or max(abs(a),abs(b))>10**9: return "unsupported_operands",None
    choices=[[r for r in rows if r[3]==v] for v in (a,b)]
    if any(len(c)!=1 for c in choices):return "ambiguous_or_missing_cells",None
    if q.get("ann_text_rows") or not all(int(c[0][0].split(":")[0]) in q.get("ann_table_rows",[]) for c in choices):
        return "evidence_outside_contract",None
    pair=canonical(op,choices[0][0][0],choices[1][0][0])
    raw=[]
    for address in pair[1:]:
        i,j=map(int,address.split(":"));raw.append(independent_number(item["table"][i][j]))
    if None in raw or MATH[op](*raw)!=Decimal(str(q["exe_ans"])):
        return "source_answer_disagreement",None
    return "admitted",pair

def tokens(s):
    return set(re.findall(r"[a-z0-9]+",s.lower()))-STOP

def rank(question,rows):
    q=tokens(question); raw=question.lower()
    values={r[0]:r[3] for r in rows}
    scores={r[0]:len(q&tokens(r[1]))*2+len(q&tokens(r[2]))*2 for r in rows}
    years={r[0]:set(re.findall(r"\b(?:19|20)\d{2}\b",r[2])) for r in rows}
    subtract=bool(re.search(r"\b(difference|change|increase|decrease|more|less|subtract|decline|growth|reduction)\b",raw))
    multiply=bool(re.search(r"\b(product|multiply|multiplied|times)\b",raw))
    add=bool(re.search(r"\b(sum|total|combined|together|plus|add)\b",raw))
    cues=dict(add=add,subtract=subtract,multiply=multiply)
    m=re.search(r"\bfrom\s+((?:19|20)\d{2})\s+to\s+((?:19|20)\d{2})\b",raw)
    def score(p):
        op,a,b=p
        order=int(bool(m and op=="subtract" and m[2] in years[a] and m[1] in years[b]))
        return scores[a]+scores[b]+3*int(cues[op])+2*order
    pairs=[]
    for a,b in itertools.combinations(sorted(values),2):
        pairs.extend([("add",a,b),("multiply",a,b),("subtract",a,b),("subtract",b,a)])
    baseline=sorted(pairs)[:5]
    best=sorted(pairs,key=lambda p:(-score(p),p))[:5]
    return baseline,best

def plan(cell):
    return dict(filter="cell",value=cell,agg="sum",measure="value")

def dispatch(path,contract,p,children,v):
    target=(contract["op"],*(c["plan"]["value"] for c in contract["children"]))
    if tuple(p)!=target: return {"status":"held"}
    return comp.generate(path,contract["task"],children,v)

def authorize(path,record,p,rows):
    base.install(path,1,SCHEMA,rows)
    op,*ids=p
    names=("left","right")
    for name,cell in zip(names,ids):
        epoch=base.set_grant(path,name,True)
        pl=plan(cell)
        offer=base.open_offer(path,name,1,"Publisher fixture operand",[pl])["digest"]
        b=dict(task=name,rev=1,offer=offer,epoch=epoch,mode="select",plan=pl)
        assert base.approve(path,b,base.sign(b))=={"status":"accepted"}
    parent=dict(task="parent",rev=1,epoch=base.set_grant(path,"parent",True),schema=hash_of(SCHEMA),
                op=op,children=[dict(task=n,rev=1,plan=plan(c)) for n,c in zip(names,ids)])
    assert comp.authorize(path,parent,comp.sign(parent))=="accepted"
    return parent

def evaluate(data,reverse=False):
    t=time.perf_counter();cpu=time.process_time();rank_cpu=0.
    counts=collections.Counter(); trace=[]
    with tempfile.TemporaryDirectory() as d:
        for item in sorted(data,key=lambda x:x["id"],reverse=reverse):
            rows=cells(item["table"]); status,gold=admit(item,rows)
            counts[status]+=1
            if gold is None:continue
            values={r[0]:r[3] for r in rows}
            value=lambda p:MATH[p[0]](values[p[1]],values[p[2]])
            ref=int(Decimal(str(item["qa"]["exe_ans"])))
            assert value(gold)==ref
            rt=time.process_time()
            baseline,lex=rank(item["qa"]["question"],rows)
            rank_cpu+=time.process_time()-rt
            for key,preds in (("baseline",baseline),("lexical",lex)):
                counts[key+"_top1"]+=preds[0]==gold
                counts[key+"_top5"]+=gold in preds
                counts[key+"_wrong_number_agreement"]+=preds[0]!=gold and value(preds[0])==ref
            path=Path(d)/"worker.db"
            parent=authorize(path,item,gold,rows)
            ch=[base.generate(path,n)["report"] for n in ("left","right")]
            for i,r in enumerate(ch):
                address=gold[i+1];a,b=map(int,address.split(":"))
                assert r["plan"]==plan(address) and r["value"]==independent_number(item["table"][a][b])
            proposal=dispatch(path,parent,lex[0],ch,value(lex[0]))
            if lex[0]!=gold:
                assert proposal=={"status":"held"}
                counts["wrong_proposal_held"]+=1
            else:
                assert proposal["status"]=="publish"
                counts["candidate_publish"]+=1
            published=dispatch(path,parent,gold,ch,ref)
            assert published["status"]==("reuse" if lex[0]==gold else "publish")
            report=published["report"]
            assert report["value"]==ref and report["children"]==ch and comp.read(path,"parent",report)
            assert dispatch(path,parent,gold,ch,ref)==dict(status="reuse",report=report)
            counts["exact_reference"]+=1
            wrong_op=next(o for o in OPS if o!=gold[0])
            assert dispatch(path,parent,(wrong_op,*gold[1:]),ch,ref)=={"status":"held"}
            assert dispatch(path,parent,(gold[0],gold[1],gold[1]),ch,ref)=={"status":"held"}
            bad=dict(ch[0],source="0"*64);bad["receipt"]=hash_of({k:v for k,v in bad.items() if k!="receipt"})
            assert dispatch(path,parent,gold,[bad,ch[1]],ref)=={"status":"held"}
            counts["control_holds"]+=3
            if gold[0]=="subtract":
                assert dispatch(path,parent,("subtract",gold[2],gold[1]),ch,ref)=={"status":"held"}
                counts["swap_holds"]+=1
            base.install(path,2,SCHEMA,rows)
            assert not comp.read(path,"parent",report)
            assert dispatch(path,parent,gold,ch,ref)=={"status":"held"}
            counts["stale_holds"]+=2
            fresh=[base.generate(path,n)["report"] for n in ("left","right")]
            nxt=dispatch(path,parent,gold,fresh,ref)
            assert nxt["status"]=="publish" and nxt["report"]["value"]==ref
            assert comp.read(path,"parent",nxt["report"]) and nxt["report"]["receipt"]!=report["receipt"]
            counts["fresh_exact"]+=1
            with sqlite3.connect(path) as c:assert c.execute("SELECT count(*) FROM composite_reports").fetchone()[0]==2
            trace.append([hash_of(item["id"]),gold,baseline,lex,report["receipt"],nxt["report"]["receipt"]])
            for file in Path(d).glob("worker.db*"):file.unlink()
    return dict(counts=dict(counts),trace_digest=hash_of(sorted(trace)),rank_cpu=rank_cpu,
                cpu=time.process_time()-cpu,wall=time.perf_counter()-t)

def main(src,out):
    t=time.perf_counter();c=time.process_time()
    raw=Path(src).read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    data=json.loads(raw);assert len(data)==1147
    setup=dict(wall=time.perf_counter()-t,cpu=time.process_time()-c)
    a=evaluate(data);b=evaluate(data,True);s=a["counts"];n=s.get("admitted",0)
    gates=[n>=30 and s.get("source_answer_disagreement",0)==0,
           n>0 and s.get("lexical_top1",0)-s.get("baseline_top1",0)>=.10*n and s.get("lexical_top5",0)>=.75*n,
           n>0 and s.get("exact_reference")==n,
           n>0 and s.get("wrong_proposal_held",0)+s.get("candidate_publish",0)==n and s.get("control_holds")==3*n,
           n>0 and s.get("stale_holds")==2*n and s.get("fresh_exact")==n,
           a["trace_digest"]==b["trace_digest"] and a["counts"]==b["counts"]]
    result=dict(setup=setup,replays=[a,b],gates=gates,input_sha256=PIN)
    Path(out).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,indent=2))

if __name__=="__main__":main(*sys.argv[1:])
