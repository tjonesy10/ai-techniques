"""Freeze-defined sampling, public source only; write no raw text to repo."""
import collections,hashlib,json,sys
from pathlib import Path
from x492_representation import tokens,get_rows
import numpy as np
SEED='4931229'
SPLITS={'train':32,'validation':12,'test':24}
def rank(v):return hashlib.sha256((SEED+'|'+json.dumps(v,ensure_ascii=False,separators=(',',':'))).encode()).hexdigest()
def key(row):
    return tuple(sorted((tuple(sorted(tokens(row['sentence1']))),tuple(sorted(tokens(row['sentence2']))))))
def canonical(row):return tuple(sorted((row['sentence1'],row['sentence2'])))
def ordered_key(row):return tuple(sorted((tuple(tokens(row['sentence1'])),tuple(tokens(row['sentence2'])))))
def prompt(row,reverse=False):
    a,b=canonical(row)
    if reverse:a,b=b,a
    return f"Sentence A: {a}\nSentence B: {b}\nRelation:"
def prepare(src):
    rows={s:get_rows(src,s) for s in SPLITS}
    groups={s:collections.defaultdict(list) for s in SPLITS}
    for s,rs in rows.items():
        for row in rs:groups[s][key(row)].append(row)
    result=[];prompts={};sources={};counts={}
    for s,num in SPLITS.items():
        eligible=[]
        elsewhere=set().union(*(set(groups[x]) for x in SPLITS if x!=s))
        for k,rs in groups[s].items():
            if k in elsewhere:continue
            rs=[r for r in rs if len(r['sentence1'])+len(r['sentence2'])<=450]
            neg=sorted((r for r in rs if r['label']==0),key=lambda r:rank([s,r['id']]))
            pos=sorted((r for r in rs if r['label']==1),key=lambda r:rank([s,r['id']]))
            pair=next(((n,p) for n in neg for p in pos if ordered_key(n)!=ordered_key(p)),None)
            if pair:eligible.append((rank(k),pair))
        eligible.sort(key=lambda x:x[0]);counts[s]=len(eligible)
        if len(eligible)<num:raise ValueError('insufficient eligible groups '+s)
        for i,(g,pair) in enumerate(eligible[:num]):
            for row in pair:
                ident=f'{s}-{row["id"]}'
                entry={'id':ident,'split':s,'source_id':row['id'],'group':g,'group_index':i,'label':row['label'],'kind':'primary','original':ident}
                ars=[entry]
                if s=='test' and i<8:ars.append({**entry,'id':ident+'-rev','kind':'reverse'})
                if s=='test' and 8<=i<12:ars.append({**entry,'id':ident+'-rep','kind':'repeat'})
                for e in ars:
                    p=prompt(row,e['kind']=='reverse')
                    e['prompt_sha256']=hashlib.sha256(p.encode()).hexdigest()
                    result.append(e);prompts[e['id']]=p;sources[e['id']]=row
    result.sort(key=lambda e:rank(e['id']))
    if len(result)!=160:raise AssertionError(len(result))
    return result,prompts,sources,counts
def main():
    src,out,tmp=map(Path,sys.argv[1:4]);out.mkdir(parents=True,exist_ok=True);tmp.mkdir(parents=True,exist_ok=True)
    entries,prompts,_,counts=prepare(src)
    (out/'manifest.json').write_text(json.dumps({'entries':entries,'eligible_groups':counts},indent=2)+'\n')
    (tmp/'inputs.tsv').write_text(''.join(e['id']+'\t'+prompts[e['id']].encode().hex()+'\n' for e in entries))
    print(counts,len(entries))
if __name__=='__main__':main()
