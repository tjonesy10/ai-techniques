"""Conservative one-cell selection, using source table and visible prior turns."""
import argparse,collections,hashlib,json,re,resource,time
from pathlib import Path
from decimal import Decimal,InvalidOperation
from fractions import Fraction
from tools.x252_year_bind import PROMPT,prompt,yr,canon
STOP=set('what which who how much many is are was were the a an of for in on at to from by and or as its it this that these those their they did does do has have had amount amounts value values year years period date respectively about under with during'.split())
CALC=set('average mean difference change increased decrease decreased increase sum ratio percentage percent proportion growth compare comparison compared subtract between more less times'.split())
N=re.compile(r'^\s*([+-]?)(?:[$€£])?\s*(\()?\s*([+-]?[0-9][0-9,]*(?:\.[0-9]+)?)\s*\)?\s*%?\s*$')
def num(x):
    s=str(x).strip()
    if ('(' in s)!=(')' in s):return None
    m=N.fullmatch(s)
    if not m:return None
    a,b,c=m.groups()
    if b and ('-' in c or a):return None
    if a and c[:1] in '+-':return None
    try:v=Decimal(a+c.replace(',','')); v=-v if b else v
    except InvalidOperation:return None
    return str(v.normalize()) if v else '0'
def tokens(s):
    return {v for v in re.findall(r'(?u)\b\w+\b',s.lower()) if v not in STOP and v not in yr(v)}
def header(table):
    options=[]
    for i,row in enumerate(table[:3]):
        y={j:next(iter(yr(str(v)))) for j,v in enumerate(row) if j>0 and len(yr(str(v)))==1}
        if len(set(y.values()))>=2:options.append((len(y),-i,y))
    if not options:return None,{}
    _,i,y=max(options,key=lambda t:(t[0],t[1]));return -i,y
def choose(table,h,ym,q,years,strict=False):
    if h is None or len(years)!=1:return None
    y=next(iter(years));cols=[j for j,v in ym.items() if v==y]
    if not cols or strict and len(cols)!=1:return None
    col=cols[0]; qt=tokens(q)
    if strict and qt&CALC:return None
    cand=[]
    for i,row in enumerate(table[h+1:],h+1):
        if col>=len(row) or not row or num(row[0]) is not None:continue
        lab=tokens(str(row[0]));v=num(row[col])
        if not lab or v is None:continue
        match=len(qt&lab); cand.append((Fraction(match,len(lab)),match,i,v))
    if not cand:return None
    cand.sort(key=lambda a:(a[0],a[1],-a[2]),reverse=True);rate,count,i,v=cand[0]
    if strict and (rate!=1 or len(cand)>1 and cand[1][:2]==cand[0][:2]):return None
    return {'row':i,'col':col,'year':y,'value':v,'score':[rate.numerator,rate.denominator,count]}
def run(data):
    start=time.process_time();out=[]
    for doc in data:
        table=doc['table']['table'];h,ym=header(table); hist=[];tdoc=[]
        for i,t in enumerate(sorted(doc['questions'],key=lambda t:t['order'])):
            q=t['question']; p=tdoc[-1] if tdoc else None; temporal=bool(p and p['req_clari'] and PROMPT.search(prompt(p['answer'])))
            current=yr(q);latest=next((yr(s) for s in reversed(hist) if yr(s)),set()); fallback=current or latest; focused=(p['question']+' '+q) if temporal else q;bound=(yr(p['question'])|current) if temporal else fallback
            pred={'history':choose(table,h,ym,' '.join(hist+[q]),fallback),'current':choose(table,h,ym,q,fallback),'pending':choose(table,h,ym,focused,bound),'strict':choose(table,h,ym,focused,bound,True)}
            g=t['answer'];target=yr(t['original_question']);v=num(g[0]) if isinstance(g,list) and len(g)==1 else None
            same=sum(num(cell)==v for row in table for cell in row) if v is not None else 0
            eligible=t['answer_type']=='span' and t['answer_from']=='table' and v is not None and len(target)==1 and same>0
            out.append(dict(id=t['uid'],temporal=temporal,eligible=eligible,gold={'value':v,'years':sorted(target),'same_value_cells':same} if eligible else None,header=h,pred=pred))
            hist.extend([q,prompt(t['answer'])]);tdoc.append(t)
    counts=collections.defaultdict(collections.Counter);strata=collections.defaultdict(collections.Counter)
    for r in out:
        for k,p in r['pred'].items():
            g=r['gold'];status=('unknown_route' if p else 'unknown_hold') if not r['eligible'] else 'hold' if p is None else 'correct' if p['year'] in g['years'] and p['value']==g['value'] else 'wrong'
            counts[k][status]+=1
            if r['eligible'] and p and p['value']==g['value']:counts[k]['value_only']+=1
            if r['eligible'] and status=='correct' and g['same_value_cells']>1:counts[k]['duplicate_value_correct']+=1
            if r['temporal']:strata[k][status]+=1
    result={'rows':len(out),'eligible':sum(r['eligible'] for r in out),'temporal_rows':sum(r['temporal'] for r in out),'temporal_eligible':sum(r['temporal'] and r['eligible'] for r in out),'policies':counts,'temporal_policies':strata,'process_cpu_s':time.process_time()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'receipt_sha256':hashlib.sha256(canon(out).encode()).hexdigest()}
    return result,out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('out');a=p.parse_args();m,r=run(json.loads(Path(a.source).read_text()));Path(a.out).write_text(canon(r));print(canon(m))
