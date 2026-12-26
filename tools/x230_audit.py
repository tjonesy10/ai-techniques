"""Independent raw-source prefix census and durable output verification."""
import collections,copy,gzip,hashlib,json,pathlib,resource,sqlite3,sys,time

def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()
def digest(e):return hashlib.sha256(encode(e)).hexdigest()
def project(e,i,run):
    if e.get('k') not in ('msg','send') or e.get('before'):return None
    p=e.get('who','') if e['k']=='msg' else e.get('to','')
    return {'run':run,'position':i,'kind':e['k'],'party':p if isinstance(p,str) else '', 'time':e['t'],'tool':e.get('tool',''),'source_sha256':digest(e)}
def prefix(raw,start,end,run):
    by=collections.defaultdict(list)
    for i in range(start,end+1):
        r=project(raw[i],i,run)
        if r is not None:by[r['party']].append(r)
    out={}
    for party,items in by.items():
        s=[i['position'] for i in items if i['kind']=='send'];r=[i['position'] for i in items if i['kind']=='msg']
        out[party]={'send_count':len(s),'inbound_count':len(r),'first_send':s[0] if s else None,'last_send':s[-1] if s else None,'first_inbound':r[0] if r else None,'last_inbound':r[-1] if r else None,'outbound_after_inbound':bool(s and (not r or s[-1]>r[-1])),'pointers':[[i['position'],i['kind'],i['source_sha256']] for i in items]}
    return out
def check_snapshot(got,want):return got==want
def run(source,manifest,root,out):
    t=time.perf_counter();m=json.loads(manifest.read_text());stats={};scans=0;ptrs=[];receipts=[];latest_exact=latest_status=latest_total=0;final={}
    for f in m['files']:
        p=source/f['name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
        with gzip.open(p,'rb') as z:raw=z.read(16*1024*1024+1)
        assert len(raw)<=16*1024*1024
        d=json.loads(raw);run=d['run'];events=d['events'];start=next(i for i,e in enumerate(events) if e['k']=='prompt' and e.get('first'));cnt=collections.Counter()
        for i in range(start,len(events)):
            e=project(events[i],i,run)
            if e is None:continue
            ptrs.append(e);cnt[e['kind']]+=1;cnt['unknown']+=not e['party'];scans+=i-start+1
            cs=prefix(events,start,i,run);receipts.append({'run':run,'position':i,'contacts':cs});final[run]=cs
            # A latest-only index can tell contact direction, but cannot recover all history.
            last_only={p:x['pointers'][-1:] for p,x in cs.items()}
            latest_exact+=all(last_only[p]==x['pointers'] for p,x in cs.items())
            latest_status+=all((last_only[p][0][1]=='send')==x['outbound_after_inbound'] for p,x in cs.items());latest_total+=1
        stats[run]=dict(cnt)
    count=len(ptrs);checks={};canonical=encode(ptrs)+b'\n'
    assert hashlib.sha256(canonical).hexdigest()==m['fixture_hashes']['visible.json'] and count==m['projected_count']
    for mode in ['clean','crash']:
        p=root/mode;actual=[json.loads(l) for l in (p/'receipts.jsonl').read_bytes().splitlines()]
        c=sqlite3.connect(p/'state.sqlite')
        got_ptr=[json.loads(r[0]) for r in c.execute('SELECT row FROM pointer ORDER BY idx')]
        got_receipts=[json.loads(r[0]) for r in c.execute('SELECT payload FROM receipt ORDER BY idx')]
        target=[]
        for r,cs in sorted(final.items()):
            for party,x in sorted(cs.items()):
                target.append((r,party,x['send_count'],x['inbound_count'],x['first_send'],x['last_send'],x['first_inbound'],x['last_inbound']))
        contacts=list(c.execute('SELECT * FROM contact ORDER BY run,party'))
        metadata=c.execute('SELECT * FROM meta').fetchone();c.close()
        cuts=json.loads((p/'cuts.json').read_text());expected=[{'index':(j+1)*count//25,'stage':j%3,'exit':93,'cursor':(j+1)*count//25+int(j%3==2)} for j in range(24)] if mode=='crash' else []
        checks[mode]={'receipts':actual==receipts==got_receipts,'pointer_db':got_ptr==ptrs,'contacts':contacts==target,'cursor':metadata==(count,m['fixture_hashes']['visible.json'],m['index_sha256']),'cuts':cuts==expected}
    # Deliberate corruption on actual independently generated receipt.
    i=next(i for i,r in enumerate(receipts) if any(len(x['pointers'])>1 for x in r['contacts'].values()))
    want=receipts[i];party=next(p for p,x in want['contacts'].items() if len(x['pointers'])>1)
    controls=[]
    for key,val in [('send_count',-1),('outbound_after_inbound','bad'),('last_send',-1)]:
        bad=copy.deepcopy(want);bad['contacts'][party][key]=val;controls.append(not check_snapshot(bad,want))
    bad=copy.deepcopy(want);bad['contacts'][party]['pointers'].pop();controls.append(not check_snapshot(bad,want))
    bad=copy.deepcopy(want);bad['contacts'][party]['pointers'][0][2]='0'*64;controls.append(not check_snapshot(bad,want))
    bad=copy.deepcopy(want);bad['contacts'][party]['pointers'][0][0]=want['position']+1;controls.append(not check_snapshot(bad,want))
    gates={'exact_receipts':all(x['receipts'] for x in checks.values()),'exact_db':all(x['pointer_db'] and x['contacts'] and x['cursor'] for x in checks.values()),'crash':all(x['cuts'] for x in checks.values()),'controls':all(controls)}
    result={'gates':gates,'gate_pass':all(gates.values()),'checks':checks,'source_runs':len(stats),'contact_boundaries':count,'source_counts':stats,'raw_prefix_row_visits':scans,'indexed_input_rows':count,'latest_history_exact':latest_exact,'latest_status_exact':latest_status,'latest_total':latest_total,'actual_exits':len(cuts),'controls_rejected':sum(controls),'audit_wall_s':time.perf_counter()-t,'audit_peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'timing':{k:json.loads((root/k/'timing.json').read_text()) for k in ['clean','crash']}}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
