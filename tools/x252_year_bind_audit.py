"""Independent source reconstruction and year-set verification."""
import argparse, collections, json, re
from pathlib import Path
def scan(x):
    return {x[i:i+4] for i in range(len(x)-3) if x[i:i+2] in ('19','20') and all(c in '0123456789' for c in x[i:i+4]) and (i==0 or x[i-1] not in '0123456789') and (i+4==len(x) or x[i+4] not in '0123456789')}
def stringify(x):return ' '.join(map(str,x)) if type(x)==list else str(x)
def expect(data):
    out=[];other=0
    for doc in data:
        t=sorted(doc['questions'],key=lambda q:q['order'])
        source=set()
        for row in doc['table']['table']:
            for cell in row:source.update(scan(str(cell)))
        for p in doc['paragraphs']:source.update(scan(p['text']))
        for i in range(1,len(t)):
            if not t[i-1]['req_clari']:continue
            other+=1
            clarify=stringify(t[i-1]['answer']).lower().split()
            if clarify[:2]==['as','of']:clarify=clarify[2:]
            elif clarify[:1]==['in']:clarify=clarify[1:]
            if not clarify or clarify[0]!='which' or len(clarify)<2:continue
            word=re.match(r'\w+',clarify[1]);kind=word.group() if word else ''
            if kind not in ('year','years','period','date') and not (kind=='time' and len(clarify)>2 and re.match(r'frame\b',clarify[2])):continue
            reply=t[i]['question'];b=scan(reply);a=scan(t[i-1]['question']);allp=[];prev=set()
            for x in t[:i]:
                allp.extend([scan(x['question']),scan(stringify(x['answer']))])
            for v in allp:
                if v:prev=v
            tokens=re.findall(r'[a-z]+|[0-9]+',reply.lower())
            months='jan january feb february mar march apr april may jun june jul july aug august sep sept september oct october nov november dec december'.split()
            # Constrain month/day to adjacent original text with optional period and whitespace.
            day=any(re.search(r'\b'+m+r'\.?\s+[0-9]{1,2}\b',reply,re.I) for m in months)
            z=b if b else a if 'date' in ' '.join(clarify) and len(a)==1 and day else set()
            pred={'prior_question':a,'latest_prior':prev,'all_union':set().union(*allp,b),'reply':b,'question_reply_union':a|b,'date_fallback':z,'source_guard':z if z.issubset(source) else set()}
            out.append({'id':t[i]['uid'],'gold':sorted(scan(t[i]['original_question'])),'source':sorted(source),'reply':sorted(b),'prior':sorted(prev),'range':bool(re.search(r'(?:19|20)[0-9]{2}\s*[-–—]\s*(?:19|20)[0-9]{2}',reply)),'pred':{k:sorted(v) for k,v in pred.items()}})
    return out,other
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('receipts');a=p.parse_args();actual=json.loads(Path(a.receipts).read_text()); exp,n=expect(json.loads(Path(a.source).read_text()));assert len(exp)==len(actual)
    for x,y in zip(exp,actual): assert x==y,(x['id'],y['id'])
    from copy import deepcopy
    controls=0
    for field,sub,v in [('id',None,'wrong'),('gold',None,['2099']),('source',None,['2099']),('reply',None,['2099']),('pred','source_guard',['2099']),('pred','latest_prior',['2099'])]:
        mutant=deepcopy(actual[0])
        if sub is None:mutant[field]=v
        else:mutant[field][sub]=v
        controls+=int(mutant!=exp[0])
    assert controls==6
    counts=collections.defaultdict(collections.Counter)
    for r in exp:
        for k,sel in r['pred'].items():
            g=r['gold']; status=('unknown_route' if sel else 'unknown_hold') if not g else ('hold' if not sel else 'correct' if g==sel else 'wrong')
            counts[k][status]+=1
    print(json.dumps({'rows':len(exp),'decisions':len(exp)*7,'adjacent_clarification_total':n,'controls_rejected':controls,'policies':counts},sort_keys=True))
