"""Independent primal/SVD score reconstruction from actual float32 probe receipts."""
import collections,copy,hashlib,json,math,sys,time
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from x492_representation import base,order,tokens,HASHES

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    return h.hexdigest()
def norm(a):
    return a/np.sqrt(np.einsum('ij,ij->i',a,a))[:,None]
def scores_and_metrics(x,entries,train,valid):
    """Primal SVD rather than candidate dual Gram solve."""
    mean=x[train].mean(axis=0);yt=np.array([entries[i]['label']*2-1 for i in train])
    u,d,vh=np.linalg.svd(x[train]-mean,full_matrices=False)
    coeff=u.T@(yt-yt.mean())
    scorelist=[];metriclist=[]
    for l in (.001,.01,.1,1,10):
        w=vh.T@((d/(d*d+l))*coeff)
        s=(x-mean)@w+yt.mean();scorelist.append(s);metriclist.append(metrics(s,entries,'validation'))
    i=max(range(5),key=lambda i:(metriclist[i]['strict_rank'],metriclist[i]['correct'],-i))
    return scorelist[i],(.001,.01,.1,1,10)[i],metriclist
def metrics(x,entries,split,kind='primary'):
    a=[i for i,e in enumerate(entries) if e['split']==split and e['kind']==kind]
    negatives={entries[i]['group']:i for i in a if entries[i]['label']==0};positives={entries[i]['group']:i for i in a if entries[i]['label']==1}
    assert negatives.keys()==positives.keys()
    n=len(negatives)
    return {'n':len(a),'groups':n,'correct':sum(int((x[i]>=0)==bool(entries[i]['label'])) for i in a),'strict_rank':sum(int(x[positives[g]]>x[negatives[g]]) for g in negatives),'both_correct':sum(int(x[negatives[g]]<0<=x[positives[g]]) for g in negatives),'ties':sum(int(x[negatives[g]]==x[positives[g]]) for g in negatives)}
def verify_row(observed,expected):
    for key in ('id','group','kind','label','embedding','lexical_features'):
        if observed[key]!=expected[key]:return False
    if observed['scores'].keys()!=expected['scores'].keys():return False
    return all(abs(observed['scores'][k]-expected['scores'][k])<=1e-9 for k in expected['scores'])
