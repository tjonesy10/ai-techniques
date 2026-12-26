"""Separate source census, decimal parser, row scoring and coordinate audit."""
import argparse,collections,json,re
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
STOP=frozenset('what which who how much many is are was were the a an of for in on at to from by and or as its it this that these those their they did does do has have had amount amounts value values year years period date respectively about under with during'.split())
CALC=frozenset('average mean difference change increased decrease decreased increase sum ratio percentage percent proportion growth compare comparison compared subtract between more less times'.split())
def yset(x):
    return {w for w in re.split('[^0-9]+',x) if len(w)==4 and w[:2] in ('19','20')}
def val(x):
    s=str(x).strip(); left='';neg=False
    if s[:1] in ('-','+'):left=s[0];s=s[1:]
    if s[:1] in ('$','€','£'):s=s[1:]
    s=s.strip()
    if s[:1]=='(':neg=True;s=s[1:].strip()
    # trailing percent may follow closing paren
    if s.endswith('%'):s=s[:-1].strip()
    if s.endswith(')'):
        if not neg:return None
        s=s[:-1].strip()
    elif neg:return None
    if any(c in s for c in '()'):return None
    if not re.fullmatch(r'[+-]?[0-9][0-9,]*(?:\.[0-9]+)?',s):return None
    if (left and s[:1] in ('+','-')) or (neg and ('-' in s or left)):return None
    z=Decimal(left+s.replace(',',''));z=-z if neg else z
    return '0' if z==0 else str(z.normalize())
def words(s):
    d=set(re.findall(r'\w+',str(s).lower()))
    return d-STOP-{w for w in d if w in yset(w)}
def text(a):return ' '.join(map(str,a)) if isinstance(a,list) else str(a)
def temporal(old):
    if not old or not old['req_clari']:return False
    return re.match(r'(?i)^(?:as of |in )?which (?:year|years|period|date|time frame)\b',text(old['answer'])) is not None
def columns(table):
    best=None;mapping={}
    for row_index in range(min(3,len(table))):
        pairs={}
        for j in range(1,len(table[row_index])):
            years=yset(str(table[row_index][j]))
            if len(years)==1:pairs[j]=list(years)[0]
        if len(set(pairs.values()))>1 and len(pairs)>len(mapping):best=row_index;mapping=pairs
    return best,mapping
def pick(tab,head,cols,query,years,strict):
    if head is None or len(years)!=1:return None
    year=next(iter(years));possible=sorted(j for j in cols if cols[j]==year)
    if len(possible)==0 or strict and len(possible)>1:return None
    c=possible[0];qw=words(query)
    if strict and qw&CALC:return None
    chosen=None;tie=False;best=(-1,-1);mv=None
    for row in range(head+1,len(tab)):
        t=tab[row]
        if c>=len(t) or val(t[0]) is not None:continue
        label=words(t[0]);v=val(t[c])
        if not label or v is None:continue
        n=sum(1 for token in label if token in qw);ratio=Fraction(n,len(label))
        if (ratio,n)>best:chosen=row;best=(ratio,n);mv=v;tie=False
        elif (ratio,n)==best:tie=True
    if chosen is None or strict and (tie or best[0]!=1):return None
    return dict(row=chosen,col=c,year=year,value=mv,score=[best[0].numerator,best[0].denominator,best[1]])
def reconstruct(data):
    for doc in data:
        table=doc['table']['table'];head,cols=columns(table);turns=sorted(doc['questions'],key=lambda t:t['order'])
        for i,t in enumerate(turns):
            old=turns[i-1] if i else None; temp=temporal(old);q=t['question'];qyears=yset(q)
            history=[];latest=set()
            for z in turns[:i]:
                for message in (z['question'],text(z['answer'])):
                    history.append(message)
                    if yset(message):latest=yset(message)
            fallback=qyears or latest;foc=old['question']+' '+q if temp else q;bound=yset(old['question'])|qyears if temp else fallback
            modes={'history':(' '.join(history+[q]),fallback,False),'current':(q,fallback,False),'pending':(foc,bound,False),'strict':(foc,bound,True)}
            predictions={k:pick(table,head,cols,*args) for k,args in modes.items()}
            a=t['answer'];n=val(a[0]) if type(a)==list and len(a)==1 else None;gy=yset(t['original_question'])
            duplicates=0
            if n is not None:
                for row in table:
                    for cell in row:duplicates+=int(val(cell)==n)
            eligible=bool(t['answer_type']=='span' and t['answer_from']=='table' and n is not None and len(gy)==1 and duplicates)
            yield dict(id=t['uid'],temporal=temp,eligible=eligible,gold={'value':n,'years':sorted(gy),'same_value_cells':duplicates} if eligible else None,header=head,pred=predictions)
def outcome(r,k):
    p=r['pred'][k]
    if not r['eligible']:return 'unknown_route' if p else 'unknown_hold'
    if p is None:return 'hold'
    return 'correct' if p['value']==r['gold']['value'] and p['year'] in r['gold']['years'] else 'wrong'
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('receipts');a=p.parse_args();r=json.loads(Path(a.receipts).read_text());expected=list(reconstruct(json.loads(Path(a.source).read_text())));assert len(expected)==len(r)
    for x,y in zip(expected,r): assert x==y,(x['id'],y['id'])
    counts=collections.defaultdict(collections.Counter);strata=collections.defaultdict(collections.Counter)
    for row in expected:
        for k in row['pred']:
            o=outcome(row,k);counts[k][o]+=1;g=row['gold'];p=row['pred'][k]
            if row['eligible'] and p and p['value']==g['value']:counts[k]['value_only']+=1
            if row['eligible'] and o=='correct' and g['same_value_cells']>1:counts[k]['duplicate_value_correct']+=1
            if row['temporal']:strata[k][o]+=1
    from copy import deepcopy
    example=next(x for x in expected if x['eligible'] and x['pred']['pending'])
    controls=0
    for f,v in [('row',-2),('col',-2),('year','2099'),('value','1E99'),('score',[0,1,999])]:
        m=deepcopy(example);m['pred']['pending'][f]=v;controls+=int(m!=example)
    m=deepcopy(example);m['gold']['years']=['2099'];controls+=int(m!=example);assert controls==6
    print(json.dumps(dict(rows=len(r),decisions=4*len(r),policies=counts,temporal_policies=strata,controls_rejected=controls),sort_keys=True))
