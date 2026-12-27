"""Text-only retrieval, no answer or evidence fields inside ranker."""
import collections,hashlib,json,math,re,resource,sys,time
from pathlib import Path
from x382_beam_retrieval import Index,tokens,rank
ARMS=('flat','density','metadata','fusion')
LIMIT=4096
def wire(v):return json.dumps(v,ensure_ascii=False,separators=(',',':')).encode()
def source(c):
    packets=[]; groups=[]
    for n in sorted(int(k[8:]) for k in c if re.fullmatch(r'session_\d+',k)):
        for t in c[f'session_{n}']:
            packets.append(dict(id=t['dia_id'],date=c[f'session_{n}_date_time'],speaker=t['speaker'],text=t['text']));groups.append(n)
    return packets,groups
def make_index(arm,packets,g):
    raw=[tokens(p['text']) for p in packets]
    if arm in ('flat','density'):return Index(raw),None
    meta=[tokens(p['speaker']+' '+p['date']) for p in packets];base=Index([m+r for m,r in zip(meta,raw)])
    if arm=='metadata':return base,None
    windows=[meta[i]+[w for j in range(max(0,i-1),min(len(g),i+2)) if g[j]==g[i] for w in raw[j]] for i in range(len(g))]
    return base,Index(windows)
def order(arm,idx,win,q,sz):
    s=idx.scores(q)
    if arm=='density':s=[v/math.sqrt(max(128,n)) for v,n in zip(s,sz)]
    if arm=='fusion':
        f=[0.]*len(s)
        for sc in (s,win.scores(q)):
            for k,i in enumerate((i for i in rank(sc) if sc[i]>0),1):f[i]+=1/(20+k)
        s=f
    return [i for i in rank(s) if s[i]>0]
def pack(seq,packets,sz,dup):
    chosen=[];used=2
    for i in seq:
        if packets[i]['id'] in dup:continue
        cost=sz[i]+bool(chosen)
        if used+cost<=LIMIT:
            chosen.append(i);used+=cost
        if len(chosen)>=16:break
    selected=[packets[i] for i in sorted(chosen)];data=wire(selected)
    assert len(data)==used
    return [x['id'] for x in selected],used,hashlib.sha256(data).hexdigest()
def main(manifest,path,out):
    m=json.load(open(manifest));p=Path(path);assert p.stat().st_size==m['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==m['sha256']
    wall=time.perf_counter();start=time.process_time();d=json.loads(p.read_text());assert len(d)==10
    common=time.process_time()-start;times=collections.Counter();rows=[]
    for i,r in enumerate(d):
        if i in m['excluded_row_indices']:continue
        t=time.process_time();packets,g=source(r['conversation']);qs=[q['question'] for q in r['qa']];common+=time.process_time()-t
        off=i%len(ARMS)
        for a in ARMS[off:]+ARMS[:off]:
            t=time.process_time();sz=[len(wire(v)) for v in packets];dup={k for k,v in collections.Counter(p['id'] for p in packets).items() if v>1};idx,win=make_index(a,packets,g)
            for j,q in enumerate(qs):
                chosen,n,digest=pack(order(a,idx,win,tokens(q),sz),packets,sz,dup)
                rows.append(dict(row=i,query=j,arm=a,selected=chosen,bytes=n,digest=digest))
            times[a]+=time.process_time()-t
    json.dump(dict(rows=rows,arm_cpu=times,common_cpu=common,combined_cpu=time.process_time()-start,wall_seconds=time.perf_counter()-wall,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),open(out,'w'))
if __name__=='__main__':main(*sys.argv[1:])