def main():
    src,out,tmp=map(Path,sys.argv[1:4]);begin=time.process_time()
    summary=json.loads((out/'summary.json').read_text())
    if not summary['complete']:return
    manifest=json.loads((out/'manifest.json').read_text());entries=manifest['entries'];assert len(entries)==160
    receipt=[json.loads(l) for l in (out/'receipts.jsonl').read_text().splitlines()];assert len(receipt)==len(entries)
    assert len({e['id'] for e in entries})==160
    source={};inventory_scope=collections.defaultdict(set)
    for split in ('train','validation','test'):
        p=src/(split+'.parquet');assert sha(p)==HASHES[split]
        rows=pq.read_table(p).to_pylist()
        source[split]={r['id']:r for r in rows}
        for r in rows:
            k=tuple(sorted((tuple(sorted(tokens(r['sentence1']))),tuple(sorted(tokens(r['sentence2']))))))
            inventory_scope[hashlib.sha256(('4931229|'+json.dumps(k,ensure_ascii=False,separators=(',',':'))).encode()).hexdigest()].add(split)
    group_data=collections.defaultdict(list);features=[];test=[];train=[];valid=[]
    for i,e in enumerate(entries):
        r=source[e['split']][e['source_id']];assert r['label']==e['label'] and len(r['sentence1'])+len(r['sentence2'])<=450
        assert inventory_scope[e['group']]=={e['split']}
        a,b=sorted((r['sentence1'],r['sentence2']))
        assert e['id']==f"{e['split']}-{r['id']}"+({'primary':'','reverse':'-rev','repeat':'-rep'}[e['kind']])
        if e['kind']=='reverse':a,b=b,a
        p=f'Sentence A: {a}\nSentence B: {b}\nRelation:'
        assert hashlib.sha256(p.encode()).hexdigest()==e['prompt_sha256']
        v,_,_=base(tokens(a),tokens(b));o=order(tokens(a),tokens(b));features.append(v+o)
        if e['kind']=='primary':
            group_data[(e['split'],e['group'])].append((r['label'],tuple(sorted((tuple(tokens(a)),tuple(tokens(b)))))))
            {'test':test,'train':train,'validation':valid}[e['split']].append(i)
    assert len(train)==64 and len(valid)==24 and len(test)==48
    assert len(group_data)==68 and all(sorted(x[0] for x in r)==[0,1] and r[0][1]!=r[1][1] for r in group_data.values())
    x={};rowmeta={};original={e['id']:i for i,e in enumerate(entries)};raw={}
    for d in ('1','2'):
        p=tmp/f'depth{d}.tsv';assert sha(p)==summary['timing'][d]['raw_sha256']
        lines=p.read_text().splitlines();assert len(lines)==160;arr=[];met=[]
        for l,e in zip(lines,entries):
            fields=l.split('\t',6);assert fields[0]==e['id'] and fields[1]=='ok' and int(fields[3])==3072
            v=np.fromstring(fields[6],sep='\t',dtype=np.float32).astype('<f4')
            assert v.shape==(3072,) and np.isfinite(v).all()
            arr.append(v);met.append({'id':e['id'],'tokens':int(fields[2]),'cpu_s':float(fields[4]),'wall_s':float(fields[5]),'vector_sha256':hashlib.sha256(v.tobytes()).hexdigest()})
        raw[d]=np.array(arr);x[d]=norm(raw[d].astype(np.float64));rowmeta[d]=met
    ft=np.array(features);std=ft[train].std(axis=0);std[std<1e-12]=1;x['lex']=norm((ft-ft[train].mean(axis=0))/std)
    score={};gm=np.load(out/'gram.npz',allow_pickle=False)
    for name,z in x.items():
        assert np.max(np.abs(np.einsum('ik,jk->ij',z,z)-gm[name]))<1e-10
        s,l,validation=scores_and_metrics(z,entries,train,valid);score[name]=s
        assert l==summary['results'][name]['lambda'] and validation==summary['results'][name]['validation_candidates']
        assert metrics(s,entries,'test')==summary['results'][name]['test']
    prior=json.loads((Path(__file__).resolve().parents[1]/'runs/X492-heldout-001/summary.json').read_text())
    score['prior']=ft@np.array(prior['weights']['joint']);score['inventory']=np.zeros(len(entries))
    for k in ('prior','inventory'):assert metrics(score[k],entries,'test')==summary['results'][k]['test']
    failures=0
    for i,e in enumerate(entries):
        expected={'id':e['id'],'group':e['group'],'kind':e['kind'],'label':e['label'],'scores':{k:float(s[i]) for k,s in score.items()},'embedding':{d:rowmeta[d][i] for d in ('1','2')},'lexical_features':features[i]}
        assert verify_row(receipt[i],expected)
        if i<8:
            z=copy.deepcopy(receipt[i])
            if i%2:z['id']+='-forged'
            else:z['scores']['2']+=1
            assert not verify_row(z,expected);failures+=1
    reverse=[i for i,e in enumerate(entries) if e['kind']=='reverse'];repeat=[i for i,e in enumerate(entries) if e['kind']=='repeat']
    assert len(reverse)==16 and len(repeat)==8
    for d,s in [(d,score[d]) for d in ('1','2')]:
        match=sum(int((s[i]>=0)==(s[original[entries[i]['original']]]>=0)) for i in reverse)
        pair_dict=collections.defaultdict(dict)
        for i in reverse:pair_dict[entries[i]['group']][entries[i]['label']]=i
        rankmatch=sum(int((s[v[1]]>s[v[0]])==(s[original[entries[v[1]]['original']]]>s[original[entries[v[0]]['original']]])) for v in pair_dict.values())
        diff=max(float(np.max(np.abs(raw[d][i].astype(float)-raw[d][original[entries[i]['original']]].astype(float)))) for i in repeat)
        repmatch=sum(int((s[i]>=0)==(s[original[entries[i]['original']]]>=0)) for i in repeat)
        assert summary['checks'][d]=={'reverse_prediction_match':match,'reverse_rank_match':rankmatch,'repeat_max_abs':diff,'repeat_prediction_match':repmatch}
        actual_cost=sum(rowmeta[d][i]['cpu_s'] for i in test)
        assert math.isclose(actual_cost,summary['costs'][d]['test_feature_cpu_s'],rel_tol=1e-12)
    r=summary['results'];a,b=r['1']['test'],r['2']['test'];lex=r['lex']['test'];prior=r['prior']['test'];c=summary['checks'];cost=summary['costs']
    strongest=max(('lex','prior'),key=lambda k:(r[k]['test']['strict_rank'],r[k]['test']['correct']))
    gates=[True,b['strict_rank']>=18 and b['strict_rank']>=a['strict_rank']+2 and b['correct']>=a['correct']+2,b['strict_rank']>=lex['strict_rank']+2 and b['strict_rank']>=prior['strict_rank'],c['2']['reverse_prediction_match']>=14 and c['2']['reverse_rank_match']>=7 and all(c[d]['repeat_max_abs']<=1e-5 and c[d]['repeat_prediction_match']==8 for d in ('1','2')),cost['2']['test_cpu_per_correct']<=1.5*cost['1']['test_cpu_per_correct'],cost['2']['test_cpu_per_correct']<=2*cost[strongest]['test_cpu_per_correct'] and b['correct']>=r[strongest]['test']['correct']]
    result={'verified_rows':320,'source_pairs':136,'independent_svd':True,'group_disjoint':True,'receipt_mutations_rejected':failures,'gates':gates,'adopt':all(gates),'audit_cpu_s':time.process_time()-begin}
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':main()
