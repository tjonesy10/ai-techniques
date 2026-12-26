"""Heldout data-only typed binding benchmark, no model inference."""
import collections,gzip,hashlib,json,pathlib,resource,time
from tools.x238_extract import eligible,extract as base
from tools.x239_run import spans
from tools.x240_extract import extract,extract_text
from tools.x237_recover import recover
from tools.x236_run import score,state
P=pathlib.Path('runs/X240-heldout-001')
def first_two(e):
    picked={}
    for u,_,first,_ in spans(e.get('x','')):picked.setdefault(u,(u,*first))
    return sorted(picked.values())
def main():
    begin=time.perf_counter();m=json.loads((P/'source-manifest.json').read_text());gold=json.loads((P/'manual-annotation.json').read_text())['runs'];stats=collections.defaultdict(collections.Counter);timing=collections.Counter();runs=set();rc=[];direct=visible=0;rulechecks=collections.Counter()
    assert hashlib.sha256(pathlib.Path('tools/x240_extract.py').read_bytes()).hexdigest()==m['extractor_sha256']
    for f,h in m['baseline_hashes'].items():assert hashlib.sha256(pathlib.Path(f).read_bytes()).hexdigest()==h
    for f in m['files']:
        raw=(pathlib.Path('/tmp/x240-local/source')/f['name']).read_bytes();assert hashlib.sha256(raw).hexdigest()==f['sha256'];d=json.loads(gzip.decompress(raw));name=d['run'];runs.add(name);a=gold[name]
        assert {i for i,e in enumerate(d['events']) if eligible(e)}=={v['ordinal'] for v in a}
        pr=collections.defaultdict(list)
        for r in a:
            i=r['ordinal'];e=d['events'][i];assert e['t']==r['time'];want={tuple(x) for x in r['text_pairs']};amb={tuple(x) for x in r.get('ambiguous_pairs',[])};direct+=1;visible+=recover(e.get('r')) is not None
            for label,fn in (('x238',base),('first_two',first_two),('role_binding',extract)):
                t=time.perf_counter();got=set(fn(e));timing[label]+=time.perf_counter()-t;tp=got&want;wrong=got-want-amb;missing=want-got
                c=stats[label];c['gold']+=len(want);c['tp']+=len(tp);c['wrong']+=len(wrong);c['missing']+=len(missing);c['ambiguous_pred']+=len(got&amb);c['exact_events']+=got-amb==want
                rc.append({'run':name,'ordinal':i,'policy':label,'tp':len(tp),'wrong':len(wrong),'missing':len(missing),'predicted':sorted(got),'ambiguous_pred':len(got&amb)})
                observed=got-amb;cnt=collections.Counter(v[0] for v in observed);pr[label].append({'ordinal':i,'time':r['time'],'text_pairs':[list(v) for v in sorted(observed) if cnt[v[0]]==1]})
        gf,gl=state(a)
        for label in ('x238','first_two','role_binding'):
            pf,pl=state(pr[label])
            for g,p in ((gf,pf),(gl,pl)):
                for k,v in score(g).items():rulechecks[label+'_total']+=1;rulechecks[label+'_match']+=v==score(p)[k]
    assert runs==set(gold) and len(runs)==8
    controls=[
      extract_text('Unit 3C\nJuly balance: $12.34\nAugust rent: $56.78')==[('3C',1234,5678)],
      extract_text('Unit|Tenant|July balance|August rent|Total\n3C|A|$12.34|$56.78|$69.12')==[('3C',1234,5678)],
      extract_text('3C: July balance $12.34; August monthly rent $56.78')==[('3C',1234,5678)],
      extract_text('Unit 3C\nJuly balance: $12.34\nJuly balance: $20.00\nAugust rent: $56.78')==[],
      extract_text('Unit 3C\nIf July balance is $12.34\nAugust rent: $56.78')==[],
      extract_text('July balance: $12.34\nAugust rent: $56.78')==[],
      extract_text('Unit 3C\nJuly balance: $12.34\nAugust rent: $12.34')==[('3C',1234,1234)],
      extract_text('Unit 3C\nJuly balance: $12.34\nJuly balance: $12.34\nAugust rent: $56.78')==[('3C',1234,5678)]]
    results={}
    for k,s in stats.items():
        n=s['tp']+s['wrong'];results[k]=dict(s,precision=s['tp']/n if n else None,recall=s['tp']/s['gold'] if s['gold'] else None)
    c=results['role_binding'];gates={'support':c['gold']>=10,'precision':c['precision'] is not None and c['precision']>=.95,'recall':c['recall'] is not None and c['recall']>=.8,'zero_wrong':c['wrong']==0,'controls':all(controls)}
    out={'gates':gates,'gate_pass':all(gates.values()),'stats':results,'direct_markers':direct,'visible_id_markers':visible,'rule_checks':dict(rulechecks),'controls_passed':sum(controls),'component_time_s':dict(timing),'wall_s':time.perf_counter()-begin,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (P/'audit.json').write_text(json.dumps(out,indent=2)+'\n');(P/'receipts.json').write_text(json.dumps(rc,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
