"""Independent published TAT-QA coordinate labels, not value-derived gold."""
import collections
import datetime
import hashlib
import json
import math
import re
import sys
import time
from fractions import Fraction
from pathlib import Path

from runtime import source_bound_dag as s, calculation_dag as g
from runtime.persistent_worker import hash_of
from tools.x537_source_binding_audit import decimal_surface
PIN="c4d08418359c1d76468dec420ee748a37f48c06b63cb8ec2766f19d5d314b597"

def document(x):
    para=sorted(x["paragraphs"],key=lambda p:p["order"])
    return dict(table=x["table"]["table"],pre_text=[p["text"] for p in para],post_text=[]),{p["order"]:i for i,p in enumerate(para)}

def candidates(doc):
    # All runtime-admissible numeric spans. No question, answers, maps or facts.
    table=doc["table"];out={}
    def add(a,raw,flat,parts):
        try:
            v,_=g.surface(raw)
            if abs(v)<=10**9:out[a]=(v,flat,parts)
        except (ValueError,TypeError):pass
    for i,row in enumerate(table):
        if i==0:continue
        for j,raw in enumerate(row):
            if j==0:continue
            col=table[0][j] if j<len(table[0]) else ""
            add(("table",i,j,0),raw," ".join(row)+" "+" ".join(table[0]),(row[0],col,raw))
    for i,line in enumerate(doc["pre_text"]):
        for m in s.TEXT_NUM.finditer(line):
            a,b=m.span()
            local=" ".join(line[:a].split()[-12:]+[m.group()]+line[b:].split()[:12])
            add(("pre_text",i,a,b),m.group(),line,(local,))
    return out

def independent(doc):
    # Separate traversal and regex: enumerate numeric spans with independent
    # boundary checks, then independent Decimal conversion.
    out={}
    for i,row in enumerate(doc["table"]):
        for j,raw in enumerate(row):
            if i*j:
                v=decimal_surface(raw)
                if v is not None:out[("table",i,j,0)]=Fraction(v)
    pattern=re.compile(r"(?:\(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,8})?\)|-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,8})?)")
    for i,line in enumerate(doc["pre_text"]):
        for m in pattern.finditer(line):
            a,b=m.span()
            prev=line[a-1:a];nxt=line[b:b+1]
            if prev and (prev.isalnum() or prev=="_" or prev in ".,+-"):continue
            if nxt and (nxt.isalnum() or nxt=="_" or (nxt in ".," and line[b+1:b+2].isdigit())):continue
            v=decimal_surface(m.group())
            if v is not None:out[("pre_text",i,a,b)]=Fraction(v)
    return out

def mapped(q,doc,orders):
    gold=set()
    for m in q["mappings"]:
        if not isinstance(m,dict) or len(m)!=1:raise ValueError("mapping")
        tag,pos=next(iter(m.items()))
        if not isinstance(pos,list) or len(pos)!=2 or any(type(k) is not int or k<0 for k in pos):raise ValueError("coordinate")
        a,b=pos
        if tag=="table":
            if a>=len(doc["table"]) or b>=len(doc["table"][a]):raise ValueError("coordinate")
            key=("table",a,b,0)
        elif tag.startswith("paragraph_") and tag[10:].isdigit():
            i=orders.get(int(tag[10:]))
            if i is None or not a<b<=len(doc["pre_text"][i]):raise ValueError("coordinate")
            key=("pre_text",i,a,b)
        else:raise ValueError("parent")
        gold.add(key)
    return gold

def tokens(t):return collections.Counter(re.findall(r"[a-z0-9]+",t.lower()))

def ranks(question,bank):
    # Matched candidate bank; flat BM25 and local role-aware lexical score.
    q=tokens(question);bags={a:tokens(x[1]) for a,x in bank.items()}
    df=collections.Counter(w for b in bags.values() for w in b)
    mean=sum(map(lambda x:sum(x.values()),bags.values()))/max(1,len(bags))
    idf={w:math.log(1+(len(bags)-df[w]+.5)/(df[w]+.5)) for w in q}
    def bm(b,avg):
        return sum(idf[w]*b[w]*2.2/(b[w]+1.2*(.25+.75*sum(b.values())/max(1,avg))) for w in q if b[w])
    flat={a:bm(b,mean) for a,b in bags.items()}
    # Sum normalized role-local coverage; no learned weights or label access.
    local={a:sum(sum(idf[w] for w in q if w in tokens(part))/max(1,len(tokens(part)))**.5 for part in x[2]) for a,x in bank.items()}
    return {k:sorted(score,key=lambda a:(-score[a],a)) for k,score in (("flat",flat),("local",local))}

