"""Independent feature and source-outcome reconstruction; verify exported linear logits, not refit."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,re,resource,time
from tools.x199_audit import candidates, references, outcome, scores, words, norm
ROOT=pathlib.Path(__file__).resolve().parents[1]
D=15;H=2048;TYPES=('flat','heading','numeric','rich');BUDGETS=(4096,8192)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,ensure_ascii=True,separators=(',',':'),sort_keys=True).encode()
def fingerprint(p):
    seq=[]
    for s in p['full_text']:seq.append([norm(s['section_name'] or ''),[norm(t) for t in s['paragraphs'] if norm(t)]])
    return sha(canonical(seq))
def fractions(a,b):return len(a.intersection(b))/max(1,len(a))
def bigrams(xs):return {(xs[j],xs[j+1]) for j in range(len(xs)-1)}
def raw_features(p,q):
    units,sect,cost,mapping=candidates(p)
    a=scores(q,{k:t for k,(_,t) in units.items()});b=scores(q,{k:h+'\n'+t for k,(h,t) in units.items()});c=scores(q,sect)
    ma=max(a.values(),default=0) or 1.;mb=max(b.values(),default=0) or 1.;mc=max(c.values(),default=0) or 1.
    qw=set(words(q));q2=bigrams(words(q));raw=re.findall('[a-z0-9]+',q.casefold());first=raw[0] if raw else ''
    fs={};bysect=collections.defaultdict(list)
    for k in sorted(units):bysect[k[0]].append(k)
    for si,ids in bysect.items():
        head=units[ids[0]][0];hw=set(words(head));sw=set(words(sect[si]));qshort=sorted(qw)[:12];hshort=sorted(hw)[:10]
        hcounts=collections.Counter()
        n=len(hshort)*(len(qshort)+1)
        for h in hshort:
            for key in [f'F/{first}/{h}']+[f'Q/{w}/{h}' for w in qshort]:
                index=15+int(sha(key.encode())[:16],16)%2048;hcounts[index]+=1
        for j,k in enumerate(ids):
            tw=words(units[k][1]);bw=set(tw)
            v=[a[k]/ma,b[k]/mb,c[si]/mc,fractions(qw,bw),fractions(qw,hw),fractions(qw,sw),len(qw&bw)/max(1,len(qw|bw)),fractions(q2,bigrams(tw)),math.log1p(len(tw))/10,j/max(1,len(ids)-1),si/max(1,len(p['full_text'])-1),float(j==0),float(j==len(ids)-1),math.log1p(len(ids))/5,len(qw.intersection(hw).difference(bw))/max(1,len(qw))]
            d={i:x for i,x in enumerate(v) if x};d.update({i:x/math.sqrt(max(n,1)) for i,x in hcounts.items()});fs[k]=d
    return units,cost,mapping,fs,a,b
def training_audit(train,dev,record):
    dv={fingerprint(p) for p in dev.values()};excluded=sorted(k for k,p in train.items() if k in dev or fingerprint(p) in dv);assert excluded==record['excluded_train_papers']
    c=collections.Counter();non=collections.Counter();h=hashlib.sha256()
    for pid,p in sorted(train.items()):
        if pid in excluded:continue
        _,_,_,mapping=candidates(p)
        for q in p['qas']:
            refs=references(q,mapping,collections.Counter())
            if not refs:c['skipped_no_mapped_gold']+=1;continue
            units,cost,mapping,f,_,_=raw_features(p,q['question']);pos=set()
            for rr in refs:
                for text in rr:pos.update(mapping[text])
            negatives=len(f)-len(pos)
            if not pos or not negatives:c['skipped_single_class']+=1;continue
            c.update(questions=1,positives=len(pos),unannotated=negatives)
            for k,v in sorted(f.items()):
                y=int(k in pos);w=1/(len(pos) if y else negatives);pairs=[[i,round(x,12)] for i,x in sorted(v.items())]
                h.update(canonical([pid,q['question_id'],list(k),y,w,pairs])+b'\n');non['numeric']+=sum(i<15 for i in v);non['rich']+=len(v)
    assert dict(c)==record['census'],(dict(c),record['census']);assert dict(non)==record['nonzeros'];assert h.hexdigest()==record['train_digest'],(h.hexdigest(),record['train_digest'])
    return dict(c),len(excluded)
def expected_scores(p,q,model):
    units,cost,mapping,f,a,b=raw_features(p,q);result={'flat':a,'heading':b}
    for k,v in [('numeric',15),('rich',2063)]:
        m=model[k];assert len(m['coef'])==v;assert all(math.isfinite(x) for x in [m['intercept'],*m['coef']]);assert 0<m['iterations']<1000
        result[k]={i:math.fsum([m['intercept']]+[m['coef'][j]*x for j,x in d.items() if j<v]) for i,d in f.items()}
    return units,cost,mapping,result
def checked(row,pid,qid,cost,exp):
    assert row['paper']==pid and row['question']==qid and set(row['policies'])==set(TYPES)
    result={}
    for nm in TYPES:
        r=row['policies'][nm];ps=r['scores'];actual={tuple(k):v for k,v in ps}
        assert list(actual)==sorted(exp[nm]) and len(ps)==len(actual)==len(exp[nm])
        for k,v in actual.items():assert math.isfinite(v) and abs(v-exp[nm][k])<1e-8
        order=sorted((k for k,v in actual.items() if nm not in ('flat','heading') or v>0),key=lambda k:(-actual[k],k))
        result[nm]={}
        for bs in BUDGETS:
            left=bs;selected=[]
            for k in order:
                if cost[k]<=left: selected.append(k);left-=cost[k]
            z=r['budgets'][str(bs)];assert z['ids']==[list(k) for k in selected] and z['bytes']==bs-left
            result[nm][bs]=selected
    return result
def main():
    parser=argparse.ArgumentParser()
    for s in ('source','first','repeat','output'):parser.add_argument(s,type=pathlib.Path)
    a=parser.parse_args();t0=time.perf_counter();pin=json.loads((ROOT/'runs/X200-heldout-001/source-manifest.json').read_text())
    for k,v in pin['hashes'].items():assert sha((a.source/k).read_bytes())==v
    train=json.loads((a.source/'qasper-train-v0.3.json').read_text());dev=json.loads((a.source/'qasper-dev-v0.3.json').read_text())
    model=(a.first/'model.json').read_bytes();raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes())
    assert model==(a.repeat/'model.json').read_bytes() and raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes())
    timings=[json.loads((p/'timing.json').read_text()) for p in (a.first,a.repeat)]
    assert all(t['model_sha256']==sha(model) and t['receipt_sha256']==sha(raw) for t in timings)
    m=json.loads(model);rows=json.loads(raw);tr,excluded=training_audit(train,dev,m['training'])
    lookup={(r['paper'],r['question']):r for r in rows};assert len(lookup)==len(rows)==1005
    census=collections.Counter();metrics=collections.defaultdict(collections.Counter);pair=collections.defaultdict(collections.Counter);num_scored=0;checks=0;controls=0
    for pid,p in dev.items():
        for q in p['qas']:
            qid=q['question_id'];units,cost,mapping,exp=expected_scores(p,q['question'],m['models']);r=lookup[pid,qid];selected=checked(r,pid,qid,cost,exp)
            if controls==0 and len(cost)>=2 and r['policies']['rich']['budgets']['4096']['ids']:
                for i in range(6):
                    z=copy.deepcopy(r);v=z['policies']['rich']
                    if i==0:z['question']='bad'
                    elif i==1:v['scores'][0][0]=[-1,-1]
                    elif i==2:v['scores'][0][1]+=1
                    elif i==3:v['scores'].pop()
                    elif i==4:v['budgets']['4096']['bytes']+=1
                    elif i==5:v['budgets']['4096']['ids'].pop()
                    try:checked(z,pid,qid,cost,exp)
                    except AssertionError:controls+=1
                    else:raise AssertionError('corruption passed')
            refs=references(q,mapping,census);census.update(questions=1,eligible_questions=int(bool(refs)),multi_only_questions=int(bool(refs) and all(len(v)>1 for v in refs)),all_unanswerable_questions=int(bool(q['answers']) and all(o['answer']['unanswerable'] for o in q['answers'])))
            out={};num_scored+=len(units)*4
            for nm in TYPES:
                for bs in BUDGETS:
                    ids=selected[nm][bs];z=outcome({norm(units[k][1]) for k in ids},refs);out[nm,bs]=z
                    mr=metrics[nm,bs];mr.update(questions=1,bytes=sum(cost[k] for k in ids),units=len(ids),eligible=int(bool(refs)))
                    if z:
                        possible=any(sum(min(cost[k] for k in mapping[t]) for t in v)<=bs for v in refs);assert not z['complete'] or possible
                        mr.update(complete=z['complete'],all_complete=z['all_complete'],f1=z['f1'],oracle=int(possible),multi=z['multi'],multi_complete=z['multi']*z['complete'])
                    checks+=1
            if refs:
                for nm in TYPES:
                    for bs in BUDGETS:
                        u=out[nm,bs]['complete'];v=out['heading',bs]['complete'];pair[nm,bs].update(win=int(u>v),loss=int(u<v),tie=int(u==v))
        assert time.perf_counter()-t0<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    assert controls==6
    final={}
    for nm in TYPES:
        final[nm]={}
        for bs in BUDGETS:
            r=metrics[nm,bs];n=r['eligible'];final[nm][str(bs)]={**r,'complete_rate':r['complete']/n,'mean_f1':r['f1']/n,'multi_complete_rate':r['multi_complete']/r['multi'],'complete_per_1000_bytes':1000*r['complete']/r['bytes'],'paired_vs_heading':dict(pair[nm,bs])}
    base=final['heading']['4096'];rich=final['rich']['4096']
    gates=dict(gain=rich['complete_rate']>=base['complete_rate']+.05,bytes=rich['bytes']<=base['bytes']*1.1,multi=rich['multi_complete_rate']>=base['multi_complete_rate']-.02,audit=True)
    ret=dict(gates=gates,gate_pass=all(gates.values()),training=tr,excluded_train_papers=excluded,training_digest=m['training']['train_digest'],census=dict(census),metrics=final,verified_scores=num_scored,verified_policy_budgets=checks,corruptions_rejected=controls,repeat_exact=True,model_sha256=sha(model),receipt_sha256=sha(raw),audit_s=time.perf_counter()-t0,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.output.write_text(json.dumps(ret,indent=2,sort_keys=True)+'\n');print(json.dumps(ret,indent=2),flush=True)
if __name__=='__main__':main()
