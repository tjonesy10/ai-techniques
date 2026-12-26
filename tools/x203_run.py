"""MuSiQue: frozen rankers plus bounded exact-title propagation, no target labels."""
import argparse,collections,gzip,hashlib,json,math,pathlib,resource,time
import numpy as np,scipy,sklearn
from tools.x199_run import paper_index,tokens
from tools.x200_run import features,csr
from tools.x201_run import graph,phrase,rank
ROOT=pathlib.Path(__file__).resolve().parents[1]
POLICIES=('flat','title','numeric','rich','graph1','graph2','diverse','hybrid1','hybrid2');BUDGETS=(4096,8192)
def js(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def adapt(r):
    groups={};sections=[];raw={}
    for i,c in enumerate(r['contexts']):
        title=c['wikipedia_title'];text=c['paragraph_text']
        if title not in groups:groups[title]=len(sections);sections.append({'section_name':title,'paragraphs':[]})
        si=groups[title];pi=len(sections[si]['paragraphs']);sections[si]['paragraphs'].append(text);raw[si,pi]=i
    return {'full_text':sections},raw
def expansion(p,base,links):
    maxscore=max(base.values(),default=0) or 1.;first=collections.defaultdict(float)
    for k,j in links['edges']:first[j]=max(first[j],base[tuple(k)]/maxscore)
    second=dict(first);anc={k[0] for k in links['anchors']};edges=[];tests=0;reached=set()
    titles=[s['section_name'] for s in p['full_text']];ph=[phrase(t) for t in titles];cnt=collections.Counter(ph);dest=[i for i,x in enumerate(ph) if len(x)>=3 and tokens(titles[i]) and cnt[x]==1]
    for j,w in sorted(first.items()):
        ks=[k for k in base if k[0]==j]
        if not ks:continue
        k=min(ks,key=lambda k:(-base[k],k));text=' '+phrase(p['full_text'][k[0]]['paragraphs'][k[1]])+' '
        for d in dest:
            if d==j or d in anc:continue
            tests+=1
            if ' '+ph[d]+' ' in text:
                edges.append([list(k),d]);reached.add(d);second[d]=max(second.get(d,0.),.5*w)
    return dict(first),second,dict(edges=edges,title_tests=tests,new_reached=len(reached-set(first)))
def sigmoid(x):return 1/(1+math.exp(-x)) if x>=0 else math.exp(x)/(1+math.exp(x))
def choose(order,cost,raw):
    out={}
    for bs in BUDGETS:
        left=bs;ids=[]
        for k in order:
            if cost[k]<=left:ids.append(raw[k]);left-=cost[k]
        out[str(bs)]={'ids':ids,'bytes':bs-left}
    return out
def evaluate(r,model,tm):
    t=time.perf_counter();p,raw=adapt(r);idx=paper_index(p);f,fs=features(p,r['question_text'],idx);keys=sorted(f);cost={k:fs[k][2] for k in keys};base={k:fs[k][1] for k in keys};tm['shared_features']+=time.perf_counter()-t;vals={};pol={}
    def store(n,v,positive):
        vals[n]=v;pol[n]={'scores':[v[k] for k in keys],'budgets':choose(rank(v,positive),cost,raw)}
    for j,n in enumerate(POLICIES[:4]):
        t=time.perf_counter()
        if j<2:s={k:fs[k][j] for k in keys}
        else:
            m=model[n];y=csr([f[k] for k in keys],len(m['coef']))@np.asarray(m['coef'])+m['intercept'];s={k:round(float(v),10) for k,v in zip(keys,y)}
        store(n,s,j<2);tm[n]+=time.perf_counter()-t
    t=time.perf_counter();g,div,links=graph(p,base);store('graph1',g,True);tm['graph1']+=time.perf_counter()-t
    t=time.perf_counter();first,second,extra=expansion(p,base,links);mx=max(base.values(),default=0) or 1.;store('graph2',{k:v/mx+.25*second.get(k[0],0.) for k,v in base.items()},True);tm['graph2_extra']+=time.perf_counter()-t
    t=time.perf_counter();pol['diverse']={'budgets':choose(div,cost,raw)};tm['diverse']+=time.perf_counter()-t
    for name,strength in [('hybrid1',first),('hybrid2',second)]:
        t=time.perf_counter();store(name,{k:sigmoid(vals['numeric'][k])+.25*strength.get(k[0],0.) for k in keys},False);tm[name]+=time.perf_counter()-t
    return {'id':r['id'],'keys':[raw[k] for k in keys],'policies':pol,'links1':links,'links2':extra}
def main():
    p=argparse.ArgumentParser()
    for n in ('source','model','output'):p.add_argument(n,type=pathlib.Path)
    a=p.parse_args();t0=time.perf_counter();pin=json.loads((ROOT/'runs/X203-heldout-001/source-manifest.json').read_text())
    for k,v in pin['hashes'].items():assert sha((a.source/k).read_bytes())==v
    b=a.model.read_bytes();assert sha(b)==pin['x200_model_sha256'];model=json.loads(b)['models']
    assert (np.__version__,scipy.__version__,sklearn.__version__)==('2.3.5','1.17.0','1.8.0')
    a.output.mkdir(parents=True,exist_ok=True);h=hashlib.sha256();cnt=collections.Counter();tm=collections.Counter();seen=set()
    with (a.source/'musique_ans_dev.jsonl').open() as inp,(a.output/'receipts.jsonl.gz').open('wb') as out,gzip.GzipFile(fileobj=out,mode='wb',mtime=0) as gz:
        for row in inp:
            x=json.loads(row);assert x['id'] not in seen;seen.add(x['id'])
            # Construct only permitted observable fields before any ranking code.
            r={'id':x['id'],'question_text':x['question_text'],'contexts':[{'wikipedia_title':z['wikipedia_title'],'paragraph_text':z['paragraph_text']} for z in x['contexts']]}
            z=evaluate(r,model,tm);cnt.update(questions=1,candidates=len(z['keys']),first_tests=z['links1']['title_tests'],first_edges=len(z['links1']['edges']),first_active=int(bool(z['links1']['edges'])),second_tests=z['links2']['title_tests'],second_edges=len(z['links2']['edges']),second_new_reached=z['links2']['new_reached'],second_active=int(bool(z['links2']['edges'])))
            line=js(z)+b'\n';h.update(line);gz.write(line)
            assert time.perf_counter()-t0<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    assert len(seen)==2417
    t=dict(counts=dict(cnt),timing_s=dict(tm),receipt_sha256=h.hexdigest(),model_sha256=sha(b),total_s=time.perf_counter()-t0,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);(a.output/'timing.json').write_text(json.dumps(t,indent=2)+'\n');print(t,flush=True)
if __name__=='__main__':main()
