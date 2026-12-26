"""Fixed paper-local evidence retrieval policies; raw data/receipts remain local."""
import argparse,collections,gzip,hashlib,json,math,pathlib,re,resource,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
from .x172_run import STOP
POLICIES=('flat','heading','hard','soft')
BUDGETS=(4096,8192)
def tokens(s):return [w for w in re.findall('[a-z0-9]+',s.casefold()) if w not in STOP]
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()

class BM25:
    def __init__(self,texts):
        self.bags={i:collections.Counter(tokens(t)) for i,t in texts.items()}
        self.length={i:sum(c.values()) for i,c in self.bags.items()};self.avg=sum(self.length.values())/max(len(self.bags),1) or 1.
        df=collections.Counter(w for c in self.bags.values() for w in c)
        self.idf={w:math.log1p((len(self.bags)-n+.5)/(n+.5)) for w,n in df.items()}
    def score(self,q,indices=None):
        words=sorted(set(tokens(q)));wts={w:self.idf[w] for w in words if w in self.idf}
        out={}
        for i in self.bags if indices is None else indices:
            c=self.bags[i];length=self.length[i];factor=1.5*(.25+.75*length/self.avg)
            out[i]=sum(wt*c[w]*2.5/(c[w]+factor) for w,wt in wts.items() if c[w])
        return out

def paper_index(paper):
    pars={};heads={};sections={};cost={}
    for si,s in enumerate(paper['full_text']):
        head=s['section_name'] or '';ps=[]
        for pi,text in enumerate(s['paragraphs']):
            if not text.strip():continue
            k=(si,pi);pars[k]=text;heads[k]=head+'\n'+text;ps.append(text);cost[k]=len((head+'\n'+text+'\n').encode())
        if ps:sections[si]=head+'\n'+'\n'.join(ps)
    return BM25(pars),BM25(heads),BM25(sections),cost

def select(scores,cost,budget):
    ranked=sorted((i for i,v in scores.items() if v>0),key=lambda i:(-scores[i],i));out=[];used=0
    for i in ranked:
        n=cost[i]
        if used+n<=budget:out.append(i);used+=n
    return out,used

def rank_policy(idx,q,policy):
    body,heading,section,cost=idx
    if policy=='flat':scores=body.score(q);n=len(scores);ns=0
    elif policy=='heading':scores=heading.score(q);n=len(scores);ns=0
    else:
        sect=section.score(q);ns=len(sect)
        if policy=='hard':
            chosen=set(sorted((s for s,v in sect.items() if v>0),key=lambda i:(-sect[i],i))[:3])
            scores=body.score(q,[i for i in body.bags if i[0] in chosen]);n=len(scores)
        elif policy=='soft':
            flat=body.score(q);n=len(flat);df=max(flat.values(),default=0) or 1.;ds=max(sect.values(),default=0) or 1.
            scores={i:v/df+.25*sect[i[0]]/ds for i,v in flat.items()}
        else:raise ValueError(policy)
    # Actual number of candidate records evaluated. Positive ranks, not source text.
    order=sorted((i for i,v in scores.items() if v>0),key=lambda i:(-scores[i],i))
    chosen={}
    for b in BUDGETS:
        sel,used=select(scores,cost,b);chosen[str(b)]={'ids':[list(i) for i in sel],'bytes':used}
    return dict(ranks=[{'id':list(i),'score':scores[i],'bytes':cost[i]} for i in order],evaluated_paragraphs=n,evaluated_sections=ns,budgets=chosen)

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X199-heldout-001/source-manifest.json').read_text())
    for fn,h in pin['hashes'].items():assert sha((a.source/fn).read_bytes())==h
    t=time.perf_counter();papers=json.loads((a.source/'qasper-test-v0.3.json').read_text());load_s=time.perf_counter()-t
    assert len(papers)==416 and sum(len(x['qas']) for x in papers.values())==1451
    rows=[];build_s=0.;elapsed=collections.Counter();nunits=0;nsections=0
    for pid,paper in sorted(papers.items()):
        t=time.perf_counter();idx=paper_index(paper);build_s+=time.perf_counter()-t;nunits+=len(idx[3]);nsections+=len(idx[2].bags)
        for q in paper['qas']:
            results={}
            for policy in POLICIES:
                t=time.perf_counter();results[policy]=rank_policy(idx,q['question'],policy);elapsed[policy]+=time.perf_counter()-t
            rows.append(dict(paper=pid,question=q['question_id'],policies=results))
        assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    assert len({(r['paper'],r['question']) for r in rows})==1451
    raw=blob(rows);a.output.mkdir(parents=True,exist_ok=True);(a.output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    timing=dict(load_s=load_s,build_s=build_s,rank_select_s=dict(elapsed),total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,papers=len(papers),questions=len(rows),paragraphs=nunits,sections=nsections,receipt_sha256=sha(raw));(a.output/'timing.json').write_text(json.dumps(timing,indent=2)+'\n');print(timing,flush=True)
if __name__=='__main__':main()
