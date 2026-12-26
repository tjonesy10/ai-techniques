"""X121 offline namespace receipt experiment. Does not connect to OPC systems."""
import argparse,hashlib,json,re,resource,time
from pathlib import Path
from collections import Counter
import xml.etree.ElementTree as ET
FILES={
'DI':('Opc.Ua.Di.NodeSet2.xml','40a02d98a8b2a014ec9f961625a422df3566d4dd783151ec6ae55b47296199de'),
'Machinery':('Opc.Ua.Machinery.NodeSet2.xml','7b0e4132b83c8c8bdbf9d1a0d09ed67adc7c8aa9e97a4beac1622664b3096376'),
'PackML':('Opc.Ua.PackML.NodeSet2.xml','79016b1468d3288da36fca3604ad5439ebae7fdfca87e4f8def2aa1999e49adf'),
'Robotics':('Opc.Ua.Robotics.NodeSet2.xml','487243c1ec85e0b747c087ed96c0e1d824629789055e74854f07d19099c08803')}
NS='{http://opcfoundation.org/UA/2011/03/UANodeSet.xsd}'
SCENARIOS=('clean','missing-recoverable','stale-recoverable','missing-unavailable','stale-corrupt-retrieval')
ARMS=('literal','scope-hold','map-only','recover')
def digest(b):return hashlib.sha256(b).hexdigest()
def numeric(s):return bool(s and re.fullmatch(r'ns=\d+;i=\d+',s))
def canonical(raw,uris):
    m=re.fullmatch(r'ns=(\d+);([is])=(.*)',raw)
    if not m:return None
    n=int(m[1]);k=m[2];v=m[3]
    if n<1 or n>len(uris) or k=='i' and not v.isdigit():return None
    return (uris[n-1],k,int(v) if k=='i' else v)
def parse(data):
    root=ET.fromstring(data)
    uris=tuple(x.text for x in root.findall(NS+'NamespaceUris/'+NS+'Uri'))
    assert len(uris)==len(set(uris)) and all(uris)
    defs={};refs=[]
    for n in root:
        raw=n.get('NodeId')
        if numeric(raw):
            k=canonical(raw,uris);assert k and raw not in defs
            defs[raw]={'canonical':k,'browse':n.get('BrowseName')}
        if raw is None:continue
        for j,r in enumerate(n.findall(NS+'References/'+NS+'Reference')):
            ref=(r.text or '').strip()
            if numeric(ref):refs.append((raw,j,ref))
    return {'uris':uris,'defs':defs,'refs':refs}
def fixture(assets):
    data={k:(assets/f).read_bytes() for k,(f,h) in FILES.items()}
    assert all(digest(v)==FILES[k][1] for k,v in data.items())
    p={k:parse(v) for k,v in data.items()}
    target=p['DI']['defs'];bykey={x['canonical']:r for r,x in target.items()};assert len(bykey)==len(target)
    cases=[]
    for source in FILES:
        if source=='DI':continue
        d=p[source]
        for raw,x in sorted(d['defs'].items()):
            targets={r for r in (raw if raw in target else None,bykey.get(x['canonical'])) if r is not None}
            for t in sorted(targets):
                cases.append({'source':source,'kind':'declaration','parent':raw,'ordinal':0,'raw':raw,'target':t,'truth':t if x['canonical']==target[t]['canonical'] else None})
        cross=[]
        for parent,j,raw in d['refs']:
            key=canonical(raw,d['uris']);t=bykey.get(key)
            cases.append({'source':source,'kind':'reference','parent':parent,'ordinal':j,'raw':raw,'target':None,'truth':t})
            if t:cross.append((key,raw,t))
        if source in ('Machinery','Robotics'):
            chosen={}
            for key,raw,t in cross:chosen.setdefault(key,(raw,t))
            for ix,key in enumerate(sorted(chosen)[:4]):
                raw,t=chosen[key]
                cases.append({'source':source,'kind':'synthetic-type','parent':'synthetic','ordinal':ix,'raw':raw.replace(';i=',';s=',1),'target':None,'truth':None})
    cases.sort(key=lambda r:(r['source'],r['parent'],r['ordinal'],r['kind'],r['target'] or ''))
    return data,p,target,bykey,cases
def run(assets,out):
    started=time.perf_counter();data,p,target,bykey,cases=fixture(assets);fixture_s=time.perf_counter()-started
    definition_counts={k:len(v['defs']) for k,v in p.items()};reference_counts={k:len(v['refs']) for k,v in p.items()}
    receipts=[];costs=[];durations=[]
    for scenario in SCENARIOS:
        for arm in ARMS:
            st=time.perf_counter();cache={};attempted=set();asked=set();counts=Counter()
            if scenario=='clean':cache={k:(FILES[k][1],p[k]['uris']) for k in FILES if k!='DI'}
            elif scenario.startswith('stale'):cache={k:(FILES['DI'][1],p['DI']['uris']) for k in FILES if k!='DI'}
            for i,c in enumerate(cases):
                source=c['source'];raw=c['raw'];target_raw=c['target'];proposal=None;action='no-match';lookup=False;request=False
                if arm=='literal':
                    proposal=(target_raw if raw==target_raw else None) if c['kind']=='declaration' else (raw if raw in target else None)
                elif arm=='scope-hold':action='hold'
                else:
                    receipt=cache.get(source)
                    if receipt is None or receipt[0]!=FILES[source][1]:
                        if arm=='recover' and source not in attempted:
                            attempted.add(source);lookup=True;counts['lookups']+=1
                            retrieved=None if scenario=='missing-unavailable' else data['DI'] if scenario=='stale-corrupt-retrieval' else data[source]
                            if retrieved is not None:
                                counts['read_bytes']+=len(retrieved)
                                if digest(retrieved)==FILES[source][1]:
                                    counts['parses']+=1;receipt=(FILES[source][1],parse(retrieved)['uris']);cache[source]=receipt
                            if receipt is None or receipt[0]!=FILES[source][1]:
                                asked.add(source);request=True;counts['requests']+=1
                        if receipt is None or receipt[0]!=FILES[source][1]:action='hold'
                    if action!='hold':
                        key=canonical(raw,receipt[1])
                        proposal=(target_raw if key==target[target_raw]['canonical'] else None) if c['kind']=='declaration' else bykey.get(key)
                if proposal is not None:action='link'
                receipts.append({'scenario':scenario,'arm':arm,'case':i,'action':action,'target':proposal,'lookup':lookup,'request':request})
            costs.append({'scenario':scenario,'arm':arm,'lookups':counts['lookups'],'parses':counts['parses'],'read_bytes':counts['read_bytes'],'requests':counts['requests']})
            durations.append({'scenario':scenario,'arm':arm,'seconds':time.perf_counter()-st})
    out.mkdir(exist_ok=True,parents=True)
    (out/'fixture.json').write_text(json.dumps({'definitions':definition_counts,'references':reference_counts,'uris':{k:v['uris'] for k,v in p.items()},'cases':cases},separators=(',',':'))+'\n')
    (out/'receipt.json').write_text(json.dumps({'decisions':receipts,'costs':costs},separators=(',',':'))+'\n')
    (out/'timing.json').write_text(json.dumps({'fixture_s':fixture_s,'durations':durations,'elapsed_s':time.perf_counter()-started,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
    print('cases',len(cases),'decisions',len(receipts),'definitions',definition_counts,flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('assets',type=Path);a.add_argument('out',type=Path);p=a.parse_args();run(p.assets,p.out)
