"""Bounded expanded candidate generation, never uses current gold SQL."""
import argparse, hashlib, itertools, json, re, resource, sqlite3, time
from collections import defaultdict
from pathlib import Path
from tools.x427_sparc_proposals import SOURCE_SHA, IDENT, eligible, options, norm, db_path, tokens, flat, sha
SALT="x428-sparc-v1:"
EXCLUDE={0,275,247,217,131,63,136,202,397,346,333,315,18,295,302,153,40,363,288,235,221,123,69,401,321}
AGGS=("COUNT","MAX","MIN","AVG","SUM")
def stem(s):
    return {t[:-1] if t.endswith("s") and len(t)>3 else t for t in tokens(s)}
def valid(s):return bool(re.fullmatch(IDENT,s))
def number(t):return bool(re.search(r"INT|REAL|FLOAT|DOUBLE|DEC|NUM",t,re.I))
def catalog(c):
    ts=[r[0] for r in c.execute("SELECT name FROM sqlite_schema WHERE type='table' ORDER BY name") if valid(r[0]) and not r[0].startswith("sqlite_")][:20]
    cols={t:[(r[0],r[1]) for r in c.execute("SELECT name,type FROM pragma_table_info(?)",(t,)) if valid(r[0])][:30] for t in ts}
    joins=[]
    for t in ts:
        for _,seq,dest,origin,target,*_ in c.execute("SELECT * FROM pragma_foreign_key_list(?)",(t,)):
            if seq==0 and dest in cols and valid(origin or "") and valid(target or "") and t!=dest:
                joins.append((t,dest,origin,target))
    return cols, sorted(set(joins))
