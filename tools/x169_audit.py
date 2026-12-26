"""Independent source-label and selective prediction census; no model fitting."""
import collections,copy,gzip,hashlib,json,math,pathlib,re,sys
RUN=pathlib.Path(__file__).resolve().parents[1]/'runs/X169-heldout-001'
THRESHOLDS=[x/100 for x in range(50,96,5)]+[.975,.99]
def read(path):return json.loads(path.read_text())
def parse(program):
    # Separate scanner: split flat annotated DSL steps, ignore operands.
    steps=program.split('),')
    ops=[]
    for step in steps:
        name,sep,args=step.strip().partition('(')
        assert sep and name and all(c.islower() or c=='_' for c in name)
        ops.append(name)
    return ','.join(ops)
def norm(s):return ' '.join(s.casefold().split())
def load(source):
    manifest=read(RUN/'source-manifest.json')
    for f,h in manifest['hashes'].items():assert hashlib.sha256((source/f).read_bytes()).hexdigest()==h
    data={}
    for s,n in [('train',6251),('dev',883),('test',1147)]:
        raw=read(source/(s+'.json'));data[s]={r['id']:dict(group=r['filename'],label=parse(r['qa']['program']),literal=norm(r['qa']['question'])) for r in raw}
        assert len(data[s])==n
    for a,b in [('train','dev'),('train','test'),('dev','test')]:assert not {r['group'] for r in data[a].values()}&{r['group'] for r in data[b].values()}
    freq=collections.Counter(r['label'] for r in data['train'].values())
    labels=[x[0] for x in sorted(freq.items(),key=lambda r:(-r[1],r[0]))[:8]]
    for rows in data.values():
        for r in rows.values():r['gold']=r['label'] if r['label'] in labels else 'OTHER'
    return data,labels
def independent_gate(dev):
    candidates=[];unsupported=sum(r['gold']=='OTHER' for r in dev)
    for t in THRESHOLDS:
        counts=collections.Counter()
        for r in dev:
            if r['prediction']!='OTHER' and r['confidence']>=t:
                counts['accepted']+=1
                counts['correct']+=r['prediction']==r['gold'];counts['unsupported']+=r['gold']=='OTHER'
        if counts['accepted']>=50 and counts['correct']*10>=counts['accepted']*9 and (unsupported-counts['unsupported'])*10>=unsupported*9:candidates.append((counts['correct'],t))
    return max(candidates)[1] if candidates else None
def check_row(r,truth,classes,threshold,policy,labels):
    assert r['gold']==truth['gold']
    if classes is not None:
        p=r['probabilities'];assert len(p)==len(classes) and all(math.isfinite(x) and 0<=x<=1 for x in p) and abs(sum(p)-1)<1e-9
        ranked=sorted(zip(classes,p),key=lambda x:(-x[1],x[0]))
        assert r['prediction']==ranked[0][0] and r['confidence']==ranked[0][1] and r['top3']==[x[0] for x in ranked[:3]]
        assert r['accepted']==(threshold is not None and r['prediction']!='OTHER' and r['confidence']>=threshold)
    else:
        assert r['prediction'] in labels+[None]
        assert r['accepted']==(r['prediction'] is not None)
        if policy=='majority':assert r['prediction']==labels[0]
        elif policy=='lexical':
            q=truth['literal']
            hits=[]
            if re.search(r'\bpercent(?:age)?\s+(?:increase|decrease|change|growth|decline|reduction)\b|\b(?:increase|decrease|change|growth|decline|reduction)\s+in\s+percent(?:age)?\b',q):hits.append('subtract,divide')
            if re.search(r'\bpercent(?:age)?\s+of\b|\bratio\b|\bwhat portion\b|\bas a percentage of\b',q):hits.append('divide')
            if re.search(r'\bdifference\b|\bhow much (?:more|less)\b',q):hits.append('subtract')
            if re.search(r'\bsum\b|\bcombined\b|\btotal\b',q):hits.append('add')
            if re.search(r'\baverage\b',q):hits.append('add,divide')
            assert r['prediction']==(hits[0] if len(hits)==1 else None)
