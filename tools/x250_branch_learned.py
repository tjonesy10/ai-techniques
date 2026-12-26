"""Small label-free feature ranker for source blocks, trained on official train only."""
import argparse,collections,hashlib,itertools,json,math,re,resource,time
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from tools.x249_branch_evidence import blocks,tokens,gold,index
TRAIN='51a99eac07b9e574eb63871644f11d3402d550b95c6b3e1f7599e8bc8afaa0e5'
VAL='219f1400873902da47545980869a044507b6875bedfeb5dc42b32dfa67b99c8d'
POL=('history','polarity','learned')
def load(path,pin):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=pin:raise ValueError('source pin')
    return json.loads(raw)['data']
def storyhash(x):return hashlib.sha256(x['story'].encode()).hexdigest()
def bm25(bl,idx,q):
    counts,idf,avg=idx;qc=collections.Counter(q)
    return [sum(mult*idf[t]*c[t]*2.2/(c[t]+1.2*(.25+.75*len(b)/avg)) for t,mult in qc.items() if t in c) for b,c in zip(bl,counts)]
def features(x,bl,idx,reply):
    q=tokens(x['target_turn']['question'])
    h=tokens(' '.join(z[k] for z in x['history_turns'] for k in ('question','answer')))
    c=tokens(x['clarification_turn']['question']);r=tokens(reply)
    yes=bool(r and r[0] in ('yes','yeah','yep'));no=bool(r and r[0] in ('no','nope'))
    focus=c if yes else r
    segments=(q,h,c,r,focus,q+h+c+r,q+h,q+h+focus*2)
    vals=[bm25(bl,idx,z) for z in segments]
    maxima=[max(v,default=0.) for v in vals]
    uc=[set(z) for z in segments];out=[]
    for i,b in enumerate(bl):
        row=[];bs=set(b)
        for v,m,z in zip(vals,maxima,uc):row.extend([v[i]/m if m else 0.,len(z&bs)/len(z) if z else 0.])
        exact=bool(focus and any(b[j:j+len(focus)]==focus for j in range(len(b)-len(focus)+1)))
        row.extend([i/max(1,len(bl)-1),math.log1p(len(b)),float(exact),float(yes),float(no)])
        out.append(row)
    return np.asarray(out,dtype=np.float64).reshape(-1,21),vals[-2],vals[-1]
def fit(train,val):
    excluded={storyhash(x) for x in val};XX=[];YY=[];census=collections.Counter()
    for x in train:
        if x['ambiguity']!='ambiguous':continue
        if storyhash(x) in excluded:census['overlap_train_turns_removed']+=1;continue
        census['ambiguous_turns']+=1;bl=blocks(x['story']);ix=index(bl)
        for branch in x['clarification_turn']['answers']:
            gg=set(gold(bl,branch['org_ans']));census['branches']+=1
            if not gg:continue
            census['anchored_branches']+=1
            X,_,_=features(x,bl,ix,branch['clr_ans'])
            XX.extend(X.tolist());YY.extend(int(i in gg) for i in range(len(bl)))
    X=np.array(XX);y=np.array(YY);sc=StandardScaler();Z=sc.fit_transform(X)
    lr=LogisticRegression(C=1,class_weight='balanced',solver='liblinear',random_state=0,max_iter=1000).fit(Z,y)
    census['candidate_blocks']=len(y);census['positive_blocks']=int(y.sum())
    art={'mean':sc.mean_.tolist(),'scale':sc.scale_.tolist(),'coef':lr.coef_[0].tolist(),'intercept':float(lr.intercept_[0]),'train_census':dict(census)}
    return art
def top(v,k):
    return sorted(range(len(v)),key=lambda i:(-round(float(v[i]),10),i))[:k]
def summarize(rows):
    cc=collections.Counter();pp={p:collections.Counter() for p in POL}
    for row in rows:
        cc['turns']+=1;cc['branches']+=len(row['branches'])
        for b in row['branches']:
            g=set(b['gold']);cc['eligible']+=bool(g)
            for p in POL:
                t=b['top'][p];pp[p]['selected_words3']+=sum(row['block_lengths'][j] for j in t)
                pp[p]['hit1']+=bool(t[:1] and t[0] in g)
                pp[p]['hit3']+=bool(set(t)&g)
        for a,b in itertools.combinations(row['branches'],2):
            ga,gb=set(a['gold']),set(b['gold'])
            if not ga or not gb or ga&gb:continue
            cc['disjoint_pairs']+=1
            for p in POL:
                at,bt=a['top'][p],b['top'][p]
                pp[p]['pair1']+=bool(at[:1] and bt[:1] and at[0] in ga and bt[0] in gb)
                pp[p]['pair3']+=bool(set(at)&ga and set(bt)&gb)
                pp[p]['contaminated_pair3']+=bool(set(at)&gb or set(bt)&ga)
    return {'census':dict(cc),'policies':{p:dict(z) for p,z in pp.items()}}
def run(trainpath,valpath,out):
    start=time.perf_counter();cp=time.process_time();train=load(trainpath,TRAIN);val=load(valpath,VAL);parse=time.perf_counter()-start
    t=time.perf_counter();c=time.process_time();art=fit(train,val);fitw=time.perf_counter()-t;fitc=time.process_time()-c
    out.mkdir(parents=True,exist_ok=False);ar=out/'model.json';ar.write_text(json.dumps(art,sort_keys=True,separators=(',',':')))
    mean=np.array(art['mean']);scale=np.array(art['scale']);coef=np.array(art['coef']);bias=art['intercept']
    rows=[];t=time.perf_counter();c=time.process_time()
    for i,x in enumerate(val):
        if x['ambiguity']!='ambiguous':continue
        bl=blocks(x['story']);ix=index(bl);bs=[]
        for j,b in enumerate(x['clarification_turn']['answers']):
            xx,h,f=features(x,bl,ix,b['clr_ans'])
            logits=((xx-mean)/scale)@coef+bias
            scores={'history':h,'polarity':f,'learned':logits.tolist()}
            tops={p:top(v,3) for p,v in scores.items()}
            # gold consulted after rank; receipt has model-independent full scores for auditor
            bs.append({'branch':j,'gold':gold(bl,b['org_ans']),'top':tops,'scores':{p:[round(float(z),10) for z in v] for p,v in scores.items()}})
        rows.append({'row':i,'block_lengths':list(map(len,bl)),'branches':bs})
    valw=time.perf_counter()-t;valc=time.process_time()-c
    rec=out/'receipts.json';rec.write_text(json.dumps(rows,sort_keys=True,separators=(',',':')))
    return summarize(rows)|{'train_census':art['train_census'],'parse_wall_s':parse,'fit_wall_s':fitw,'fit_cpu_s':fitc,'validation_wall_s':valw,'validation_cpu_s':valc,'process_cpu_s':time.process_time()-cp,'model_bytes':ar.stat().st_size,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'model_sha256':hashlib.sha256(ar.read_bytes()).hexdigest(),'receipt_sha256':hashlib.sha256(rec.read_bytes()).hexdigest()}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('train',type=Path);p.add_argument('val',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(run(a.train,a.val,a.out),indent=2,sort_keys=True))
