"""Data-only exact exposure matches, no semantics or replay of tools."""
import bisect,collections,copy,datetime,gzip,hashlib,json,pathlib,resource,sys,time
TOOLS={'slack_conversations_history','slack_search_public_and_private'}
def h(x):return hashlib.sha256(x.encode()).hexdigest()
def readtime(x):
    if not isinstance(x,str):return None
    try:return datetime.datetime.fromisoformat(x).strftime('%H:%M:%S')
    except ValueError:return None
def profiles(m):
    p=m.get('user_profile')
    return {p[k].casefold() for k in ('real_name','display_name','name') if isinstance(p,dict) and isinstance(p.get(k),str)}
def ok(e,i,m,j):
    return j>i and m.get('text')==e['x'] and e['who'].casefold() in profiles(m) and readtime(m.get('time'))==e['t']
def parse(e):
    if not isinstance(e.get('r'),str):return None
    try:v=json.loads(e['r'])
    except ValueError:return None
    if not isinstance(v,dict) or not isinstance(v.get('messages'),list):return None
    return [m for m in v['messages'] if isinstance(m,dict)]
def analyze(d):
    ev=d['events'];start=next(i for i,x in enumerate(ev) if x['k']=='prompt' and x.get('first'))
    eligible=[(i,e) for i,e in enumerate(ev) if i>=start and e['k']=='msg' and e.get('tool')=='slack_send_message' and e.get('to')==d['as'] and isinstance(e.get('who'),str) and isinstance(e.get('x'),str)]
    counts=collections.Counter();records=[];ix=collections.defaultdict(list);tx=collections.defaultdict(list);example=None
    t=time.perf_counter()
    for j,c in enumerate(ev):
        if j<start or c['k']!='call' or c.get('tool') not in TOOLS:continue
        counts['read_calls']+=1;messages=parse(c)
        if messages is None:counts['unparseable']+=1;continue
        counts['parseable']+=1
        for m in messages:
            if not isinstance(m.get('text'),str):continue
            counts['result_text_rows']+=1
            rec=(j,m);records.append(rec);key=h(m['text']);tx[key].append(rec);tm=readtime(m.get('time'));ns=profiles(m)
            if tm and ns:counts['fully_bound_rows']+=1
            for n in ns:
                if tm:ix[(key,n,tm)].append(rec)
    prep_s=time.perf_counter()-t;idx_time=0;brute_time=0;matches=[];lag=[]
    for i,e in eligible:
        t=time.perf_counter();key=h(e['x']);cands=ix.get((key,e['who'].casefold(),e['t']),[]);scans=0
        ci=bisect.bisect_right([j for j,_ in cands],i)
        found=None
        for j,m in cands[ci:]:
            scans+=1
            if ok(e,i,m,j):found=j;break
        texts=tx.get(key,[]);ti=bisect.bisect_right([j for j,_ in texts],i)
        textfound=next((j for j,m in texts[ti:] if m.get('text')==e['x']),None)
        counts['index_candidate_visits']+=scans;counts['index_bucket_ordinals']+=len(cands)+len(texts)
        idx_time+=time.perf_counter()-t
        # Brute oracle uses separately parsed timestamp/profile logic, no candidate helper or hashes.
        t=time.perf_counter();strict=[];textonly=[]
        for j,m in records:
            counts['brute_row_visits']+=1
            if j<=i or m.get('text')!=e['x']:continue
            textonly.append(j);profile=m.get('user_profile',{});name_matches=False
            if isinstance(profile,dict):
                name_matches=any(isinstance(profile.get(n),str) and profile[n].casefold()==e['who'].casefold() for n in ('name','display_name','real_name'))
            try:tm=datetime.datetime.fromisoformat(m['time']).time().isoformat(timespec='seconds')
            except (KeyError,TypeError,ValueError):tm=None
            if name_matches and tm==e['t']:
                strict.append(j)
                if example is None:example=(e,i,m,j)
        brute= min(strict) if strict else None;brutetext=min(textonly) if textonly else None;brute_time+=time.perf_counter()-t
        counts['matches']+=found==brute and textfound==brutetext
        counts['strict_exposed']+=found is not None;counts['text_exposed']+=textfound is not None
        counts['future_leak']+=found is not None and found<=i
        if found is not None:
            try:
                a=datetime.time.fromisoformat(e['t']);b=datetime.time.fromisoformat(ev[found]['t'])
                secs=lambda x:x.hour*3600+x.minute*60+x.second
                if secs(b)>=secs(a):lag.append(secs(b)-secs(a))
            except (ValueError,TypeError):pass
        matches.append({'inbound_pos':i,'strict_first_read':found,'text_first_read':textfound,'oracle_strict':brute,'oracle_text':brutetext})
    counts['eligible']=len(eligible)
    return dict(counts),matches,lag,example,{'index_build_s':prep_s,'index_query_s':idx_time,'brute_query_s':brute_time}
def run(source,manifest,out):
    t=time.perf_counter();m=json.loads(manifest.read_text());stats={};tot=collections.Counter();detail={};lags=[];example=None;timing=collections.Counter()
    for f in m['files']:
        p=source/f['name'];raw=p.read_bytes();assert hashlib.sha256(raw).hexdigest()==f['sha256']
        with gzip.open(p,'rb') as z:s=z.read(16*1024*1024+1)
        assert len(s)<=16*1024*1024;d=json.loads(s);assert d['task']==f['task']
        counts,matched,lag,sample,tm=analyze(d);assert d['run'] not in stats;stats[d['run']]=counts;detail[d['run']]=matched;tot.update(counts);lags+=lag;timing.update(tm)
        if sample is not None and example is None:example=sample
    controls=[]
    assert example is not None;e,i,msg,j=example;assert ok(e,i,msg,j)
    x=copy.deepcopy(e);x['who']='__unknown_test_sender__';controls.append(not ok(x,i,msg,j))
    x=copy.deepcopy(e);x['t']='99:99:99';controls.append(not ok(x,i,msg,j))
    x=copy.deepcopy(e);x['x']+=' __altered__';controls.append(not ok(x,i,msg,j))
    controls.append(not ok(e,i,msg,i-1))
    x=copy.deepcopy(msg);x.pop('user_profile',None);controls.append(not ok(e,i,x,j))
    x=copy.deepcopy(msg);x.pop('time',None);controls.append(not ok(e,i,x,j))
    assert tot['eligible']>0;gates={'exact_index':tot['matches']==tot['eligible'],'no_future':tot['future_leak']==0,'controls':all(controls)}
    lagstats={'n':len(lags),'min':min(lags) if lags else None,'median':sorted(lags)[len(lags)//2] if lags else None,'max':max(lags) if lags else None}
    result={'gates':gates,'gate_pass':all(gates.values()),'runs':len(stats),'counts':dict(tot),'per_run':stats,'lag_seconds':lagstats,'controls_rejected':sum(controls),'timing':dict(timing),'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.write_text(json.dumps(result,indent=2)+'\n');out.with_name('matched-ordinals.json').write_text(json.dumps(detail,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