def measure(rows,data,seen):
    out={}
    for cohort in ('all','unseen_literal'):
        vals=[r for r in rows if cohort=='all' or data[r['id']]['literal'] not in seen]
        counts=collections.Counter();by=collections.defaultdict(collections.Counter)
        for r in vals:
            gold=r['gold'];correct=r['prediction']==gold;accept=r['accepted'];supported=gold!='OTHER'
            counts.update(n=1,supported=int(supported),unsupported=int(not supported),top1=int(correct),supported_top1=int(correct and supported),accepted=int(accept),accepted_correct=int(accept and correct and supported),accepted_supported=int(accept and supported),accepted_unsupported=int(accept and not supported),top3_supported=int(supported and gold in r.get('top3',[])))
            by[gold].update(n=1,accepted=int(accept),correct=int(accept and correct))
        m=dict(counts)
        for key,num,den in [('precision','accepted_correct','accepted'),('supported_coverage','accepted_supported','supported'),('unsupported_rejection','accepted_unsupported','unsupported'),('top1_accuracy','top1','n'),('supported_top3_coverage','top3_supported','supported')]:
            m[key]=(1-counts[num]/counts[den] if key=='unsupported_rejection' else counts[num]/counts[den]) if counts[den] else None
        m['confirmed_supported_coverage']=counts['accepted_correct']/counts['supported'] if counts['supported'] else None
        if vals and 'top3' not in vals[0]:m['supported_top3_coverage']=None
        m['by_label']=by;out[cohort]=m
    return out
def main():
    data,labels=load(pathlib.Path(sys.argv[1]));result=json.loads(gzip.decompress((RUN/'receipts.json.gz').read_bytes()));assert result['labels']==labels
    seen={r['literal'] for s in ('train','dev') for r in data[s].values()}
    stats={}
    for name,p in result['policies'].items():
        classes=p.get('classes');threshold=p.get('threshold')
        if classes is not None:
            assert sorted(classes)==sorted(labels+['OTHER'])
            assert threshold==independent_gate(p['dev'])
        stats[name]={'threshold':threshold}
        for split in ('dev','test'):
            rows=p[split];assert len(rows)==len(data[split]) and {r['id'] for r in rows}==set(data[split])
            for r in rows:check_row(r,data[split][r['id']],classes,threshold,name,labels)
            stats[name][split]=measure(rows,data[split],seen if split=='test' else {r['literal'] for r in data['train'].values()})
    sample=result['policies']['word']['test'][0];p=result['policies']['word']
    bad=[]
    for k,v in [('gold','bad'),('prediction','bad'),('confidence',-1),('top3',[]),('accepted',not sample['accepted']),('probabilities',[2]*len(p['classes']))]:
        r=copy.deepcopy(sample);r[k]=v;bad.append(r)
    rejected=0
    for r in bad:
        try:check_row(r,data['test'][r['id']],p['classes'],p['threshold'],'word',labels)
        except AssertionError:rejected+=1
    word=stats['word']['test']['all'];gates=dict(precision=word['precision'] is not None and word['precision']>=.9,supported_coverage=word['supported_coverage']>=.25,unsupported_rejection=word['unsupported_rejection']>=.9,repeat=(RUN/'receipts.json.gz').read_bytes()==(RUN/'repeat.json.gz').read_bytes(),corruptions=rejected==6)
    result=dict(labels=labels,metrics=stats,primary_gates=gates,passed=all(gates.values()),corruptions_rejected=rejected,heldout_questions=len(data['test']),test_seen_literal=sum(r['literal'] in seen for r in data['test'].values()))
    (RUN/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    for a,m in stats.items():
        t=m['test']['all'];print(a,'threshold',m['threshold'],'precision',t['precision'],'coverage',t['supported_coverage'],'unknown rejection',t['unsupported_rejection'],'top1',t['top1_accuracy'],'supported top3',t['supported_top3_coverage'])
    print(gates,'primary_passed',result['passed'],'corruptions_rejected',rejected)
    assert gates['repeat'] and gates['corruptions']
if __name__=='__main__':main()
