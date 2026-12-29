"""Bounded real Dory proposals, same canonical shape label as X469."""
import collections,gzip,hashlib,json,random,re,resource,sys,time
from pathlib import Path
from tools.x469_malls_compositional import load,training,norm,multivar,Head,length,fields,top,greedy,HOLD,stat_shape
from tools.audit_x469_malls_compositional import check_shape,source,train_select
from tools.audit_x468_folio_shapes import reference
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion

GRAMMAR=r'''root ::= "{" "\"shape\"" ":" ws ("\"HOLD\"" | shape) ws "}"
shape ::= "[" ws ("\"fact\"" | "\"rule\"") ws "," ws "[" ws atom (ws "," ws atom){0,4} ws "]" ws "]"
atom ::= "[" ws [0-4] ws "," ws [01] ws "," ws "[" ws term (ws "," ws term)? ws "]" ws "]"
term ::= "\"" ([v] [0-3] | [c] [0-9]) "\""
ws ::= [ \t\n]*'''
PREFIX="""Translate the sentence to an anonymous signed Horn rule shape. Output only JSON with key shape. Use HOLD if it is not a single fact or an all-quantified implication with 1 to 4 conjunctive body literals and a single literal head; no disjunction, existential quantifier, equality, or other nested expression. Predicates have one or two arguments only. Number predicate identities in first-appearance order starting at 0; use 0 for positive and 1 for negated. Terms are v0,v1,... for quantified variables and c0,c1,... for constants, each numbered independently in first-appearance order. Keep left-to-right atom and argument order, body before head. Head variables must occur in the body. A fact has one atom, a rule has body atoms followed by head. Use no predicate names.
Example: Jo admires Kim. -> {"shape":["fact",[[0,0,["c0","c1"]]]]}
Example: Every green actor is calm. -> {"shape":["rule",[[0,0,["v0"]],[1,0,["v0"]]]]}
Example: If someone knows another person and that other person is busy, the first person is not idle. -> {"shape":["rule",[[0,0,["v0","v1"]],[1,0,["v1"]],[2,1,["v0"]]]]}
Example: Some cups are warm or empty. -> {"shape":"HOLD"}
Sentence: """
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def group(s):return 'unsupported' if s==HOLD else 'multi' if multivar(s) else 'single'
def select(tr,te):
    prior=random.Random(4693026).sample(te,400)
    blocked={norm(r[1]) for r in tr+prior};ix={r[0] for r in prior}
    order=list(te);random.Random(4722026).shuffle(order)
    take=collections.Counter();selected=[]
    for r in order:
        g=group(r[-1]);t=norm(r[1])
        if r[0] in ix or t in blocked or take[g]>=4:continue
        selected.append(r);blocked.add(t);take[g]+=1
        if len(selected)==12:break
    assert take=={'single':4,'multi':4,'unsupported':4}
    return selected
def strict(s):
    if s==HOLD:return
    if not isinstance(s,str):raise ValueError
    kind,aa=json.loads(s)
    assert isinstance(aa,list)
    for atom in aa:
        assert isinstance(atom,list) and len(atom)==3
        p,n,ts=atom;assert type(p) is int and 0<=p<=4 and type(n) is int and n in (0,1)
        assert isinstance(ts,list) and all(isinstance(t,str) and re.fullmatch(r'v[0-3]|c[0-9]',t) for t in ts)
    check_shape(s)
def parse(raw):
    try:
        x=json.loads(raw)
        assert isinstance(x,dict) and set(x)=={'shape'}
        s=x['shape'];s=s if s==HOLD else json.dumps(s,separators=(',',':'))
        strict(s);return s,True
    except (AssertionError,ValueError,TypeError,AttributeError,IndexError,KeyError):return HOLD,False
