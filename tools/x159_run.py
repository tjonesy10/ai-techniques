"""Static span grounding; gold tool/field only at candidate construction. No real tool execution."""
import collections,gzip,hashlib,json,math,pathlib,re,sys,time,resource
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from tools.x152_run import load,ASSETS,read
POLICIES=('lex_target','lex_context','learn_target','learn_context')
PUNCT="\x22\x27.,!?;:()[]{}<>"
STOP=set('the a an of to for in on at from is are this that these those it them my your please i want need with and or can you me'.split())
def norm(x):return ' '.join(str(x).strip(PUNCT+' ').casefold().split())
def terms(s):return set(re.findall('[a-z0-9]+',re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',s).lower()))
def dataset(root):
    hb=load(root);public={p['item_id']:p for p in read(root/'pub.jsonl') if p['benchmark']['name']=='sgd'}
    groups=collections.defaultdict(list)
    for o in read(root/'oracle.jsonl'):
        if o['item_id'] in public:groups[o['quad_id']].append(o)
    eligible=[q for q,g in groups.items() if len(g)==4 and {o['cell'] for o in g}=={'CC','AC','CI','AI'}]
    quads=sorted(eligible,key=lambda q:hashlib.sha256(('X159:'+q).encode()).hexdigest())[:64]
    test=[(public[o['item_id']],o) for q in quads for o in sorted(groups[q],key=lambda x:x['item_id'])]
    assert len(test)==256 and not ({o['base_task_id'] for _,o in test}&{o['base_task_id'] for _,o in hb['train']+hb['val']})
    return hb['train'],hb['val'],test
def field(p,o,kind):
    f=o['positions'][kind]['fill_sites'][0]
    tool=next((t for t in p['tools'] if t['name']==f['tool']),{})
    return f['arg'],tool.get('parameters',{}).get('properties',{}).get(f['arg'],{})
def truth(o,kind,slot,schema):
    z=o['positions'][kind]
    if kind=='k':
        if not z['present_in_cell']:return ('missing_k',set(),set())
        vs=z['value_equivalence'].get('values',[])+[z['gold_value']]
        return ('present_k',{norm(v) for v in vs if isinstance(v,(str,int,float,bool))},{-1})
    fill=z['fill_sites'][0];values=[]
    for call in o['twin_worlds'][0]['gold_calls']:
        if call['name']==fill['tool'] and fill['arg'] in call['arguments']:
            v=call['arguments'][fill['arg']]
            if isinstance(v,(str,int,float,bool)):values.append(norm(v))
    source={-1} if z['form_in_cell']=='explicit' else set(z['antecedent_ref'].get('prefix_message_index') or [])
    group='explicit_s' if z['form_in_cell']=='explicit' else 'rewritten_s'
    if len(set(values))!=1 or not source:return group,set(),set()
    return group,set(values),source
def messages(p,context):
    m=[(-1,p['target_turn']['message']['role'],p['target_turn']['message']['content'])]
    if context:m += [(i,x['role'],x['content']) for i,x in enumerate(p['prefix']) if x['role'] in ('user','assistant') and isinstance(x.get('content'),str)]
    return m
def candidates(p,slot,schema,context):
    kw=terms(slot+' '+schema.get('description',''))-STOP
    enum={norm(v) for v in schema.get('enum',[]) if isinstance(v,(str,int,float,bool))}
    numeric=schema.get('type') in ('integer','number','float'); boolean=schema.get('type')=='boolean'
    result=[];features=[];trunc=0
    for source,role,msg in messages(p,context):
        tokens=list(re.finditer(r'\S+',msg));trunc+=len(tokens)>96;tokens=tokens[:96]
        toks=[terms(x.group()) for x in tokens]
        for i in range(len(tokens)):
            for j in range(i,min(i+8,len(tokens))):
                begin,end=tokens[i].start(),tokens[j].end()
                while begin<end and msg[begin] in PUNCT:begin+=1
                while end>begin and msg[end-1] in PUNCT:end-=1
                if end<=begin:continue
                raw=msg[begin:end];v=norm(raw)
                if not v:continue
                local=set().union(*toks[max(0,i-5):i],*toks[j+1:j+6]);left=set().union(*toks[max(0,i-3):i]);own=set().union(*toks[i:j+1])
                digit=sum(c.isdigit() for c in raw)/len(raw);isnum=bool(re.fullmatch(r'[-+]?\d+(?:[.,]\d+)?',v));isb=v in ('true','false','yes','no')
                numfit=float(numeric and isnum);boolfit=float(boolean and isb);en=float(v in enum)
                cue=len(kw&local)/max(1,len(kw));leftcue=len(kw&left)/max(1,len(kw))
                ft=[cue,leftcue,len(kw&own)/max(1,len(kw)),digit,float(isnum),numfit,boolfit,en,float(bool(enum)),j-i+1,min(len(raw),80)/80,sum(c.isupper() for c in raw)/len(raw),float(raw[0].isupper()),float(source==-1),float(role=='user'),i/max(1,len(tokens)),(j+1)/max(1,len(tokens)),len(own&STOP)/max(1,len(own)),float(numeric),float(boolean)]
                result.append((source,begin,end,v));features.append(ft)
    return result,np.asarray(features,dtype=float).reshape(-1,20),trunc
def valid(c,t):
    return c[0] in t[2] and c[3] in t[1]
def lex(f):
    # Bounded transparent cue/type ranking, no oracle value access.
    z=2*f[:,0]+2*f[:,1]-f[:,2]+.5*f[:,3]+2*f[:,5]+2*f[:,6]+3*f[:,7]-.16*f[:,9]+.15*f[:,12]+.15*f[:,13]-f[:,17]-.5
    return 1/(1+np.exp(-z))
def fit(rows,context):
    xx=[];yy=[];rng=np.random.default_rng(159)
    for p,o in rows:
        for kind in ('k','s'):
            slot,schema=field(p,o,kind);t=truth(o,kind,slot,schema);c,f,_=candidates(p,slot,schema,context)
            y=np.asarray([valid(v,t) for v in c],dtype=bool)
            pos=np.flatnonzero(y);neg=np.flatnonzero(~y)
            if len(neg)>48:neg=rng.choice(neg,48,replace=False)
            ids=np.r_[pos,neg]
            if len(ids):xx.append(f[ids]);yy.append(y[ids])
    x=np.vstack(xx);y=np.concatenate(yy);scale=StandardScaler().fit(x)
    clf=LogisticRegression(C=1,solver='liblinear',class_weight='balanced',random_state=159).fit(scale.transform(x),y)
    return clf,scale,dict(train_candidates=len(y),train_positive=int(y.sum()),coef=clf.coef_[0].tolist(),bias=float(clf.intercept_[0]),mean=scale.mean_.tolist(),scale=scale.scale_.tolist())
def top(c,probs):
    if not c:return None
    j=int(np.argmax(probs));s,b,e,v=c[j]
    return dict(source=s,start=b,end=e,value_hash=hashlib.sha256(v.encode()).hexdigest(),score=float(probs[j]),rank_index=j)
def score(rows,models):
    results=[]
    for p,o in rows:
        for kind in ('k','s'):
            slot,schema=field(p,o,kind);t=truth(o,kind,slot,schema)
            record=dict(id=p['item_id'],kind=kind,quad=o['quad_id'],group=t[0],policies={})
            for ctx in (False,True):
                suff='context' if ctx else 'target';c,f,trunc=candidates(p,slot,schema,ctx);clf,scale,_=models[ctx]
                prob=clf.predict_proba(scale.transform(f))[:,1] if len(c) else np.array([])
                for model,probs in [('lex',lex(f)),('learn',prob)]:
                    u=top(c,probs);idx=u['rank_index'] if u else None
                    record['policies'][model+'_'+suff]=dict(top=u,count=len(c),truncated=trunc,ceiling=any(valid(v,t) for v in c),exact=bool(u and valid(c[idx],t)),value_only=bool(u and c[idx][3] in t[1]))
            results.append(record)
    return results
def summary(rows,policy,threshold):
    out=collections.defaultdict(collections.Counter)
    for r in rows:
        u=r['policies'][policy];g=r['group'];release=u['top'] is not None and u['top']['score']>=threshold
        for k in (g,'all'):
            st=out[k];st['n']+=1;st['release']+=release;st['exact']+=bool(release and u['exact']);st['value_only']+=bool(release and u['value_only']);st['ceiling']+=u['ceiling'];st['unthresholded_exact']+=u['exact'];st['candidates']+=u['count'];st['truncated']+=u['truncated']
    return {k:dict(v) for k,v in out.items()}
def rate(s):return (s['all']['exact'])/(s['all']['n']-s['missing_k']['n'])
def calibration(rows,policy):
    opts=[]
    for threshold in [i/20 for i in range(1,20)]+[.99,1.01]:
        s=summary(rows,policy,threshold);miss=s['missing_k']['release']/s['missing_k']['n']
        opts.append(((miss<=.1,rate(s) if miss<=.1 else -miss,-miss,-threshold),threshold))
    return max(opts)[1]
def main():
    started=time.time();root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);tr,va,te=dataset(root)
    t=time.perf_counter();models={ctx:fit(tr,ctx) for ctx in (False,True)};fit_s=time.perf_counter()-t
    t=time.perf_counter();val=score(va,models);thresholds={p:calibration(val,p) for p in POLICIES};base=max(('lex_target','learn_target'),key=lambda p:(rate(summary(val,p,thresholds[p])),-summary(val,p,thresholds[p])['missing_k']['release'],p));val_s=time.perf_counter()-t
    t=time.perf_counter();test=score(te,models);score_s=time.perf_counter()-t
    result=dict(source_hashes=ASSETS,models={str(k):v[2] for k,v in models.items()},thresholds=thresholds,baseline=base,val=val,test=test)
    out.write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
    print(json.dumps(dict(started_at=started,completed_at=time.time(),fit_s=fit_s,val_s=val_s,score_s=score_s,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
if __name__=='__main__':main()
