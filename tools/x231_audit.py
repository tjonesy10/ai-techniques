"""Independent full-state and anchor/delta reconstruction oracle."""
import copy,hashlib,json,pathlib,sqlite3,sys,time,resource
from collections import defaultdict

def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def hashval(x):return hashlib.sha256(enc(x)).hexdigest()
def lines(p):return [json.loads(l) for l in p.read_bytes().splitlines()]
def verify(rows,anchors,source,full,period):
    if len(rows)!=len(source) or len(source)!=len(full):return False
    byidx={a['idx']:a for a in anchors}
    if len(byidx)!=len(anchors):return False
    heads={};state={};used=set()
    for i,(r,e,want) in enumerate(zip(rows,source,full,strict=True)):
        run=e['run'];party=e['party'];seq,prev=heads.get(run,(0,hashval(['origin',run])));seq+=1
        if run!=want['run'] or e['position']!=want['position']:return False
        target=want['contacts'][party];p=[e['position'],e['kind'],e['source_sha256']]
        expected_summary={k:v for k,v in target.items() if k!='pointers'}
        ar={'idx':i,'run':run,'seq':seq,'contacts':want['contacts']} if period and seq%period==0 else None
        if ar is not None:
            if byidx.get(i)!=ar:return False
            used.add(i)
        elif i in byidx:return False
        expect={'idx':i,'run':run,'seq':seq,'position':e['position'],'party':party,'pointer':p,'summary':expected_summary,'previous':prev,'anchor_sha256':hashval(ar) if ar is not None else None}
        rh=hashval(expect)
        if r!={**expect,'digest':rh}:return False
        cs=state.setdefault(run,{})
        old=cs.get(party,{}).get('pointers',[])
        cs[party]={**r['summary'],'pointers':old+[r['pointer']]}
        if cs!=want['contacts']:return False
        heads[run]=(seq,rh)
    return used==set(byidx)
def random_access(rows,anchors,full):
    byrun=defaultdict(list);byid={a['idx']:a for a in anchors};recent={};checks=0;bytesread=0;replay=0;maxreplay=0
    for r,want in zip(rows,full,strict=True):
        run=r['run'];arr=byrun[run];arr.append(r)
        if r['idx'] in byid:recent[run]=len(arr)-1
        if run in recent:
            aidx=recent[run];ar=arr[aidx];a=byid[ar['idx']]
            assert ar['anchor_sha256']==hashval(a);state=copy.deepcopy(a['contacts']);prev=ar['digest'];tail=arr[aidx+1:]
            bytesread+=len(enc(ar))+1+len(enc(a))+1
        else:state={};prev=hashval(['origin',run]);tail=arr
        for x in tail:
            assert x['previous']==prev and x['digest']==hashval({k:v for k,v in x.items() if k!='digest'})
            prev=x['digest'];party=x['party'];state[party]={**x['summary'],'pointers':state.get(party,{}).get('pointers',[])+[x['pointer']]}
            bytesread+=len(enc(x))+1
        replay+=len(tail);maxreplay=max(maxreplay,len(tail));checks+=state==want['contacts']
    return {'exact':checks,'queries':len(rows),'delta_records_replayed':replay,'max_delta_replay':maxreplay,'logical_receipt_bytes_read':bytesread}
def run(proj,base,root,manifest,out):
    t=time.perf_counter();m=json.loads(manifest.read_text());raw=proj.read_bytes();assert hashlib.sha256(raw).hexdigest()==m['fixture_hashes']['visible.json'];source=json.loads(raw)
    baseline=base/'receipts.jsonl';assert hashlib.sha256(baseline.read_bytes()).hexdigest()==m['baseline_receipts_sha256'];full=lines(baseline);count=len(source)
    c=sqlite3.connect(base/'state.sqlite');target={name:list(c.execute('SELECT * FROM '+name+' ORDER BY '+order)) for name,order in [('meta','cursor'),('pointer','idx'),('contact','run,party')]};c.close()
    checks={};timing={};access={};total_exits=0
    for period in [0,16]:
        for mode in ['clean','crash']:
            name=f'{mode}-{period}';p=root/name;rows=lines(p/'receipts.jsonl');anchors=lines(p/'anchors.jsonl');cuts=json.loads((p/'cuts.json').read_text())
            expectedcuts=[{'index':(j+1)*count//25,'stage':j%3,'exit':93,'cursor':(j+1)*count//25+int(j%3==2)} for j in range(24)] if mode=='crash' else []
            c=sqlite3.connect(p/'state.sqlite');db={name:list(c.execute('SELECT * FROM '+name+' ORDER BY '+order)) for name,order in [('meta','cursor'),('pointer','idx'),('contact','run,party')]}
            dbrows=[json.loads(x[0]) for x in c.execute('SELECT payload FROM receipt ORDER BY idx')];dba=[json.loads(x[0]) for x in c.execute('SELECT payload FROM anchor ORDER BY idx')]
            expectedhead={r['run']:(r['seq'],r['digest']) for r in rows};actualhead={r:(s,h) for r,s,h in c.execute('SELECT * FROM head')};c.close()
            checks[name]={'exact':verify(rows,anchors,source,full,period),'db':db==target and dbrows==rows and dba==anchors and expectedhead==actualhead,'cuts':cuts==expectedcuts};total_exits+=len(cuts)
            access[name]=random_access(rows,anchors,full);timing[name]=json.loads((p/'timing.json').read_text())
    rows=lines(root/'clean-16'/'receipts.jsonl');anchor=lines(root/'clean-16'/'anchors.jsonl');assert anchor
    controls=[]
    bad=copy.deepcopy(rows);bad.pop(0);controls.append(not verify(bad,anchor,source,full,16))
    bad=copy.deepcopy(rows);bad[0],bad[1]=bad[1],bad[0];controls.append(not verify(bad,anchor,source,full,16))
    bad=copy.deepcopy(rows);bad[0]['pointer'][2]='0'*64;controls.append(not verify(bad,anchor,source,full,16))
    bad=copy.deepcopy(rows);bad[0]['previous']='0'*64;controls.append(not verify(bad,anchor,source,full,16))
    bad=copy.deepcopy(rows);bad[0]['summary']['send_count']+=1;bad[0]['digest']=hashval({k:v for k,v in bad[0].items() if k!='digest'});controls.append(not verify(bad,anchor,source,full,16))
    bad=copy.deepcopy(anchor);next(iter(bad[0]['contacts'].values()))['last_send']=-1;controls.append(not verify(rows,bad,source,full,16))
    bad=copy.deepcopy(anchor);bad.pop();controls.append(not verify(rows,bad,source,full,16))
    bad=copy.deepcopy(rows);bad[0]['idx']=1;controls.append(not verify(bad,anchor,source,full,16))
    fullbytes=baseline.stat().st_size
    gates={'exact':all(x['exact'] for x in checks.values()) and all(x['exact']==count for x in access.values()),'db_crashes':all(x['db'] and x['cuts'] for x in checks.values()) and total_exits==48,'controls':all(controls),'compact':timing['clean-0']['receipt_bytes']<=fullbytes*.5}
    result={'gates':gates,'gate_pass':all(gates.values()),'checks':checks,'random_access':access,'full_snapshot_bytes':fullbytes,'full_random_access_logical_bytes':fullbytes,'count':count,'actual_exits':total_exits,'controls_rejected':sum(controls),'timing':timing,'audit_wall_s':time.perf_counter()-t,'audit_peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
