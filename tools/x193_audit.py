"""Scalar independent ranking and source matching on released AIT-QA body cells."""
import argparse, collections, copy, gzip, hashlib, json, math, pathlib, re, resource, time, unicodedata
STOP=set('a an the of in on for to from as by with and or is are was were be been being what which how much many did does do had has have it its that this these those at during between'.split())
ARMS=('leaf','full','axis','row_context','adaptive')
def n(v):
    return ' '.join(unicodedata.normalize('NFKC',v).casefold().split())
def tokenize(v):
    return [x for x in re.findall('[a-z0-9]+',v.lower()) if x not in STOP]
def bm(query,doclist):
    q=set(tokenize(query));docs=list(map(tokenize,doclist));cnt=len(docs);avg=sum(map(len,docs))/max(1,cnt) or 1
    freq={w:sum(w in d for d in docs) for w in q}
    return [sum(math.log1p((cnt-freq[w]+.5)/(freq[w]+.5))*2.5*d.count(w)/(d.count(w)+1.5*(.25+.75*len(d)/avg)) for w in sorted(q) if w in d) for d in docs]
def reconstruct(q,t):
    rows=t['data'];rh=t['row_header'];ch=t['column_header'];valid=(not rh or len(rh)==len(rows)) and all(len(row)==len(ch) for row in rows)
    coords=[];rawvals={};leaf={};full={};extra={};rowlabel={};collabel={}
    if valid:
        for i in range(len(rows)):
            for j in range(len(ch)):
                value=rows[i][j]
                if not value.strip():continue
                c=(i,j);coords.append(c);rawvals[c]=value
                r=[] if not rh else rh[i];h=ch[j]
                rowlabel[c]=' '.join(r);collabel[c]=' '.join(h)
                leaf[c]=f"{r[-1] if r else ''} | {h[-1] if h else ''} | {value}"
                full[c]=f'{rowlabel[c]} | {collabel[c]} | {value}'
                extra[c]=full[c]+' | '+' | '.join(f"{' '.join(ch[k])}: {rows[i][k]}" for k in range(len(ch)) if k!=j)
    ans=[n(x) for x in q['answers']];wanted=set(x for x in ans if x)
    hits=[c for c in coords if n(rawvals[c]) in wanted]
    if not ans or not wanted or '' in ans:reason='empty-answer'
    elif not valid:reason='shape-error'
    elif len(ans)!=1:reason='multi-answer'
    elif len(hits)==0:reason='absent'
    elif len(hits)>1:reason='ambiguous'
    else:reason='unique'
    expected={'id':q['id'],'reason':reason,'candidate_count':len(coords),'arms':{}}
    query=q['question']
    for arm in ARMS:
        chosen=('row_context' if not rh else 'full') if arm=='adaptive' else arm
        docs={'leaf':leaf,'full':full,'axis':full,'row_context':extra}[chosen]
        if chosen=='axis':
            axes=[]
            for axis in (rowlabel,collabel,rawvals):
                raw=bm(query,[axis[c] for c in coords]);mx=max(raw,default=0)
                axes.append([x/mx if mx else 0 for x in raw])
            scores=[axes[0][k]+axes[1][k]+.25*axes[2][k] for k in range(len(coords))]
        else:scores=bm(query,[docs[c] for c in coords])
        ranks=sorted([[list(c),round(v,8),len(docs[c].encode())] for c,v in zip(coords,scores)],key=lambda x:(-x[1],x[0]))[:5]
        outcomes={}
        for k in (1,3,5):
            selected=ranks[:k];keys=[tuple(x[0]) for x in selected];values={n(rawvals[c]) for c in keys}
            outcomes[str(k)]=dict(complete=bool(wanted) and '' not in ans and wanted<=values,coordinate=reason=='unique' and hits[0] in keys,bytes=sum(len(docs[c].encode()) for c in keys),slots=len(keys))
        expected['arms'][arm]={'ranked':ranks,'outcomes':outcomes}
    return expected

def verify(q,t,rec,expected=None):
    exp=reconstruct(q,t) if expected is None else expected
    assert exp==rec
    return exp

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());receipts=json.loads(raw)
    qs=[json.loads(l) for l in (a.source/'raw_data/aitqa_questions.jsonl').read_text().splitlines()];ts=[json.loads(l) for l in (a.source/'raw_data/aitqa_tables.jsonl').read_text().splitlines()];t={x['id']:x for x in ts}
    assert len(qs)==len(receipts)==515 and len(t)==113
    metrics=collections.defaultdict(collections.Counter);groups=collections.defaultdict(list);census=collections.Counter();checks=corruptions=0;candidate_n=0
    for q,r in zip(qs,receipts,strict=True):
        table=t[q['table_id']];r=verify(q,table,r);census[r['reason']]+=1;candidate_n+=r['candidate_count']
        if not corruptions and len(r['arms']['leaf']['ranked'])>=3:
            for i in range(6):
                bad=copy.deepcopy(r);leaf=bad['arms']['leaf']
                if i==0:bad['id']='BAD'
                elif i==1:leaf['ranked'][0][0]=[-1,-1]
                elif i==2:leaf['ranked'][0],leaf['ranked'][1]=leaf['ranked'][1],leaf['ranked'][0]
                elif i==3:leaf['ranked'][0][1]+=1
                elif i==4:leaf['outcomes']['1']['bytes']+=1
                else:leaf['outcomes']['1']['coordinate']=not leaf['outcomes']['1']['coordinate']
                try:verify(q,table,bad,r)
                except AssertionError:corruptions+=1
                else:raise AssertionError('corruption accepted')
        strata=['all','hierarchy_'+str(q['row_hierarchy_needed']),q['type'],'row_header_present' if table['row_header'] else 'row_header_absent']
        for arm,v in r['arms'].items():
            for k,o in v['outcomes'].items():
                checks+=1
                for g in strata:
                    metrics[arm,k,g].update(n=1,unique=int(r['reason']=='unique'),matched=int(o['complete']),coordinate=int(o['coordinate']),bytes=o['bytes'],slots=o['slots'])
            if q['paraphrase_group']:groups[arm,q['paraphrase_group']].append(v['outcomes']['1']['complete'])
    assert corruptions==6
    out={}
    for (arm,k,g),d in metrics.items():
        out.setdefault(arm,{}).setdefault(k,{})[g]={**d,'answer_rate':d['matched']/d['n'],'coordinate_rate':d['coordinate']/d['unique'] if d['unique'] else None,'bytes_per_matched':d['bytes']/d['matched'] if d['matched'] else None}
    para={arm:dict(n=sum(1 for a,_ in groups if a==arm),all_correct=sum(all(vals) for (a,_),vals in groups.items() if a==arm),any_correct=sum(any(vals) for (a,_),vals in groups.items() if a==arm)) for arm in ARMS}
    leaf=out['leaf']['1']['all'];adaptive=out['adaptive']['1']['all']
    gates=dict(primary_coord=adaptive['coordinate_rate']-leaf['coordinate_rate']>=.05,primary_bytes=adaptive['bytes']<=1.5*leaf['bytes'],secondary_answer=out['adaptive']['3']['all']['answer_rate']-out['leaf']['3']['all']['answer_rate']>=.05,audit=True)
    data=dict(metrics=out,paraphrase_groups=para,census=dict(census),candidate_n=candidate_n,checks=checks,corruptions_rejected=corruptions,repeat_exact=True,receipt_sha256=hashlib.sha256(raw).hexdigest(),gates=gates,gate_pass=all(gates.values()),audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.output.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print({arm:out[arm]['1']['all'] for arm in ARMS},gates,census)
if __name__=='__main__':main()
