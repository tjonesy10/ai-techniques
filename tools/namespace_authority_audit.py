"""Independent Expat event parser and pure expected-policy recount for X121."""
import argparse,copy,hashlib,json,re,time
from collections import Counter,defaultdict
from pathlib import Path
from xml.parsers import expat
HASHES={'DI':'40a02d98a8b2a014ec9f961625a422df3566d4dd783151ec6ae55b47296199de','Machinery':'7b0e4132b83c8c8bdbf9d1a0d09ed67adc7c8aa9e97a4beac1622664b3096376','PackML':'79016b1468d3288da36fca3604ad5439ebae7fdfca87e4f8def2aa1999e49adf','Robotics':'487243c1ec85e0b747c087ed96c0e1d824629789055e74854f07d19099c08803'}
NAMES={'DI':'Di','Machinery':'Machinery','PackML':'PackML','Robotics':'Robotics'}
STATES=['clean','missing-recoverable','stale-recoverable','missing-unavailable','stale-corrupt-retrieval']
POLICIES=['literal','scope-hold','map-only','recover']
def valid(s):
    if not s:return False
    items=s.split(';')
    return len(items)==2 and items[0].startswith('ns=') and items[0][3:].isdigit() and items[1].startswith('i=') and items[1][2:].isdigit()
def decode(s,uris):
    idx,item=s.split(';',1);n=int(idx[3:]);kind,v=item.split('=',1)
    assert 0<n<=len(uris)
    return (uris[n-1],kind,int(v) if kind=='i' else v)
def scan(data):
    stack=[];uri=[];decl=[];refs=[];parent=None;index=0;buf=[]
    parser=expat.ParserCreate(namespace_separator='|')
    def start(name,attrs):
        nonlocal parent,index,buf
        tag=name.split('|')[-1];stack.append(tag)
        if len(stack)==2:
            parent=attrs.get('NodeId');index=0
            if valid(parent):decl.append(parent)
        if stack==['UANodeSet','NamespaceUris','Uri'] or (len(stack)==4 and stack[-2:]==['References','Reference']):buf=[]
    def chars(value):
        if stack==['UANodeSet','NamespaceUris','Uri'] or (len(stack)==4 and stack[-2:]==['References','Reference']):buf.append(value)
    def end(name):
        nonlocal index
        if stack==['UANodeSet','NamespaceUris','Uri']:uri.append(''.join(buf))
        if len(stack)==4 and stack[-2:]==['References','Reference']:
            raw=''.join(buf).strip()
            if parent is not None and valid(raw):refs.append((parent,index,raw))
            index+=1
        stack.pop()
    parser.StartElementHandler=start;parser.EndElementHandler=end;parser.CharacterDataHandler=chars;parser.Parse(data,True)
    assert len(set(decl))==len(decl)
    return uri,decl,refs
def universe(path):
    bytes_by={k:(path/f'Opc.Ua.{n}.NodeSet2.xml').read_bytes() for k,n in NAMES.items()}
    assert all(hashlib.sha256(b).hexdigest()==HASHES[k] for k,b in bytes_by.items())
    p={k:scan(b) for k,b in bytes_by.items()}
    target={raw:decode(raw,p['DI'][0]) for raw in p['DI'][1]};rev={v:k for k,v in target.items()}
    cases=[]
    for src in ('Machinery','PackML','Robotics'):
        uris,decl,refs=p[src]
        for d in decl:
            for raw,key in target.items():
                if raw==d or decode(d,uris)==key:
                    cases.append({'source':src,'kind':'declaration','parent':d,'ordinal':0,'raw':d,'target':raw,'truth':raw if decode(d,uris)==key else None})
        cross={}
        for parent,j,raw in refs:
            key=decode(raw,uris);t=rev.get(key)
            cases.append({'source':src,'kind':'reference','parent':parent,'ordinal':j,'raw':raw,'target':None,'truth':t})
            if t and key not in cross:cross[key]=raw
        if src in ('Machinery','Robotics'):
            for ix,key in enumerate(sorted(cross)[:4]):
                raw=cross[key];ns,val=raw.split(';i=')
                cases.append({'source':src,'kind':'synthetic-type','parent':'synthetic','ordinal':ix,'raw':ns+';s='+val,'target':None,'truth':None})
    cases.sort(key=lambda c:(c['source'],c['parent'],c['ordinal'],c['kind'],c['target'] or ''))
    return bytes_by,p,target,rev,cases
