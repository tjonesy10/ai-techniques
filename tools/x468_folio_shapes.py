"""FOLIO premise text -> alpha-normalized finite Horn *shape*, not complete FOL."""
import collections,hashlib,gzip,json,re,random,resource,sys,time
from pathlib import Path
import numpy as np
from runtime.wsp_factored import Atom,Rule,compile_plan,tensor_trace

REV='5d7bb84c7edab3fb358e057d2807f19cf5cf5e2d'
HASHES={'train':'008d34b750d31fa7f014e953228adf4db81ec34bbda9e7f67c96c60438d1e6b2','validation':'6922c988ef10987bd6545568ee8e63e897af80994591fa20539767da58f8e3d1'}
HOLD='HOLD'
TOK=re.compile(r'∀|¬|→|∧|[(),]|[A-Za-z0-9_\-+]+')
def parse_formula(f):
    tokens=TOK.findall(f)
    if ''.join(tokens)!=re.sub(r'\s+','',f):return None
    i=0;vs=[]
    while i<len(tokens) and tokens[i]=='∀':
        if i+1>=len(tokens) or tokens[i+1] in vs or not re.fullmatch(r'[a-zA-Z]\w*',tokens[i+1]):return None
        vs.append(tokens[i+1]);i+=2
    if len(vs)>4:return None
    def eat(tok):
        nonlocal i
        if i>=len(tokens) or tokens[i]!=tok:raise ValueError
        i+=1
    def expr():
        nonlocal i
        if i>=len(tokens):raise ValueError
        if tokens[i]=='(':
            i+=1;a=imp();eat(')');return a
        if tokens[i]=='¬':
            i+=1;a=expr()
            if a[0]!='lit' or a[2]:raise ValueError
            return ('lit',a[1],True,a[3])
        p=tokens[i];i+=1
        if not re.fullmatch(r'[A-Za-z0-9_\-+]+',p):raise ValueError
        eat('(');args=[]
        while True:
            if i>=len(tokens) or not re.fullmatch(r'[A-Za-z0-9_\-+]+',tokens[i]):raise ValueError
            args.append(tokens[i]);i+=1
            if i<len(tokens) and tokens[i]==',':i+=1
            else:break
        eat(')')
        if len(args) not in (1,2):raise ValueError
        return ('lit',p,False,tuple(args))
    def conjunction():
        nonlocal i
        a=expr()
        while i<len(tokens) and tokens[i]=='∧':
            i+=1;a=('and',a,expr())
        return a
    def imp():
        nonlocal i
        a=conjunction()
        if i<len(tokens) and tokens[i]=='→':
            i+=1;a=('imp',a,imp())
        return a
    try:
        a=imp()
        if i!=len(tokens):return None
        if not vs and a[0]=='lit':
            atoms=[a];kind='fact'
        elif vs and a[0]=='imp' and a[2][0]=='lit':
            def flat(q):
                if q[0]=='lit':return [q]
                if q[0]=='and':return flat(q[1])+flat(q[2])
                raise ValueError
            body=flat(a[1]);atoms=body+[a[2]];kind='rule'
            bound={v for b in body for v in b[3] if v in vs}
            if not bound or len(body)>4 or not set(v for v in a[2][3] if v in vs)<=bound:return None
            # Ignore vacuous quantifiers, but reject likely free x/y/z variables.
        else:return None
        if any(t in ('x','y','z','w','u','v') and t not in vs for b in atoms for t in b[3]):return None
        ps={};cs={};variables={};arity={};out=[]
        for _,p,neg,args in atoms:
            if p in arity and arity[p]!=len(args):return None
            arity[p]=len(args);pidx=ps.setdefault(p,len(ps));ts=[]
            for t in args:
                d,prefix=(variables,'v') if t in vs else (cs,'c')
                ts.append(prefix+str(d.setdefault(t,len(d))))
            out.append([pidx,int(neg),ts])
        return json.dumps([kind,out],separators=(',',':'))
    except (ValueError,IndexError,RecursionError):return None
def load(root,split):
    path=root/f'folio-{split}.jsonl';raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==HASHES[split]
    stories={}
    for row in map(json.loads,raw.splitlines()):
        key=row.get('story_id','premises-'+hashlib.sha256(json.dumps(row['premises'],ensure_ascii=False).encode()).hexdigest()); v=(row['premises'],row['premises-FOL'])
        if key in stories:assert stories[key]==v
        stories[key]=v
    return [(k,i,t,f,parse_formula(f) or HOLD) for k,(texts,fs) in sorted(stories.items()) if len(texts)==len(fs) for i,(t,f) in enumerate(zip(texts,fs))]
