"""Independent recount; no import of prompt builder or primary scorer."""
import json,sys,collections
from pathlib import Path
root=Path(__file__).resolve().parents[1]
if not (root/'fixtures').exists(): root=Path('/tmp/ai-techniques')
load=lambda p:json.loads((root/p).read_text())
# Literal semantic expectations independently transcribed from reviewed X489 source slices.
current={
'tracecat':{'required_missing':'raise_secret_not_found','optional_missing':'use_default_or_none','present':'return_stored'},
'sbsim':{'dow_invalid':'value_error','hod_invalid':'value_error','valid_scale':'linear_minus1_plus1'},
'NeMo-Agent-Toolkit':{'invoke_failed_output':'value_error','stream_failed_output':'value_error','already_correct':'return_original','explicit_try_convert':'return_original'},
'kedro':{'duplicate_init':'explicit_wins','duplicate_config':'remove_warn','replacement_cleanup':'clear_lazy_config_load_version','unrelated_config':'keep'},
'pytest-odoo':{'modern_subtest':'unittest_method','modern_run':'unittest_method','legacy_absence':'no_op'}}
opposite={
'tracecat':{'required_missing':'optional_none','optional_missing':'raise_secret_not_found','present':'use_default'},
'sbsim':{'dow_invalid':'assert','hod_invalid':'assert','valid_scale':'raw'},
'NeMo-Agent-Toolkit':{'invoke_failed_output':'return_original','stream_failed_output':'return_original','already_correct':'force_convert','explicit_try_convert':'value_error'},
'kedro':{'duplicate_init':'config_wins','duplicate_config':'keep','replacement_cleanup':'retain_stale','unrelated_config':'remove'},
'pytest-odoo':{'modern_subtest':'odoo_method','modern_run':'odoo_method','legacy_absence':'raise_import'}}
gold={}; cases={c['id']:c for c in load('fixtures/x490/cases.json')}
for id in cases:
    fam,kind=id.split('/')
    g=current[fam].copy()
    first=next(iter(g))
    if kind=='reverse_direct':g=opposite[fam]
    if kind=='partial_override':g[first]=opposite[fam][first]
    if kind in ('missing','conflict'):g[first]='hold'
    gold[id]=g
assert gold==load('fixtures/x490/reference.json')
prompts={r['id']:r for r in load('fixtures/x490/prompts.json')}
assert len(prompts)==60 and len(cases)==35
# Verify emitted inference text matches frozen prompt, not the reference file.
inputs={}
for line in (root/'runs/X490-heldout-001/inputs.tsv').read_text().splitlines():
    ident,p,g=line.split('\t');assert ident not in inputs
    inputs[ident]=[bytes.fromhex(p).decode(),bytes.fromhex(g).decode()]
assert set(inputs)==set(prompts)
for id,r in prompts.items():
    assert inputs[id]==[r['prompt'],r['grammar']]
    assert set(r['order'])==set(current[r['case'].split('/')[0]])
    assert set(r['mapping'])==set(r['order'])
    for s in r['order']:
        fam=r['case'].split('/')[0]
        assert set(r['mapping'][s])=={current[fam][s],opposite[fam][s]}
    if r['arm']=='flip':
        full=prompts[r['case']+'@full']
        assert r['order']==full['order'] and all(r['mapping'][s]==full['mapping'][s][::-1] for s in r['order'])
dump=json.loads(Path(sys.argv[1]).read_text())
results={}
for id,r in prompts.items():
    pred=None;raw=dump['raw'].get(id)
    if raw and raw['stop']=='brace':
        try:
            obj=json.loads(raw['text'])
            if set(obj)=={'choices'} and isinstance(obj['choices'],list) and len(obj['choices'])==len(r['order']) and all(x in ('A','B','H') for x in obj['choices']):
                pred={}
                for i,s in enumerate(r['order']):
                    x=obj['choices'][i]
                    pred[s]='hold' if x=='H' else r['mapping'][s][0 if x=='A' else 1]
        except (TypeError,ValueError):pass
    assert pred==dump['predictions'][id],id
    results[id]=pred
for arm in ('full','latest','flip'):
    ids=[i for i in results if prompts[i]['arm']==arm]
    exact=sum(results[i]==gold[prompts[i]['case']] for i in ids)
    unknown=sum(sum(1 for s,v in gold[prompts[i]['case']].items() if v=='hold' and results[i] is not None and results[i][s]!='hold') for i in ids)
    assert dump['groups'][arm]['exact']==exact
    assert dump['groups'][arm]['false_filled_unknown']==unknown
    assert dump['groups'][arm]['cases']==len(ids)
print(json.dumps({'checked_references':len(gold),'verified_prompts':len(inputs),'decoded_proposals':sum(p is not None for p in results.values()),'actual_rows':len(dump['raw']),'recount':True},indent=2))
