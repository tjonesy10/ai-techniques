"""Lexical year mention binding from PACIFIC clarification replies."""
import argparse, hashlib, json, re, time, resource, collections
from pathlib import Path
YEAR=re.compile(r'(?<![0-9])(?:19|20)[0-9]{2}(?![0-9])')
PROMPT=re.compile(r'^(?:as of |in )?which (?:years?|period|date|time frame)\b',re.I)
DATE=re.compile(r'\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?\s+[0-9]{1,2}\b',re.I)
def canon(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def yr(s):return set(YEAR.findall(s))
def prompt(a):return ' '.join(str(x) for x in a) if isinstance(a,list) else str(a)
def retrieve(d):
    source=yr(canon([d['table']['table'],[p['text'] for p in d['paragraphs']]]))
    previous=[]; output=[]
    turns=sorted(d['questions'],key=lambda t:t['order'])
    for i,t in enumerate(turns):
        if i and turns[i-1]['req_clari']:
            p=turns[i-1]; ptext=prompt(p['answer'])
            if PROMPT.search(ptext):
                a,b=yr(p['question']),yr(t['question']); all_prior=set().union(*(yr(s) for s in previous)); latest=next((yr(s) for s in reversed(previous) if yr(s)),set())
                date=b or (a if 'date' in ptext.lower() and len(a)==1 and DATE.search(t['question']) else set())
                pred={'prior_question':a,'latest_prior':latest,'all_union':all_prior|b,'reply':b,'question_reply_union':a|b,'date_fallback':date,'source_guard':date if date<=source else set()}
                g=yr(t['original_question'])
                output.append({'id':t['uid'],'gold':sorted(g),'source':sorted(source),'reply':sorted(b),'prior':sorted(latest),'range':bool(re.search(r'(?:19|20)[0-9]{2}\s*[-–—]\s*(?:19|20)[0-9]{2}',t['question'])),'pred':{k:sorted(v) for k,v in pred.items()}})
        previous.extend([t['question'],prompt(t['answer'])])
    return output, sum(bool(a['req_clari']) for a in turns[:-1])
def run(data):
    start=time.process_time(); out=[]; total=0
    for d in data:
        r,n=retrieve(d);out+=r;total+=n
    assert len({r['id'] for r in out})==len(out)
    counts=collections.defaultdict(collections.Counter); groups=collections.defaultdict(collections.Counter)
    for r in out:
        for k,p in r['pred'].items():
            g=r['gold']; status='unknown_route' if not g and p else 'unknown_hold' if not g else 'hold' if not p else 'correct' if p==g else 'wrong'
            counts[k][status]+=1
            for label,yes in [('multi_gold',len(g)>1),('prior_reply_conflict',bool(r['prior'] and r['reply'] and r['prior']!=r['reply'])),('range_reply',r['range']),('gold_in_source',bool(g) and set(g)<=set(r['source']))]:
                if yes:groups[label][k+':'+status]+=1
    result={'adjacent_clarification_total':total,'eligible_temporal_prompts':len(out),'known_gold':sum(bool(r['gold']) for r in out),'policies':counts,'strata':groups,'process_cpu_s':time.process_time()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'receipt_sha256':hashlib.sha256(canon(out).encode()).hexdigest()}
    return result,out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('out');a=p.parse_args();r,rows=run(json.loads(Path(a.source).read_text()));Path(a.out).write_text(canon(rows));print(canon(r))