def tokens(t):return re.findall(r"[a-z0-9]+|[^\w\s]",t.lower())
def encode(xs,vocab,width):
    out=np.zeros((len(xs),width),np.int32)
    for i,s in enumerate(xs):
        v=[vocab.get(t,1) for t in tokens(s)][:width];out[i,:len(v)]=v
    return out
def softmax(x):
    e=np.exp(x-x.max(1,keepdims=True));return e/e.sum(1,keepdims=True)
def forward(x,p):
    e,w,b,o,c=p;h=np.zeros((len(x),len(b)),np.float32);hs=[h];cs=[]
    for col in x.T:
        z=np.tanh(e[col]+h@w+b);cs.append(z);h=np.where((col!=0)[:,None],z,h);hs.append(h)
    return softmax(h@o+c),hs,cs
def train_rnn(xs,ys,classes):
    vocab={t:i+2 for i,(t,n) in enumerate(collections.Counter(t for s in xs for t in tokens(s)).most_common(4096)) if n>=2}
    width=48;x=encode(xs,vocab,width);d=48;rng=np.random.default_rng(4682026)
    p=[rng.normal(0,.10,s).astype(np.float32) for s in [(max(vocab.values(),default=1)+1,d),(d,d),(d,),(d,len(classes)),(len(classes),)]]
    m=[np.zeros_like(t) for t in p];v=[np.zeros_like(t) for t in p];step=0
    for _ in range(28):
        for ix in np.array_split(rng.permutation(len(x)),32):
            a=x[ix];z,hs,cs=forward(a,p);z[np.arange(len(a)),ys[ix]]-=1;z/=len(a)
            e,w,b,o,c=p;g=[np.zeros_like(t) for t in p];g[3]=hs[-1].T@z;g[4]=z.sum(0);dh=z@o.T
            for j in reversed(range(a.shape[1])):
                mk=(a[:,j]!=0)[:,None];dz=dh*mk*(1-cs[j]**2)
                np.add.at(g[0],a[:,j],dz);g[1]+=hs[j].T@dz;g[2]+=dz.sum(0);dh=dz@w.T+dh*(~mk)
            step+=1
            for j in range(len(p)):
                m[j]=.9*m[j]+.1*g[j];v[j]=.999*v[j]+.001*g[j]**2
                p[j]-=.004*m[j]/(1-.9**step)/(np.sqrt(v[j]/(1-.999**step))+1e-8)
    return vocab,width,p
def stat_shape(label,seed):
    if label==HOLD:return None
    kind,atoms=json.loads(label)
    n=max(4,1+max((int(t[1:]) for _,_,ts in atoms for t in ts if t.startswith('c')),default=-1));schema={};aa=[];rng=random.Random(seed)
    for p,neg,ts in atoms:
        pred=f'p{p}n{neg}';schema[pred]=len(ts);args=tuple(t if t[0]=='v' else int(t[1:]) for t in ts)
        aa.append(Atom(pred,args))
    import itertools
    facts={(p,ts) for p,ar in schema.items() for ts in itertools.product(range(n),repeat=ar) if rng.random()<.25}
    rules=[]
    if kind=='fact':facts.add((aa[0].predicate,aa[0].terms))
    else:rules=[Rule(tuple(aa[:-1]),aa[-1])]
    tr=tensor_trace(n,schema,compile_plan(n,schema,rules),facts)
    return hashlib.sha256(b''.join(tr)).hexdigest()
