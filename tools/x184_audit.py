"""Independent source, checkpoint, page/cache, tensor and output audit for X184."""
import argparse,collections,copy,hashlib,json,math,pathlib,statistics
import numpy as np
import torch
from . import x160_run as base
ROWS=16384;WIDTH=16;PAGE=4096;CAP=64;SEEDS=(347,349);ARCHES=('shared','separate')
MODES={'shared':('resident','site-sync','site-async'),'separate':('resident','site-sync','site-async','packed-sync','packed-async')}
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(a):return sha(np.ascontiguousarray(a).tobytes())
def windows(n):
    v=list(range((n-1)//64))
    for s in (20261229,20261230,20261301,20261302,20261303):
        remove=set(np.random.default_rng(s).choice(v,128,replace=False));v=[x for x in v if x not in remove]
    return np.random.default_rng(20261304).choice(v,48,replace=False)*64
def reconstruct(root,meta,source,manifest):
    train=source['train'];test=source['test'];assert meta['source_manifest_sha256']==sha(manifest.read_bytes())
    # Independent dictionary census and stable tie-breaking; no model code.
    k=train[:-1].astype(np.int64)*1024+train[1:];count=np.bincount(k,minlength=1024**2)
    keys=np.array(sorted(sorted(np.flatnonzero(count),key=lambda i:(-count[i],i))[:1152]),dtype=np.int64)
    assert len(keys)==1152 and digest(keys)==meta['dictionary_sha256']
    starts=np.random.default_rng(2026+meta['seed']).integers(0,len(train)-64,size=(128,8),dtype=np.int64);assert digest(starts)==meta['train_starts_sha256']
    w=windows(len(test));assert w.tolist()==meta['test_starts'] and meta['train_predictions']==128*512 and len(meta['train_losses'])==128 and all(math.isfinite(a) for a in meta['train_losses'])
    blobs={name:(root/name).read_bytes() for name in meta['table_files']}
    tables=[]
    for name,data in blobs.items():
        info=meta['table_files'][name];assert sha(data)==info['sha256'] and len(data)==info['bytes'] and len(data)%PAGE==0
        width=192 if name=='packed.bin' else 64;per=PAGE//width;assert info['row_bytes']==width and info['rows_per_page']==per
        n=math.ceil(ROWS/per);assert len(data)==n*PAGE
        for page in range(n):
            used=min(per,ROWS-page*per)*width;assert not any(data[page*PAGE+used:(page+1)*PAGE])
    for i in range(1 if meta['arch']=='shared' else 3):
        arr=np.frombuffer(blobs[f'site{i}.bin'],dtype=np.float32).reshape(ROWS,16);assert digest(arr)==meta['table_hashes'][i];tables.append(arr)
    if meta['arch']=='separate':
        raw=blobs['packed.bin']
        for i in range(ROWS):
            off=i//21*PAGE+i%21*192
            assert raw[off:off+192]==b''.join(a[i].tobytes() for a in tables)
    assert sum(a.nbytes for a in tables)==meta['table_bytes']
    ck=root/'backbone.pt';assert sha(ck.read_bytes())==meta['backbone_file']['sha256'] and ck.stat().st_size==meta['backbone_file']['bytes']
    state=torch.load(ck,map_location='cpu',weights_only=True);h=hashlib.sha256()
    for k,v in sorted(state.items()):h.update(k.encode());h.update(v.detach().contiguous().numpy().tobytes())
    assert h.hexdigest()==meta['backbone_hash']
    all_state={k:v.detach().contiguous().numpy() for k,v in state.items()};all_state.update({f'tables.{i}.weight':arr for i,arr in enumerate(tables)});h=hashlib.sha256()
    for k,v in sorted(all_state.items()):h.update(k.encode());h.update(v.tobytes())
    assert h.hexdigest()==meta['final_model_sha256']
    # Derive every exact output row from the source sequence.
    d={int(v):i for i,v in enumerate(keys)};x=test[w[:,None]+np.arange(65)].astype(np.int64);ids=np.empty((48,64),dtype=np.int64)
    for i,sequence in enumerate(x[:,:64]):
        prev=1024
        for j,t in enumerate(sequence):
            t=int(t);ids[i,j]=d.get(prev*1024+t,1152+(prev*65537+t*31337)%(ROWS-1152));prev=t
    return w,ids,x[:,1:],tables,blobs
def check_receipt(r,meta,w,ids,ys,tables,blobs,logits,oracle):
    arch=meta['arch'];mode=r['mode'];batch=r['batch'];rev=r['reverse'];assert r['arch']==arch and r['seed']==meta['seed'] and r['checkpoint_sha256']==meta['final_model_sha256'] and r['source_manifest_sha256']==meta['source_manifest_sha256'] and r['table_bytes']==meta['table_bytes']
    assert mode in MODES[arch] and batch in (1,6) and logits.shape==(48,64,1024) and logits.dtype==np.float32 and np.isfinite(logits).all() and digest(logits)==r['logits_sha256']
    assert 0<=r['causal_prefix_max_delta']<=1e-6 and 0<=r['setup_s']<=r['total_s']<=180 and r['peak_rss_kib']<3*1024**2
    diff=float(np.max(np.abs(logits-oracle)));args=np.argmax(logits,axis=-1);assert diff<=1e-6 and np.array_equal(args,np.argmax(oracle,axis=-1))
    expected=list(range(0,48,batch));expected=expected[::-1] if rev else expected;assert [v['start'] for v in r['rows']]==expected
    cache=[];total_reads=0;losses=[];sem=[];packed=mode.startswith('packed');asyn=mode.endswith('async')
    for row in r['rows']:
        s=row['start'];end=s+batch;h=ids[s:end];v=logits[s:end];assert row['windows']==w[s:end].tolist() and row['indices_sha256']==digest(h) and row['row_hashes']==[digest(a[h]) for a in tables]
        assert row['logits_sha256']==digest(v) and row['argmax_sha256']==digest(args[s:end])
        # Stable independent double-precision loss calculation.
        z=v.astype(np.float64);mx=z.max(axis=-1);lse=mx+np.log(np.exp(z-mx[:,:,None]).sum(axis=-1));target=np.take_along_axis(z,ys[s:end,:,None],axis=-1)[:,:,0];loss=(lse-target).sum(axis=1);assert len(row['loss_sums'])==batch and np.max(np.abs(loss-np.array(row['loss_sums'])))<1e-4;losses.extend(loss.tolist())
        assert row['elapsed_ns']>0 and 0<=row['row_hash_ns']<=row['elapsed_ns']
        if mode=='resident':
            assert not row['events'] and not row['site_times'] and row['reads']==0 and row['cache_staging_upper_bytes']==meta['table_bytes'] and row['unique_pages']==0 and row['cache_digest'] is None
            sem.append([s,row['indices_sha256'],row['row_hashes'],row['logits_sha256']]);continue
        sites=1 if arch=='shared' else 3;req=[];per=21 if packed else 64
        for i in range(sites):req.append(sorted(set(('packed.bin' if packed else f'site{i}.bin',int(j)//per) for j in h.ravel())))
        issue=list(dict.fromkeys(k for g in req for k in g));startcache=len(cache);assert row['cache_start']==startcache and row['unique_pages']==len(issue)
        expected_modes={}
        for k in issue:
            if k in cache:cache.remove(k);cache.append(k);expected_modes[k]='hit'
            else:expected_modes[k]='read'
        events={tuple(e[0]):e for e in row['events']};assert len(events)==len(row['events'])==len(issue) and set(events)==set(issue)
        prev=-1;ready={}
        for k in issue:
            _,m,sub,beg,fin,d=events[k];assert m==expected_modes[k] and 0<=sub and prev<=sub<=beg<=fin<=row['elapsed_ns'];prev=sub;ready[k]=fin
            assert d==sha(blobs[k[0]][k[1]*PAGE:(k[1]+1)*PAGE]) and (sub==beg==fin if m=='hit' else beg<fin)
        for k in issue:
            if expected_modes[k]=='read':
                cache.append(k)
                if len(cache)>CAP:cache.pop(0)
        assert row['cache_end']==len(cache) and row['cache_digest']==sha(repr(cache).encode()) and row['reads']==sum(x=='read' for x in expected_modes.values())
        assert row['cache_staging_upper_bytes']==(startcache+len(issue)+(4 if asyn else 1))*PAGE+h.size*64
        assert len(row['site_times'])==sites
        last=row['submit_ns'] if asyn else 0
        for i,(site,t0,t1,t2) in enumerate(row['site_times']):
            assert site==i and 0<=last<=t0<=t1<=t2<=row['elapsed_ns'] and all(ready[k]<=t1 for k in req[site]);last=t2
        if asyn:assert all(e[2]<=row['submit_ns'] for e in events.values())
        else:assert row['submit_ns']==0
        total_reads+=row['reads'];sem.append([s,row['indices_sha256'],row['row_hashes'],row['logits_sha256'],[[k,expected_modes[k],events[k][-1]] for k in issue],row['cache_digest']])
    return dict(max_logit_delta=diff,identical_argmax=True,nll=sum(losses)/(48*64),reads=total_reads,read_bytes=total_reads*PAGE,median_ms=statistics.median(x['elapsed_ns'] for x in r['rows'])/1e6,p90_ms=sorted(x['elapsed_ns'] for x in r['rows'])[math.ceil(len(r['rows'])*.9)-1]/1e6,median_row_hash_ms=statistics.median(x['row_hash_ns'] for x in r['rows'])/1e6,median_dependency_ms=statistics.median(sum(b-a for _,a,b,c in x['site_times']) for x in r['rows'])/1e6,table_cache_staging_upper=max(x['cache_staging_upper_bytes'] for x in r['rows']),peak_rss_kib=r['peak_rss_kib'],setup_s=r['setup_s'],semantic_sha256=sha(repr(sem).encode()),logits_sha256=r['logits_sha256'])
def case(source,manifest,root,arch,seed,reverse,controls=False,only=None):
    cp=root/f'{arch}-{seed}';meta=json.loads((cp/'training.json').read_text());assert meta['arch']==arch and meta['seed']==seed
    w,ids,ys,tables,blobs=reconstruct(cp,meta,source,manifest);out={};rejected=0;tag='reverse' if reverse else 'forward'
    for batch in (1,6):
        oracle=np.load(cp/tag/f'resident-{batch}'/'logits.npy',allow_pickle=False)
        for mode in MODES[arch]:
            if only is not None and (mode,batch)!=only:continue
            path=cp/tag/f'{mode}-{batch}';r=json.loads((path/'receipt.json').read_text());v=np.load(path/'logits.npy',allow_pickle=False)
            assert r['reverse']==reverse
            result=check_receipt(r,meta,w,ids,ys,tables,blobs,v,oracle);out[f'{mode}-{batch}']=result
            if controls and mode=='site-async' and batch==1 and not rejected:
                for mut in range(6):
                    q=copy.deepcopy(r);row=q['rows'][0]
                    if mut==0:row['indices_sha256']='x'
                    elif mut==1:row['row_hashes'][0]='x'
                    elif mut==2:row['events'][0][0][1]+=1
                    elif mut==3:row['cache_staging_upper_bytes']-=PAGE
                    elif mut==4:row['argmax_sha256']='x'
                    else:row['loss_sums'][0]+=1
                    try:check_receipt(q,meta,w,ids,ys,tables,blobs,v,oracle)
                    except AssertionError:rejected+=1
                    else:raise AssertionError('corruption accepted')
    return out,rejected
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);p.add_argument('root',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);p.add_argument('--single',nargs=4);p.add_argument('--reverse',action='store_true');a=p.parse_args();data=base.source(a.source,a.manifest)
    if a.single:
        arch,seed,mode,batch=a.single;out,_=case(data,a.manifest,a.root,arch,int(seed),a.reverse,only=(mode,int(batch)));print(out);return
    results={};gates=[];repeat_gates=[];reject=0;scenarios=0;checks=0
    for arch in ARCHES:
        for seed in SEEDS:
            values,n=case(data,a.manifest,a.root,arch,seed,False,controls=(arch=='shared' and seed==347));reject+=n;results[f'{arch}-{seed}']=values;scenarios+=len(values);checks+=len(values)*48*64
            if seed==347:
                repeat,_=case(data,a.manifest,a.root,arch,seed,True);results[f'{arch}-{seed}-reverse']=repeat;scenarios+=len(repeat);checks+=len(repeat)*48*64
                for k,v in values.items():assert v['logits_sha256']==repeat[k]['logits_sha256']
                for mode in MODES[arch][1:]:
                    b=repeat['resident-1'];b1=repeat[f'{mode}-1'];b6=repeat[f'{mode}-6'];ratio=max(b1['table_cache_staging_upper'],b6['table_cache_staging_upper'])/b['table_cache_staging_upper'];tim=b1['median_ms']/b['median_ms']
                    repeat_gates.append(dict(arch=arch,seed=seed,mode=mode,payload_ratio=ratio,batch1_time_ratio=tim,passed=ratio<.75 and tim<=2))
            for mode in MODES[arch][1:]:
                base1=values['resident-1'];b1=values[f'{mode}-1'];b6=values[f'{mode}-6'];table=base1['table_cache_staging_upper'];ratio=max(b1['table_cache_staging_upper'],b6['table_cache_staging_upper'])/table;tim=b1['median_ms']/base1['median_ms']
                gates.append(dict(arch=arch,seed=seed,mode=mode,payload_ratio=ratio,batch1_time_ratio=tim,payload_pass=ratio<.75,time_pass=tim<=2,passed=ratio<.75 and tim<=2))
    assert reject==6
    result=dict(results=results,gates=gates,repeat_gates=repeat_gates,scenarios=scenarios,scored_token_checks=checks,corruptions_rejected=reject,reverse_order_output_repeat=True,all_gates=all(g['passed'] for g in gates))
    a.out.write_text(json.dumps(result,indent=2)+'\n');print('gates',sum(g['passed'] for g in gates),'/',len(gates),'scenarios',scenarios,'tokens',checks)
if __name__=='__main__':main()
