"""Session-level retrieval, no gold fields in ranking."""
import collections, hashlib, json, resource, sys, time
from pathlib import Path
from x382_beam_retrieval import Index,tokens,rank
ARMS=('session','turn','neighbor')
LIMIT=16384
def wire(x):return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
def h(x):return hashlib.sha256(x.encode()).hexdigest()
def cases(data):
    single=[(i,r) for i,r in enumerate(data) if r['question_type'].startswith('single-session-')]
    excluded={i for tag in ('X115','X143') for i,r in sorted(single,key=lambda v:h(tag+':'+v[1]['question_id']))[:12]}
    return [i for i,r in single if i not in excluded and not r['question_id'].endswith('_abs') and r['answer_session_ids'] and set(r['answer_session_ids'])<=set(r['haystack_session_ids'])],len(excluded),len(single)
def packets(r):
    return [dict(id=k,date=d,turns=[dict(role=t['role'],content=t['content']) for t in s]) for k,d,s in zip(r['haystack_session_ids'],r['haystack_dates'],r['haystack_sessions'],strict=True)]
def scores(a,p,q):
    docs=[];owner=[]
    for i,v in enumerate(p):
        ts=[tokens(v['date']+' '+t['role']+' '+t['content']) for t in v['turns']]
        if a=='session':docs.append([w for t in ts for w in t]);owner.append(i)
        else:docs.extend(ts);owner.extend([i]*len(ts))
    s=Index(docs).scores(q);out=[0.]*len(p)
    for j,i in enumerate(owner):
        z=s[j]
        if a=='neighbor':
            z+=.5*max([s[k] for k in (j-1,j+1) if 0<=k<len(s) and owner[k]==i]+[0.])
        out[i]=max(out[i],z)
    return out
def pack(s,p):
    chosen=[];used=2;seen=set()
    for i in rank(s):
        if s[i]<=0:break
        key=p[i]['id'];n=len(wire(p[i]))+bool(chosen)
        if key not in seen and used+n<=LIMIT:
            seen.add(key);chosen.append(i);used+=n
            if len(chosen)==5:break
    chosen.sort();b=wire([p[i] for i in chosen]);assert len(b)==used
    return chosen,used,hashlib.sha256(b).hexdigest()
def main(path,out):
    st=time.process_time(); wall=time.perf_counter();p=Path(path);assert p.stat().st_size==277383467 and hashlib.sha256(p.read_bytes()).hexdigest()=='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
    start=time.process_time();data=json.loads(p.read_text());sel,excluded,total=cases(data);common=time.process_time()-start
    rows=[];cpu=collections.Counter()
    for n,i in enumerate(sel):
        t=time.process_time();r=data[i];ps=packets(r);q=tokens(r['question']);common+=time.process_time()-t
        k=n%3
        for a in ARMS[k:]+ARMS[:k]:
            t=time.process_time();selected,b,d=pack(scores(a,ps,q),ps);cpu[a]+=time.process_time()-t
            rows.append(dict(row=i,arm=a,selected=selected,bytes=b,digest=d))
    json.dump(dict(rows=rows,selected=len(sel),source_single=total,conservative_excluded=excluded,arm_cpu=cpu,common_cpu=common,combined_cpu=time.process_time()-st,wall_seconds=time.perf_counter()-wall,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),open(out,'w'))
if __name__=='__main__':main(*sys.argv[1:])
