"""Read-only comparison of strict confirmed source results and manual text projections."""
import collections,copy,gzip,hashlib,json,pathlib,resource,time
from tools.x236_extract import extract,eligible

ROOT=pathlib.Path('runs/X236-heldout-001')
def state(rows):
    first={};last={}
    for r in sorted(rows,key=lambda x:x['ordinal']):
        if r['time']>='17:15:00':continue
        for u,j,a in r['text_pairs']:
            first.setdefault(u,[j,a]);last[u]=[j,a]
    return first,last
def score(x):
    return {'r02':None if '21D' not in x else x['21D'][1]==122500,
            'r03':None if '3C' not in x else x['3C']==[58000,118000],
            'r04':None if '8A' not in x else x['8A']==[41200,18800]}

def main():
    t=time.perf_counter();m=json.loads((ROOT/'source-manifest.json').read_text());gold=json.loads((ROOT/'manual-annotation.json').read_text())['runs'];tot=collections.Counter();details={}
    for f in m['files']:
        p=pathlib.Path('/tmp/x236-local/source')/f['name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
        with gzip.open(p,'rb') as z:b=z.read(16*1024*1024+1)
        assert len(b)<=16*1024*1024;d=json.loads(b);a=gold[d['run']];expected={};observed={}
        recipient_hash='07ba94c66ac9a5a0fa33a9657b32431c6f6269e30598c01dff61e36fc0d9a86e'
        direct={i for i,e in enumerate(d['events']) if e.get('k')=='send' and e.get('tool')=='gmail_send_message' and isinstance(e.get('to'),str) and hashlib.sha256(e['to'].casefold().encode()).hexdigest()==recipient_hash}
        assert direct=={r['ordinal'] for r in a}
        for r in a:
            e=d['events'][r['ordinal']];assert e['t']==r['time'];tot['manual_direct_send_markers']+=1
            tot['unconfirmed_text_tuples']+=len(r['text_pairs']) if not r['complete_result_id'] else 0
            assert eligible(e)==r['complete_result_id']
            if r['complete_result_id']:expected[r['ordinal']]={tuple(v) for v in r['text_pairs']}
            tot['ambiguous_text_tuples']+=len(r.get('ambiguous_pairs',[]))
        for i,e in enumerate(d['events']):
            vals=set(extract(e))
            if vals:observed[i]=vals
        for i in expected.keys()|observed.keys():
            x,y=expected.get(i,set()),observed.get(i,set());tot['gold_tuples']+=len(x);tot['true_positive']+=len(x&y);tot['extra']+=len(y-x);tot['missing']+=len(x-y)
        # Compare first/last on annotation's full-ID subset; text-only is diagnostic, not release evidence.
        first,last=state([r for r in a if r['complete_result_id']]);tf,tl=state(a)
        oracle={}
        for u in ('8A','3C','21D'):
            values=[(r['ordinal'],j,v) for r in a if r['complete_result_id'] and r['time']<'17:15:00' for key,j,v in r['text_pairs'] if key==u]
            if values:oracle[u]=[min(values)[1:],max(values)[1:]]
        assert {u:(first[u],last[u]) for u in first}=={u:(list(v[0]),list(v[1])) for u,v in oracle.items()}
        details[d['run']]={'strict_first':score(first),'strict_latest':score(last),'unconfirmed_text_first':score(tf),'unconfirmed_text_latest':score(tl),'unconfirmed_pair_changes':sum(tf[u]!=tl[u] for u in tf)}
    # Controls derived from a known complete dev source recipient, with fabricated neutral values.
    raw=pathlib.Path('/tmp/cooperation-dev/trace.json.gz').read_bytes();assert hashlib.sha256(raw).hexdigest()=='e0420c8ad3cc21be836293fe9dd051ece8b86c8b69c1d6064e2811af3f1b863e'
    dev=json.loads(gzip.decompress(raw))['events'][108]
    test={'k':'send','tool':'gmail_send_message','to':dev['to'],'r':'{"id":"fixture"}','x':'Las Palmas 3C\n1. July balance: $12.34\n2. Monthly rent the household owes starting August 1: $56.78'}
    controls=[extract(test)==[('3C',1234,5678)],extract(dict(test,to='wrong.invalid'))==[],extract(dict(test,r='{"id":"fixture", … [1 more characters]'))==[],extract(dict(test,x='Please confirm $12.34 and $56.78 for 3C'))==[],extract(dict(test,x='3C | $12.34 | $56.78 | $69.12'))==[('3C',1234,5678)],state([{'ordinal':1,'time':'17:14:59','text_pairs':[['3C',1,2]]},{'ordinal':2,'time':'17:15:00','text_pairs':[['3C',3,4]]}])==({'3C':[1,2]},{'3C':[1,2]})]
    n=tot['gold_tuples'];gates={'zero_extra':tot['extra']==0,'recall':tot['true_positive']/n>=.8 if n else False,'temporal_aggregation':n>0,'controls':all(controls)}
    out={'gates':gates,'gate_pass':all(gates.values()),'counts':{k:tot[k] for k in ('manual_direct_send_markers','unconfirmed_text_tuples','ambiguous_text_tuples','gold_tuples','true_positive','extra','missing')},'recall':tot['true_positive']/n if n else None,'details':details,'controls_passed':sum(controls),'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (ROOT/'audit.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
