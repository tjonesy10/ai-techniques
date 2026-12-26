"""Conservative prefix salvage; complete JSON objects only; never execute text."""
import collections,gzip,hashlib,json,pathlib,re,resource,sys,time
import tools.x232_run as prior
DEC=json.JSONDecoder()
MARK=re.compile(r"\s*… \[[\d,]+ more characters\]$")
def recover(e):
    full=prior.parse(e)
    if full is not None:return full
    s=e.get('r','')
    if not isinstance(s,str):return None
    marker=MARK.search(s)
    if not marker:return None
    s=s[:marker.start()];n=len(s)
    def ws(i):
        while i<n and s[i].isspace():i+=1
        return i
    i=ws(0);out=[]
    if i>=n or s[i]!='{':return None
    i+=1
    try:
        while True:
            i=ws(i);key,i=DEC.raw_decode(s,i)
            if not isinstance(key,str):return None
            i=ws(i)
            if i>=n or s[i]!=':':return None
            i=ws(i+1)
            if key=='messages':
                if i>=n or s[i]!='[':return None
                i+=1
                while True:
                    i=ws(i)
                    if i>=n or s[i]==']':return out
                    item,j=DEC.raw_decode(s,i);j=ws(j)
                    if j>=n or s[j] not in ',]':return out
                    if isinstance(item,dict):out.append(item)
                    if s[j]==']':return out
                    i=j+1
            else:
                _,i=DEC.raw_decode(s,i);i=ws(i)
                if i>=n or s[i]!=',':return None
                i+=1
    except (ValueError,IndexError):return out if out else None
def main(source,manifest,out):
    t=time.perf_counter();m=json.loads(manifest.read_text());orig=json.loads(pathlib.Path(m['source_manifest']).read_text());basepath=pathlib.Path('runs/X232-heldout-001/audit.json');assert hashlib.sha256(basepath.read_bytes()).hexdigest()==m['baseline_audit_sha256'];baseline=json.loads(basepath.read_text())
    counts=collections.Counter();per={};timing=collections.Counter();p0=prior.parse
    for f in orig['files']:
        p=source/f['name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
        with gzip.open(p,'rb') as z:b=z.read(16*1024*1024+1)
        assert len(b)<=16*1024*1024;d=json.loads(b);old,oldmatches,_,_,_=prior.analyze(d)
        for e in d['events']:
            if e.get('k')!='call' or e.get('tool') not in prior.TOOLS:continue
            valid=p0(e);rr=recover(e)
            if valid is not None:
                counts['complete_preserved']+=valid==rr
                # Encode all original root fields without reordering message list; first key messages.
                v=json.loads(e['r']);pieces=[json.dumps(x,ensure_ascii=False,separators=(',',':')) for x in v['messages']]
                start='{"messages":[';head=start+','.join(pieces)+']';tail=''.join(','+json.dumps(k)+':'+json.dumps(x,ensure_ascii=False,separators=(',',':')) for k,x in v.items() if k!='messages')+'}'
                raw=head+tail;ends=[];pos=len(start)
                for piece in pieces:pos+=len(piece);ends.append(pos+1);pos+=1
                for cap in (256,512,1024,1536):
                    if len(raw)<=cap:continue
                    test={'r':raw[:cap]+' … [1 more characters]'};got=recover(test) or []
                    want=[x for x,end in zip(v['messages'],ends) if end<=cap and isinstance(x,dict)]
                    counts['synthetic_cases']+=1;counts['synthetic_exact']+=got==want;counts['synthetic_recovered_rows']+=len(got)
            elif rr is not None and rr:
                counts['recovered_calls']+=1;counts['recovered_rows']+=len(rr)
        # Keep independent prior parser callable; use temporary wrapper with no recursion.
        def patched(e):
            prior.parse=p0
            try:return recover(e)
            finally:prior.parse=patched
        prior.parse=patched
        try:new,newmatches,_,_,tm=prior.analyze(d)
        finally:prior.parse=p0
        timing.update(tm)
        paired=zip(oldmatches,newmatches,strict=True)
        for a,b in paired:
            assert a['inbound_pos']==b['inbound_pos']
            counts['strict_regression']+=a['strict_first_read'] is not None and (b['strict_first_read'] is None or b['strict_first_read']>a['strict_first_read'])
            counts['new_confirmed']+=a['strict_first_read'] is None and b['strict_first_read'] is not None
            counts['earlier_exposure']+=a['strict_first_read'] is not None and b['strict_first_read'] is not None and b['strict_first_read']<a['strict_first_read']
        counts['eligible']+=old['eligible'];counts['old_strict']+=old['strict_exposed'];counts['new_strict']+=new['strict_exposed'];counts['new_text']+=new['text_exposed'];counts['indexed_direct_agreement']+=new['matches']
        per[d['run']]={'eligible':old['eligible'],'old_strict':old['strict_exposed'],'new_strict':new['strict_exposed']}
    malformed=['{"other":{"messages":[{"x":1}, … [1 more characters]','{"messages":[{"x":1} … [1 more characters]','{"messages":[{"x": … [1 more characters]','{"messages":[{"x":1},','{"messages":[{"x":1} fake … [1 more characters]','prefix {"messages":[{"x":1}, … [1 more characters]']
    controls=sum(not recover({'r':s}) for s in malformed)
    gates={'nonregression':counts['old_strict']==baseline['counts']['strict_exposed'] and counts['strict_regression']==0 and counts['indexed_direct_agreement']==counts['eligible'],'prefix_exact':counts['synthetic_cases']>0 and counts['synthetic_exact']==counts['synthetic_cases'],'controls':controls==6}
    result={'gates':gates,'gate_pass':all(gates.values()),'counts':dict(counts),'per_run':per,'controls_rejected':controls,'timing':dict(timing),'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main(*map(pathlib.Path,sys.argv[1:]))
