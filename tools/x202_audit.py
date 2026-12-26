"""Independent input geometry, receipt and fixed-shape intervention audit."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,statistics,time
from tokenizers import Tokenizer
from tools.x197_audit import ROOT,read,sha,blob,reconstruct,check,LABELS
CONDS=('tight','pad256','replicated','short','long','reversed')
def derive(length):
    allkeys=sorted(length,key=lambda k:(length[k],k));out={};n=len(allkeys)
    for g in range(4):
        pool=allkeys[n*g//4:n*(g+1)//4];points=[(hashlib.sha256(('X202/'+k).encode()).hexdigest(),k) for k in pool]
        out.update({k:g for _,k in sorted(points)[:12]})
    return out,allkeys
def expected(k,cond,length,ordered):
    if cond=='tight':return [k],length[k],0
    if cond=='pad256':return [k],256,0
    if cond=='replicated':return [k for _ in range(8)],256,0
    pool=ordered if cond=='short' else ordered[::-1];peers=[j for j in pool if j!=k][:7]
    items=[k,*peers]
    if cond=='reversed':return items[::-1],256,7
    return items,256,0
def decision(out):
    v=out['logits'];assert len(v)==3 and all(math.isfinite(x) for x in v)
    i=max(range(3),key=lambda k:v[k]);pro=1/sum(math.exp(x-v[i]) for x in v)
    expected=(LABELS[i],LABELS[i] if LABELS[i]!='NEI' and pro>=.9 else None)
    assert (out['stance'],out['gate'])==expected and abs(out['probability']-pro)<1e-12
    return expected
def verify(z,exp,k,quartile,cond,encoded):
    ids,pad,row=exp;lengths=[len(encoded[j]) for j in ids]
    assert z['anchor']==k and z['quartile']==quartile and z['condition']==cond and z['target_row']==row
    assert z['ids']==ids and z['pad_to']==pad and z['lengths']==lengths and z['token_hashes']==[sha(blob(encoded[i])) for i in ids]
    mat=[encoded[i]+[1]*(pad-len(encoded[i])) for i in ids];mask=[[1]*len(encoded[i])+[0]*(pad-len(encoded[i])) for i in ids]
    assert z['geometry_sha256']==sha(blob([mat,mask])) and len(z['outputs'])==len(ids)
    for o in z['outputs']:decision(o)
def stats(pairs):
    vals=[abs(x-y) for a,b in pairs for x,y in zip(a['logits'],b['logits'],strict=True)]
    return dict(n=len(pairs),changed_logits=sum(a['logits']!=b['logits'] for a,b in pairs),max_abs_logit=max(vals,default=0),median_abs_logit=statistics.median(vals) if vals else None,stance_flips=sum(a['stance']!=b['stance'] for a,b in pairs),gate_flips=sum(a['gate']!=b['gate'] for a,b in pairs),decision_flips=sum((a['stance'],a['gate'])!=(b['stance'],b['gate']) for a,b in pairs))
def main():
    p=argparse.ArgumentParser()
    for n in ('source','model','retrieval','parent','first','repeat','output'):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args();t0=time.perf_counter();pin=json.loads((ROOT/'runs/X202-heldout-001/source-manifest.json').read_text())
    for b,hs in ((a.source,pin['data_hashes']),(a.model,pin['model_hashes'])):
        for fn,h in hs.items():assert sha((b/fn).read_bytes())==h
    rr=gzip.decompress((a.retrieval/'receipts.json.gz').read_bytes());pr=gzip.decompress((a.parent/'receipts.json.gz').read_bytes());assert sha(rr)==pin['x196_receipt_sha256'] and sha(pr)==pin['x197_receipt_sha256']
    parent={r['id']:r for r in json.loads(pr)};jobs,known,_,truth,_=reconstruct(read(a.source/'data/claims_dev.jsonl'),{v['doc_id']:v for v in read(a.source/'data/corpus.jsonl')},json.loads(rr))
    tok=Tokenizer.from_file(str(a.model/'tokenizer.json'));tok.no_padding();tok.enable_truncation(max_length=256,strategy='only_first');full=Tokenizer.from_file(str(a.model/'tokenizer.json'));full.no_padding();full.no_truncation()
    encoded={}
    for key,job in jobs.items():
        k=f'{key[0]}/{key[1]}/{key[2]}';check(parent[k],key,job,full,tok);encoded[k]=tok.encode(*job[:2]).ids
    assert set(encoded)==set(parent) and len(encoded)==1873
    length={k:len(v) for k,v in encoded.items()};ak,ordered=derive(length);assert len(ak)==48
    recs=[];timing=[];raws=[];controls=0;count=0
    for i,d in enumerate((a.first,a.repeat)):
        raw=gzip.decompress((d/'receipts.json.gz').read_bytes());raws.append(raw);ds=(d/'dispatch.json').read_bytes();t=json.loads((d/'timing.json').read_text());timing.append(t)
        assert t['receipt_sha256']==sha(raw) and t['dispatch_sha256']==sha(ds) and t['source_pairs']==1873 and t['anchors']==48
        order=CONDS if i==0 else CONDS[::-1];assert json.loads(ds)==[[c,k] for c in order for k in sorted(ak)] and t['order']==('forward' if i==0 else 'reverse')
        rs=json.loads(raw);lookup={(r['condition'],r['anchor']):r for r in rs};assert len(lookup)==len(rs)==288
        for c in CONDS:
            census=collections.Counter()
            for k,g in ak.items():
                r=lookup[c,k];ex=expected(k,c,length,ordered);verify(r,ex,k,g,c,encoded);count+=len(r['ids'])
                census.update(batches=1,rows=len(r['ids']),effective_tokens=sum(r['lengths']),padded_tokens=len(r['ids'])*r['pad_to'])
                if controls==0:
                    for j in range(6):
                        z=copy.deepcopy(r)
                        if j==0:z['anchor']='bad'
                        elif j==1:z['ids'][0]='bad'
                        elif j==2:z['pad_to']+=1
                        elif j==3:z['token_hashes'][0]='0'*64
                        elif j==4:z['geometry_sha256']='0'*64
                        elif j==5:z['outputs'][0]['gate']='bad'
                        try:verify(z,ex,k,g,c,encoded)
                        except AssertionError:controls+=1
                        else:raise AssertionError('corruption accepted')
            assert all(t['conditions'][c][k]==v for k,v in census.items())
        recs.append(lookup)
    assert controls==6 and raws[0]==raws[1]
    first=recs[0];get=lambda c,k:first[c,k]['outputs'][first[c,k]['target_row']]
    out={}
    comps=[('padding','tight','pad256'),('shape','pad256','replicated'),('short_vs_replicated','replicated','short'),('long_vs_replicated','replicated','long'),('peer_primary','short','long'),('row_order','long','reversed')]
    for name,l,r in comps:
        pairs=[(get(l,k),get(r,k)) for k in sorted(ak)];z=stats(pairs);z['quartiles']={str(g):stats([(get(l,k),get(r,k)) for k in sorted(ak) if ak[k]==g]) for g in range(4)}
        def status(k):
            v=parent[k];pair=(v['claim_id'],v['doc_id'])
            return 'annotated_positive' if pair in known and truth[pair] else ('cited_neutral' if pair in known else 'unlabeled_or_empty')
        z['annotation_strata']={s:stats([(get(l,k),get(r,k)) for k in sorted(ak) if status(k)==s]) for s in ('annotated_positive','cited_neutral','unlabeled_or_empty')};out[name]=z
    permutation=stats([(v,w) for k in sorted(ak) for v,w in zip(first['long',k]['outputs'],reversed(first['reversed',k]['outputs']),strict=True)])
    replicate=stats([(first['replicated',k]['outputs'][0],v) for k in sorted(ak) for v in first['replicated',k]['outputs'][1:]])
    parent_delta={c:stats([(parent[k],get(c,k)) for k in sorted(ak)]) for c in CONDS}
    result=dict(gates={'peer_sensitivity':out['peer_primary']['decision_flips']>=5,'audit':True},comparisons=out,permutation_all_rows=permutation,replica_internal=replicate,parent_deltas=parent_delta,repeat_exact=True,verified_batches=576,verified_model_rows=count,verified_source_inputs=1873,corruptions_rejected=controls,receipt_sha256=sha(raws[0]),anchor_quartiles={str(k):[min(length[id] for id in ak if ak[id]==k),max(length[id] for id in ak if ak[id]==k)] for k in range(4)},audit_s=time.perf_counter()-t0)
    result['gate_pass']=all(result['gates'].values());a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:result[k] for k in ('gates','permutation_all_rows','replica_internal','verified_model_rows','audit_s')},indent=2),flush=True)
if __name__=='__main__':main()
