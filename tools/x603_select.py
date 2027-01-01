"""ATE-enriched public metadata selection only. Never emit prompts or reference labels."""
import copy,json,sys,urllib.request
from pathlib import Path
from tools.x591_causalds import REV,MAIN,strict_json,project,split,NoRedirect,sha
from tools.x592_contracts import EXAM,verify
ROOT=Path(__file__).resolve().parents[1]
PIN={591:'78ea7bde4881acb044cbef34085b0b8dce680435083d9c346f6361a9cc2502c7',
     595:'ca96eb72bd20e911f11ff31e496ce9b218c49cf2cb0ca6c863b724064eed151c',
     599:'90f6b5989e56609999c57d41537ec9f327ddd7d3f9559d9f11c5e854a678f6d1',
     601:'e8bad280046c4d239d32c8aa51c1d618e1046646b943895c6232f3bfed5c8697'}
KINDS=('method_label','n_valid_adjustment_sets','all_minimal_adjustment_sets')
def prior():
    d={}
    for k,v in PIN.items():
        raw=(ROOT/f'runs/X{k}-dev-001/manifest.json').read_bytes()
        if sha(raw)!=v:raise ValueError('prior identity')
        d[k]=strict_json(raw)
    return d
def metadata(tree,exam):
    d=prior();rows=project(tree)
    if rows!=d[591]['rows'] or split(rows)!=d[591]['groups']:raise ValueError('cohort identity')
    eligible={g['ids'][0] for g in d[591]['groups'] if g['cohort']=='unassigned' and len(g['ids'])==1}
    prior_ids={i['scene_id'] for k in (595,599,601) for i in d[k]['items']}
    remain=eligible-prior_ids
    results=[];seen=set()
    for x in exam['items']:
        sid=x['scene_id']
        if sid not in remain:continue
        if sid in seen:raise ValueError('multiple exam tasks')
        seen.add(sid)
        m={k:x[k] for k in ('scene_id','task_id','task_type','output_variant','input_mode','observation_variant','output_type')}
        if m['task_type']=='identification' and m['input_mode']=='symbolic' and m['output_variant'] in KINDS and m['task_id']=='identification__'+m['output_variant'] and m['output_type']=='json':
            results.append(m)
    if seen!=remain:raise ValueError('missing remaining scene')
    return sorted(results,key=lambda x:x['scene_id']),len(remain)
def select(rows):
    if len({x['scene_id'] for x in rows})!=len(rows):raise ValueError('duplicate scene')
    def rank(x):return sha(('X603-ATE-metadata:'+x['scene_id']).encode())
    out=[]
    for kind in KINDS:
        out.extend(sorted((x for x in rows if x['output_variant']==kind),key=rank)[:2])
    used={x['scene_id'] for x in out}
    out.extend(sorted((x for x in rows if x['scene_id'] not in used),key=rank)[:6-len(out)])
    return out
def acquire(folder):
    folder.mkdir(parents=True,exist_ok=True)
    def get(url,limit):
        with urllib.request.build_opener(NoRedirect()).open(url,timeout=30) as f:
            if f.geturl()!=url:raise ValueError('redirect')
            return f.read(limit)
    treepath=folder/'tree.json'
    if not treepath.exists():treepath.write_bytes(get('https://api.github.com/repos/andleb/CausalDS/git/trees/'+REV+'?recursive=1',20_000_000))
    tree=strict_json(treepath.read_bytes())
    if tree['sha']!=REV or tree['truncated']:raise ValueError('tree identity')
    index={x['path']:x for x in tree['tree'] if x['type']=='blob'}
    path=folder/'exam.json';entry=index[EXAM]
    if not path.exists():path.write_bytes(get('https://raw.githubusercontent.com/andleb/CausalDS/'+REV+'/'+EXAM,entry['size']+1))
    raw=path.read_bytes();r=verify(entry,raw)
    rows,n=metadata(tree,strict_json(raw))
    return dict(revision=REV,prior_hashes=PIN,exam_receipt=r,remaining=n,candidates=rows,selected=select(rows),whole_exam_transport_exposure=True,reference_access=False,story_access=False)
def verify_selection(tree,raw,claimed):
    try:
        rows,n=metadata(tree,strict_json(raw))
        entry=next(x for x in tree["tree"] if x["path"]==EXAM and x["type"]=="blob")
        if claimed["exam_receipt"]!=verify(entry,raw):return False
        # Independent ordinal selection by digest and subtype, then remaining global order.
        groups={k:[] for k in KINDS}
        for r in rows:groups[r['output_variant']].append(r)
        ordered=lambda group:sorted(group,key=lambda r:int(sha(('X603-ATE-metadata:'+r['scene_id']).encode()),16))
        chosen=[r for k in KINDS for r in ordered(groups[k])[:2]]
        chosen_ids={r['scene_id'] for r in chosen}
        chosen+=ordered([r for r in rows if r['scene_id'] not in chosen_ids])[:6-len(chosen)]
        return claimed['revision']==REV and claimed['prior_hashes']==PIN and claimed['remaining']==n and claimed['candidates']==rows and claimed['selected']==chosen and claimed['whole_exam_transport_exposure'] is True and claimed['reference_access'] is False and claimed['story_access'] is False
    except (KeyError,TypeError,ValueError,StopIteration):return False
def audit(folder):
    r=acquire(folder);tree=strict_json((folder/'tree.json').read_bytes());raw=(folder/'exam.json').read_bytes();exam=strict_json(raw)
    if not verify_selection(tree,raw,r):raise ValueError('selection mismatch')
    n=0
    for k,v in [('revision','0'*40),('prior_hashes',{}),('remaining',-1),('exam_receipt',{}),('candidates',[]),('selected',[]),('reference_access',True),('story_access',True),('whole_exam_transport_exposure',False)]:
        mutant=copy.deepcopy(r);mutant[k]=v
        if mutant==r:continue
        if verify_selection(tree,raw,mutant):raise AssertionError(k)
        n+=1
    return dict(**r,mutations_rejected=n)
if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),sort_keys=True,indent=2))
