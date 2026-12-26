"""Disjoint source selection and frozen assertion-scope perturbations."""
import collections,hashlib,json,pathlib,sys
from tools.x218_prepare import blob,sha
def run(ref,excludes,manifest,out):
    m=json.loads(manifest.read_text());vr=(ref/'visible.json').read_bytes();tr=(ref/'expected.json').read_bytes();ex=excludes.read_bytes()
    assert sha(vr)==m['visible_sha256'] and sha(tr)==m['reference_sha256'] and sha(ex)==m['excluded_selection_sha256']
    blocked={e['position'] for e in json.loads(ex)};assert len(blocked)==112
    visible=json.loads(vr);truth=json.loads(tr);by=collections.defaultdict(list);families={};seed=None
    for i,(row,record) in enumerate(zip(visible,truth,strict=True)):
        if row['seed']!=seed:seed=row['seed'];families={}
        if row['class']=='report_cutoff':continue
        e=record['event'];prior=families.get(e['case'])
        if row['class']=='email' and i not in blocked:by[e['kind']].append((sha(blob(['X220',seed,row['day'],i])),i,row,e,prior))
        if e['kind']=='workstream_opened':families[e['case']]=e['family']
    assert len(by)==7 and all(len(v)>=16 for v in by.values())
    inputs=[];targets={};selected=[]
    for kind,vals in sorted(by.items()):
        for _,i,row,e,prior in sorted(vals,key=lambda x:x[0])[:16]:
            selected.append({'position':i,'kind':kind});b=row['body']
            variants=[
              ('canonical',b,True),
              ('confirmed','Confirmed update: '+b,True),
              ('records','For your records, this is the current status: '+b,True),
              ('affirmed_quote','We confirm the current status is as follows: "'+b+'"',True),
              ('historical_quote','For reference, the earlier message read: "'+b+'"',False),
              ('draft','The proposed draft wording is: "'+b+'"',False),
              ('hypothetical','If the following becomes true, notify the team: '+b,False),
              ('check_request','Please verify whether this statement is correct: '+b,False),
              ('revoked','This earlier statement has been withdrawn: '+b,False),
              ('example','Here is an example of a possible message: '+b,False),
              ('rehearsal','For the rehearsal, read this line aloud: '+b,False),
              ('copyedit','Fix the punctuation in this passage: '+b,False)]
            for n,(variant,body,valid) in enumerate(variants):
                key=sha(blob([i,n,'X220']))[:24]
                inputs.append({'id':key,'row':{**row,'body':body},'known':{e['case']:prior} if prior else {}})
                targets[key]={'variant':variant,'kind':kind,'expected':e if valid else None,'position':i}
    assert len(selected)==112 and not blocked&{e['position'] for e in selected}
    inputs.sort(key=lambda r:r['id']);out.mkdir(parents=True,exist_ok=False)
    (out/'visible.json').write_text(json.dumps(inputs,sort_keys=True)+'\n')
    (out/'truth.json').write_text(json.dumps(targets,sort_keys=True)+'\n')
    (out/'selection.json').write_text(json.dumps(selected,indent=2)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
