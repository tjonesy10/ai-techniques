"""X113 independent source selection, role keys, lexical and vector score audit."""
import argparse,copy,hashlib,json,math,re,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
TYPES=['knowledge-update','temporal-reasoning','multi-session']
ARMS=['bm25-all','bm25-user','bm25-key','mini-prefix','mini-key','rrf-full','cascade12']
SOURCE='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def select(source):
    assert sha(source)==SOURCE and source.stat().st_size==277383467
    data=json.load(source.open());assert len(data)==500
    selected=[]
    for t in TYPES:
        candidates=[(hashlib.sha256(('X113:'+v['question_id']).encode()).hexdigest(),v['question_id'],v) for v in data if v['question_type']==t and not v['question_id'].endswith('_abs')]
        selected.extend(v for _,_,v in sorted(candidates,key=lambda x:x[:2])[:6])
    return selected
def rebuild(case):
    ids=case['haystack_session_ids'];assert len(ids)==len(case['haystack_sessions'])==len(case['haystack_dates'])
    full=[];user=[];key=[];owners=[];prefix=[];fallback=0
    for i,session in enumerate(case['haystack_sessions']):
        allwords=[turn['content'].split() for turn in session]
        uw=[turn['content'].split() for turn in session if turn['role']=='user' and len(turn['content'].strip())]
        if not uw:uw=allwords;fallback+=1
        flat=[w for turn in allwords for w in turn];usr=[w for turn in uw for w in turn];full.append(' '.join(flat));user.append(' '.join(usr));prefix.append(' '.join(flat[:96]))
        local=[' '.join(turn[j:j+96]) for turn in uw for j in range(0,len(turn),96)]
        if not local:local=['']
        key+=local;owners.extend([i]*len(local))
    return ids,full,user,key,owners,prefix,fallback
def bm25(docs,query):
    terms=sorted(set(re.findall('[a-z0-9]+',query.lower())))
    counts=[Counter(re.findall('[a-z0-9]+',d.lower())) for d in docs]
    sizes=[sum(c.values()) for c in counts];avg=max(sum(sizes)/len(sizes),1e-12)
    df={t:sum(t in d for d in counts) for t in terms};n=len(docs);out=[]
    for d,size in zip(counts,sizes,strict=True):
        value=0.
        for token in terms:
            f=d.get(token,0)
            if f:value+=math.log1p((n-df[token]+.5)/(df[token]+.5))*f*2.2/(f+1.2*(.25+.75*size/avg))
        out.append(value)
    return np.array(out)
def close(a,b):np.testing.assert_allclose(a,b,rtol=2e-5,atol=2e-6)
def order(ids,owner,scores):
    values=defaultdict(list)
    for i,v in zip(owner,scores,strict=True):values[ids[i]].append(float(v))
    return sorted(values,key=lambda k:(-max(values[k]),k))
def fuse(a,b):
    assert set(a)==set(b)
    val={x:1/(61+a.index(x))+1/(61+b.index(x)) for x in a}
    return sorted(val,key=lambda k:(-val[k],k)),val
def metric(r,g,k):
    flags=[int(x in g) for x in r[:k]];n=sum(flags)
    return {'recall':n/len(g),'ndcg':sum(f/math.log2(i+2) for i,f in enumerate(flags))/sum(1/math.log2(i+2) for i in range(min(k,len(g)))),'mrr':next((1/(i+1) for i,f in enumerate(flags) if f),0.),'hit':int(n>0),'all':int(n==len(g))}
