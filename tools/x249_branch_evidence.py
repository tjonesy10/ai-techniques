"""Clarification-conditioned source-block retrieval; official data, no learned model."""
import argparse,collections,hashlib,itertools,json,math,re,resource,time
from pathlib import Path
PIN='ebe79f026d5455161660945bb6fdacf96e4dce07c09b2251d5ddf393cd7f15e0'
POLICIES=('question','history','no_reply','full','reply_only','polarity')
EXCLUDED={'','yes','no','unknown','cannot answer','unanswerable'}
def tokens(s):return re.findall(r'\w+',s.casefold())
def blocks(s):return [t for p in re.split(r'(?<=[.!?])\s+|\n+',s) if (t:=tokens(p))]
def gold(bl,a):
    t=tokens(a)
    if ' '.join(t) in EXCLUDED:return []
    return [i for i,b in enumerate(bl) if any(b[j:j+len(t)]==t for j in range(len(b)-len(t)+1))]
def index(bl):
    counts=[collections.Counter(b) for b in bl]
    df=collections.Counter(t for c in counts for t in c)
    n=len(bl);avg=sum(map(len,bl))/n if n else 1
    return counts,{t:math.log(1+(n-d+.5)/(d+.5)) for t,d in df.items()},avg
def rank(bl,idx,q):
    counts,idf,avg=idx;qc=collections.Counter(q)
    scores=[sum(mult*idf[t]*(c[t]*2.2)/(c[t]+1.2*(.25+.75*len(b)/avg)) for t,mult in qc.items() if t in c)
            for b,c in zip(bl,counts)]
    if not scores:return None,0.
    best=max(range(len(scores)),key=lambda j:(scores[j],-j))
    return best,round(scores[best],12)
def queries(q,h,c,r):
    q,h,c,r=map(tokens,(q,h,c,r));base=q+h
    focus=c if r and r[0] in {'yes','yeah','yep'} else r
    return (q,base,base+c,base+c+r,base+r,base+focus+focus)
def summarize(rows):
    total=collections.Counter();domains=collections.defaultdict(collections.Counter);policies={k:collections.Counter() for k in POLICIES}
    for row in rows:
        total['turns']+=1;total['source_blocks']+=row['blocks'];total['branches']+=len(row['branches']);domains[row['source']]['turns']+=1
        for b in row['branches']:
            total['eligible_branches']+=bool(b['gold']);domains[row['source']]['branches']+=1
            domains[row['source']]['eligible_branches']+=bool(b['gold'])
            if b['gold']:
                total['unique_anchors']+=len(b['gold'])==1
                for p in POLICIES:
                    hit=b['top'][p][0] in b['gold'];policies[p]['branch_hits']+=hit
                    domains[row['source']][p+'_branch_hits']+=hit
        for a,b in itertools.combinations(row['branches'],2):
            total['all_pairs']+=1
            if not a['gold'] or not b['gold']:total['unanchored_pairs']+=1;continue
            if set(a['gold'])&set(b['gold']):total['overlap_pairs']+=1;continue
            total['disjoint_pairs']+=1
            domains[row['source']]['disjoint_pairs']+=1
            for p in POLICIES:
                ga,gb=a['top'][p][0],b['top'][p][0]
                both=ga in a['gold'] and gb in b['gold']
                policies[p]['pair_hits']+=both
                policies[p]['same_top']+=ga==gb
                policies[p]['wrong_branch_hits']+=int(ga in b['gold'])+int(gb in a['gold'])
                domains[row['source']][p+'_pair_hits']+=both
            # Counterfactual identical method, swapped replies (hence swapped ranking).
            ga,gb=a['top']['polarity'][0],b['top']['polarity'][0]
            total['swap_both_correct']+=gb in a['gold'] and ga in b['gold']
    return {'census':dict(total),'domains':{k:dict(v) for k,v in domains.items()},'policies':{k:dict(v) for k,v in policies.items()}}
def run(source,out):
    s=source.read_bytes()
    if hashlib.sha256(s).hexdigest()!=PIN:raise ValueError('source pin')
    t=time.perf_counter();cpu=time.process_time();data=json.loads(s)['data'];parsed=time.perf_counter()-t;rows=[];setup=0.;setupcpu=0.;wt=collections.Counter();ct=collections.Counter()
    for i,x in enumerate(data):
        if x['ambiguity']!='ambiguous':continue
        a=x['clarification_turn'];q=x['target_turn']['question'];h=' '.join(y[k] for y in x['history_turns'] for k in ('question','answer'))
        t=time.perf_counter();c0=time.process_time();bl=blocks(x['story']);idx=index(bl);setup+=time.perf_counter()-t;setupcpu+=time.process_time()-c0
        bs=[]
        for j,branch in enumerate(a['answers']):
            top={}
            # Label-independent ranking before reading authored original answer.
            for p,query in zip(POLICIES,queries(q,h,a['question'],branch['clr_ans'])):
                t=time.perf_counter();c0=time.process_time();top[p]=rank(bl,idx,query);wt[p]+=time.perf_counter()-t;ct[p]+=time.process_time()-c0
            bs.append({'branch':j,'top':top,'gold':gold(bl,branch['org_ans'])})
        rows.append({'row':i,'source':x['source'],'blocks':len(bl),'branches':bs})
    result=summarize(rows);out.write_text(json.dumps(rows,sort_keys=True,separators=(',',':')))
    result.update({'source_rows':len(data),'receipt_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'time':{'parse_wall_s':parsed,'setup_wall_s':setup,'setup_cpu_s':setupcpu,'policy_wall_s':dict(wt),'policy_cpu_s':dict(ct),'process_cpu_s':time.process_time()-cpu},'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();print(json.dumps(run(a.source,a.out),indent=2,sort_keys=True))