def run(data,reverse):
    began=time.process_time();wall=time.perf_counter();counts=collections.Counter();scores=collections.defaultdict(collections.Counter);traces=[]
    for x in (reversed(data) if reverse else data):
        doc,orders=document(x);bank=candidates(doc);ref=independent(doc)
        # Compare the independent scans, preserving disagreements as failures,
        # not silently dropping candidates. Also materialize each candidate.
        counts["documents"]+=1;counts["candidates"]+=len(bank)
        counts["scan_disagreement"]+=len(set(bank)^set(ref))+sum(bank[a][0]!=ref[a] for a in set(bank)&set(ref))
        for a,(v,*_) in bank.items():
            binding,cells=s.materialize(1,doc,[list(a)])
            raw=s.raw_at(doc,list(a))
            assert next(iter(binding.values()))["raw"]==hash_of(raw)
            value=next(iter(cells.values()))
            assert Fraction(value[0],value[1])==v
            counts["materialized"]+=1
        buckets=collections.defaultdict(set)
        for a,(v,*_) in bank.items():buckets[v].add(a)
        for q in (reversed(x["questions"]) if reverse else x["questions"]):
            counts["questions"]+=1
            try:gold=mapped(q,doc,orders)
            except ValueError:
                counts["malformed"]+=1;continue
            if not gold:
                counts["empty"]+=1;continue
            counts["mapped"]+=len(gold);counts["numeric_mapped"]+=len(gold&set(bank))
            if not gold<=set(bank):
                counts["unsupported"]+=1;continue
            counts["eligible"]+=1
            vals={bank[a][0] for a in gold};dup=any(buckets[bank[a][0]]-gold for a in gold)
            counts["equal_value_distractors"]+=dup
            # An equal-value replacement is a wrong annotated coordinate even
            # when the complete numerical set exactly matches.
            for a in sorted(gold):
                extras=buckets[bank[a][0]]-gold
                if extras:
                    wrong=(gold-{a})|{min(extras)}
                    assert {bank[k][0] for k in wrong}==vals and wrong!=gold
                    counts["wrong_address_controls"]+=1
            result=ranks(q["question"],bank)
            info=[]
            for arm,order in result.items():
                for k in (1,5):
                    chosen=set(order[:k]);ok=gold<=chosen
                    m=scores[f"{arm}@{k}"]
                    m["complete"]+=ok;m["hit"]+=len(gold&chosen);m["required"]+=len(gold)
                    m["selected"]+=len(chosen)
                    m["value_only_false_complete"]+=vals<={bank[a][0] for a in chosen} and not ok
                info.append((arm,order[:5]))
            traces.append((q["uid"],sorted(gold),info))
    return dict(counts=dict(counts),scores={k:dict(v) for k,v in scores.items()},digest=hash_of(sorted(traces)),cpu_s=time.process_time()-began,wall_s=time.perf_counter()-wall)

def main(source,dest):
    start=datetime.datetime.now(datetime.timezone.utc).isoformat()
    raw=Path(source).read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    data=json.loads(raw);a=run(data,False);b=run(data,True);c=a["counts"]
    gates=[c["documents"]==277 and c["questions"]==1663,c["scan_disagreement"]==0,
           c["materialized"]==c["candidates"] and c["eligible"]>=100,
           c["equal_value_distractors"]>0 and c["wrong_address_controls"]>=c["equal_value_distractors"],
           a["counts"]==b["counts"] and a["scores"]==b["scores"] and a["digest"]==b["digest"],
           max(a["wall_s"],b["wall_s"])<=180]
    adoption=a["scores"]["local@5"]["complete"]>=a["scores"]["flat@5"]["complete"]+.03*c["eligible"]
    out=dict(started_at=start,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_sha256=PIN,forward=a,reverse=b,gates=gates,adoption=adoption)
    Path(dest).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print(json.dumps(out,indent=2))

if __name__=="__main__":main(*sys.argv[1:])