def make(root,db,previous,current,parsed):
    start=time.process_time()
    sel,prior,where,_=parsed
    q=current.lower(); qt=stem(q); prior_lower=prior.casefold()
    wants={a for a,words in [("COUNT",r"how many|number of|count"),("MAX",r"maximum|highest|largest|most|longest|oldest"),("MIN",r"minimum|lowest|smallest|least|shortest|youngest"),("AVG",r"average|mean"),("SUM",r"total|sum")] if re.search(r"\b(?:"+words+r")\b",q)}
    group=bool(re.search(r"\b(each|per|every|by)\b",q))
    order=bool(re.search(r"\b(order|sort|top|first|last|highest|lowest|most|least|largest|smallest)\b",q))
    distinct=bool(re.search(r"\b(distinct|different|unique)\b",q))
    candidates={}
    def rank_col(col):return len(stem(col)&qt)
    def add(sql,expr,tab,cond=None,g=None,o=None,lim=None,join=False):
        key=norm(sql)
        a=next((a for a in AGGS if re.search(r"\b"+a+r"\s*\(",expr,re.I)),None)
        score=3*len((stem(expr)-{a.lower() for a in AGGS}-{"t1","t2","distinct"})&qt)+2*len(stem(tab)&qt)
        score+=int(prior_lower in tab.lower().split())*2+int(cond==where)*2
        score+=5 if a in wants else -3 if a or wants else 0
        score+=3 if distinct and "DISTINCT" in expr else -1 if "DISTINCT" in expr else 0
        score+=4 if g and group else -3 if g else -2 if group else 0
        score+=3 if o and order else -3 if o else -2 if order else 0
        score+=2 if cond and cond!=where else 0
        score-=1 if join else 0
        score-=1 if "," in expr and not group else 0
        if lim: score+=3 if re.search(r"\b"+str(lim)+r"\b",q) else 1 if lim==1 and order else -2
        score+=int(key==norm(previous))
        if key not in candidates or score>candidates[key][0]:candidates[key]=(score,sql)
    old=options(previous,current,parsed)
    with sqlite3.connect(db_path(root,db).as_uri()+"?mode=ro",uri=True) as c:
        c.execute("PRAGMA query_only=ON")
        cols,joins=catalog(c)
        relations=[(t,t,[(x,typ,x,t) for x,typ in cs],False) for t,cs in cols.items() if cs]
        joins=sorted(joins,key=lambda j:(-int(prior_lower in (j[0].casefold(),j[1].casefold())),-len(stem(j[0]+" "+j[1])&qt),j))[:12]
        for t,u,a,b in joins:
            rel=f"{t} AS T1 JOIN {u} AS T2 ON T1.{a} = T2.{b}"
            cs=[(f"T1.{x}",ty,x,t) for x,ty in cols[t]]+[(f"T2.{x}",ty,x,u) for x,ty in cols[u]]
            relations.append((rel,t+" "+u,cs[:30],True))
        for fr,tab,cs,is_join in relations:
            ranked=sorted(cs,key=lambda x:(-rank_col(x[2]),x[0]))
            conds=[None]
            if not is_join and tab.casefold()==prior_lower and where:conds.append(where)
            literals=[]
            for e,typ,col,t in ranked[:8]:
                if number(typ):
                    for n in re.findall(r"(?<![A-Za-z0-9])[+-]?\d+(?:\.\d+)?(?![A-Za-z0-9])",current)[:3]:
                        op="=" 
                        if re.search(r"\b(over|above|greater than|more than|after)\b",q):op=">"
                        if re.search(r"\b(under|below|less than|before)\b",q):op="<"
                        literals.append((rank_col(col),f"{e} {op} {n}"))
                else:
                    t0=time.monotonic();c.set_progress_handler(lambda:int(time.monotonic()-t0>2),1000)
                    try:
                        vals=c.execute(f'SELECT DISTINCT "{col}" FROM "{t}" WHERE "{col}" IS NOT NULL LIMIT 128').fetchall()
                    except sqlite3.Error:vals=[]
                    finally:c.set_progress_handler(None,0)
                    for (v,) in vals:
                        if isinstance(v,str) and 1<len(v)<=80 and re.search(r"(?<!\w)"+re.escape(v.casefold())+r"(?!\w)",q) and not any(k in v for k in ("'",'"',"\n","\r")):
                            literals.append((len(v.split())+rank_col(col),f"{e} = '{v}'"))
                            literals.append((len(v.split())+rank_col(col),f'{e} = "{v}"'))
            conds+=list(dict.fromkeys(v for _,v in sorted(literals,key=lambda x:(-x[0],x[1]))))[:8]
            exprs=["*","COUNT(*)"]
            for e,ty,_,_ in cs:
                exprs += [e,"DISTINCT "+e,f"COUNT({e})",f"COUNT(DISTINCT {e})",f"MAX({e})",f"MIN({e})"]
                if number(ty):exprs += [f"AVG({e})",f"SUM({e})"]
            exprs += [f"{a[0]}, {b[0]}" for a,b in itertools.permutations(ranked[:8],2)]
            for cond in dict.fromkeys(conds):
                frw=fr+(" WHERE "+cond if cond else "")
                def emit(e,g=None,o=None,lim=None):
                    sql=f"SELECT {e} FROM {frw}"+(f" GROUP BY {g}" if g else "")+(f" ORDER BY {o}" if o else "")+(f" LIMIT {lim}" if lim else "")
                    add(sql,e,tab,cond,g,o,lim,is_join)
                for e in exprs:emit(e)
                for a in ranked[:6]:
                    e=a[0]
                    emit(f"{e}, COUNT(*)",g=e)
                    emit(f"COUNT(*), {e}",g=e)
                    for b in ranked[:6]:
                        if e!=b[0] and number(b[1]):
                            for agg in ("AVG","SUM","MAX","MIN"):emit(f"{e}, {agg}({b[0]})",g=e)
                    for b in ranked[:6]:
                        for direction in ("ASC","DESC"):
                            for limit in (None,1,3,5,10):emit(e,o=b[0]+" "+direction,lim=limit)
    for sql in old:
        if norm(sql) not in candidates:add(sql,sql.split(" FROM ")[0],prior,where)
    ordered=sorted(candidates.values(),key=lambda x:(-x[0],x[1]))[:5000]
    return old,[sql for _,sql in ordered],time.process_time()-start
def prepare(root,out):
    started=time.process_time()
    assert hashlib.sha256((root/"dev.json").read_bytes()).hexdigest()==SOURCE_SHA
    rows=json.loads((root/"dev.json").read_text());assert len(rows)==422
    by=defaultdict(list)
    for i,row in enumerate(rows):
        if i in EXCLUDE:continue
        parsed=eligible(row,root)
        if parsed:by[row["db_id"]].append((sha(SALT+str(i)),i,parsed))
    for v in by.values():v.sort()
    chosen=[]
    for rank in range(3):
        for db in sorted(by,key=lambda d:sha(SALT+d)):
            if len(by[db])>rank:chosen.append(by[db][rank])
            if len(chosen)==24:break
        if len(chosen)==24:break
    assert len(chosen)==24
    manifest=[]
    for _,i,parsed in chosen:
        row=rows[i];prev=row["interaction_query"][-2];current=row["interaction_utterance"][-1]
        old,pool,cpu=make(root,row["db_id"],prev,current,parsed)
        manifest.append(dict(index=i,db=row["db_id"],baseline=old,pool=pool,cpu_s=cpu))
    out.mkdir(parents=True,exist_ok=True)
    (out/"manifest.json").write_text(json.dumps(dict(rows=manifest,eligible=sum(map(len,by.values())),cpu_s=time.process_time()-started,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("root",type=Path);a.add_argument("out",type=Path);p=a.parse_args();prepare(p.root.resolve(),p.out)
