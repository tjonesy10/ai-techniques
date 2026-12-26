"""Independent train-locality permutation, packed rows, fixed-budget cache and outcome audit."""
import argparse,collections,copy,hashlib,json,math,pathlib,statistics
import numpy as np
from . import x160_run as base
from . import x184_audit as old
P=4096;R=16384;POLICIES=('resident','identity','frequency','pinned');ARCHES=('shared','separate');SEEDS=(347,349)
sha=old.sha;digest=old.digest
def source_windows(n):
    v=list(range((n-1)//64))
    for s in (20261229,20261230,20261301,20261302,20261303,20261304):
        gone=set(np.random.default_rng(s).choice(v,48 if s==20261304 else 128,replace=False).tolist());v=[i for i in v if i not in gone]
    return np.random.default_rng(20261305).choice(v,48,replace=False)*64
def lookup(pr,t,keymap):
    val=keymap.get(int(pr)*1024+int(t));return val if val is not None else 1152+(int(pr)*65537+int(t)*31337)%(R-1152)
def training_rank(train):
    k=train[:-1].astype(np.int64)*1024+train[1:];counts=np.bincount(k,minlength=1024**2);keys=sorted(sorted(np.flatnonzero(counts),key=lambda v:(-counts[v],v))[:1152]);km={int(k):i for i,k in enumerate(keys)}
    # Independent frequency census over logical n-gram counts, not the
    # preparation program's vectorized token-by-token mapping.
    n=np.zeros(R,dtype=np.int64)
    for key in np.flatnonzero(counts):
        pr,t=divmod(int(key),1024);n[lookup(pr,t,km)]+=counts[key]
    for t in train[::64]:n[lookup(1024,t,km)]+=1
    order=np.array(sorted(range(R),key=lambda i:(-n[i],i)),dtype=np.int64);inverse=np.empty(R,dtype=np.uint16)
    for i,r in enumerate(order):inverse[r]=i
    return km,n,order,inverse
def check_prep(cp,pr,source,manifest,km,n,order,inverse):
    meta=json.loads((cp/'training.json').read_text());pm=json.loads((pr/'prepared.json').read_text());_,_,_,tables,orig=old.reconstruct(cp,meta,source,manifest)
    assert pm['arch']==meta['arch'] and pm['seed']==meta['seed'] and pm['checkpoint_sha256']==meta['final_model_sha256'] and pm['source_manifest_sha256']==meta['source_manifest_sha256']
    assert pm['dictionary_sha256']==meta['dictionary_sha256']==digest(np.array(sorted(km),dtype=np.int64)) and pm['count_sha256']==digest(n) and pm['frequency_sum']==int(n.sum()) and pm['order_sha256']==digest(order)
    mp=(pr/'mapping.bin').read_bytes();assert mp==inverse.tobytes() and len(mp)==32768 and sha(mp)==pm['mapping']['sha256'] and len(mp)==pm['mapping']['bytes']
    name='site0.bin' if meta['arch']=='shared' else 'packed.bin';assert name==pm['file'];raw=(pr/name).read_bytes();info=pm['file_info'];stride=64*len(tables);per=P//stride
    assert len(raw)==math.ceil(R/per)*P==info['bytes'] and sha(raw)==info['sha256'] and info['rows_per_page']==per and info['row_bytes']==stride
    for i,key in enumerate(order):
        off=i//per*P+i%per*stride;assert raw[off:off+stride]==b''.join(a[key].tobytes() for a in tables)
    for i in range(math.ceil(R/per)):
        used=min(per,R-i*per)*stride;assert not any(raw[i*P+used:(i+1)*P])
    w=source_windows(len(source['test']));assert w.tolist()==pm['test_windows'];tokens=source['test'][w[:,None]+np.arange(65)].astype(np.int64);ids=np.empty((48,64),dtype=np.int64)
    for i,seq in enumerate(tokens[:,:64]):
        pr=1024
        for j,t in enumerate(seq):ids[i,j]=lookup(pr,t,km);pr=t
    return meta,pm,w,ids,tokens[:,1:],tables,name,orig[name],raw
def check(r,meta,pm,w,ids,ys,tables,name,original,packed,inverse,logits,oracle):
    policy=r['policy'];arch=meta['arch'];batch=r['batch'];rev=r['reverse'];assert policy in POLICIES and batch in (1,6) and r['arch']==arch and r['seed']==meta['seed'] and r['checkpoint_sha256']==meta['final_model_sha256'] and r['table_bytes']==meta['table_bytes'] and r['source_manifest_sha256']==meta['source_manifest_sha256']
    assert 0<=r['causal_prefix_max_delta']<=1e-6 and 0<=r['setup_s']<=r['total_s']<=180 and r['peak_rss_kib']<3*1024**2 and logits.shape==(48,64,1024) and logits.dtype==np.float32 and np.isfinite(logits).all() and r['logits_sha256']==digest(logits)
    diff=float(np.max(np.abs(logits-oracle)));args=logits.argmax(-1);assert diff<=1e-6 and np.array_equal(args,oracle.argmax(-1))
    expected=list(range(0,48,batch));expected=expected[::-1] if rev else expected;assert [x['start'] for x in r['rows']]==expected
    mp=32768 if policy in ('frequency','pinned') else 0;assert r['map_bytes']==mp
    pc=28 if policy=='pinned' else 0;pin=[(name,j) for j in range(pc)];cap=64-mp//P-pc;assert len(r['prewarm'])==pc
    blob=original if policy=='identity' else packed;last=0
    for j,(k,t0,t1,h) in enumerate(r['prewarm']):assert tuple(k)==pin[j] and last<=t0<t1<=r['prewarm_ns'] and h==sha(blob[j*P:(j+1)*P]);last=t1
    assert 0<=r['prewarm_ns']<=r['setup_s']*1e9
    cache=[];total_reads=pc;losses=[];semantic=[];per=P//(64*len(tables))
    for row in r['rows']:
        s=row['start'];end=s+batch;h=ids[s:end];v=logits[s:end];assert row['windows']==w[s:end].tolist() and row['indices_sha256']==digest(h) and row['row_hashes']==[digest(t[h]) for t in tables] and row['logits_sha256']==digest(v) and row['argmax_sha256']==digest(args[s:end])
        assert row['elapsed_ns']>0 and 0<=row['row_hash_ns']<=row['elapsed_ns']
        z=v.astype(np.float64);mx=z.max(-1);loss=(mx+np.log(np.exp(z-mx[:,:,None]).sum(-1))-np.take_along_axis(z,ys[s:end,:,None],axis=-1)[:,:,0]).sum(1)
        assert len(row['loss_sums'])==batch and np.max(np.abs(loss-np.array(row['loss_sums'])))<1e-4;losses.extend(loss.tolist())
        if policy=='resident':
            assert not row['events'] and not row['site_times'] and row['reads']==0 and row['cache_staging_upper_bytes']==meta['table_bytes'] and row['cache_digest'] is None
            semantic.append([s,row['logits_sha256'],row['row_hashes']]);continue
        phys=h if policy=='identity' else inverse[h];issue=sorted(set((name,int(i)//per) for i in phys.ravel()));startcache=len(cache)+len(pin)
        assert row['cache_start']==startcache and row['unique_pages']==len(issue)
        types={}
        for k in issue:
            if k in pin:types[k]='pinned'
            elif k in cache:cache.remove(k);cache.append(k);types[k]='hit'
            else:types[k]='read'
        events={tuple(e[0]):e for e in row['events']};assert len(events)==len(row['events'])==len(issue) and set(events)==set(issue)
        last=0;ready={}
        for k in issue:
            _,typ,sub,t0,t1,dh=events[k];assert typ==types[k] and last<=sub<=t0<=t1<=row['elapsed_ns'] and sub<=row['submit_ns'];last=sub;ready[k]=t1
            assert dh==sha(blob[k[1]*P:(k[1]+1)*P]) and (t0<t1 if typ=='read' else sub==t0==t1)
        for k in issue:
            if types[k]=='read':cache.append(k)
            if len(cache)>cap:cache.pop(0)
        assert row['cache_end']==len(cache)+len(pin) and row['cache_digest']==sha(repr((pin,cache)).encode()) and row['reads']==sum(typ=='read' for typ in types.values())
        assert row['cache_staging_upper_bytes']==(startcache+len(issue)+4)*P+h.size*64+mp and (len(cache)+len(pin))*P+mp<=64*P
        assert len(row['site_times'])==len(tables);last=row['submit_ns']
        for i,(site,t0,t1,t2) in enumerate(row['site_times']):assert site==i and last<=t0<=t1<=t2<=row['elapsed_ns'] and all(t<=t1 for t in ready.values());last=t2
        total_reads+=row['reads'];semantic.append([s,row['logits_sha256'],row['row_hashes'],[(k,types[k],events[k][-1]) for k in issue],row['cache_digest']])
    elapsed=[x['elapsed_ns'] for x in r['rows']]
    return dict(max_logit_delta=diff,logits_sha256=r['logits_sha256'],identical_argmax=True,nll=sum(losses)/(48*64),read_pages=total_reads,read_bytes=total_reads*P,prewarm_pages=pc,prewarm_ms=r['prewarm_ns']/1e6,median_ms=statistics.median(elapsed)/1e6,p90_ms=sorted(elapsed)[math.ceil(len(elapsed)*.9)-1]/1e6,forward_sum_ms=sum(elapsed)/1e6,setup_s=r['setup_s'],total_s=r['total_s'],peak_rss_kib=r['peak_rss_kib'],peak_payload_upper=max(x['cache_staging_upper_bytes'] for x in r['rows']),semantic_sha256=sha(repr(semantic).encode()))
def case(root,prepared,checkpoints,source,manifest,arch,seed,reverse,km,n,order,inverse,controls=False):
    key=f'{arch}-{seed}';cp=checkpoints/key;pr=prepared/key;meta,pm,w,ids,ys,tables,name,orig,raw=check_prep(cp,pr,source,manifest,km,n,order,inverse);tag='reverse' if reverse else 'forward';out={};rejected=0
    for batch in (1,6):
        oracle=np.load(root/key/tag/f'resident-{batch}'/'logits.npy',allow_pickle=False)
        for policy in POLICIES:
            p=root/key/tag/f'{policy}-{batch}';r=json.loads((p/'receipt.json').read_text());v=np.load(p/'logits.npy',allow_pickle=False);assert r['reverse']==reverse
            out[f'{policy}-{batch}']=check(r,meta,pm,w,ids,ys,tables,name,orig,raw,inverse,v,oracle)
            if controls and policy=='pinned' and batch==1:
                for i in range(6):
                    q=copy.deepcopy(r);row=q['rows'][0]
                    if i==0:q['map_bytes']=0
                    elif i==1:q['prewarm'][0][3]='x'
                    elif i==2:row['row_hashes'][0]='x'
                    elif i==3:row['cache_digest']='x'
                    elif i==4:row['events'][0][0][1]+=1
                    else:row['logits_sha256']='x'
                    try:check(q,meta,pm,w,ids,ys,tables,name,orig,raw,inverse,v,oracle)
                    except AssertionError:rejected+=1
                    else:raise AssertionError('corruption accepted')
    return out,rejected
def evaluate(values,arch,seed,reverse):
    g=[]
    for policy in POLICIES[2:]:
        b1=values['identity-1'];b6=values['identity-6'];v1=values[f'{policy}-1'];v6=values[f'{policy}-6'];r1=v1['read_bytes']/b1['read_bytes'];r6=v6['read_bytes']/b6['read_bytes'];t=v1['median_ms']/b1['median_ms'];p=max(v1['peak_payload_upper']/b1['peak_payload_upper'],v6['peak_payload_upper']/b6['peak_payload_upper'])
        g.append(dict(arch=arch,seed=seed,reverse=reverse,policy=policy,read_ratio_1=r1,read_ratio_6=r6,median_time_ratio_1=t,peak_payload_ratio=p,passed=r1<=.8 and r6<=.8 and t<=.85 and p<=1))
    return g
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);p.add_argument('checkpoints',type=pathlib.Path);p.add_argument('prepared',type=pathlib.Path);p.add_argument('root',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();data=base.source(a.source,a.manifest);km,n,order,inv=training_rank(data['train'])
    results={};gates=[];repeats=[];reject=0;scenarios=0
    for arch in ARCHES:
        for seed in SEEDS:
            values,c=case(a.root,a.prepared,a.checkpoints,data,a.manifest,arch,seed,False,km,n,order,inv,controls=(arch=='shared' and seed==347));reject+=c;results[f'{arch}-{seed}']=values;gates.extend(evaluate(values,arch,seed,False));scenarios+=len(values)
            if seed==347:
                rv,_=case(a.root,a.prepared,a.checkpoints,data,a.manifest,arch,seed,True,km,n,order,inv);results[f'{arch}-{seed}-reverse']=rv;repeats.extend(evaluate(rv,arch,seed,True));scenarios+=len(rv)
                assert all(values[k]['logits_sha256']==rv[k]['logits_sha256'] for k in values)
    assert reject==6
    result=dict(results=results,gates=gates,repeat_gates=repeats,scenarios=scenarios,scored_token_checks=scenarios*48*64,corruptions_rejected=reject,exact_reverse_output=True,primary_gate_pass=all(g['passed'] for g in gates if g['policy']=='frequency'))
    a.out.write_text(json.dumps(result,indent=2)+'\n');print('primary',sum(g['passed'] for g in gates if g['policy']=='frequency'),'/4 secondary',sum(g['passed'] for g in gates if g['policy']=='pinned'),'/4',flush=True)
if __name__=='__main__':main()
