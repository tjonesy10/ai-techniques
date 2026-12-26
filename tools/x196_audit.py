"""Independent scalar scan and complete rationale set/byte verification."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,re,resource,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
STOP=set('a an the of in on for to from as by with and or is are was were be been being what which how much many did does do had has have it its that this these those at during between'.split())
def words(s):return [w for w in re.findall('[a-z0-9]+',s.lower()) if w not in STOP]
def sha(v):return hashlib.sha256(v).hexdigest()
def read(p):return [json.loads(l) for l in p.read_text().splitlines()]
def scan_index(docs):
    counts={k:collections.Counter(words(v)) for k,v in docs.items()};length={k:sum(v.values()) for k,v in counts.items()};df=collections.Counter(w for bag in counts.values() for w in bag)
    return counts,length,df,sum(length.values())/max(1,len(counts)) or 1
def scan(q,index,zeros=False):
    bags,length,df,avg=index;Q=sorted(set(words(q)));N=len(bags)
    weights={w:math.log1p((N-df[w]+.5)/(df[w]+.5)) for w in Q};out={}
    for i,b in bags.items():
        value=0.
        for w in Q:
            if w in b:value+=weights[w]*(2.5*b[w])/(b[w]+1.5*(.25+.75*length[i]/avg))
        if value or zeros:out[i]=value
    return out,weights
def order(scores):return sorted(scores,key=lambda i:(-scores[i],i))
def independent_docs(q,full,title):
    fs,_=scan(q,full);ts,_=scan(q,title);rank_f=order(fs);rank_t=order(ts);fr={i:j for j,i in enumerate(rank_f,1)};tr={i:j for j,i in enumerate(rank_t,1)}
    rr={i:(1/(60+fr[i]) if i in fr else 0)+(1/(60+tr[i]) if i in tr else 0) for i in set(fr)|set(tr)}
    return {'full':[[i,round(fs[i],12)] for i in rank_f[:5]],'fused':[[i,round(rr[i],12)] for i in order(rr)[:5]]}
def independent_sent(q,doc):
    txt=doc['abstract'];s,w=scan(q,scan_index(dict(enumerate(txt))),True);sets={i:set(words(v)) for i,v in enumerate(txt)};mx=max(s.values(),default=0) or 1;den=sum(w[k] for k in sorted(w)) or 1
    top=[[i,round(s[i],12),len(txt[i].encode())] for i in order(s)[:3]];d=[];chosen=set()
    while len(d)<min(3,len(txt)):
        union=set().union(*(sets[j] for j in chosen));obj={}
        for i in set(sets)-chosen:
            novelty=sum(w[t] for t in sorted(set(w)&sets[i]-union))/den
            redundant=max((len(sets[i]&sets[j])/max(1,len(sets[i]|sets[j])) for j in chosen),default=0)
            obj[i]=s[i]/mx+.5*novelty-.25*redundant
        i=min(obj,key=lambda j:(-obj[j],j));chosen.add(i);d.append([i,round(obj[i],12),len(txt[i].encode())])
    return dict(title_bytes=len(doc['title'].encode()),top=top,diverse=d)
def compare(receipt,exp):
    assert receipt['id']==exp['id'] and set(receipt)==set(exp)
    for k in ('docs',):
        assert set(receipt[k])==set(exp[k])
        for a,x in exp[k].items():
            z=receipt[k][a];assert len(z)==len(x) and all(v[0]==w[0] and abs(v[1]-w[1])<1e-9 for v,w in zip(z,x))
    for k in ('sentences','known_source'):
        assert set(receipt[k])==set(exp[k])
        for i,a in exp[k].items():
            b=receipt[k][i];assert b['title_bytes']==a['title_bytes'] and set(a)==set(b)
            for typ in ('top','diverse'):
                x,z=a[typ],b[typ];assert len(z)==len(x) and all(v[0]==w[0] and abs(v[1]-w[1])<1e-9 and v[2]==w[2] for v,w in zip(z,x))
def complete(rationales,selected):return any(set(x['sentences'])<=selected for x in rationales)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X196-heldout-001/source-manifest.json').read_text())
    for fn,h in pin['hashes'].items():assert sha((a.source/fn).read_bytes())==h
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());rows=json.loads(raw)
    assert all(json.loads((d/'timing.json').read_text())['receipt_sha256']==sha(raw) for d in (a.first,a.repeat))
    corpus={x['doc_id']:x for x in read(a.source/'data/corpus.jsonl')};claims=read(a.source/'data/claims_dev.jsonl');assert len(claims)==len(rows)==300 and len(corpus)==5183 and len({c['id'] for c in claims})==300
    full=scan_index({i:r['title']+' '+' '.join(r['abstract']) for i,r in corpus.items()});title=scan_index({i:r['title'] for i,r in corpus.items()})
    metrics=collections.defaultdict(collections.Counter);oracle=collections.defaultdict(collections.Counter);controls=0;checks=0;pair_labels=collections.Counter();pos=0;pairs=0;set_count=0;multi=0;sentence_checks=0;doc_checks=0
    for c,r in zip(claims,rows,strict=True):
        q=c['claim'];docs=independent_docs(q,full,title);ids={i for d in docs.values() for i,_ in d}
        exp=dict(id=c['id'],docs=docs,sentences={str(i):independent_sent(q,corpus[i]) for i in ids},known_source={i:independent_sent(q,corpus[int(i)]) for i in c['evidence']})
        compare(r,exp);doc_checks+=len(corpus)*2;sentence_checks+=sum(len(corpus[int(i)]['abstract']) for i in set(exp['sentences'])|set(exp['known_source']))
        gold=c['evidence'];pos+=bool(gold);pairs+=len(gold)
        for i,rs in gold.items():
            assert rs and int(i) in corpus
            labels={x['label'] for x in rs};assert len(labels)==1;pair_labels.update(labels);set_count+=len(rs);multi+=all(len(x['sentences'])>1 for x in rs)
            for evidence in rs:
                assert evidence['sentences'] and all(0<=j<len(corpus[int(i)]['abstract']) for j in evidence['sentences'])
            for arm in ('top','diverse'):
                for k in (1,3):
                    picked={x[0] for x in exp['known_source'][i][arm][:k]};x=oracle[arm,k];x.update(pairs=1,exact=int(complete(rs,picked)),bytes=exp['known_source'][i]['title_bytes']+sum(v[2] for v in exp['known_source'][i][arm][:k]));checks+=1
        for docarm in ('full','fused'):
            for sentarm in ('top','diverse'):
                for d in (1,3,5):
                    cur={str(i) for i,_ in exp['docs'][docarm][:d]}
                    for k in (1,3):
                        chosen={i:{v[0] for v in exp['sentences'][i][sentarm][:k]} for i in cur};correct={i for i,rs in gold.items() if complete(rs,chosen.get(i,set()))}
                        m=metrics[docarm,sentarm,d,k];m.update(queries=1,positive=int(bool(gold)),doc_any=int(bool(cur&gold.keys())),doc_all=int(bool(gold) and gold.keys()<=cur),pairs=len(gold),pair_docs=len(cur&gold.keys()),claim_complete=int(bool(correct)),pair_complete=len(correct),bytes=sum(exp['sentences'][i]['title_bytes']+sum(v[2] for v in exp['sentences'][i][sentarm][:k]) for i in cur),selected_docs=len(cur),selected_sentences=sum(map(len,chosen.values())),annotated_overlap=sum(len(chosen.get(i,set())&set().union(*(set(x['sentences']) for x in rs))) for i,rs in gold.items()))
                        for i,rs in gold.items():
                            label=rs[0]['label'];m[label+'_pairs']+=1;m[label+'_complete']+=int(i in correct)
                        checks+=1
        if not controls and len(r['docs']['full'])>=2 and r['sentences']:
            for typ in ('id','doc','sentence','score','bytes','rank'):
                bad=copy.deepcopy(r);i=next(iter(bad['sentences']))
                if typ=='id':bad['id']=-1
                elif typ=='doc':bad['docs']['full'][0][0]=-1
                elif typ=='sentence':bad['sentences'][i]['top'][0][0]=-1
                elif typ=='score':bad['docs']['full'][0][1]+=1
                elif typ=='bytes':bad['sentences'][i]['title_bytes']+=1
                elif typ=='rank':bad['docs']['full'][0],bad['docs']['full'][1]=bad['docs']['full'][1],bad['docs']['full'][0]
                try:compare(bad,exp)
                except AssertionError:controls+=1
                else:raise AssertionError('corruption accepted')
        assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    assert controls==6
    result={}
    for (a1,a2,d,k),m in metrics.items():result.setdefault(a1+'_'+a2,{})[str(d)+'x'+str(k)]=dict(m)
    b=result['full_top']['3x3'];v=result['fused_diverse']['3x3'];gates=dict(gain=(v['claim_complete']-b['claim_complete'])/pos>=.05,bytes=v['bytes']<=1.1*b['bytes'],doc_noninferior=v['doc_any']>=b['doc_any'],audit=True)
    out=dict(metrics=result,known_source={a+'_'+str(k):dict(v) for (a,k),v in oracle.items()},positive_claims=pos,positive_pairs=pairs,pair_labels=dict(pair_labels),rationale_sets=set_count,pairs_all_rationales_multi=multi,checks=checks,corruptions_rejected=controls,repeat_exact=True,doc_score_checks=doc_checks,sentence_candidates_checked=sentence_checks,receipt_sha256=sha(raw),audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,gates=gates,gate_pass=all(gates.values()))
    a.output.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print({k:v['3x3'] for k,v in result.items()},out['known_source'],gates)
if __name__=='__main__':main()
