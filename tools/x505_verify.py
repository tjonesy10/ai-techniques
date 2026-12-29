"""Independent label recount and receipt checks for X505 development."""
import argparse, json, math, hashlib
from pathlib import Path
from collections import defaultdict

def verify(rows, views, predictions, source):
    # Independently derive gold from source country ID or integer operands.
    source_by={r['cca2']:r for r in source}
    case_by={r['group']:r for r in rows}
    expected={(r['group'],r['format'],r['reverse']):r for r in views}
    seen=set()
    counts=defaultdict(lambda:[0,0,0,0])
    paired=defaultdict(list)
    rejected=0
    def check(p):
        key=(p['group'],p['format'],p['reverse'])
        v=expected[key]; row=case_by[p['group']]
        if p['group'].startswith('country:'):
            fact=source_by[p['group'].split(':')[1]]
            truth=fact['capital'][0] if row['kind']=='capital' else fact['region']
        else:
            _,op,a,b=p['group'].split(':')
            truth=str(int(a)+int(b) if op=='addition' else int(a)-int(b))
        opts=row['options'][::-1] if p['reverse'] else row['options']
        gold=v['candidates'][opts.index(truth)]
        if (p['domain'],p['kind'],p['candidates'],p['gold']) != (v['domain'],v['kind'],v['candidates'],gold):raise ValueError('binding')
        if len(p['scores'])!=4 or not all(math.isfinite(x) for x in p['scores']):raise ValueError('score')
        win=max(zip(p['scores'],range(4)),key=lambda x:(x[0],-x[1]))[1]
        if p['choice']!=p['candidates'][win]:raise ValueError('argmax')
        if p['top'] in p['candidates'] and p['top']!=p['choice']:raise ValueError('unrestricted contradiction')
        return key, gold
    for p in predictions:
        key,gold=check(p)
        if key in seen:raise ValueError('duplicate receipt')
        seen.add(key)
        correct=p['choice']==gold
        k=(p['format'],p['domain'],str(p['reverse']))
        c=counts[k];c[0]+=1;c[1]+=correct;c[2]+=p['top']==gold;c[3]+=p['top']==p['choice']
        paired[(p['format'],p['domain'],p['group'])].append(correct)
        for mutant in ({**p,'gold':next(x for x in p['candidates'] if x!=gold)},
                       {**p,'choice':next(x for x in p['candidates'] if x!=p['choice'])},
                       {**p,'candidates':p['candidates'][::-1]},
                       {**p,'scores':[float('nan')]*4}):
            try:check(mutant)
            except ValueError:rejected+=1
            else:raise ValueError('accepted mutant')
    if seen!=set(expected):raise ValueError('incomplete')
    joint=defaultdict(int)
    for (fmt,domain,_),values in paired.items():
        if len(values)!=2:raise ValueError('pair')
        joint[(fmt,domain)]+=all(values)
    admission={fmt:all(counts[(fmt,d,str(rev))][1]>=24 and counts[(fmt,d,str(rev))][3]>=24 for d in ('fact','math') for rev in (False,True)) and all(joint[(fmt,d)]>=23 for d in ('fact','math')) for fmt in ('raw','chat')}
    return dict(recount=len(seen),mutations_rejected=rejected,counts={'/'.join(k):v for k,v in counts.items()},joint={'/'.join(k):v for k,v in joint.items()},admission=admission,chosen='chat' if admission['chat'] else 'raw' if admission['raw'] else None)

if __name__=='__main__':
    from transformers import AutoTokenizer
    from tools.x505_admission import make_cases,prompts,digest
    p=argparse.ArgumentParser()
    for name in ('model','source','old_tokenizer','result','output'):p.add_argument(name,type=Path)
    a=p.parse_args()
    rows=make_cases(a.source,a.old_tokenizer)
    vs=prompts(rows,AutoTokenizer.from_pretrained(a.model,local_files_only=True,trust_remote_code=False))
    result=json.loads(a.result.read_text())
    if result['case_hash']!=digest(json.dumps(vs,sort_keys=True,separators=(',',':'))):raise ValueError('case digest')
    out=verify(rows,vs,result['predictions'],json.loads(a.source.read_text()))
    a.output.write_text(json.dumps(out,indent=2)+'\n')