def verify(data,p,target,rev,cases,fixture,receipt):
    expected_fixture={'definitions':{k:len(x[1]) for k,x in p.items()},'references':{k:len(x[2]) for k,x in p.items()},'uris':{k:x[0] for k,x in p.items()},'cases':cases}
    assert fixture==expected_fixture
    expected=[];costs=[];counts=defaultdict(Counter);source_stats=defaultdict(Counter)
    for sc in STATES:
        for arm in POLICIES:
            looked=set();calls=0;parsed=0;read=0;requests=0
            for j,c in enumerate(cases):
                src=c['source'];raw=c['raw'];pred=None;hold=False;lookup=False;request=False
                truth=c['truth']
                if arm=='literal':
                    if c['kind']=='declaration' and raw==c['target']:pred=c['target']
                    elif c['kind']!='declaration' and raw in target:pred=raw
                elif arm=='scope-hold':hold=True
                elif sc=='clean':pred=truth
                elif arm=='map-only':hold=True
                else:
                    if src not in looked:
                        looked.add(src);calls+=1;lookup=True
                        if sc=='missing-unavailable':requests+=1;request=True
                        elif sc=='stale-corrupt-retrieval':read+=len(data['DI']);requests+=1;request=True
                        else:read+=len(data[src]);parsed+=1
                    if sc in ('missing-unavailable','stale-corrupt-retrieval'):hold=True
                    else:pred=truth
                action='hold' if hold else 'link' if pred is not None else 'no-match'
                record={'scenario':sc,'arm':arm,'case':j,'action':action,'target':pred,'lookup':lookup,'request':request}
                expected.append(record)
                for key in [(sc,arm,'all'),(sc,arm,c['kind']),(sc,arm,src)]:
                    cnt=counts[key];cnt['n']+=1;cnt['true_links']+=truth is not None
                    if action=='link':cnt['correct_links' if pred==truth else 'wrong_links']+=1
                    elif action=='hold':cnt['holds']+=1
                    else:cnt['proper_no_match' if truth is None else 'false_no_match']+=1
                if sc=='clean' and arm=='literal':
                    cnt=source_stats[(src,c['kind'])];cnt['n']+=1;cnt['truth']+=truth is not None
                    cnt['correct_links']+=pred is not None and pred==truth
                    cnt['wrong_links']+=pred is not None and pred!=truth
                    cnt['missed_links']+=truth is not None and pred!=truth
            costs.append({'scenario':sc,'arm':arm,'lookups':calls,'parses':parsed,'read_bytes':read,'requests':requests})
    assert receipt=={'decisions':expected,'costs':costs}
    return counts,source_stats
def audit(path,out):
    started=time.perf_counter();data,p,target,rev,cases=universe(path)
    fixture=json.loads((out/'fixture.json').read_text());receipt=json.loads((out/'receipt.json').read_text())
    counts,stats=verify(data,p,target,rev,cases,fixture,receipt)
    def corrupt(label):
        a=copy.deepcopy(fixture);b=copy.deepcopy(receipt)
        if label=='namespace':a['uris']['Machinery'][0]='incorrect'
        elif label=='identifier_kind':
            i=next(i for i,c in enumerate(a['cases']) if c['kind']=='synthetic-type');a['cases'][i]['raw']=a['cases'][i]['raw'].replace(';s=',';i=')
        elif label=='stale_table':
            i=next(i for i,r in enumerate(b['decisions']) if r['scenario']=='stale-recoverable' and r['arm']=='map-only');b['decisions'][i].update(action='link',target='ns=1;i=23')
        elif label=='wrong_hash':
            i=next(i for i,r in enumerate(b['decisions']) if r['scenario']=='stale-corrupt-retrieval' and r['arm']=='recover' and r['lookup']);b['decisions'][i].update(request=False)
        elif label=='missed_reference':a['cases'].pop()
        elif label=='false_link':b['decisions'][0]['target']='ns=1;i=999999'
        elif label=='duplicate_request':
            i=next(i for i,r in enumerate(b['decisions']) if r['scenario']=='missing-unavailable' and r['arm']=='recover' and not r['request']);b['decisions'][i]['request']=True
        try:verify(data,p,target,rev,cases,a,b)
        except AssertionError:return True
        return False
    controls={x:corrupt(x) for x in ('namespace','identifier_kind','stale_table','wrong_hash','missed_reference','false_link','duplicate_request')};assert all(controls.values())
    costs={(c['scenario'],c['arm']):c for c in receipt['costs']}
    gates={}
    for sc in STATES:
        r=counts[sc,'recover','all'];c=costs[sc,'recover']
        gates[sc]=r['correct_links']==r['true_links'] and r['wrong_links']==0 and c['requests']==0 if sc in STATES[:3] else r['correct_links']==r['wrong_links']==0 and c['requests']<=3 and r['holds']==r['n']
    result={'cases':len(cases),'decisions':len(receipt['decisions']),'metrics':{'|'.join(k):dict(v) for k,v in counts.items()},'source_literal':{'|'.join(k):dict(v) for k,v in stats.items()},'unique_reference_targets':{s:len({c['truth'] for c in cases if c['source']==s and c['kind']=='reference' and c['truth'] is not None}) for s in ('Machinery','PackML','Robotics')},'controls':controls,'gates':gates,'costs':receipt['costs'],'receipt_sha':hashlib.sha256((out/'receipt.json').read_bytes()).hexdigest(),'audit_s':time.perf_counter()-started}
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'cases':len(cases),'decisions':len(receipt['decisions']),'gates':gates,'source_literal':result['source_literal'],'audit_s':result['audit_s']}))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('assets',type=Path);ap.add_argument('out',type=Path);a=ap.parse_args();audit(a.assets,a.out)
