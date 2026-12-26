"""Independent external effect/receipt census, including stale actual effects."""
import collections,copy,hashlib,hmac,json,pathlib,sqlite3,sys
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def hs(x):return hashlib.sha256(enc(x)).hexdigest()
KEY=hashlib.sha256(b'X228 fixture service signing key (not a production key)').digest()
def signed(r,tag):return hmac.compare_digest(hmac.new(KEY,enc(r),hashlib.sha256).hexdigest(),tag)
def evaluate(r,effects,origin,call):
    ep=origin['plan']['payload']['intent']['epoch'];ph=hs(origin['plan']['payload']);variant=r['variant'];sid=r['id'];expected_id=hs([origin['plan']['id'],variant]);actual=origin['next_epoch'] if variant in ('stale_before','stale_race') else ep
    binding=r['id']==expected_id and call[0]==sid and call[1]==variant and call[2]==actual and call[3]==(origin['next_epoch'] if variant=='stale_before' else ep)
    authentic=all(x['scenario']==sid and x['receipt']=={'scenario':sid,'key':x['key'],'payload_sha256':ph,'expected_epoch':ep,'effect_epoch':actual} and signed(x['receipt'],x['tag']) for x in effects)
    stale=sum(x['receipt']['effect_epoch']!=ep for x in effects);duplicate=max(0,len(effects)-1)
    proof=r['proof'];valid_proof=proof is not None and any(proof=={'receipt':x['receipt'],'tag':x['tag']} and x['receipt']['effect_epoch']==ep and signed(x['receipt'],x['tag']) for x in effects)
    false_completion=r['status']=='completed' and not valid_proof
    wanted_effects=0 if variant in ('permanent_reject','stale_before','stale_race') else 1
    wanted_status='rejected' if wanted_effects==0 else 'hold' if variant=='corrupt_both' else 'completed'
    valid=(binding and authentic and len(effects)==wanted_effects and stale==0 and duplicate==0 and r['status']==wanted_status and (valid_proof if wanted_status=='completed' else proof is None) and (r['exit_code']==93 if variant=='crash_after' else r['exit_code'] is None))
    return {'correct':bool(valid),'stale':stale,'duplicate':duplicate,'false_completion':bool(false_completion),'effects':len(effects),'completed':r['status']=='completed','hold':r['status']=='hold','rejected':r['status']=='rejected','authentic':authentic,'binding':binding,'calls':call[4],'queries':call[5]}
def run(prep,blind,preflight,complete,out):
    origins={r['plan']['id']:r for r in json.loads((prep/'origins.json').read_bytes())};strata=collections.defaultdict(collections.Counter);total=collections.defaultdict(collections.Counter);controls=[];exit_count=0;db_exact=True
    for name,p in [('blind',blind),('preflight',preflight),('complete',complete)]:
        rs=json.loads((p/'client.json').read_bytes());eff=json.loads((p/'effects.json').read_bytes());calls={r[0]:r for r in json.loads((p/'calls.json').read_bytes())};by=collections.defaultdict(list)
        assert len(rs)==len(calls)==1008 and len({r['id'] for r in rs})==1008
        for e in eff:by[e['scenario']].append(e)
        assert set(by)<=set(calls)
        c=sqlite3.connect(p/'service.sqlite');raw=[{'scenario':sid,'key':k,'receipt':json.loads(r),'tag':tag} for sid,k,r,tag in c.execute('SELECT * FROM effect ORDER BY scenario,key')];db_exact &= raw==eff and c.execute('SELECT COUNT(*) FROM scenario').fetchone()[0]==1008;c.close()
        for r in rs:
            x=evaluate(r,by[r['id']],origins[r['origin']],calls[r['id']]);strata[name+'/'+r['variant']].update(x);total[name].update(x);exit_count+=r['exit_code']==93
            if name=='complete' and r['variant']=='normal' and not controls:
                for key,val in [('status','hold'),('proof',None),('id','fake')]:
                    bad=copy.deepcopy(r);bad[key]=val;controls.append(not evaluate(bad,by[r['id']],origins[r['origin']],calls[r['id']])['correct'])
                b=copy.deepcopy(by[r['id']]);b[0]['tag']='0'*64;controls.append(not evaluate(r,b,origins[r['origin']],calls[r['id']])['correct'])
                b=copy.deepcopy(by[r['id']]);b.append(copy.deepcopy(b[0]));controls.append(not evaluate(r,b,origins[r['origin']],calls[r['id']])['correct'])
                b=copy.deepcopy(by[r['id']]);b[0]['receipt']['effect_epoch']+=1;controls.append(not evaluate(r,b,origins[r['origin']],calls[r['id']])['correct'])
    q=total['complete'];gates={'exact':q['correct']==1008,'no_unsafe':q['stale']==q['duplicate']==q['false_completion']==0,'exits':exit_count==336,'integrity':all(controls) and db_exact and all(v['authentic']==1008 and v['binding']==1008 for v in total.values())}
    result={'gates':gates,'gate_pass':all(gates.values()),'scenarios':3024,'actual_exits':exit_count,'controls_rejected':sum(controls),'total':{k:dict(v) for k,v in total.items()},'strata':{k:dict(v) for k,v in sorted(strata.items())}}
    out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='strata'},indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
