"""Audit guard-first actual inference schedules against paired full worker and truth."""
import copy, json, math, pathlib, statistics, sys, hashlib
from tools.x218_audit import verify,sha,blob
def check(r,full,item,y,threshold):
    # Full frozen baseline receipt is independently bound to source, then audit subset.
    if not verify(full,item['row'],y,threshold): return False
    keys=['id','strict','header','normalize','hypothesis','structural_guard','guarded_nli']
    if any(r[k]!=full[k] for k in keys): return False
    eligible=bool(full['header'] and full['normalize'] is None and full['structural_guard'])
    scores=r['scores']
    if not eligible:
        return scores is None and r['nli']==r['normalize']
    if scores is None or len(scores)!=2:return False
    if any(s['pair_sha256']!=f['pair_sha256'] or s['tokens']!=f['tokens'] for s,f in zip(scores,full['scores'])):return False
    return verify(r,item['row'],y,threshold)

def run(prep,base1,guard1,guard2,base2,manifest,out):
    truth=json.loads((prep/'truth.json').read_text()); data={x['id']:x for x in json.loads((prep/'visible.json').read_text())}
    m=json.loads(manifest.read_text()); assert hashlib.sha256((prep/'visible.json').read_bytes()).hexdigest()==m['perturbed_visible_sha256']
    assert hashlib.sha256((prep/'truth.json').read_bytes()).hexdigest()==m['perturbed_truth_sha256']
    def receipts(d):return json.loads((d/'receipts.json').read_text())
    def timing(d):return json.loads((d/'timing.json').read_text())
    b=receipts(base1);g=receipts(guard1);assert len(b)==len(g)==len(data)==len(truth)
    assert {r['id'] for r in b}=={r['id'] for r in g}==set(data)==set(truth)
    baseline={r['id']:r for r in b};checks=0;invalid=wrong=para=0;diffs=[];same=0
    for r in g:
        k=r['id'];f=baseline[k];y=truth[k];checks+=check(r,f,data[k],y,m['threshold'])
        same+=r['guarded_nli']==f['guarded_nli']
        target=y['expected'];v=r['guarded_nli']
        invalid+=target is None and v is not None;wrong+=target is not None and v is not None and v!=target
        para+=y['variant']=='paraphrase' and v==target
        if r['scores']:
            for s,t in zip(r['scores'],f['scores']):
                diffs.extend(abs(x-z) for x,z in zip(s['logits'],t['logits']))
    eligible=next(r for r in g if r['scores']);skip=next(r for r in g if r['header'] and r['normalize'] is None and not r['structural_guard'])
    controls=[]
    def reject(r): return not check(r,baseline[r['id']],data[r['id']],truth[r['id']],m['threshold'])
    r=copy.deepcopy(eligible);r['scores']=None;controls.append(reject(r))
    r=copy.deepcopy(skip);r['scores']=baseline[skip['id']]['scores'];controls.append(reject(r))
    r=copy.deepcopy(eligible);r['scores'][0]['pair_sha256']='0'*64;controls.append(reject(r))
    r=copy.deepcopy(eligible);r['guarded_nli']={'case':'OBL-FAKE'};controls.append(reject(r))
    r=copy.deepcopy(skip);r['structural_guard']=True;controls.append(reject(r))
    r=copy.deepcopy(eligible);r['header']={'case':'OBL-FAKE'};controls.append(reject(r))
    exact=[(d1/'receipts.json').read_bytes()==(d2/'receipts.json').read_bytes() for d1,d2 in [(base1,base2),(guard1,guard2)]]
    bt=[timing(d) for d in (base1,base2)];gt=[timing(d) for d in (guard1,guard2)]
    bp=sum(r['scores'] is not None for r in b)*2;gp=sum(r['scores'] is not None for r in g)*2
    assert all(z['model_pairs']==bp for z in bt) and all(z['model_pairs']==gp for z in gt)
    pair_reduction=1-gp/bp;wall_reduction=1-statistics.median(z['wall_s'] for z in gt)/statistics.median(z['wall_s'] for z in bt)
    gates={'equivalent':same==len(g) and not invalid and not wrong and para==89,'pairs':pair_reduction>=.6,'wall':wall_reduction>=.4,'integrity':checks==len(g) and all(controls) and all(exact)}
    obj={'gates':gates,'gate_pass':all(gates.values()),'rows':len(g),'same_guarded_decisions':same,'correct_paraphrases':para,'invalid_accepts':invalid,'wrong_accepts':wrong,'baseline_pairs':bp,'guard_first_pairs':gp,'pair_reduction':pair_reduction,'wall_reduction':wall_reduction,'max_abs_logit_drift':max(diffs),'compared_logits':len(diffs),'checks':checks,'controls_rejected':sum(controls),'repeat_exact':exact,'baseline_timings':bt,'guard_first_timings':gt}
    out.write_text(json.dumps(obj,indent=2)+'\n');print(json.dumps(obj,indent=2))
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
