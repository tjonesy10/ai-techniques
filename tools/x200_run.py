"""Tiny supervised source paragraph ranking, fixed train/dev QASPER v0.3."""
import argparse,collections,gzip,hashlib,json,math,pathlib,re,resource,time
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.linear_model import LogisticRegression
import sklearn,scipy
from tools.x199_run import paper_index,tokens
ROOT=pathlib.Path(__file__).resolve().parents[1]
D=15;H=2048;POLICIES=('flat','heading','numeric','rich');BUDGETS=(4096,8192)
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def norm(s):return ' '.join(s.split())
def paperhash(p):return sha(blob([[norm(s['section_name'] or ''),[norm(v) for v in s['paragraphs'] if norm(v)]] for s in p['full_text']]))
def pairs(ws):return set(zip(ws,ws[1:]))
def ratio(a,b):return a/max(1,b)
def bucket(s):return D+int.from_bytes(hashlib.sha256(s.encode()).digest()[:8],'big')%H
def features(p,question,idx):
    body,heading,section,cost=idx
    b=body.score(question);h=heading.score(question);s=section.score(question)
    bm=max(b.values(),default=0) or 1.;hm=max(h.values(),default=0) or 1.;sm=max(s.values(),default=0) or 1.
    qt=tokens(question);q=set(qt);qb=pairs(qt);first=re.findall('[a-z0-9]+',question.casefold());fw=first[0] if first else ''
    out={};raw={}
    for si,sec in enumerate(p['full_text']):
        head=sec['section_name'] or '';ht=set(tokens(head));pp=[(pi,t) for pi,t in enumerate(sec['paragraphs']) if norm(t)]
        st=set(tokens(head+'\n'+'\n'.join(v for _,v in pp)));keys=[f'Q/{x}/{y}' for x in sorted(q)[:12] for y in sorted(ht)[:10]]+[f'F/{fw}/{y}' for y in sorted(ht)[:10]]
        sparse=collections.Counter(bucket(k) for k in keys);den=math.sqrt(max(1,len(keys)))
        for j,(pi,t) in enumerate(pp):
            k=(si,pi);bt=tokens(t);w=set(bt)
            fs=[b[k]/bm,h[k]/hm,s[si]/sm,ratio(len(q&w),len(q)),ratio(len(q&ht),len(q)),ratio(len(q&st),len(q)),ratio(len(q&w),len(q|w)),ratio(len(qb&pairs(bt)),len(qb)),math.log1p(len(bt))/10,j/max(1,len(pp)-1),si/max(1,len(p['full_text'])-1),float(j==0),float(j==len(pp)-1),math.log1p(len(pp))/5,ratio(len((q&ht)-w),len(q))]
            assert len(fs)==D
            out[k]={**{i:v for i,v in enumerate(fs) if v},**{i:n/den for i,n in sparse.items()}}
            raw[k]=(b[k],h[k],cost[k])
    return out,raw
def golds(p,q):
    available={norm(t) for s in p['full_text'] for t in s['paragraphs'] if norm(t)}
    sets=[]
    for obj in q['answers']:
        z=obj['answer'];refs={norm(e) for e in z['evidence'] if norm(e)}
        if not z['unanswerable'] and refs and refs<=available:sets.append(refs)
    return sets
def pagetext(p,k):return norm(p['full_text'][k[0]]['paragraphs'][k[1]])
def csr(rows,dimension):
    data=[];inds=[];ptr=[0]
    for r in rows:
        for i,v in sorted(r.items()):
            if i<dimension:inds.append(i);data.append(v)
        ptr.append(len(inds))
    return csr_matrix((np.asarray(data,dtype=np.float64),np.asarray(inds,dtype=np.int32),np.asarray(ptr,dtype=np.int32)),shape=(len(rows),dimension))
def selection(scores,cost,budget,positive):
    order=sorted((k for k,v in scores.items() if not positive or v>0),key=lambda k:(-scores[k],k));used=0;out=[]
    for k in order:
        if used+cost[k]<=budget:used+=cost[k];out.append(list(k))
    return {'ids':out,'bytes':used}
