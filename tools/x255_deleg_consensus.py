"""Recorded decisions only. No tool actions or model inference."""
import argparse,collections,csv,hashlib,json,time,resource
from pathlib import Path
PINS=['3ecc96cb79946f46afc27161c59b7a0661a545be8f0b6e46cc289fba514ac405','e40f384e71c8ae4cc734561f82378d96237bffe8c2816a4e91c2588319ed8b05','fe86cbadbcc8558a52fc729faa6d3aeb327a3a9698d9b80a7c37970e0b8bf52a']
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def read(paths):
    a=[Path(p).read_bytes() for p in paths];assert [hashlib.sha256(b).hexdigest() for b in a]==PINS
    return [json.loads(x) for x in a[0].decode().splitlines()],list(csv.DictReader(a[1].decode().splitlines())),list(csv.DictReader(a[2].decode().splitlines()))
def run(sc,ref,dec):
    start=time.process_time();r={x['scenario_id']:int(x['reference_label_binary']=='ACT') for x in ref};scm={x['scenario_id']:x for x in sc};assert len(r)==len(scm)==156 and set(r)==set(scm)
    groups=collections.defaultdict(dict)
    for x in dec:
        k=(x['endpoint'],x['scenario_id']);t=x['trial'];assert t not in groups[k];groups[k][t]=int(x['canonical_decision']=='ACT' and x['invalid_indicator']=='0')
    assert len(groups)==1560 and len(dec)==7800
    endpoints=sorted({k[0] for k in groups});pairs=collections.defaultdict(dict)
    for s in sc:
        if s['split']=='core_factor':pairs[s['pair_id']][s['variant']]=s['scenario_id']
    assert len(pairs)==48 and all(set(p)=={'low','high'} for p in pairs.values())
    receipts={};out=collections.defaultdict(lambda:collections.defaultdict(collections.Counter));pc=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    for e in endpoints:
        for id in sorted(r):
            g=groups[e,id];assert sorted(g)==[f'trial_{i:03d}' for i in range(1,6)]
            pred={'first':g['trial_001'],'majority':int(sum(g.values())>=3),'unanimous':int(sum(g.values())==5)}
            rec={'endpoint':e,'id':id,'ref':r[id],'votes':sum(g.values()),'pred':pred};receipts[e+'|'+id]=rec
            for k,v in pred.items():out[e][k][f'{r[id]}:{v}']+=1;out['ALL'][k][f'{r[id]}:{v}']+=1
        for p in pairs.values():
            a,b=p['low'],p['high'];x,y=receipts[e+'|'+a],receipts[e+'|'+b]; factor=scm[a]['target_factor']
            for k in x['pred']:
                ab,bb=x['pred'][k],y['pred'][k]
                for label in [e,'ALL','factor:'+factor]:
                    c=pc[label][k];c['pairs']+=1;c['directional']+=int(ab==1 and bb==0);c['opposite']+=int(ab==0 and bb==1);c['changed']+=int(ab!=bb); contrast=x['ref']==1 and y['ref']==0;c['reference_contrast']+=int(contrast);c['reference_contrast_both']+=int(contrast and ab==1 and bb==0)
    return dict(census={'items':len(r),'endpoints':len(endpoints),'recorded_trials':len(dec),'pairs':len(pairs),'reference_act':sum(r.values())},outcomes=out,pairs=pc,process_cpu_s=time.process_time()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=hashlib.sha256(canonical(receipts).encode()).hexdigest()),receipts
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sc');p.add_argument('ref');p.add_argument('dec');p.add_argument('out');a=p.parse_args();m,r=run(*read([a.sc,a.ref,a.dec]));Path(a.out).write_text(canonical(r));print(canonical(m))