def main(src,out):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.pipeline import FeatureUnion
    from sklearn.linear_model import LogisticRegression
    start=time.process_time();out.mkdir(parents=True,exist_ok=True)
    tr=load(src,'train');te=load(src,'validation')
    # Exclude text overlap from heldout *by holding it*, not by removing cases.
    tx={re.sub(r'\s+',' ',r[2].strip().lower()) for r in tr}
    def story_texts(rs):
        g=collections.defaultdict(list)
        for k,_,t,_,_ in rs:g[k].append(re.sub(r'\s+',' ',t.strip().lower()))
        return {tuple(v) for v in g.values()}
    assert not (story_texts(tr)&story_texts(te))
    classes=sorted({r[4] for r in tr});labels={l:i for i,l in enumerate(classes)}
    train_text=[r[2] for r in tr];test_text=[r[2] for r in te];y=np.array([labels[r[4]] for r in tr])
    t=time.process_time()
    vec=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),min_df=2,sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=2,max_features=16000,sublinear_tf=True))])
    a=vec.fit_transform(train_text)
    clf=LogisticRegression(max_iter=300,C=4,random_state=4682026).fit(a,y)
    fit_linear=time.process_time()-t
    t=time.process_time();vocab,width,p=train_rnn(train_text,y,classes);fit_rnn=time.process_time()-t
    t=time.process_time();b=vec.transform(test_text);pr=clf.predict_proba(b);linear_cpu=time.process_time()-t
    t=time.process_time();sim=(b@a.T).toarray();near=sim.argmax(1);nn_cpu=time.process_time()-t
    t=time.process_time();rnn=forward(encode(test_text,vocab,width),p)[0];rnn_cpu=time.process_time()-t
    rows=[];metrics=collections.defaultdict(collections.Counter);by_group=collections.defaultdict(lambda:collections.defaultdict(collections.Counter));coh=collections.Counter();major=collections.Counter(y).most_common(1)[0][0]
    for j,(story,i,text,f,truth) in enumerate(te):
        overlap=re.sub(r'\s+',' ',text.strip().lower()) in tx
        supported=truth!=HOLD;seen=truth in labels;coh.update(total=1,supported=int(supported),seen_supported=int(supported and seen),overlap=int(overlap))
        if supported and truth not in labels:coh['unseen_supported']+=1
        group='unsupported'
        if supported:
            kind,atoms=json.loads(truth); nv=len({t for _,_,ts in atoms for t in ts if t.startswith('v')});group=('multivar' if nv>=2 else 'binary' if any(len(ts)==2 for _,_,ts in atoms) else 'unary')
        coh[group]+=1
        choices={'majority':([classes[major]],None),'nearest':([classes[y[near[j]]]],float(sim[j,near[j]]))}
        for name,dist in [('linear',pr[j]),('rnn',rnn[j])]:
            inds=np.argsort(-dist,kind='stable')[:5]
            choices[name]=([classes[k] for k in inds],float(dist[inds[0]]))
        row=dict(story=story,index=i,source_sha=hashlib.sha256(text.encode()).hexdigest(),gold=truth,gold_trace=stat_shape(truth,4680000+j),overlap=overlap,choices={})
        for name,(top,confidence) in choices.items():
            cand=HOLD if overlap else top[0]
            held=cand==HOLD
            # Confidence gate predeclared separately; no claim of calibrated confidence.
            conf_gate=cand if confidence is not None and confidence>=.90 else HOLD
            score=metrics[name]
            score.update(total=1,exact=int(cand==truth),supported_exact=int(supported and cand==truth),unsupported_held=int(not supported and held),wrong_proposal=int(not held and cand!=truth),top5_supported=int(not overlap and supported and truth in top),gated_exact=int(supported and conf_gate==truth),gated_wrong=int(conf_gate!=HOLD and conf_gate!=truth),held=int(held))
            by_group[group][name].update(total=1,exact=int(cand==truth),top5=int(not overlap and truth in top),wrong_proposal=int(not held and cand!=truth))
            row['choices'][name]=dict(top=top,confidence=confidence,candidate=cand,trace=stat_shape(cand,4680000+j))
        rows.append(row)
    raw=(json.dumps(rows,separators=(',',':'),sort_keys=True)+'\n').encode()
    (out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    stats=dict(cohort=coh,metrics=metrics,by_group=by_group,train_premises=len(tr),train_stories=len({r[0] for r in tr}),validation_stories=len({r[0] for r in te}),train_shapes=len(classes)-1,train_shape_counts=collections.Counter(r[4] for r in tr),rnn_bytes=sum(x.nbytes for x in p),linear_coefficient_bytes=clf.coef_.nbytes+clf.intercept_.nbytes,training_csr_bytes=a.data.nbytes+a.indices.nbytes+a.indptr.nbytes,fit_linear_cpu_s=fit_linear,fit_rnn_cpu_s=fit_rnn,linear_cpu_s=linear_cpu,nearest_cpu_s=nn_cpu,rnn_cpu_s=rnn_cpu,primary_cpu_s=time.process_time()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=hashlib.sha256(raw).hexdigest(),source_hashes=HASHES)
    (out/'score.json').write_text(json.dumps(stats,indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
