"""X127 source groups and three-way calibrated decision policy; reuses X126 worker."""
import argparse,hashlib,json,math,resource,time
from collections import Counter,defaultdict
from pathlib import Path
import contrastive_source_revision as b
import compact_nli_revision as nli
X126_PREP='eff5ee74ae4ac74e666443881ee99bf8ae18155224fb2e83004762b8330a47fd'
LABELS=['REFUTES','SUPPORTS','NOT ENOUGH INFO']
FAMILIES=['support-nei','refute-nei','support-refute','standalone-nei']
LIMITS={'cal':[75,40,75,40],'test':[150,80,150,80]}
PRIORS={'balanced':[1/3]*3,'nei-heavy':[.2,.2,.6],'support-heavy':[.2,.6,.2]}
def authentic(path,split):
    blob=(path/(split+'.jsonl')).read_bytes();assert nli.byteshash(blob)==b.PINS[split]
    groups=defaultdict(lambda:defaultdict(list));pool=[];counts=Counter()
    for line in blob.splitlines():
        r=json.loads(line);counts['rows']+=1
        if r['revision_type']!='real' or not r['wiki_revision_id'] or not r['evidence'] or r['label'] not in LABELS:counts['excluded']+=1;continue
        pool.append(r);groups[(r['page'],r['case_id'],r['claim'])][r['label']].append(r)
    out=[]
    for g in groups.values():
        labs=set(g);family=None;desired=[]
        for f,d in zip(FAMILIES,[(LABELS[1],LABELS[2]),(LABELS[0],LABELS[2]),(LABELS[1],LABELS[0]),(LABELS[2],)]):
            if (set(d)<=labs and f!='standalone-nei') or (f=='standalone-nei' and labs==set(d)):
                family=f;desired=d;break
        if family is None:counts['unsupported_group']+=1;continue
        pair=sorted([min(g[x],key=b.rowhash) for x in desired],key=b.rowhash)
        if len({r['evidence'] for r in pair})!=len(pair):counts['same_text']+=1;continue
        for r in pair:
            r=r.copy()
        pair=[dict(r,family=family,availability='verified',expected_hash=b.h(r['evidence'])) for r in pair]
        out.append(pair)
    seen=set();keep=[]
    for p in sorted(out,key=b.pid):
        ks={(r['claim'],r['evidence']) for r in p}
        if ks&seen:counts['duplicate_group']+=1;continue
        seen|=ks;keep.append(p)
    counts['eligible']=len(keep)
    return keep,pool,dict(counts)
