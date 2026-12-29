"""Group-disjoint calibrated sets using recorded human clarifications; no external action."""
import collections,csv,gzip,hashlib,io,json,math,re,resource,sys,time,unicodedata
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'runs/X499-heldout-001'
PIN='f1fbde25beb48b8ba727a6159ca9ab80a8349e20a6c13a7869998bc5bf9cdcaa'
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def norm(s):return ' '.join(re.findall(r"\w+",unicodedata.normalize('NFKC',s).casefold()))
def words(s):return set(norm(s).split())
def alias(s):return tuple(sorted({norm(x) for x in s.split(';') if norm(x)}))
def sources(path):
    b=path.read_bytes();assert hashlib.sha256(b).hexdigest()==PIN
    groups=collections.defaultdict(list);skips=collections.Counter()
    for r in csv.DictReader(io.StringIO(b.decode('utf-8-sig'))):
        groups[norm(r['vagueQuestion'])].append(r)
    eligible={}
    for g,rows in groups.items():
        if not g or any(not norm(r[k]) for r in rows for k in ('clearQuestion','clarifyingQuestion','clarification')) or any(not alias(r['answers']) for r in rows):skips['empty']+=1;continue
        if len({r['id'] for r in rows})!=1 or len({norm(r['clarifyingQuestion']) for r in rows})!=1:skips['inconsistent']+=1;continue
        if len(rows)<2 or len({norm(r['clearQuestion']) for r in rows})!=len(rows):skips['duplicate_or_single']+=1;continue
        eligible[g]=sorted(rows,key=lambda r:sha(norm(r['clearQuestion'])))
    ordered=sorted(eligible,key=lambda g:sha('X499|'+g));n=len(ordered)
    return eligible,(ordered[:n//2],ordered[n//2:3*n//4],ordered[3*n//4:]),dict(skips)
def pair_features(c,q,ask,response,others,wvec,cvec,vectors):
    a=words(c);rr=words(response);v=words(q);o=set().union(*(words(x) for x in others));distinct=a-o-v
    def overlap(left,right):
        n=len(left&right);return [n/max(1,len(left|right)),n/max(1,len(left)),n/max(1,len(right))]
    feats=[]
    for t in (q,ask,response):
        wa,ca=vectors[c];wb,cb=vectors[t]
        feats += [float(wa.multiply(wb).sum()),float(ca.multiply(cb).sum()),*overlap(a,words(t))]
    feats+=overlap(distinct,rr)+[float(bool(rr&distinct)),float(norm(response).split()[0] in ('yes','no'))]
    return feats
def fit(groups,train):
    vocab=[r[k] for g in train for r in groups[g] for k in ('vagueQuestion','clarifyingQuestion','clarification','clearQuestion')]
    w=TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True);c=TfidfVectorizer(analyzer='char',ngram_range=(3,5),sublinear_tf=True);w.fit(vocab);c.fit(vocab)
    def packs(gs):
        docs=sorted({r[k] for g in gs for r in groups[g] for k in ('vagueQuestion','clarifyingQuestion','clarification','clearQuestion')})
        W=w.transform(docs);C=c.transform(docs);vec={d:(W[i],C[i]) for i,d in enumerate(docs)}
        out=[]
        for g in gs:
            rows=groups[g];cs=[r['clearQuestion'] for r in rows]
            for i,r in enumerate(rows):
                X=[pair_features(x,r['vagueQuestion'],r['clarifyingQuestion'],r['clarification'],cs[:j]+cs[j+1:],w,c,vec) for j,x in enumerate(cs)]
                out.append((g,i,np.array(X),[sha('|'.join(alias(z['answers']))) for z in rows]))
        return out
    packets=packs(train);X=np.vstack([z[2] for z in packets]);y=np.concatenate([np.arange(len(z[2]))==z[1] for z in packets])
    m=LogisticRegression(C=1,class_weight='balanced',max_iter=1000,random_state=499).fit(X,y)
    return packs,m
def scores(packets,m):
    return [(g,i,X,m.predict_proba(X)[:,1].tolist(),a) for g,i,X,a in packets]
def thresh(v):
    rank=math.ceil((len(v)+1)*.95)
    return sorted(v)[rank-1] if rank<=len(v) else float('inf')
def calibration(rows):
    r=[];intent=collections.defaultdict(list);outcome=collections.defaultdict(list)
    for g,i,X,s,a in rows:
        v=max(s)-s[i];w=max(s)-max(z for z,k in zip(s,a) if k==a[i]);r.append(v);intent[g].append(v);outcome[g].append(w)
    return {'row':thresh(r),'group':thresh([max(x) for x in intent.values()]),'outcome':thresh([max(x) for x in outcome.values()])}
def membership(s,t):return [j for j,v in enumerate(s) if max(s)-v<=t]
def receipt_valid(x):
    n=x['candidate_count'];idx=x['indices'];a=x['buckets']
    return (n==len(a) and isinstance(idx,list) and bool(idx) and len(idx)==len(set(idx)) and all(type(j)==int and 0<=j<n for j in idx) and x['outcomes']==sorted({a[j] for j in idx}) and x['intent_covered']==(x['target'] in idx) and x['outcome_covered']==(a[x['target']] in x['outcomes']))
def evaluate(rows,ts):
    stat=collections.defaultdict(collections.Counter);group_cov=collections.defaultdict(lambda:collections.defaultdict(list));receipts=[];mutants=0
    for g,i,X,s,a in rows:
        rank=sorted(range(len(s)),key=lambda j:(-s[j],j))
        outcomes={k:max(v for v,z in zip(s,a) if z==k) for k in set(a)}
        selected={k for k,v in outcomes.items() if max(s)-v<=ts['outcome']}
        arms={'prior':[int(np.argmax(X[:,0]))],'response_lexical':[int(np.argmax(X[:,10]))],'learned_top1':rank[:1],
              'learned_top2':rank[:2],'full':list(range(len(s))),'row95':membership(s,ts['row']),
              'group95':membership(s,ts['group']),'outcome95':[j for j,k in enumerate(a) if k in selected]}
        for arm,idx in arms.items():
            b=sorted({a[j] for j in idx});ic=i in idx;oc=a[i] in b
            t=stat[arm];t['rows']+=1;t['intent_covered']+=ic;t['outcome_covered']+=oc;t['candidate_options']+=len(idx)+1;t['outcome_options']+=len(b)+1
            t['singleton_outcomes']+=len(b)==1;t['singleton_correct']+=len(b)==1 and oc;t['singleton_wrong']+=len(b)==1 and not oc
            group_cov[arm][g].append((ic,oc))
            x=dict(arm=arm,group=sha(g),target=i,candidate_count=len(s),indices=idx,buckets=a,outcomes=b,intent_covered=ic,outcome_covered=oc)
            assert receipt_valid(x);receipts.append(x)
            if arm=='outcome95':
                for corrupt in (x|{'indices':[-1]},x|{'outcomes':['f'*64]},x|{'outcome_covered':not oc}):
                    assert not receipt_valid(corrupt);mutants+=1
    for arm,t in stat.items():
        groups=group_cov[arm];t['groups']=len(groups);t['all_intent_groups']=sum(all(ic for ic,oc in v) for v in groups.values());t['all_outcome_groups']=sum(all(oc for ic,oc in v) for v in groups.values())
    return dict(stat),receipts,mutants
def main(path):
    t=time.process_time();groups,splits,skips=sources(path);train,cal,test=splits
    assert len(set(train)|set(cal)|set(test))==sum(map(len,splits))
    pack,model=fit(groups,train);fit_s=time.process_time()-t
    t=time.process_time();calrows=scores(pack(cal),model);ts=calibration(calrows);cal_s=time.process_time()-t
    t=time.process_time();testrows=scores(pack(test),model);m,r,mutants=evaluate(testrows,ts);test_s=time.process_time()-t
    g=m['group95'];o=m['outcome95'];full=m['full'];top=m['learned_top2'];n=len(testrows)
    gates=[len(test)>=100 and n>=250,mutants==3*n,g['all_intent_groups']>=.95*len(test),o['all_outcome_groups']>=.95*len(test) and o['all_outcome_groups']>=top['all_outcome_groups']+.05*len(test),o['outcome_options']<=.8*full['outcome_options'],o['singleton_wrong']==0 and o['singleton_correct']>=.1*n]
    summary=dict(groups=len(groups),split_groups=list(map(len,splits)),split_rows=[sum(len(groups[g]) for g in p) for p in splits],split_digests=[sha('|'.join(sha(g) for g in p)) for p in splits],skips=skips,thresholds=ts,metrics=m,mutations=mutants,gates=gates,fit_cpu_s=fit_s,calibration_cpu_s=cal_s,test_cpu_s=test_s,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');(OUT/'receipts.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(x)+'\n' for x in r).encode(),mtime=0))
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main(Path(sys.argv[1]))
