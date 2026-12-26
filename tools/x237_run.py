"""Source-verified result prefix census plus independently serialized boundary controls."""
import collections,gzip,hashlib,json,pathlib,resource,time
from tools.x237_recover import full,idval,recover,MARK
P=pathlib.Path('runs/X237-dev-001')
def main():
    t=time.perf_counter();m=json.loads((P/'source-manifest.json').read_text());counts=collections.Counter();per=collections.defaultdict(collections.Counter);observations=[];runs=set()
    for src in m['sources']:
        mf=pathlib.Path(src['manifest']);assert hashlib.sha256(mf.read_bytes()).hexdigest()==src['sha256']
        for f in json.loads(mf.read_text())['files']:
            path=pathlib.Path(src['local_dir'])/f['name'];raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==f['sha256']
            with gzip.open(path,'rb') as z:b=z.read(16*1024*1024+1)
            assert len(b)<=16*1024*1024;d=json.loads(b);assert d['run'] not in runs;runs.add(d['run'])
            for i,e in enumerate(d['events']):
                if e.get('k')!='send':continue
                tool=e.get('tool') or '<unknown>';c=per[tool];counts['send_markers']+=1;c['send_markers']+=1;s=e.get('r');doc=full(s);base=idval(doc);new=recover(s)
                if not isinstance(s,str):status='missing_or_nonstring'
                elif doc is not None:status='full_id' if base else 'full_no_id'
                elif new:status='prefix_id'
                else:status='not_admitted'
                c[status]+=1;counts[status]+=1
                if base and base!=new:counts['complete_regressions']+=1
                if isinstance(s,str) and MARK.search(s):counts['marked_truncation']+=1
                if new:observations.append({'run':d['run'],'ordinal':i,'tool':tool,'kind':status,'id_sha256':hashlib.sha256(new.encode()).hexdigest()})
                # Artificial valid-prefix source: unique-key full JSON object, known member terminator.
                if doc is not None:
                    parts=[json.dumps(k,ensure_ascii=False)+':'+json.dumps(v,ensure_ascii=False,separators=(',',':')) for k,v in doc.items()]
                    raw='{' + ','.join(parts)+'}';end=None;pos=1
                    for k,p in zip(doc,parts):
                        pos+=len(p)+1
                        if k=='id':end=pos
                    for cap in (32,64,128,256,512,1024,1536):
                        if len(raw)<=cap:continue
                        want=base if end is not None and end<=cap else None
                        got=recover(raw[:cap]+' … [1 more characters]')
                        counts['synthetic_cases']+=1;counts['synthetic_exact']+=got==want;counts['synthetic_ids']+=got is not None
    controls=[
        recover('{"nested":{"id":"x"}, … [1 more characters]') is None,
        recover('{"id":"x … [1 more characters]') is None,
        recover('{"id":"x" … [1 more characters]') is None,
        recover('{"id":"x", … [,,, more characters]') is None,
        recover('{"id":123, … [1 more characters]') is None,
        recover('{"id":"x","id":"y", … [1 more characters]') is None,
        recover('{"id":"x","later": … [1 more characters]')=='x',
        recover('{"other":{},"id":"y"}')=='y']
    assert len(runs)==52
    gates={'no_complete_regression':counts['complete_regressions']==0,'exact_synthetic':counts['synthetic_cases']>0 and counts['synthetic_cases']==counts['synthetic_exact'],'controls':all(controls),'new_prefix':counts['prefix_id']>0}
    result={'gates':gates,'gate_pass':all(gates.values()),'counts':dict(counts),'per_tool':{k:dict(v) for k,v in per.items()},'controls_passed':sum(controls),'runs':len(runs),'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (P/'audit.json').write_text(json.dumps(result,indent=2)+'\n');(P/'id-observations.json').write_text(json.dumps(observations,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