def expected(case,row,arrays):
    ids,full,user,keys,owner,prefix,fallback=rebuild(case)
    assert row['ids']==ids and row['owners']==owner and row['fallback_sessions']==fallback
    g=set(case['answer_session_ids']);assert g and g<=set(ids)
    q=' '.join(case['question'].split());ranks={};lex={}
    for name,docs,own in [('bm25-all',full,list(range(len(ids)))),('bm25-user',user,list(range(len(ids)))),('bm25-key',keys,owner)]:
        arr=bm25(docs,q);close(row['scores'][name],arr);ranks[name]=order(ids,own,arr);lex[name]=arr
    qv=arrays['query'];assert qv.shape==(1,384);close(np.linalg.norm(qv,axis=1),1)
    for name,own in [('mini-prefix',list(range(len(ids)))),('mini-key',owner)]:
        z=arrays[name];assert z.shape==(len(own),384);close(np.linalg.norm(z,axis=1),1)
        arr=np.einsum('ij,j->i',z.astype('float64'),qv[0].astype('float64'));close(row['scores'][name],arr)
        ranks[name]=order(ids,own,row['scores'][name])
    ranks['rrf-full'],rrf=fuse(ranks['bm25-all'],ranks['mini-key']);assert set(rrf)==set(row['scores']['rrf-full'])
    for k,v in rrf.items():close(v,row['scores']['rrf-full'][k])
    shortlist=ranks['bm25-all'][:12];indices=[j for j,i in enumerate(owner) if ids[i] in set(shortlist)]
    assert row['cascade_indices']==indices
    z=arrays['cascade12'];assert z.shape==(len(indices),384);close(np.linalg.norm(z,axis=1),1)
    sc=np.einsum('ij,j->i',z.astype('float64'),qv[0].astype('float64'));close(row['scores']['cascade12-cos'],sc)
    ranks['cascade12'],cas=fuse(shortlist,order(ids,[owner[j] for j in indices],row['scores']['cascade12-cos']))
    assert set(cas)==set(row['scores']['cascade12'])
    for k,v in cas.items():close(v,row['scores']['cascade12'][k])
    metrics={arm:{str(k):metric(rank,g,k) for k in [5,10]} for arm,rank in ranks.items()}
    return {'question_id':case['question_id'],'question_type':case['question_type'],'gold':sorted(g),'ranks':ranks,'metrics':metrics,'rrf':rrf,'cas':cas}
def check(row,ex):
    for k in ['question_id','question_type','gold','ranks']:assert row[k]==ex[k],k
    for arm,ks in ex['metrics'].items():
        for k,met in ks.items():
            for name,val in met.items():close(row['metrics'][arm][k][name],val)
    for k,v in ex['rrf'].items():close(v,row['scores']['rrf-full'][k])
    for k,v in ex['cas'].items():close(v,row['scores']['cascade12'][k])
def audit(src,assets,out):
    st=time.perf_counter();cases=select(src);rows=json.loads((out/'receipt.json').read_text());assert len(rows)==len(cases)==18
    manifest=json.loads((ROOT/'runs/X99-heldout-001/assets.json').read_text())
    for k,v in manifest.items():
        if k.startswith('mini'):assert sha(assets/k)==v['sha256'] and (assets/k).stat().st_size==v['bytes']
    agg=defaultdict(lambda:defaultdict(float));scores=vecs=occ=unique=keys=casekeys=0;hashes={};exs=[]
    for j,(case,row) in enumerate(zip(cases,rows,strict=True)):
        path=out/f'vectors-{j:02}.npz';arrays=np.load(path);ex=expected(case,row,arrays);check(row,ex);exs.append(ex)
        hashes[path.name]=sha(path);occ+=len(row['ids']);unique+=len(set(row['ids']));keys+=len(row['owners']);casekeys+=len(row['cascade_indices']);vecs+=sum(len(arrays[k]) for k in arrays.files)
        scores+=sum(len(v) for v in row['scores'].values())
        for arm,ks in ex['metrics'].items():
            for k,m in ks.items():
                for t in ['all',row['question_type']]:
                    a=agg[(arm,k,t)];a['n']+=1
                    for name,v in m.items():a[name]+=v
    controls=[]
    row=rows[0];ex=exs[0]
    for kind in ['duplicate_rank','wrong_gold','rrf','all_required','out_of_shortlist']:
        d=copy.deepcopy(row)
        if kind=='duplicate_rank':d['ranks']['bm25-all'][0]=d['ranks']['bm25-all'][1]
        elif kind=='wrong_gold':d['gold']=['wrong-id']
        elif kind=='rrf':d['scores']['rrf-full'][next(iter(d['scores']['rrf-full']))]+=.1
        elif kind=='all_required':d['metrics']['rrf-full']['5']['all']=1-d['metrics']['rrf-full']['5']['all']
        else:d['ranks']['cascade12'][0]=next(x for x in d['ids'] if x not in d['ranks']['cascade12'])
        try:check(d,ex)
        except AssertionError:controls.append(kind)
        else:raise RuntimeError(kind)
    assert len(rows[:-1])!=len(cases);controls.append('missing_question')
    result={'questions':len(rows),'session_occurrences':occ,'unique_question_sessions':unique,'full_user_keys':keys,'cascade_keys':casekeys,'vector_rows':vecs,'scored_values':scores,'rankings':len(rows)*len(ARMS),'controls_rejected':controls,'receipt_sha256':sha(out/'receipt.json'),'vector_file_hashes':hashes,'elapsed_s':time.perf_counter()-st}
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    (out/'summary.json').write_text(json.dumps({'|'.join(k):{**v,**{name+'_mean':value/v['n'] for name,value in v.items() if name!='n'}} for k,v in sorted(agg.items())},indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('assets',type=Path);p.add_argument('out',type=Path);z=p.parse_args();audit(z.source,z.assets,z.out)
