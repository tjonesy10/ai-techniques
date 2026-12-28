"""SParC final-turn proposals from previous accepted SQL, without final SQL in generation."""
import argparse
import hashlib
import json
import re
import random
import sqlite3
import time
from collections import defaultdict
from pathlib import Path

SOURCE_SHA = "cef2fd558edb6a3824fe4528496a1966fd76a75c05a1d277f50ef6781aab07d8"
DB_SHA = "00636695dabed6b5f4b8328a16b13e069a2f16591d5efcce57660669c85b121b"
SALT = "x427-sparc-v1:"
IDENT = r"[A-Za-z_][A-Za-z_0-9]*"
PREVIOUS = re.compile(r"SELECT\s+(.+?)\s+FROM\s+("+IDENT+r")(?:\s+WHERE\s+("+IDENT+r"\s*(?:=|>=|<=|>|<|!=)\s*(?:[+-]?\d+(?:\.\d+)?|'[^']*'|\"[^\"]*\")))?\s*;?\s*$", re.I)
def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()
def flat(s):
    return " ".join(s.split())
def tokens(s):
    return set(re.findall(r"[a-z0-9]+", re.sub(r"([a-z])([A-Z])",r"\1 \2",s).lower()))
def norm(s):
    # Keep quoted literals unchanged; fold only unquoted SQL tokens.
    return tuple(m.group() if m.group()[0] in "\"'" else m.group().casefold()
                 for m in re.finditer(r'''(?:'[^']*'|"[^"]*"|[A-Za-z_0-9]+|[^\s;])''',s))
def db_path(root,db):
    return root/"spider_data/database"/db/(db+".sqlite")
def schema(root,db,table):
    with sqlite3.connect(db_path(root,db).as_uri()+"?mode=ro",uri=True) as c:
        return [(r[0],r[1]) for r in c.execute("SELECT name,type FROM pragma_table_info(?)",(table,))]
def eligible(row,root):
    utterances=row["interaction_utterance"]
    queries=row["interaction_query"]
    if len(utterances)<3 or len(utterances)!=len(queries): return None
    m=PREVIOUS.fullmatch(flat(queries[-2]))
    if not m: return None
    select,table,where=m.groups()
    if not re.fullmatch(r"[A-Za-z_0-9 *,()]+",select):return None
    if re.search(r"\b(?:JOIN|GROUP|ORDER|LIMIT|HAVING|UNION|SELECT)\b",select,re.I):return None
    cols=schema(root,row["db_id"],table)
    cols=[(c,t) for c,t in cols if re.fullmatch(IDENT,c)]
    if len(cols)<2 or len(cols)>30:return None
    return select,table,where,cols
def options(previous,current,parsed):
    select,table,where,cols=parsed
    prior=flat(previous).rstrip(";")
    question=tokens(current)
    q=current.lower()
    aggs=("COUNT","MAX","MIN","AVG","SUM")
    wanted=set()
    if re.search(r"\b(how many|number of|count)\b",q):wanted.add("COUNT")
    if re.search(r"\b(maximum|highest|largest|most|longest|oldest)\b",q):wanted.add("MAX")
    if re.search(r"\b(minimum|lowest|smallest|least|shortest|youngest)\b",q):wanted.add("MIN")
    if re.search(r"\b(average|mean)\b",q):wanted.add("AVG")
    if re.search(r"\b(total|sum)\b",q):wanted.add("SUM")
    candidates={}
    def add(expr,cond):
        sql=f"SELECT {expr} FROM {table}"+(" WHERE "+cond if cond else "")
        agg=next((a for a in aggs if expr.upper().startswith(a+"(")),None)
        score=3*len((tokens(expr)-set(a.lower() for a in aggs))&question)
        score+=5 if agg in wanted else -3 if wanted or agg else 0
        score+=int(cond==where)*2+int(norm(sql)==norm(prior))
        score+=int("distinct" in question and "DISTINCT" in expr.upper())*3
        key=norm(sql)
        if key not in candidates or score>candidates[key][0]:candidates[key]=(score,sql)
    for cond in dict.fromkeys([where,None]):
        add(select,cond)
        add("*",cond)
        add("COUNT(*)",cond)
        for column,typ in cols:
            add(column,cond);add("DISTINCT "+column,cond)
            add("COUNT("+column+")",cond);add("COUNT(DISTINCT "+column+")",cond)
            for a in aggs[1:]:
                if a in ("AVG","SUM") and not re.search(r"INT|REAL|FLOAT|DOUBLE|DEC|NUM",typ,re.I):continue
                add(a+"("+column+")",cond)
    ordered=sorted(candidates.values(),key=lambda x:(-x[0],x[1]))
    return [x[1] for x in ordered[:3]]
def prepare(root,out):
    start=time.process_time()
    path=root/"dev.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest()==SOURCE_SHA
    rows=json.loads(path.read_text())
    assert len(rows)==422
    by=defaultdict(list); skipped=0
    for i,row in enumerate(rows):
        # Index 0 was inspected during source-format admission; exclude it.
        if i==0:continue
        parsed=eligible(row,root)
        if parsed is None:skipped+=1;continue
        by[row["db_id"]].append((sha(SALT+str(i)),i,parsed))
    for v in by.values():v.sort()
    chosen=[]
    for rank in range(2):
        for db in sorted(by,key=lambda d:sha(SALT+d)):
            if len(by[db])>rank:chosen.append(by[db][rank])
            if len(chosen)==24:break
        if len(chosen)==24:break
    assert len(chosen)==24
    manifest=[]; inputs=[]
    for _,i,parsed in chosen:
        row=rows[i];u=row["interaction_utterance"];prev=row["interaction_query"][-2]
        t=time.process_time();cands=options(prev,u[-1],parsed);cost=time.process_time()-t
        assert len(cands)==3
        base=cands[0];cands=cands+[None]
        random.Random(427000+i).shuffle(cands)
        choices=" ".join(f"{k}) {v if v else 'NONE MATCHES'}" for k,v in zip("ABCD",cands))
        for arm in (("full","contract") if len(manifest)%4==0 else ("contract","full")):
            history=" ".join(f"Turn {j+1}: {flat(x)}" for j,x in enumerate(u)) if arm=="full" else "Current question: "+flat(u[-1])
            prompt=f"Choose the SQL query answering the last question, or NONE MATCHES. Previous accepted report SQL: {flat(prev)}. {history}. {choices} Answer:"
            assert len(prompt.encode())<=1500
            key=f"{i}-{arm}"
            inputs.append(key+"\t"+prompt)
            manifest.append(dict(key=key,index=i,db=row["db_id"],choices=cands,lexical=base,prior=flat(prev),prompt_sha256=sha(prompt),candidate_cpu_s=cost))
    out.mkdir(parents=True,exist_ok=True)
    (out/"inputs.tsv").write_text("\n".join(inputs)+"\n")
    (out/"manifest.json").write_text(json.dumps(dict(source_sha=SOURCE_SHA,eligible=sum(map(len,by.values())),skipped=skipped,dbs=len(by),selection=[i for _,i,_ in chosen],setup_cpu_s=time.process_time()-start,rows=manifest),indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("out",type=Path);a=p.parse_args();prepare(a.root.resolve(),a.out)