def fit(train,dev):
    devhash={paperhash(p) for p in dev.values()};excluded=sorted(k for k,p in train.items() if k in dev or paperhash(p) in devhash)
    rows=[];y=[];weights=[];h=hashlib.sha256();counts=collections.Counter();t0=time.perf_counter()
    for pid,p in sorted(train.items()):
        if pid in excluded:continue
        idx=paper_index(p)
        for q in p['qas']:
            refs=golds(p,q)
            if not refs:counts['skipped_no_mapped_gold']+=1;continue
            f,raw=features(p,q['question'],idx);pos={k for k in f if pagetext(p,k) in set.union(*refs)}
            n=len(f)-len(pos)
            if not pos or not n:counts['skipped_single_class']+=1;continue
            counts['questions']+=1;counts['positives']+=len(pos);counts['unannotated']+=n
            for k,v in sorted(f.items()):
                label=int(k in pos);weight=1/(len(pos) if label else n)
                rows.append(v);y.append(label);weights.append(weight)
                h.update(blob([pid,q['question_id'],list(k),label,weight,[[i,round(x,12)] for i,x in sorted(v.items())]])+b'\n')
    build_s=time.perf_counter()-t0;models={};fit_s={};nonzeros={}
    for name,dim in [('numeric',D),('rich',D+H)]:
        t=time.perf_counter();x=csr(rows,dim);nonzeros[name]=int(x.nnz)
        model=LogisticRegression(solver='liblinear',C=1.,tol=1e-6,max_iter=1000,random_state=0)
        model.fit(x,np.asarray(y,dtype=np.int32),sample_weight=np.asarray(weights,dtype=np.float64))
        assert model.classes_.tolist()==[0,1] and int(model.n_iter_[0])<1000
        fit_s[name]=time.perf_counter()-t;models[name]={'coef':model.coef_[0].tolist(),'intercept':float(model.intercept_[0]),'iterations':int(model.n_iter_[0])}
    return models,dict(excluded_train_papers=excluded,census=dict(counts),train_digest=h.hexdigest(),nonzeros=nonzeros),dict(build_train_s=build_s,fit_s=fit_s)
def evaluate(dev,model):
    rows=[];build=0.;times=collections.Counter();candidate_count=0
    for pid,p in sorted(dev.items()):
        t=time.perf_counter();idx=paper_index(p);build+=time.perf_counter()-t
        for q in p['qas']:
            t=time.perf_counter();f,raw=features(p,q['question'],idx);keys=sorted(f);build+=time.perf_counter()-t;cost={k:raw[k][2] for k in keys};candidate_count+=len(keys);result={}
            for j,name in enumerate(POLICIES):
                t=time.perf_counter()
                if j<2:scores={k:raw[k][j] for k in keys}
                else:
                    m=model[name];x=csr([f[k] for k in keys],len(m['coef']));sc=x@np.asarray(m['coef'])+m['intercept'];scores={k:round(float(v),10) for k,v in zip(keys,sc)}
                result[name]={'scores':[[list(k),scores[k]] for k in keys],'budgets':{str(b):selection(scores,cost,b,j<2) for b in BUDGETS}}
                times[name]+=time.perf_counter()-t
            rows.append({'paper':pid,'question':q['question_id'],'policies':result})
    return rows,dict(dev_feature_s=build,rank_select_s=dict(times),dev_candidates=candidate_count)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X200-heldout-001/source-manifest.json').read_text())
    for k,v in pin['hashes'].items():assert sha((a.source/k).read_bytes())==v
    assert (np.__version__,scipy.__version__,sklearn.__version__)==('2.2.6','1.15.3','1.6.1')
    train=json.loads((a.source/'qasper-train-v0.3.json').read_text());dev=json.loads((a.source/'qasper-dev-v0.3.json').read_text())
    assert (len(train),sum(len(p['qas']) for p in train.values()),len(dev),sum(len(p['qas']) for p in dev.values()))==(888,2593,281,1005)
    model,training,ts=fit(train,dev);rows,es=evaluate(dev,model)
    out={'models':model,'training':training};b=blob(out);r=blob(rows);a.output.mkdir(parents=True,exist_ok=True)
    (a.output/'model.json').write_bytes(b);(a.output/'receipts.json.gz').write_bytes(gzip.compress(r,mtime=0))
    timing=dict(**ts,**es,model_sha256=sha(b),receipt_sha256=sha(r),coef_bytes={k:8*(len(v['coef'])+1) for k,v in model.items()},total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    assert timing['total_s']<240 and timing['peak_rss_kib']<3*1024**2
    (a.output/'timing.json').write_text(json.dumps(timing,indent=2)+'\n');print(json.dumps(timing),flush=True)
if __name__=='__main__':main()
