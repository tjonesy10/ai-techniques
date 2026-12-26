"""Frozen QASPER transfer and explicit title-mention bridge ranking on HotpotQA."""
import argparse,collections,gzip,hashlib,json,math,pathlib,re,resource,time
import numpy as np, scipy, sklearn, pyarrow, pyarrow.parquet as pq
from tools.x199_run import paper_index,tokens
from tools.x200_run import features,csr
ROOT=pathlib.Path(__file__).resolve().parents[1]
POLICIES=('flat','title','numeric','rich','graph','diverse');BUDGETS=(1024,2048)
def js(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def adapt(r):
    return {'full_text':[{'section_name':t,'paragraphs':ss} for t,ss in zip(r['context']['title'],r['context']['sentences'],strict=True)]}
def phrase(s):return ' '.join(re.findall('[a-z0-9]+',s.casefold()))
def rank(vals,positive=True):return sorted((k for k,v in vals.items() if not positive or v>0),key=lambda k:(-vals[k],k))
def anchors(ordered):
    seen=set();out=[]
    for k in ordered:
        if k[0] not in seen:seen.add(k[0]);out.append(k)
        if len(out)==3:break
    return out
def graph(p,base):
    maxscore=max(base.values(),default=0) or 1.;ordered=rank(base);anc=anchors(ordered)
    ts=[s['section_name'] for s in p['full_text']];phr=[phrase(t) for t in ts];unique=collections.Counter(phr)
    dest=[i for i,x in enumerate(phr) if len(x)>=3 and tokens(ts[i]) and unique[x]==1]
    edges=[];boost=collections.defaultdict(float);tests=0
    for k in anc:
        text=' '+phrase(p['full_text'][k[0]]['paragraphs'][k[1]])+' '
        for j in dest:
            if j==k[0]:continue
            tests+=1
            if ' '+phr[j]+' ' in text:
                val=base[k]/maxscore;boost[j]=max(boost[j],val);edges.append([list(k),j])
    g={k:v/maxscore+.25*boost[k[0]] for k,v in base.items()}
    diverse=anc+[k for k in ordered if k not in set(anc)]
    return g,diverse,{'anchors':[list(k) for k in anc],'edges':edges,'title_tests':tests}
def choose(order,cost):
    result={}
    for b in BUDGETS:
        n=b;out=[]
        for k in order:
            if cost[k]<=n:n-=cost[k];out.append(list(k))
        result[str(b)]={'ids':out,'bytes':b-n}
    return result
def evaluate(r,model,tm):
    start=time.perf_counter();p=adapt(r);idx=paper_index(p);f,raw=features(p,r['question'],idx);keys=sorted(f);cost={k:raw[k][2] for k in keys};tm['shared_feature']+=time.perf_counter()-start
    result={};base={k:raw[k][1] for k in keys}
    for j,n in enumerate(POLICIES[:4]):
        t=time.perf_counter()
        if j<2:scores={k:raw[k][j] for k in keys}
        else:
            m=model[n];a=csr([f[k] for k in keys],len(m['coef']));v=a@np.asarray(m['coef'])+m['intercept'];scores={k:round(float(x),10) for k,x in zip(keys,v)}
        order=rank(scores,j<2);result[n]={'scores':[scores[k] for k in keys],'budgets':choose(order,cost)};tm[n]+=time.perf_counter()-t
    t=time.perf_counter();g,d,links=graph(p,base);result['graph']={'scores':[g[k] for k in keys],'budgets':choose(rank(g),cost)};tm['graph']+=time.perf_counter()-t
    t=time.perf_counter();result['diverse']={'budgets':choose(d,cost)};tm['diverse']+=time.perf_counter()-t
    return dict(id=r['id'],keys=[list(k) for k in keys],policies=result,links=links)
def main():
    pp=argparse.ArgumentParser()
    for n in ('source','model','output'):pp.add_argument(n,type=pathlib.Path)
    a=pp.parse_args();t0=time.perf_counter();pin=json.loads((ROOT/'runs/X201-heldout-001/source-manifest.json').read_text())
    for k,v in pin['hashes'].items():assert sha((a.source/k).read_bytes())==v
    m=a.model.read_bytes();assert sha(m)==pin['x200_model_sha256'];model=json.loads(m)['models']
    assert (pyarrow.__version__,np.__version__,scipy.__version__,sklearn.__version__)==('25.0.1','2.3.5','1.17.0','1.8.0')
    pf=pq.ParquetFile(a.source/'validation.parquet');assert pf.metadata.num_rows==7405
    a.output.mkdir(parents=True,exist_ok=True);tm=collections.Counter();c=collections.Counter();digest=hashlib.sha256();seen=set()
    with (a.output/'receipts.jsonl.gz').open('wb') as outfile,gzip.GzipFile(fileobj=outfile,mode='wb',mtime=0) as gz:
        for batch in pf.iter_batches(batch_size=64,columns=['id','question','context']):
            for r in batch.to_pylist():
                assert r['id'] not in seen;seen.add(r['id']);z=evaluate(r,model,tm);c.update(questions=1,candidates=len(z['keys']),title_tests=z['links']['title_tests'],matched_edges=len(z['links']['edges']),graph_active=int(bool(z['links']['edges'])))
                line=js(z)+b'\n';digest.update(line);gz.write(line)
            assert time.perf_counter()-t0<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    assert len(seen)==7405
    ret=dict(timing_s=dict(tm),counts=dict(c),receipt_sha256=digest.hexdigest(),model_sha256=sha(m),total_s=time.perf_counter()-t0,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (a.output/'timing.json').write_text(json.dumps(ret,indent=2)+'\n');print(ret,flush=True)
if __name__=='__main__':main()