def prepare(data,oldpath,prevpath,out):
    start=time.perf_counter();old=json.loads(oldpath.read_text());assert nli.byteshash(oldpath.read_bytes())==nli.OLD_HASH
    prev=json.loads(prevpath.read_text());assert nli.byteshash(prevpath.read_bytes())==X126_PREP
    t,c,h=nli.inventory(data)
    X125=[p for bank in (t[:2000],c[:500],h[:1000]) for p in bank]
    previous=X125+[p for rows in prev['groups'].values() for p in rows]
    op={p[0]['page'] for p in previous};oc={p[0]['claim'] for p in previous};oe={r['evidence'] for p in previous for r in p};ou={r['unique_id'] for p in previous for r in p}
    dev,pool,dc=authentic(data,'dev');test,_,tc=authentic(data,'test')
    pages={r['page'] for r in pool};cases={r['case_id'] for r in pool};claims={r['claim'] for r in pool};ev={r['evidence'] for r in pool};uid={r['unique_id'] for r in pool}
    chosen={};overlap={}
    for name,bank in [('cal',dev),('test',test)]:
        families=defaultdict(list);counts=Counter()
        for p in bank:
            if name=='cal' and int(b.h(p[0]['page']),16)%5!=0:counts['not_cal_page']+=1;continue
            old_overlap=p[0]['page'] in op or p[0]['claim'] in oc or any(r['evidence'] in oe or r['unique_id'] in ou for r in p)
            cross=name=='test' and (p[0]['page'] in pages or p[0]['case_id'] in cases or p[0]['claim'] in claims or any(r['evidence'] in ev or r['unique_id'] in uid for r in p))
            counts['previous_overlap']+=old_overlap;counts['dev_overlap']+=cross
            if old_overlap or cross:continue
            families[p[0]['family']].append(p)
        chosen[name]=sorted([p for f,limit in zip(FAMILIES,LIMITS[name]) for p in families[f][:limit]],key=b.pid)
        overlap[name]=dict(counts)|{'available':{f:len(families[f]) for f in FAMILIES},'selected':dict(Counter(p[0]['family'] for p in chosen[name]))}
    ctrl=[p for p in chosen['test'] if len(p)==2][:50];controls=[]
    for i,p in enumerate(ctrl):
        r=p[0];next_r=next(ctrl[(i+j)%len(ctrl)][0] for j in range(1,len(ctrl)) if ctrl[(i+j)%len(ctrl)][0]['evidence']!=r['evidence'])
        for typ,text in [('missing',''),('wrong-source',next_r['evidence'])]:
            x=dict(r,case_id=r['case_id']+'-control-'+typ,unique_id=r['unique_id']+'-control-'+typ,evidence=text,label='UNAVAILABLE',family='availability-control',availability=typ)
            controls.append([x])
    chosen['test']+=controls
    out.mkdir(parents=True,exist_ok=True);nli.write(out/'prepared.json',{'groups':chosen,'lineage':{'dev':dc,'test':tc,'overlap':overlap,'controls':len(controls)}})
    nli.write(out/'prepare_timing.json',{'seconds':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    print('genuine groups',{k:sum(p[0]['availability']=='verified' for p in v) for k,v in chosen.items()},'controls',len(controls),flush=True)
def choose(rows,pred=None):
    choices=[]
    for t in b.THRESHOLDS:
        selected=[r for r in rows if r['auth'] and r['pred']<2 and (pred is None or r['pred']==pred) and r['confidence']>=t]
        good=sum(r['pred']==r['true'] for r in selected);need=50 if pred is None else 20
        if good>=need and good/len(selected)>=.95:choices.append((len(selected),-t))
    return -max(choices)[1] if choices else None
def decisions(prep,raw):
    rows={'cal':[],'test':[]};expected={(k,b.pid(p),i):r for k,groups in prep['groups'].items() for p in groups for i,r in enumerate(p)}
    for v in raw['rows']:
        cohort,pid,i=v[:3];r=expected.pop((cohort,pid,i));logits=v[-1];pred=max(range(3),key=lambda j:logits[j]);confidence=nli.softmax(logits)[pred]
        auth=b.h(r['evidence'])==r['expected_hash'] and bool(r['evidence']) and r['availability']=='verified'
        rows[cohort].append({'id':pid,'i':i,'family':r['family'],'availability':r['availability'],'expected_hash':r['expected_hash'],'supplied_hash':b.h(r['evidence']),'true':LABELS.index(r['label']) if r['label'] in LABELS else None,'pred':pred,'confidence':confidence,'auth':auth})
    assert not expected
    return rows
def release(row,thresholds,mode,auth):
    if auth and not row['auth']:return False
    if row['pred']==2:return False
    threshold=thresholds['global'] if mode=='global' else thresholds['classes'][str(row['pred'])]
    return threshold is not None and row['confidence']>=threshold
def score(prep_path,out):
    prep=json.loads(prep_path.read_text());allout={}
    for arm in nli.MODEL:
        raw=json.loads((out/(arm+'.json')).read_text());rows=decisions(prep,raw);th={'global':choose(rows['cal']),'classes':{str(k):choose(rows['cal'],k) for k in (0,1)}}
        for cohort,rs in rows.items():
            for r in rs:
                for mode in ('global','classes'):
                    r[mode]=release(r,th,mode,True)
                    r[mode+'_blind']=release(r,th,mode,False)
        allout[arm]={'rows':rows,'thresholds':th}
    nli.write(out/'scores.json',allout)
if __name__=='__main__':
    a=argparse.ArgumentParser();s=a.add_subparsers(dest='cmd',required=True)
    p=s.add_parser('prepare');p.add_argument('data',type=Path);p.add_argument('old',type=Path);p.add_argument('prev',type=Path);p.add_argument('out',type=Path)
    p=s.add_parser('score');p.add_argument('prepared',type=Path);p.add_argument('out',type=Path)
    z=a.parse_args()
    if z.cmd=='prepare':prepare(z.data,z.old,z.prev,z.out)
    else:score(z.prepared,z.out)
