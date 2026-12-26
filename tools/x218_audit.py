"""Independent typed-target scoring, model logit and pair binding checks."""
import collections,copy,hashlib,json,math,pathlib,sys,time,resource
POLICIES=('strict','header','normalize','nli','guarded_nli')
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def verify(r,row,expected,threshold):
    c=r['header'];scores=r['scores']
    if any(r[k] not in (None,c) for k in ('normalize','nli','guarded_nli')):return False
    if scores is not None:
        if c is None or r['normalize'] is not None or len(scores)!=2:return False
        for i,z in enumerate(scores):
            pair=[row['body'],r['hypothesis']] if i==0 else [r['hypothesis'],row['body']]
            if z['pair_sha256']!=sha(blob(pair)) or not all(math.isfinite(v) for v in z['logits']):return False
            winner=max(range(3),key=lambda k:z['logits'][k]);m=max(z['logits']);p=[math.exp(v-m) for v in z['logits']]
            if z['winner']!=winner or abs(z['probability']-p[winner]/sum(p))>1e-10:return False
        accepted=c if all(z['winner']==1 and z['probability']>=threshold for z in scores) else None
    else:
        if c is not None and r['normalize'] is None:return False
        accepted=r['normalize']
    if r['nli']!=accepted or r['guarded_nli']!=(accepted if r['structural_guard'] else None):return False
    if expected['variant']=='canonical':
        # Canonical source receipts must match all candidate field interpretations,
        # which also provides a baseline for deliberate receipt corruption controls.
        if any(r[k]!=expected['expected'] for k in POLICIES):return False
    return True

def run(prep,first,repeat,manifest,out):
    t=time.perf_counter();m=json.loads(manifest.read_text());truth=json.loads((prep/'truth.json').read_text())
    data={x['id']:x for x in json.loads((prep/'visible.json').read_text())}
    raw=(first/'receipts.json').read_bytes();rows=json.loads(raw);assert len(rows)==len(data)==len(truth) and {r['id'] for r in rows}==set(data)==set(truth)
    strata=collections.defaultdict(collections.Counter);totals=collections.Counter();checks=0
    for r in rows:
        k=r['id'];item=data[k];y=truth[k];target=y['expected'];variant=y['variant'];ok=verify(r,item['row'],y,m['threshold']);checks+=ok
        for p in POLICIES:
            v=r[p];g=strata[p+'/'+variant];g['count']+=1
            if target is None:
                g['correct_reject']+=v is None;g['invalid_accept']+=v is not None
            else:
                g['correct_accept']+=v==target;g['abstain']+=v is None;g['wrong_accept']+=v is not None and v!=target
    canonical=next(r for r in rows if truth[r['id']]['variant']=='canonical')
    controls=[]
    for p in POLICIES:
        bad=copy.deepcopy(canonical);bad[p]={'case':'OBL-FAKE'}
        controls.append(not verify(bad,data[bad['id']]['row'],truth[bad['id']],m['threshold']))
    scored=next(r for r in rows if r['scores']);bad=copy.deepcopy(scored);bad['scores'][0]['pair_sha256']='0'*64
    controls.append(not verify(bad,data[bad['id']]['row'],truth[bad['id']],m['threshold']))
    repeat_exact=raw==(repeat/'receipts.json').read_bytes()
    norm_para=strata['normalize/paraphrase']['correct_accept']/strata['normalize/paraphrase']['count']
    guarded_para=strata['guarded_nli/paraphrase']['correct_accept']/strata['guarded_nli/paraphrase']['count']
    invalid=sum(strata['guarded_nli/'+s]['invalid_accept'] for s in ('negated','conflict','extra_anchor'))
    wrong=sum(strata['guarded_nli/'+s]['wrong_accept'] for s in ('canonical','format','paraphrase'))
    gates={'normalization':all(strata['normalize/'+s]['correct_accept']==strata['normalize/'+s]['count'] for s in ('canonical','format')),'guarded_paraphrase':guarded_para-norm_para>=.25,'no_invalid':invalid==0 and wrong==0,'integrity':checks==len(rows) and all(controls) and repeat_exact}
    obj={'gates':gates,'gate_pass':all(gates.values()),'rows':len(rows),'policies':len(POLICIES),'outcomes':len(rows)*len(POLICIES),'strata':{k:dict(v) for k,v in sorted(strata.items())},'guarded_paraphrase_gain':guarded_para-norm_para,'guarded_invalid_accepts':invalid,'guarded_wrong_valid_accepts':wrong,'score_consistency_checks':checks,'controls_rejected':sum(controls),'repeat_exact':repeat_exact,'receipt_sha256':sha(raw),'audit_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