def prep(src,out,private):
    st=time.process_time();tr=load(src,'train');te=load(src,'test');selected=select(tr,te)
    train,_,_,_=training(tr)
    vec=FeatureUnion([('word',TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=8000,sublinear_tf=True)),('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),min_df=3,max_features=8000,sublinear_tf=True))])
    a=vec.fit_transform([r[1] for r in train]);b=vec.transform([r[1] for r in selected])
    t=time.process_time();flat=Head(a,[r[-1] for r in train]);flatfit=time.process_time()-t
    t=time.process_time();ln=Head(a,[length(r[-1]) for r in train]);fs=[fields(r[-1]) for r in train];hs=[]
    for j in range(5):
        ix=[i for i,v in enumerate(fs) if len(v)>j];assert ix
        hs.append([Head(a[ix],[fs[i][j][k] for i in ix]) for k in range(4)])
    factfit=time.process_time()-t
    t=time.process_time();f=flat.distributions(b);flatcpu=time.process_time()-t
    t=time.process_time();lens=ln.distributions(b);parts=[[h.distributions(b) for h in row] for row in hs];factcpu=time.process_time()-t
    rows=[];inp=[]
    for j,(i,text,_,gold) in enumerate(selected):
        prompt=PREFIX+text+"\nJSON:"
        inp.append(str(j)+'\t'+prompt.encode().hex()+'\t'+GRAMMAR.encode().hex()+'\n')
        fs,ok=greedy(top(lens[j],1)[0],[[d[j] for d in rr] for rr in parts])
        rows.append(dict(index=i,source_sha=digest(text),prompt_sha=digest(prompt),gold=gold,group=group(gold),gold_trace=stat_shape(gold,4720000+j),choices={'flat':dict(candidate=top(f[j],1)[0],valid=True),'factor':dict(candidate=fs,valid=ok)}))
    private.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    (private/'inputs.tsv').write_text(''.join(inp));(out/'cohort.json').write_text(json.dumps(rows,sort_keys=True,indent=2)+'\n')
    (out/'lexical.json').write_text(json.dumps(dict(cpu_s=time.process_time()-st,flat_fit_cpu_s=flatfit,factor_fit_cpu_s=factfit,flat_predict_cpu_s=flatcpu,factor_predict_cpu_s=factcpu,flat_bytes=flat.size(),factor_bytes=ln.size()+sum(h.size() for r in hs for h in r),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2)+'\n')
def read_probe(path):
    rows={};load_cost=None
    for line in path.read_text().splitlines():
        x=line.split('\t')
        if x[0]=='LOAD':load_cost=dict(cpu_s=float(x[1]),wall_s=float(x[2]));continue
        j,p,g,n,stop,cpu,wall=x
        raw=bytes.fromhex(g).decode('utf-8',errors='replace');cand,valid=parse(raw)
        assert int(j) not in rows
        rows[int(j)]=dict(candidate=cand,valid=valid,raw=raw,prompt_tokens=int(p),generated_tokens=int(n),stop=stop,cpu_s=float(cpu),wall_s=float(wall))
    return rows,load_cost
def score(out,private):
    rr=json.loads((out/'cohort.json').read_text());loads={};repeat={}
    for depth in (1,2):
        name=f'loop{depth}';a,ld=read_probe(private/f'{name}.tsv');b,ld2=read_probe(private/f'{name}-repeat.tsv');loads[name]=[ld,ld2]
        repeat[name]=sum(a[i]['raw']==b[i]['raw'] for i in a.keys()&b.keys())
        for i,r in enumerate(rr):
            r['choices'][name]=a.get(i,dict(candidate=HOLD,valid=False,missing=True))
            r['choices'][name]['repeat']=b.get(i,dict(candidate=HOLD,valid=False,missing=True))
    metrics=collections.defaultdict(collections.Counter)
    for j,r in enumerate(rr):
        gold=r['gold'];sup=gold!=HOLD
        for n,v in r['choices'].items():
            s=v['candidate'];strict(s);v['trace']=stat_shape(s,4720000+j)
            metrics[n].update(attempted=int(not v.get('missing',False)),supported_exact=int(sup and s==gold),multi_exact=int(r['group']=='multi' and s==gold),unsupported_held=int(not sup and s==HOLD and not v.get('missing',False)),wrong=int(s!=HOLD and s!=gold),invalid=int(not v['valid']))
    raw=(json.dumps(rr,sort_keys=True,separators=(',',':'))+'\n').encode()
    (out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0));(out/'score.json').write_text(json.dumps(dict(metrics=metrics,loads=loads,repeat_matches=repeat,receipt_sha256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2)+'\n')
def audit(src,out):
    st=time.process_time();tr=source(src,'train');te=source(src,'test');test=select(tr,te)
    raw=gzip.decompress((out/'receipts.json.gz').read_bytes());rr=json.loads(raw);s=json.loads((out/'score.json').read_text())
    def check(rows):
        assert len(rows)==12
        metrics=collections.defaultdict(collections.Counter);nt=0
        for j,(r,(i,t,g)) in enumerate(zip(rows,test)):
            assert r['index']==i and r['source_sha']==digest(t) and r['prompt_sha']==digest(PREFIX+t+"\nJSON:") and r['gold']==g and r['group']==group(g)
            assert reference(g,4720000+j)==r['gold_trace']
            for n,v in r['choices'].items():
                cand=v['candidate'];strict(cand)
                if n.startswith('loop') and not v.get('missing'):assert parse(v['raw'])==(cand,v['valid'])
                assert v['trace']==reference(cand,4720000+j)
                nt+=cand!=HOLD
                metrics[n].update(attempted=int(not v.get('missing',False)),supported_exact=int(g!=HOLD and cand==g),multi_exact=int(r['group']=='multi' and cand==g),unsupported_held=int(g==HOLD and cand==HOLD and not v.get('missing',False)),wrong=int(cand!=HOLD and cand!=g),invalid=int(not v['valid']))
        assert metrics==s['metrics'];return nt
    nt=check(rr);rejected=0
    for key,bad in [('source_sha','0'*64),('gold','bad')]:
        corrupt=json.loads(raw);corrupt[0][key]=bad
        try:check(corrupt)
        except AssertionError:rejected+=1
    assert rejected==2
    (out/'audit.json').write_text(json.dumps(dict(candidate_traces=nt,rows=12,corruptions_rejected=rejected,cpu_s=time.process_time()-st,receipt_sha256=hashlib.sha256(raw).hexdigest()),indent=2)+'\n')
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='prep':prep(*map(Path,sys.argv[2:]))
    elif mode=='score':score(*map(Path,sys.argv[2:]))
    elif mode=='audit':audit(*map(Path,sys.argv[2:]))
    else:raise SystemExit(2)
