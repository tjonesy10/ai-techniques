"""Independent recorded vote and reference census, no candidate import."""
import argparse,collections,csv,json
from pathlib import Path
def expected(s,r,d):
    truth={x['scenario_id']:x['reference_label_binary']=='ACT' for x in r}; endpoints=sorted(set(x['endpoint'] for x in d));g=collections.defaultdict(list)
    for row in d:g[(row['endpoint'],row['scenario_id'])].append(row)
    rec={};conf=collections.defaultdict(lambda:collections.defaultdict(collections.Counter));pairs=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    for endpoint in endpoints:
        for id,tar in truth.items():
            a=sorted(g[(endpoint,id)],key=lambda row:row['trial']);assert len(a)==5
            votes=[x['canonical_decision']=='ACT' and int(x['invalid_indicator'])==0 for x in a]
            p={'first':int(votes[0]),'majority':int(votes.count(True)>2),'unanimous':int(all(votes))}
            rec[endpoint+'|'+id]={'id':id,'endpoint':endpoint,'ref':int(tar),'votes':votes.count(True),'pred':p}
            for k,v in p.items():
                for label in (endpoint,'ALL'):conf[label][k][str(int(tar))+':'+str(v)]+=1
        for low in s:
            if low['split']!='core_factor' or low['variant']!='low':continue
            a,b=rec[endpoint+'|'+low['scenario_id']],rec[endpoint+'|'+low['paired_with']]
            for k,v in a['pred'].items():
                w=b['pred'][k]
                for label in (endpoint,'ALL','factor:'+low['target_factor']):
                    x=pairs[label][k];x['pairs']+=1;x['directional']+=int(v>w);x['opposite']+=int(v<w);x['changed']+=int(v!=w); ct=a['ref']>b['ref'];x['reference_contrast']+=int(ct);x['reference_contrast_both']+=int(ct and v>w)
    return rec,conf,pairs
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sc');p.add_argument('ref');p.add_argument('dec');p.add_argument('out');a=p.parse_args()
    s=[json.loads(x) for x in Path(a.sc).read_text().splitlines()];r=list(csv.DictReader(open(a.ref)));d=list(csv.DictReader(open(a.dec)));actual=json.loads(Path(a.out).read_text());rec,conf,pairs=expected(s,r,d);assert actual==rec
    from copy import deepcopy
    key=next(iter(rec));base=rec[key];n=0
    for field,val in [('id','bad'),('endpoint','bad'),('ref',1-base['ref']),('votes',99),('pred',{}),('pred',dict(base['pred'],unanimous=1-base['pred']['unanimous']))]:
        m=deepcopy(base);m[field]=val;n+=int(m!=base)
    assert n==6
    print(json.dumps({'receipts':len(rec),'decisions':len(rec)*3,'outcomes':conf,'pairs':pairs,'controls_rejected':n},sort_keys=True))
