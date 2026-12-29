"""Compositional learned rule-shape readout with a bounded canonical beam."""
import collections,gzip,hashlib,itertools,json,math,random,re,resource,sys,time
from pathlib import Path
import numpy as np
from tools.x468_folio_shapes import parse_formula,HOLD,stat_shape
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.linear_model import SGDClassifier

REV='d3cb90d034130c1269f4f49515d235e03271127e'
HASHES={'train':'37af68dada67f9e501e25b6b0a7dbc35b2a6be1fa2f64c31ed7c17e5f6afd039','test':'709de7d04f3af8d9404e4622d901a9b9d6ae66755fa2e3bf46c438751b9c6c8c'}
def norm(t):return re.sub(r'\s+',' ',t.strip().lower())
def load(root,split):
    raw=(root/f'{split}.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==HASHES[split]
    return [(i,v['NL'],v['FOL'],parse_formula(v['FOL']) or HOLD) for i,v in enumerate(json.loads(raw))]
def multivar(shape):
    return shape!=HOLD and len({t for p,n,ts in json.loads(shape)[1] for t in ts if t.startswith('v')})>=2
def training(rows):
    groups=collections.defaultdict(list)
    for r in rows:groups[norm(r[1])].append(r)
    clean=[v[0] for v in groups.values() if len({x[3] for x in v})==1]
    c=collections.Counter(r[3] for r in clean if multivar(r[3]))
    withheld=[s for s,n in sorted(c.items(),key=lambda kv:(-kv[1],kv[0]))[:4]]
    clean=[r for r in clean if r[3] not in withheld];random.Random(4692026).shuffle(clean)
    return clean[:8000],withheld,len(groups),sum(len({x[3] for x in v})>1 for v in groups.values())
def length(shape):
    if shape==HOLD:return HOLD
    k,a=json.loads(shape);return k+str(len(a))
def fields(shape):
    if shape==HOLD:return []
    return [(str(p),str(len(ts))+str(n),ts[0],ts[1] if len(ts)==2 else '-') for p,n,ts in json.loads(shape)[1]]
class Head:
    def __init__(self,x,y):
        self.classes=sorted(set(y));self.model=None
        if len(self.classes)>1:self.model=SGDClassifier(loss='log_loss',alpha=.0001,max_iter=30,tol=None,random_state=4692026,average=True).fit(x,y)
    def distributions(self,x):
        if self.model is None:return [{self.classes[0]:1.} for _ in range(x.shape[0])]
        return [dict(zip(self.model.classes_,map(float,p))) for p in self.model.predict_proba(x)]
    def size(self):return 0 if self.model is None else self.model.coef_.nbytes+self.model.intercept_.nbytes
TOP=3;BEAM=16
def top(d,n=TOP):return sorted(d,key=lambda k:(-d[k],k))[:n]
def lg(v):return math.log(max(v,1e-12))
def valid_partial(items,kind,final):
    """Enforce alpha-canonical first occurrence, arity and head range restriction."""
    ps={};vs=set();cs=set()
    for j,(pred,ty,t1,t2) in enumerate(items):
        p=int(pred);a=int(ty[0]);sign=int(ty[1]);ts=[t1]+([t2] if a==2 else [])
        if p not in ps:
            if p!=len(ps):return False
            ps[p]=a
        elif ps[p]!=a:return False
        if a==2 and t2=='-':return False
        for t in ts:
            if not re.fullmatch(r'[vc]\d+',t):return False
            v=vs if t[0]=='v' else cs
            if kind=='fact' and t[0]=='v':return False
            if t not in v:
                if final and j==len(items)-1 and t[0]=='v':return False
                if int(t[1:])!=len(v):return False
                v.add(t)
    if final and kind=='rule' and not vs:return False
    return True
def serial(kind,items):
    return json.dumps([kind,[[int(p),int(ty[1]),[a,b] if ty[0]=='2' else [a]] for p,ty,a,b in items]],separators=(',',':'))
def greedy(cat,parts):
    if cat==HOLD:return HOLD,True
    kind=cat[:-1];n=int(cat[-1]);items=[]
    for j in range(n):
        ds=parts[j];p,ty,a=[top(d,1)[0] for d in ds[:3]]
        b=top(ds[3],1)[0] if ty[0]=='2' else '-'
        items.append((p,ty,a,b))
    if not valid_partial(items,kind,True):return HOLD,False
    return serial(kind,items),True
def decode(cat,parts):
    if cat==HOLD:return [(HOLD,0.)]
    kind=cat[:-1];n=int(cat[-1]);beam=[(0.,())]
    for j in range(n):
        ds=parts[j];opts=[]
        for p,ty,a in itertools.product(*(top(d) for d in ds[:3])):
            for b in (top(ds[3]) if ty[0]=='2' else ['-']):
                cand=(p,ty,a,b)
                ls=sum(lg(d[k]) for d,k in zip(ds,cand) if k!='-')
                opts.append((ls,cand))
        nxt=[]
        for sc,items in beam:
            for s,o in opts:
                new=items+(o,)
                if valid_partial(new,kind,j==n-1):nxt.append((sc+s,new))
        beam=sorted(nxt,key=lambda r:(-r[0],r[1]))[:BEAM]
        if not beam:return []
    return [(serial(kind,items),sc) for sc,items in beam]
def candidates(d,parts):
    # Keep top 3 length hypotheses. Normalize conditional scores within retained
    # beam, then combine with independently estimated length posterior.
    pool=[]
    for cat in top(d):
        items=decode(cat,parts)
        if not items:continue
        m=max(v for _,v in items);z=sum(math.exp(v-m) for _,v in items)
        pool.extend((d[cat]*math.exp(v-m)/z,k) for k,v in items)
    if not pool:return [(0.,HOLD)]
    pool.sort(key=lambda t:(-t[0],t[1]))
    return pool[:5]
def main(src,out):
    st=time.process_time();out.mkdir(parents=True,exist_ok=True)
    trall=load(src,'train');train,withheld,groups,conflicts=training(trall);te=load(src,'test')
    # Frozen 400-row uniformly sampled human-verified test source. Never filter
    # by label or invalidity. Hold any exact training overlap.
    te=random.Random(4693026).sample(te,400);traintexts={norm(r[1]) for r in trall};seen={r[3] for r in train}
    vec=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=8000,sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=3,max_features=8000,sublinear_tf=True))])
    t=time.process_time();a=vec.fit_transform([r[1] for r in train]);fitvec=time.process_time()-t
    t=time.process_time();f=Head(a,[r[3] for r in train]);fitflat=time.process_time()-t
    t=time.process_time();ln=Head(a,[length(r[3]) for r in train]);fs=[fields(r[3]) for r in train];hs=[]
    for j in range(5):
        ix=[i for i,v in enumerate(fs) if len(v)>j]
        assert ix
        hs.append([Head(a[ix],[fs[i][j][k] for i in ix]) for k in range(4)])
    fitfact=time.process_time()-t
    t=time.process_time();b=vec.transform([r[1] for r in te]);encode=time.process_time()-t
    t=time.process_time();fl=f.distributions(b);flatcpu=time.process_time()-t
    t=time.process_time();lens=ln.distributions(b);parts=[[h.distributions(b) for h in row] for row in hs];factorcpu=time.process_time()-t
    scores=collections.defaultdict(collections.Counter);coh=collections.Counter();by_group=collections.defaultdict(lambda:collections.defaultdict(collections.Counter));rows=[];greedy_cpu=0.;beam_cpu=0.
    for j,(idx,text,formula,gold) in enumerate(te):
        overlap=norm(text) in traintexts;sup=gold!=HOLD;novel=sup and gold not in seen;specified=gold in withheld
        group='unsupported' if not sup else 'withheld' if specified else 'novel' if novel else 'seen'
        coh.update(total=1,supported=int(sup),novel_supported=int(novel),withheld_supported=int(specified),multi=int(multivar(gold)),overlap=int(overlap));coh[group]+=1
        p=[[d[j] for d in row] for row in parts];cat=top(lens[j],1)[0]
        t=time.process_time();g,valid=greedy(cat,p);greedy_cpu+=time.process_time()-t
        t=time.process_time();pool=candidates(lens[j],p);beam_cpu+=time.process_time()-t
        ff=[(fl[j][k],k) for k in top(fl[j],5)];choices={'flat':ff,'greedy':[(lens[j][cat],g)],'beam':pool}
        row=dict(index=idx,source_sha=hashlib.sha256(text.encode()).hexdigest(),gold=gold,overlap=overlap,group=group,greedy_valid=valid,gold_trace=stat_shape(gold,4690000+j),choices={})
        for name,opt in choices.items():
            conf,k=opt[0];cand=HOLD if overlap else k;correct=sup and cand==gold
            delta=dict(total=1,exact=int(cand==gold),supported_exact=int(correct),top5_supported=int(sup and not overlap and gold in [v for _,v in opt]),wrong=int(cand!=HOLD and cand!=gold),unsupported_hold=int(not sup and cand==HOLD),gated_correct=int(correct and conf>=.9),gated_wrong=int(cand!=HOLD and cand!=gold and conf>=.9))
            scores[name].update(delta);by_group[group][name].update(delta)
            if multivar(gold):by_group['multivar'][name].update(delta)
            row['choices'][name]=dict(top=[v for _,v in opt],confidence=conf,candidate=cand,trace=stat_shape(cand,4690000+j))
        coh['greedy_invalid']+=not valid;rows.append(row)
    raw=(json.dumps(rows,sort_keys=True,separators=(',',':'))+'\n').encode();(out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    (out/'score.json').write_text(json.dumps(dict(cohort=coh,metrics=scores,by_group=by_group,train=len(train),train_groups=groups,train_conflicting_groups=conflicts,seen_shapes=len(seen)-1,withheld_shapes=withheld,flat_bytes=f.size(),factor_bytes=ln.size()+sum(h.size() for row in hs for h in row),feature_csr_bytes=a.data.nbytes+a.indices.nbytes+a.indptr.nbytes,fit_vec_cpu_s=fitvec,fit_flat_cpu_s=fitflat,fit_factor_cpu_s=fitfact,transform_cpu_s=encode,predict_flat_cpu_s=flatcpu,predict_heads_cpu_s=factorcpu,greedy_cpu_s=greedy_cpu,beam_cpu_s=beam_cpu,primary_cpu_s=time.process_time()-st,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
