"""Budgeted scientific evidence proposals, no stance or verification claim."""
import argparse, collections, gzip, hashlib, json, math, pathlib, resource, time
from .x172_run import toks
ROOT=pathlib.Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return [json.loads(l) for l in p.read_text().splitlines()]
class Index:
    def __init__(self,docs):
        self.N=len(docs);self.length={};self.post=collections.defaultdict(list)
        for i,d in docs.items():
            bag=collections.Counter(toks(d));self.length[i]=sum(bag.values())
            for t,c in bag.items():self.post[t].append((i,c))
        self.avg=sum(self.length.values())/max(1,self.N) or 1
    def idf(self,t):return math.log1p((self.N-len(self.post.get(t,()))+.5)/(len(self.post.get(t,()))+.5))
    def scores(self,q):
        s=collections.defaultdict(float)
        for t in sorted(set(toks(q))):
            idf=self.idf(t)
            for i,c in self.post.get(t,()):
                s[i]+=idf*2.5*c/(c+1.5*(.25+.75*self.length[i]/self.avg))
        return s
def ranked(s):return sorted(s,key=lambda i:(-s[i],i))
def top_docs(q,full,title):
    F=full.scores(q);T=title.scores(q);a=ranked(F);b=ranked(T);fuse=collections.defaultdict(float)
    for ls in (a,b):
        for i,id in enumerate(ls,1):fuse[id]+=1/(60+i)
    return {k:[[i,round(s[i],12)] for i in ls[:5]] for k,(s,ls) in {'full':(F,a),'fused':(fuse,ranked(fuse))}.items()}
def sentences(q,doc):
    texts=doc['abstract'];idx=Index(dict(enumerate(texts)));s=idx.scores(q);base={i:s.get(i,0.) for i in range(len(texts))};ordered=ranked(base)[:3];mx=max(base.values(),default=0) or 1
    query=set(toks(q));weights={t:idx.idf(t) for t in query};total=sum(weights[t] for t in sorted(weights)) or 1;bags=[set(toks(t)) for t in texts];covered=set();chosen=[];scores=[]
    for _ in range(min(3,len(texts))):
        candidates={}
        for i,b in enumerate(bags):
            if i in chosen:continue
            novel=sum(weights[t] for t in sorted((query&b)-covered))/total
            overlap=max((len(b&bags[j])/max(1,len(b|bags[j])) for j in chosen),default=0)
            candidates[i]=base[i]/mx+.5*novel-.25*overlap
        i=ranked(candidates)[0];chosen.append(i);covered|=bags[i];scores.append(candidates[i])
    return dict(title_bytes=len(doc['title'].encode()),top=[[i,round(base[i],12),len(texts[i].encode())] for i in ordered],diverse=[[i,round(v,12),len(texts[i].encode())] for i,v in zip(chosen,scores)])
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X196-heldout-001/source-manifest.json').read_text())
    for fn,h in pin['hashes'].items():assert sha((a.source/fn).read_bytes())==h
    corpus={r['doc_id']:r for r in read(a.source/'data/corpus.jsonl')};claims=read(a.source/'data/claims_dev.jsonl');assert len(corpus)==5183 and len(claims)==300
    full=Index({i:r['title']+' '+' '.join(r['abstract']) for i,r in corpus.items()});title=Index({i:r['title'] for i,r in corpus.items()});build_s=time.perf_counter()-start
    rows=[];rank_s=0.;sentence_s=0.;oracle_s=0.
    for c in claims:
        q=c['claim'];t0=time.perf_counter();docs=top_docs(q,full,title);rank_s+=time.perf_counter()-t0
        ids=sorted({i for ls in docs.values() for i,_ in ls});t0=time.perf_counter();ss={str(i):sentences(q,corpus[i]) for i in ids};sentence_s+=time.perf_counter()-t0
        # Explicit diagnostic, run after candidate selection. Never use annotations in docs/ss.
        t0=time.perf_counter();oracle={i:sentences(q,corpus[int(i)]) for i in sorted(c['evidence'])};oracle_s+=time.perf_counter()-t0
        rows.append(dict(id=c['id'],docs=docs,sentences=ss,known_source=oracle))
        assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();a.output.mkdir(parents=True,exist_ok=True);(a.output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    result=dict(total_s=time.perf_counter()-start,build_s=build_s,rank_s=rank_s,sentence_s=sentence_s,known_source_s=oracle_s,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=sha(raw),index_postings=sum(len(v) for v in full.post.values())+sum(len(v) for v in title.post.values()))
    (a.output/'timing.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
